"""Casos de uso: coordina dominio, consultas y transacciones SQLAlchemy.

La interfaz llama estos métodos; no necesita conocer SQL ni calcular cobros.
"""

from contextlib import contextmanager
from datetime import datetime, timedelta

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from .dominio import (
    CobroDiario, CobroMensual, CobroPorMinuto, ErrorNegocio,
    Vehiculo, normalizar_patente,
)
from .funciones import (
    esta_vigente, filtrar_pagos, periodos_se_superponen,
    resumir_recaudacion, validar_fechas,
)
from .persistencia import EstadiaORM, PagoORM, SuscripcionORM, VehiculoORM, crear_base


TIPOS_COBRO = {"minuto": CobroPorMinuto, "diaria": CobroDiario, "mensual": CobroMensual}
TARIFAS_PREDETERMINADAS = {"minuto": 80, "diaria": 12000, "mensual": 90000}


def fecha_local(fecha=None):
    """El reloj solo se consulta en el borde del servicio, no en funciones puras."""
    fecha = datetime.now() if fecha is None else fecha
    if not isinstance(fecha, datetime) or fecha.tzinfo is not None:
        raise ErrorNegocio("Usa una fecha y hora local válida, sin zona horaria.")
    return fecha


class ServicioEstacionamiento:
    def __init__(self, ruta_bd=None, tarifas=None):
        self.__tarifas = dict(TARIFAS_PREDETERMINADAS if tarifas is None else tarifas)
        if set(self.__tarifas) != set(TIPOS_COBRO):
            raise ErrorNegocio("Debes definir tarifas para minuto, diaria y mensual.")
        for codigo, tarifa in self.__tarifas.items():
            TIPOS_COBRO[codigo](tarifa)  # Las propiedades del dominio validan el valor.
        self.motor, self.Sesion, self.ruta_bd = crear_base(ruta_bd)

    @property
    def tarifas(self):
        return dict(self.__tarifas)  # Una copia evita modificaciones accidentales.

    @contextmanager
    def _transaccion(self):
        with self.Sesion() as sesion:
            try:
                # SQLite admite un escritor a la vez. Reservar el turno antes de
                # consultar evita que dos solicitudes acepten el mismo período.
                sesion.execute(text("BEGIN IMMEDIATE"))
                yield sesion
                sesion.commit()
            except IntegrityError as error:
                sesion.rollback()
                raise ErrorNegocio("La operación duplicaría un registro o produciría datos inconsistentes.") from error
            except SQLAlchemyError as error:
                sesion.rollback()
                raise ErrorNegocio("No se pudo guardar. Los cambios fueron revertidos; vuelve a intentarlo.") from error
            except Exception:
                sesion.rollback()
                raise

    def _vehiculo(self, sesion, patente):
        patente = normalizar_patente(patente)
        vehiculo = sesion.scalar(select(VehiculoORM).where(VehiculoORM.patente == patente))
        if vehiculo is None:
            raise ErrorNegocio("La patente no está registrada. Registra primero el vehículo.")
        return vehiculo

    @staticmethod
    def _vehiculo_dict(vehiculo):
        return {campo: getattr(vehiculo, campo) for campo in
                ("id", "patente", "responsable", "telefono", "correo")}

    @staticmethod
    def _estadia_dict(estadia):
        return {"id": estadia.id, "patente": estadia.vehiculo.patente,
                "ingreso": estadia.ingreso, "salida": estadia.salida,
                "modalidad": estadia.modalidad, "tarifa": estadia.tarifa,
                "monto": estadia.importe, "suscripcion_id": estadia.suscripcion_id,
                "duracion_segundos": None if estadia.salida is None else
                int((estadia.salida - estadia.ingreso).total_seconds())}

    @staticmethod
    def _suscripcion_dict(suscripcion, referencia):
        return {"id": suscripcion.id, "patente": suscripcion.vehiculo.patente,
                "inicio": suscripcion.inicio, "fin": suscripcion.fin,
                "monto": suscripcion.monto,
                "vigente": esta_vigente(suscripcion.inicio, suscripcion.fin, referencia)}

    @staticmethod
    def _pago_dict(pago):
        origen = pago.estadia if pago.estadia_id is not None else pago.suscripcion
        return {"id": pago.id, "patente": origen.vehiculo.patente,
                "fecha_pago": pago.fecha_pago, "modalidad": pago.modalidad,
                "monto": pago.monto, "estadia_id": pago.estadia_id,
                "suscripcion_id": pago.suscripcion_id}

    @staticmethod
    def _filtros(patente, desde, hasta, modalidad):
        if not isinstance(patente, str):
            raise ErrorNegocio("La búsqueda de patente debe ser texto.")
        if desde is not None:
            fecha_local(desde)
        if hasta is not None:
            fecha_local(hasta)
        if desde is not None and hasta is not None and hasta <= desde:
            raise ErrorNegocio("La fecha final debe ser posterior a la fecha inicial.")
        if modalidad not in (None, "", "minuto", "diaria", "mensual"):
            raise ErrorNegocio("Selecciona una modalidad válida.")

    def registrar_vehiculo(self, patente, responsable, telefono, correo=""):
        datos = Vehiculo(patente, responsable, telefono, correo)
        with self._transaccion() as sesion:
            if sesion.scalar(select(VehiculoORM).where(VehiculoORM.patente == datos.patente)):
                raise ErrorNegocio("Ya existe un vehículo con esa patente.")
            vehiculo = VehiculoORM(patente=datos.patente, responsable=datos.responsable,
                                   telefono=datos.telefono, correo=datos.correo)
            sesion.add(vehiculo)
            sesion.flush()
            resultado = self._vehiculo_dict(vehiculo)
        return resultado

    def listar_vehiculos(self, patente=""):
        if not isinstance(patente, str):
            raise ErrorNegocio("La patente de búsqueda debe ser texto.")
        with self.Sesion() as sesion:
            vehiculos = sesion.scalars(select(VehiculoORM).order_by(VehiculoORM.patente)).all()
            consulta = patente.strip().replace("-", "").replace(" ", "").upper()
            return [self._vehiculo_dict(v) for v in vehiculos if consulta in v.patente]

    def registrar_ingreso(self, patente, modalidad="minuto", fecha=None):
        ingreso = fecha_local(fecha)
        if modalidad not in ("minuto", "diaria"):
            raise ErrorNegocio("Selecciona cobro por minuto o diario. La cobertura mensual es automática.")
        with self._transaccion() as sesion:
            vehiculo = self._vehiculo(sesion, patente)
            estadias = sesion.scalars(select(EstadiaORM).where(EstadiaORM.vehiculo_id == vehiculo.id)).all()
            if any(e.salida is None for e in estadias):
                raise ErrorNegocio("Este vehículo ya tiene una estadía activa.")
            if any(e.salida > ingreso for e in estadias):
                raise ErrorNegocio("El ingreso no puede ser anterior a una salida ya registrada.")
            suscripciones = sesion.scalars(select(SuscripcionORM).where(
                SuscripcionORM.vehiculo_id == vehiculo.id)).all()
            cobertura = next((s for s in suscripciones if esta_vigente(s.inicio, s.fin, ingreso)), None)
            codigo = "mensual" if cobertura is not None else modalidad
            estadia = EstadiaORM(vehiculo=vehiculo, ingreso=ingreso, modalidad=codigo,
                                tarifa=self.__tarifas[codigo], suscripcion=cobertura)
            sesion.add(estadia)
            sesion.flush()
            resultado = self._estadia_dict(estadia)
        return resultado

    def registrar_salida(self, patente, fecha=None):
        salida = fecha_local(fecha)
        with self._transaccion() as sesion:
            vehiculo = self._vehiculo(sesion, patente)
            estadia = sesion.scalar(select(EstadiaORM).where(
                EstadiaORM.vehiculo_id == vehiculo.id, EstadiaORM.salida.is_(None)))
            if estadia is None:
                raise ErrorNegocio("El vehículo no tiene una estadía activa.")
            validar_fechas(estadia.ingreso, salida)
            # Polimorfismo: la misma llamada; cada subclase contiene su fórmula.
            cobro = TIPOS_COBRO[estadia.modalidad](estadia.tarifa)
            monto = cobro.calcular_importe(estadia.ingreso, salida)
            estadia.salida = salida
            estadia.importe = monto
            if monto > 0:
                sesion.add(PagoORM(estadia=estadia, fecha_pago=salida,
                                  modalidad=estadia.modalidad, monto=monto))
            sesion.flush()
            resultado = self._estadia_dict(estadia)
        return resultado

    def contratar_suscripcion(self, patente, inicio=None):
        inicio = fecha_local(inicio)
        fin = inicio + timedelta(days=30)
        fecha_pago = fecha_local()  # Contratación: el pago se registra ahora.
        with self._transaccion() as sesion:
            vehiculo = self._vehiculo(sesion, patente)
            anteriores = sesion.scalars(select(SuscripcionORM).where(
                SuscripcionORM.vehiculo_id == vehiculo.id)).all()
            if any(periodos_se_superponen(s.inicio, s.fin, inicio, fin) for s in anteriores):
                raise ErrorNegocio("El período se superpone con otra suscripción de este vehículo.")
            modalidad = CobroMensual(self.__tarifas["mensual"])
            suscripcion = SuscripcionORM(vehiculo=vehiculo, inicio=inicio, fin=fin,
                                        monto=modalidad.importe_contratacion)
            sesion.add(suscripcion)
            sesion.add(PagoORM(suscripcion=suscripcion, fecha_pago=fecha_pago,
                              modalidad="mensual", monto=modalidad.importe_contratacion))
            sesion.flush()
            resultado = self._suscripcion_dict(suscripcion, fecha_pago)
        return resultado

    def listar_presentes(self):
        with self.Sesion() as sesion:
            estadias = sesion.scalars(select(EstadiaORM).where(
                EstadiaORM.salida.is_(None)).order_by(EstadiaORM.ingreso)).all()
            return [self._estadia_dict(e) for e in estadias]

    def historial_estadias(self, patente="", desde=None, hasta=None, modalidad=None):
        self._filtros(patente, desde, hasta, modalidad)
        consulta = patente.strip().replace("-", "").replace(" ", "").upper()
        with self.Sesion() as sesion:
            registros = [self._estadia_dict(e) for e in sesion.scalars(
                select(EstadiaORM).order_by(EstadiaORM.ingreso.desc(), EstadiaORM.id.desc())).all()]
            return [e for e in registros if consulta in e["patente"]
                    and (desde is None or e["ingreso"] >= desde)
                    and (hasta is None or e["ingreso"] < hasta)
                    and (not modalidad or e["modalidad"] == modalidad)]

    def historial_pagos(self, patente="", desde=None, hasta=None, modalidad=None):
        self._filtros(patente, desde, hasta, modalidad)
        with self.Sesion() as sesion:
            pagos = [self._pago_dict(p) for p in sesion.scalars(
                select(PagoORM).order_by(PagoORM.fecha_pago.desc(), PagoORM.id.desc())).all()]
        return filtrar_pagos(pagos, patente, desde, hasta, modalidad or None)

    def listar_suscripciones(self, patente="", referencia=None):
        referencia = fecha_local(referencia)
        if not isinstance(patente, str):
            raise ErrorNegocio("La patente de búsqueda debe ser texto.")
        consulta = patente.strip().replace("-", "").replace(" ", "").upper()
        with self.Sesion() as sesion:
            return [self._suscripcion_dict(s, referencia) for s in sesion.scalars(
                select(SuscripcionORM).order_by(SuscripcionORM.inicio.desc())).all()
                if consulta in s.vehiculo.patente]

    def reporte_recaudacion(self, desde=None, hasta=None, modalidad=None, patente=""):
        pagos = self.historial_pagos(patente, desde, hasta, modalidad)
        return {**resumir_recaudacion(pagos), "pagos": pagos}

    def cargar_datos_ejemplo(self):
        # Se usan patentes reservadas para ejemplos y nunca se borran datos.
        ahora = fecha_local().replace(microsecond=0)
        ejemplos = [("DEMO01", "Ejemplo por minuto"), ("DEMO02", "Ejemplo diario"),
                    ("DEMO03", "Ejemplo mensual"), ("DEMO04", "Vehículo presente")]
        agregados = 0
        for patente, nombre in ejemplos:
            if any(v["patente"] == patente for v in self.listar_vehiculos(patente)):
                continue
            self.registrar_vehiculo(patente, nombre, "+56 9 0000 0000", "demo@example.com")
            if patente == "DEMO01":
                self.registrar_ingreso(patente, "minuto", ahora - timedelta(seconds=70))
                self.registrar_salida(patente, ahora)
            elif patente == "DEMO02":
                self.registrar_ingreso(patente, "diaria", ahora - timedelta(hours=24, minutes=1))
                self.registrar_salida(patente, ahora)
            elif patente == "DEMO03":
                self.contratar_suscripcion(patente, ahora - timedelta(days=1))
                self.registrar_ingreso(patente, "minuto", ahora - timedelta(hours=1))
                self.registrar_salida(patente, ahora)
            else:
                self.registrar_ingreso(patente, "minuto", ahora - timedelta(minutes=12))
            agregados += 1
        return {"vehiculos_agregados": agregados, "total_vehiculos": len(self.listar_vehiculos())}

    def cerrar(self):
        self.motor.dispose()
