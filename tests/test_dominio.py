"""Pruebas de las reglas puras, sin abrir ventanas ni acceder a una base de datos."""

import unittest
from copy import deepcopy
from datetime import datetime, timedelta, timezone

from estacionamiento.dominio import (
    CobroDiario,
    CobroMensual,
    CobroPorMinuto,
    ErrorNegocio,
    ModalidadCobro,
    Vehiculo,
    normalizar_patente,
)
from estacionamiento.funciones import (
    calcular_unidades,
    esta_vigente,
    filtrar_pagos,
    periodos_se_superponen,
    resumir_recaudacion,
    validar_fechas,
)


class PruebasVehiculo(unittest.TestCase):
    def test_normaliza_patentes_equivalentes(self):
        self.assertEqual(normalizar_patente(" ab cd-12 "), "ABCD12")

    def test_rechaza_patente_vacia_o_con_caracteres_invalidos(self):
        for patente in ("", "   - ", "AB!123", None, 123):
            with self.subTest(patente=patente), self.assertRaises(ErrorNegocio):
                normalizar_patente(patente)

    def test_getters_devuelven_datos_validados(self):
        vehiculo = Vehiculo(
            "ab-cd12", " Ana Pérez ", " +56 9 1234-5678 ", " ANA@EJEMPLO.CL "
        )
        self.assertEqual(vehiculo.patente, "ABCD12")
        self.assertEqual(vehiculo.responsable, "Ana Pérez")
        self.assertEqual(vehiculo.telefono, "+56 9 1234-5678")
        self.assertEqual(vehiculo.correo, "ana@ejemplo.cl")

    def test_setters_actualizan_datos_y_rechazan_valores_incorrectos(self):
        vehiculo = Vehiculo("ABCD12", "Ana", "912345678")
        vehiculo.responsable = "María"
        vehiculo.telefono = "987654321"
        vehiculo.correo = "maria@ejemplo.cl"
        vehiculo.patente = " bb-cc34 "
        self.assertEqual(vehiculo.patente, "BBCC34")
        self.assertEqual(vehiculo.responsable, "María")
        self.assertEqual(vehiculo.telefono, "987654321")
        self.assertEqual(vehiculo.correo, "maria@ejemplo.cl")
        valores_invalidos = (
            ("responsable", ""),
            ("telefono", "sin teléfono"),
            ("correo", "correo inválido"),
            ("patente", ""),
        )
        for campo, valor in valores_invalidos:
            anterior = getattr(vehiculo, campo)
            with self.subTest(campo=campo), self.assertRaises(ErrorNegocio):
                setattr(vehiculo, campo, valor)
            self.assertEqual(getattr(vehiculo, campo), anterior)


