"""Pruebas de negocio y persistencia con SQLite real en un directorio temporal."""

import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import event, select

from estacionamiento.dominio import ErrorNegocio
from estacionamiento.persistencia import EstadiaORM, PagoORM, SuscripcionORM, VehiculoORM
from estacionamiento.servicios import ServicioEstacionamiento


class PruebasServicio(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.ruta = Path(self.temporal.name) / "pruebas.db"
        self.servicio = ServicioEstacionamiento(self.ruta)
        self.inicio = datetime(2026, 1, 1, 10, 0, 0)
        self.servicio.registrar_vehiculo("ab-cd12", "Persona de ejemplo", "+56 9 1234 5678", "demo@example.com")

    def tearDown(self):
        self.servicio.cerrar()
        self.temporal.cleanup()

    def test_ingreso_y_salida_por_minuto(self):
        self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio)
        self.assertEqual(len(self.servicio.listar_presentes()), 1)
        salida = self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(minutes=3))
        self.assertEqual(salida["monto"], 240)
        self.assertEqual(self.servicio.listar_presentes(), [])
        self.assertEqual(self.servicio.historial_pagos()[0]["monto"], 240)

    def test_un_minuto_diez_segundos_son_dos_minutos(self):
        self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio)
        salida = self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(seconds=70))
        self.assertEqual(salida["monto"], 160)
        self.assertEqual(salida["duracion_segundos"], 70)

    def test_exactamente_24_horas_un_dia(self):
        self.servicio.registrar_ingreso("ABCD12", "diaria", self.inicio)
        salida = self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(hours=24))
        self.assertEqual(salida["monto"], 12000)

    def test_24_horas_un_minuto_dos_dias(self):
        self.servicio.registrar_ingreso("ABCD12", "diaria", self.inicio)
        salida = self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(hours=24, minutes=1))
        self.assertEqual(salida["monto"], 24000)

    def test_mensual_vigente_cubre_sin_segundo_pago(self):
        self.servicio.contratar_suscripcion("ABCD12", self.inicio)
        entrada = self.servicio.registrar_ingreso("ABCD12", "diaria", self.inicio)
        self.assertEqual(entrada["modalidad"], "mensual")
        salida = self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(hours=1))
        self.assertEqual(salida["monto"], 0)
        self.assertEqual(len(self.servicio.historial_pagos()), 1)
        self.assertEqual(self.servicio.reporte_recaudacion()["total"], 90000)

    def test_salida_despues_del_vencimiento_sigue_cubierta(self):
        self.servicio.contratar_suscripcion("ABCD12", self.inicio)
        self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio + timedelta(days=29))
        salida = self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(days=35))
        self.assertEqual(salida["monto"], 0)
        self.assertEqual(len(self.servicio.historial_pagos()), 1)

    def test_exactamente_en_vencimiento_no_hay_cobertura(self):
        self.servicio.contratar_suscripcion("ABCD12", self.inicio)
        entrada = self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio + timedelta(days=30))
        self.assertEqual(entrada["modalidad"], "minuto")

    def test_suscripcion_futura_no_cubre_ingreso_anterior(self):
        self.servicio.contratar_suscripcion("ABCD12", self.inicio + timedelta(days=1))
        entrada = self.servicio.registrar_ingreso("ABCD12", "diaria", self.inicio)
        self.assertEqual(entrada["modalidad"], "diaria")

    def test_no_admite_dos_ingresos_activos(self):
        self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio)
        with self.assertRaisesRegex(ErrorNegocio, "activa"):
            self.servicio.registrar_ingreso("ABCD12", "diaria", self.inicio)
        self.assertEqual(len(self.servicio.listar_presentes()), 1)

    def test_reabrir_programa_conserva_datos(self):
        self.servicio.registrar_ingreso("ABCD12", "diaria", self.inicio)
        self.servicio.cargar_datos_ejemplo()
        antes = {
            "vehiculos": self.servicio.listar_vehiculos(),
            "presentes": self.servicio.listar_presentes(),
            "estadias": self.servicio.historial_estadias(),
            "suscripciones": self.servicio.listar_suscripciones(referencia=self.inicio),
            "pagos": self.servicio.historial_pagos(),
            "reporte": self.servicio.reporte_recaudacion(),
        }
        self.servicio.cerrar()
        self.servicio = ServicioEstacionamiento(self.ruta)
        despues = {
            "vehiculos": self.servicio.listar_vehiculos(),
            "presentes": self.servicio.listar_presentes(),
            "estadias": self.servicio.historial_estadias(),
            "suscripciones": self.servicio.listar_suscripciones(referencia=self.inicio),
            "pagos": self.servicio.historial_pagos(),
            "reporte": self.servicio.reporte_recaudacion(),
        }
        self.assertEqual(despues, antes)

    def test_mensual_se_cuenta_una_vez_en_varias_estadias(self):
        self.servicio.contratar_suscripcion("ABCD12", self.inicio)
        for dia in range(3):
            fecha = self.inicio + timedelta(days=dia)
            self.servicio.registrar_ingreso("ABCD12", "minuto", fecha)
            self.servicio.registrar_salida("ABCD12", fecha + timedelta(hours=2))
        reporte = self.servicio.reporte_recaudacion()
        self.assertEqual(reporte["total"], 90000)
        self.assertEqual(reporte["cantidad_pagos"], 1)
        self.assertEqual(reporte["por_modalidad"]["mensual"], 90000)

    def test_salida_anterior_se_rechaza_y_puede_reintentar(self):
        self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio)
        with self.assertRaises(ValueError):
            self.servicio.registrar_salida("ABCD12", self.inicio - timedelta(seconds=1))
        self.assertEqual(len(self.servicio.listar_presentes()), 1)
        self.assertEqual(self.servicio.historial_pagos(), [])
        salida = self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(minutes=1))
        self.assertEqual(salida["monto"], 80)

    def test_patente_duplicada_normalizada(self):
        with self.assertRaisesRegex(ErrorNegocio, "existe"):
            self.servicio.registrar_vehiculo(" AB CD-12 ", "Otra persona", "+56 9 0000 0000")

    def test_rechaza_suscripciones_superpuestas_permite_adyacentes(self):
        self.servicio.contratar_suscripcion("ABCD12", self.inicio)
        with self.assertRaisesRegex(ErrorNegocio, "superpone"):
            self.servicio.contratar_suscripcion("ABCD12", self.inicio + timedelta(days=29))
        self.servicio.contratar_suscripcion("ABCD12", self.inicio + timedelta(days=30))
        self.assertEqual(len(self.servicio.listar_suscripciones()), 2)

    def test_reporte_filtra_fecha_del_pago_no_inicio_suscripcion(self):
        self.servicio.contratar_suscripcion("ABCD12", datetime(2030, 1, 1))
        pago = self.servicio.historial_pagos()[0]
        fecha = pago["fecha_pago"].replace(hour=0, minute=0, second=0, microsecond=0)
        self.assertEqual(self.servicio.reporte_recaudacion(fecha, fecha + timedelta(days=1))["total"], 90000)
        self.assertEqual(self.servicio.reporte_recaudacion(datetime(2030, 1, 1), datetime(2030, 2, 1))["total"], 0)

    def test_historial_con_filtros_y_distribucion(self):
        self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio)
        self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(seconds=70))
        siguiente = self.inicio + timedelta(days=1)
        self.servicio.registrar_ingreso("ABCD12", "diaria", siguiente)
        self.servicio.registrar_salida("ABCD12", siguiente + timedelta(days=1))
        reporte = self.servicio.reporte_recaudacion()
        self.assertEqual(reporte["por_modalidad"], {"minuto": 160, "diaria": 12000, "mensual": 0})
        self.assertEqual(reporte["total"], 12160)
        self.assertEqual(len(self.servicio.historial_pagos(patente="abcd", modalidad="minuto")), 1)
        self.assertEqual(len(self.servicio.historial_estadias(modalidad="diaria")), 1)
        self.assertEqual(self.servicio.reporte_recaudacion(modalidad="minuto")["total"], 160)
        self.assertEqual(self.servicio.reporte_recaudacion(modalidad="")["total"], 12160)

    def test_salida_y_pago_se_revierten_juntos(self):
        self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio)

        def fallar_pago(_mapper, _connection, _target):
            raise RuntimeError("Fallo simulado antes de insertar pago")

        event.listen(PagoORM, "before_insert", fallar_pago)
        try:
            with self.assertRaises(RuntimeError):
                self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(minutes=1))
        finally:
            event.remove(PagoORM, "before_insert", fallar_pago)
        # Una nueva sesión verifica la base, no el objeto que falló en memoria.
        self.assertEqual(len(self.servicio.listar_presentes()), 1)
        self.assertEqual(self.servicio.historial_pagos(), [])
        self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(minutes=1))
        self.assertEqual(len(self.servicio.historial_pagos()), 1)

    def test_suscripcion_y_pago_se_revierten_juntos(self):
        def fallar_pago(_mapper, _connection, _target):
            raise RuntimeError("Fallo simulado de pago mensual")

        event.listen(PagoORM, "before_insert", fallar_pago)
        try:
            with self.assertRaises(RuntimeError):
                self.servicio.contratar_suscripcion("ABCD12", self.inicio)
        finally:
            event.remove(PagoORM, "before_insert", fallar_pago)
        self.assertEqual(self.servicio.listar_suscripciones(), [])
        self.assertEqual(self.servicio.historial_pagos(), [])

    def test_base_refuerza_estadia_activa_duplicada(self):
        self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio)
        with self.assertRaises(ErrorNegocio):
            with self.servicio._transaccion() as sesion:
                vehiculo = sesion.scalar(select(VehiculoORM))
                sesion.add(EstadiaORM(vehiculo=vehiculo, ingreso=self.inicio,
                                     modalidad="minuto", tarifa=80))
        self.assertEqual(len(self.servicio.listar_presentes()), 1)

    def test_dos_ingresos_concurrentes_solo_uno_es_aceptado(self):
        def ingresar(_numero):
            try:
                self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio)
                return "aceptado"
            except ErrorNegocio:
                return "rechazado"

        with ThreadPoolExecutor(max_workers=2) as grupo:
            self.assertCountEqual(list(grupo.map(ingresar, range(2))), ["aceptado", "rechazado"])
        self.assertEqual(len(self.servicio.listar_presentes()), 1)

    def test_ejemplos_idempotentes(self):
        self.servicio.cargar_datos_ejemplo()
        cantidad = len(self.servicio.historial_pagos())
        nuevamente = self.servicio.cargar_datos_ejemplo()
        self.assertEqual(nuevamente["vehiculos_agregados"], 0)
        self.assertEqual(len(self.servicio.historial_pagos()), cantidad)

    def test_tarifa_de_ingreso_se_conserva_si_cambian_valores_futuros(self):
        self.servicio.registrar_ingreso("ABCD12", "minuto", self.inicio)
        self.servicio.cerrar()
        self.servicio = ServicioEstacionamiento(self.ruta, {"minuto": 100, "diaria": 15000, "mensual": 95000})
        salida = self.servicio.registrar_salida("ABCD12", self.inicio + timedelta(minutes=1))
        self.assertEqual(salida["monto"], 80)

    def test_entrada_sin_vehiculo_y_salida_sin_estadia(self):
        with self.assertRaisesRegex(ErrorNegocio, "registrada"):
            self.servicio.registrar_ingreso("ZZZZ99")
        with self.assertRaisesRegex(ErrorNegocio, "activa"):
            self.servicio.registrar_salida("ABCD12")

    def test_fechas_y_tarifas_invalidas(self):
        with self.assertRaises(ValueError):
            ServicioEstacionamiento(self.ruta, {"minuto": 0, "diaria": 12000, "mensual": 90000})
        with self.assertRaises(ValueError):
            self.servicio.registrar_ingreso("ABCD12", fecha="no es fecha")
        with self.assertRaises(ValueError):
            self.servicio.reporte_recaudacion(self.inicio, self.inicio - timedelta(days=1))


if __name__ == "__main__":
    unittest.main()
