"""Cálculos y consultas puras: reciben sus datos y no consultan la base de datos."""

from datetime import datetime
from functools import reduce

MODALIDADES = ("minuto", "diaria", "mensual")


def _validar_fecha(fecha: datetime, nombre: str) -> None:
    if not isinstance(fecha, datetime):
        raise ValueError(f"{nombre} debe ser una fecha y hora válida.")
    if fecha.tzinfo is not None:
        raise ValueError(f"{nombre} debe ser una fecha local sin zona horaria.")


def validar_fechas(ingreso: datetime, salida: datetime) -> None:
    """Permite duraciones de cero, pero rechaza una salida anterior al ingreso."""
    _validar_fecha(ingreso, "El ingreso")
    _validar_fecha(salida, "La salida")
    if salida < ingreso:
        raise ValueError("La salida no puede ser anterior al ingreso.")


def calcular_unidades(
    ingreso: datetime, salida: datetime, segundos_bloque: int
) -> int:
    """Redondea hacia arriba, con mínimo de una unidad y precisión de microsegundos."""
    validar_fechas(ingreso, salida)
    if type(segundos_bloque) is not int or segundos_bloque <= 0:
        raise ValueError("La duración del bloque debe ser un entero positivo.")

    duracion = salida - ingreso
    # Evitamos total_seconds(), que convierte a float y puede perder precisión.
    microsegundos = (
        duracion.days * 86_400_000_000
        + duracion.seconds * 1_000_000
        + duracion.microseconds
    )
    bloque = segundos_bloque * 1_000_000
    unidades = (microsegundos + bloque - 1) // bloque
    return max(1, unidades)


def esta_vigente(inicio: datetime, fin: datetime, referencia: datetime) -> bool:
    """El inicio se incluye y el instante exacto de término se excluye."""
    validar_fechas(inicio, fin)
    _validar_fecha(referencia, "La referencia")
    return inicio <= referencia < fin


def periodos_se_superponen(
    inicio1: datetime, fin1: datetime, inicio2: datetime, fin2: datetime
) -> bool:
    """Dos períodos adyacentes no se superponen; un período vacío tampoco."""
    validar_fechas(inicio1, fin1)
    validar_fechas(inicio2, fin2)
    return max(inicio1, inicio2) < min(fin1, fin2)


def _patente_para_busqueda(patente: str) -> str:
    if not isinstance(patente, str):
        raise ValueError("La patente de búsqueda debe ser un texto.")
    return "".join(patente.upper().split()).replace("-", "")


def filtrar_pagos(
    pagos: list[dict],
    patente: str = "",
    desde: datetime | None = None,
    hasta: datetime | None = None,
    modalidad: str | None = None,
) -> list[dict]:
    """Filtra por patente parcial y fecha de pago en el intervalo [desde, hasta)."""
    busqueda = _patente_para_busqueda(patente)
    if desde is not None:
        _validar_fecha(desde, "La fecha desde")
    if hasta is not None:
        _validar_fecha(hasta, "La fecha hasta")
    if desde is not None and hasta is not None:
        validar_fechas(desde, hasta)
    if modalidad is not None and modalidad not in MODALIDADES:
        raise ValueError("La modalidad debe ser minuto, diaria o mensual.")

    seleccionados = filter(
        lambda pago: (
            (not busqueda or busqueda in _patente_para_busqueda(pago["patente"]))
            and (desde is None or pago["fecha_pago"] >= desde)
            and (hasta is None or pago["fecha_pago"] < hasta)
            and (modalidad is None or pago["modalidad"] == modalidad)
        ),
        pagos,
    )
    # Las copias permiten preparar la tabla sin modificar los registros recibidos.
    return list(map(dict, seleccionados))


def resumir_recaudacion(pagos: list[dict]) -> dict:
    """Suma los pagos registrados una vez cada uno y separa el total por modalidad."""
    for pago in pagos:
        if type(pago["monto"]) is not int or pago["monto"] < 0:
            raise ValueError("Los importes deben ser enteros no negativos en pesos.")
        if pago["modalidad"] not in MODALIDADES:
            raise ValueError("El pago contiene una modalidad desconocida.")

    importes = map(lambda pago: pago["monto"], pagos)
    total = reduce(lambda acumulado, importe: acumulado + importe, importes, 0)
    por_modalidad = {}
    for modalidad in MODALIDADES:
        seleccionados = filter(lambda pago: pago["modalidad"] == modalidad, pagos)
        por_modalidad[modalidad] = sum(map(lambda pago: pago["monto"], seleccionados))

    return {
        "total": total,
        "cantidad_pagos": len(pagos),
        "por_modalidad": por_modalidad,
    }