class PruebasModalidades(unittest.TestCase):
    def setUp(self):
        self.ingreso = datetime(2026, 12, 1, 10)

    def test_contrato_abstracto_no_se_instancia(self):
        with self.assertRaises(TypeError):
            ModalidadCobro(80)

    def test_minuto_cobra_fracciones_hacia_arriba_con_minimo_uno(self):
        casos = (
            (timedelta(0), 80),
            (timedelta(microseconds=1), 80),
            (timedelta(seconds=60), 80),
            (timedelta(seconds=60, microseconds=1), 160),
            (timedelta(minutes=1, seconds=10), 160),
        )
        for duracion, importe in casos:
            with self.subTest(duracion=duracion):
                calculado = CobroPorMinuto().calcular_importe(
                    self.ingreso, self.ingreso + duracion
                )
                self.assertEqual(calculado, importe)

    def test_diaria_cobra_bloques_de_24_horas(self):
        casos = (
            (timedelta(0), 12000),
            (timedelta(hours=24), 12000),
            (timedelta(hours=24, microseconds=1), 24000),
            (timedelta(hours=24, minutes=1), 24000),
            (timedelta(hours=48), 24000),
        )
        for duracion, importe in casos:
            with self.subTest(duracion=duracion):
                calculado = CobroDiario().calcular_importe(
                    self.ingreso, self.ingreso + duracion
                )
                self.assertEqual(calculado, importe)

    def test_calculo_mantiene_precision_en_periodos_largos(self):
        salida = self.ingreso + timedelta(days=1_000_000, minutes=1, microseconds=1)
        self.assertEqual(
            calcular_unidades(self.ingreso, salida, 60), 1_000_000 * 1440 + 2
        )

    def test_mismo_metodo_aplica_polimorfismo(self):
        salida = self.ingreso + timedelta(minutes=1, seconds=10)
        modalidades = [CobroPorMinuto(), CobroDiario(), CobroMensual()]
        importes = [
            modalidad.calcular_importe(self.ingreso, salida)
            for modalidad in modalidades
        ]
        self.assertEqual(importes, [160, 12000, 0])

    def test_mensual_separa_contratacion_y_cobro_de_estadia(self):
        mensual = CobroMensual()
        self.assertEqual(mensual.importe_contratacion, 90000)
        self.assertEqual(
            mensual.calcular_importe(self.ingreso, self.ingreso + timedelta(days=40)),
            0,
        )
        mensual.tarifa = 95000
        self.assertEqual(mensual.importe_contratacion, 95000)

    def test_tarifas_invalidas_se_rechazan_en_constructor_y_setter(self):
        for clase in (CobroPorMinuto, CobroDiario, CobroMensual):
            modalidad = clase()
            tarifa_original = modalidad.tarifa
            for tarifa in (0, -1, 80.0, "80", True, None):
                with self.subTest(clase=clase.__name__, tarifa=tarifa):
                    with self.assertRaises(ErrorNegocio):
                        clase(tarifa)
                    with self.assertRaises(ErrorNegocio):
                        modalidad.tarifa = tarifa
                    self.assertEqual(modalidad.tarifa, tarifa_original)

    def test_todas_las_modalidades_rechazan_salida_anterior(self):
        for modalidad in (CobroPorMinuto(), CobroDiario(), CobroMensual()):
            with self.subTest(modalidad=type(modalidad).__name__):
                with self.assertRaises(ValueError):
                    modalidad.calcular_importe(
                        self.ingreso, self.ingreso - timedelta(microseconds=1)
                    )


class PruebasFuncionesPuras(unittest.TestCase):
    def setUp(self):
        self.inicio = datetime(2026, 12, 1, 10)
        self.fin = self.inicio + timedelta(days=30)

    def test_vigencia_incluye_inicio_y_excluye_fin(self):
        self.assertTrue(esta_vigente(self.inicio, self.fin, self.inicio))
        self.assertTrue(
            esta_vigente(self.inicio, self.fin, self.fin - timedelta(microseconds=1))
        )
        self.assertFalse(esta_vigente(self.inicio, self.fin, self.fin))
        self.assertFalse(
            esta_vigente(self.inicio, self.fin, self.inicio - timedelta(microseconds=1))
        )

    def test_periodos_adyacentes_estan_permitidos(self):
        siguiente_fin = self.fin + timedelta(days=30)
        self.assertFalse(
            periodos_se_superponen(self.inicio, self.fin, self.fin, siguiente_fin)
        )
        self.assertFalse(
            periodos_se_superponen(self.fin, siguiente_fin, self.inicio, self.fin)
        )

    def test_periodos_con_interseccion_se_detectan(self):
        self.assertTrue(
            periodos_se_superponen(
                self.inicio,
                self.fin,
                self.fin - timedelta(microseconds=1),
                self.fin + timedelta(days=1),
            )
        )
        self.assertTrue(
            periodos_se_superponen(self.inicio, self.fin, self.inicio, self.fin)
        )

    def test_periodo_vacio_no_esta_vigente_ni_se_superpone(self):
        medio = self.inicio + timedelta(days=1)
        self.assertFalse(esta_vigente(medio, medio, medio))
        self.assertFalse(
            periodos_se_superponen(medio, medio, self.inicio, self.fin)
        )

    def test_fechas_invalidas_y_bloques_no_positivos_se_rechazan(self):
        with self.assertRaises(ValueError):
            validar_fechas(self.fin, self.inicio)
        with self.assertRaises(ValueError):
            validar_fechas("2026-12-01", self.fin)
        with self.assertRaises(ValueError):
            validar_fechas(self.inicio.replace(tzinfo=timezone.utc), self.fin)
        for bloque in (0, -1, 60.0, True):
            with self.subTest(bloque=bloque), self.assertRaises(ValueError):
                calcular_unidades(self.inicio, self.fin, bloque)


class PruebasReportes(unittest.TestCase):
    def setUp(self):
        self.desde = datetime(2026, 12, 1, 10)
        self.hasta = self.desde + timedelta(days=1)
        self.pagos = [
            {
                "id": 1,
                "patente": "ABCD12",
                "fecha_pago": self.desde - timedelta(microseconds=1),
                "modalidad": "minuto",
                "monto": 80,
            },
            {
                "id": 2,
                "patente": "ABCD12",
                "fecha_pago": self.desde,
                "modalidad": "mensual",
                "monto": 90000,
            },
            {
                "id": 3,
                "patente": "BBCC34",
                "fecha_pago": self.desde + timedelta(hours=1),
                "modalidad": "diaria",
                "monto": 12000,
            },
            {
                "id": 4,
                "patente": "ABCD12",
                "fecha_pago": self.hasta,
                "modalidad": "minuto",
                "monto": 160,
            },
        ]

    def test_filtra_por_fecha_pago_desde_incluido_hasta_excluido(self):
        resultado = filtrar_pagos(self.pagos, desde=self.desde, hasta=self.hasta)
        self.assertEqual([pago["id"] for pago in resultado], [2, 3])

    def test_combina_patente_normalizada_y_modalidad(self):
        resultado = filtrar_pagos(
            self.pagos, patente=" ab-cd ", modalidad="mensual"
        )
        self.assertEqual([pago["id"] for pago in resultado], [2])

    def test_rango_vacio_no_incluye_pagos(self):
        self.assertEqual(
            filtrar_pagos(self.pagos, desde=self.desde, hasta=self.desde), []
        )

    def test_recaudacion_distribuye_pagos_y_mensual_se_cuenta_una_vez(self):
        reporte = resumir_recaudacion(self.pagos)
        self.assertEqual(
            reporte,
            {
                "total": 102240,
                "cantidad_pagos": 4,
                "por_modalidad": {"minuto": 240, "diaria": 12000, "mensual": 90000},
            },
        )

    def test_reporte_vacio_devuelve_ceros(self):
        self.assertEqual(
            resumir_recaudacion([]),
            {
                "total": 0,
                "cantidad_pagos": 0,
                "por_modalidad": {"minuto": 0, "diaria": 0, "mensual": 0},
            },
        )

    def test_consultas_no_modifican_datos_recibidos(self):
        originales = deepcopy(self.pagos)
        resultado = filtrar_pagos(self.pagos, patente="AB")
        resumir_recaudacion(self.pagos)
        self.assertEqual(self.pagos, originales)
        resultado[0]["monto"] = 999
        self.assertEqual(self.pagos, originales)

    def test_rechaza_filtros_incorrectos_e_importes_invalidos(self):
        with self.assertRaises(ValueError):
            filtrar_pagos(self.pagos, desde=self.hasta, hasta=self.desde)
        with self.assertRaises(ValueError):
            filtrar_pagos(self.pagos, modalidad="hora")
        for importe in (-1, 80.5, True):
            with self.subTest(importe=importe), self.assertRaises(ValueError):
                resumir_recaudacion([{"monto": importe, "modalidad": "minuto"}])


if __name__ == "__main__":
    unittest.main()
