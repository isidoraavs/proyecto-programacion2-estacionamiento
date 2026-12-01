"""Vehículos y modalidades de cobro, independientes de Tkinter y SQLAlchemy."""

import re
from abc import ABC, abstractmethod
from datetime import datetime

from .funciones import calcular_unidades, validar_fechas


class ErrorNegocio(ValueError):
    """Error esperado que la interfaz puede mostrar mediante un mensaje claro."""


def normalizar_patente(patente: str) -> str:
    if not isinstance(patente, str):
        raise ErrorNegocio("La patente debe ser un texto.")
    normalizada = "".join(patente.upper().split()).replace("-", "")
    if not normalizada:
        raise ErrorNegocio("La patente no puede estar vacía.")
    if not re.fullmatch(r"[A-Z0-9]+", normalizada):
        raise ErrorNegocio("La patente solo puede contener letras y números.")
    return normalizada


class Vehiculo:
    """La escritura de cada atributo privado pasa por su setter validado."""

    def __init__(
        self, patente: str, responsable: str, telefono: str, correo: str = ""
    ) -> None:
        self.patente = patente
        self.responsable = responsable
        self.telefono = telefono
        self.correo = correo

    @property
    def patente(self) -> str:
        return self.__patente

    @patente.setter
    def patente(self, valor: str) -> None:
        self.__patente = normalizar_patente(valor)

    @property
    def responsable(self) -> str:
        return self.__responsable

    @responsable.setter
    def responsable(self, valor: str) -> None:
        if not isinstance(valor, str) or not valor.strip():
            raise ErrorNegocio("El nombre de la persona responsable es obligatorio.")
        self.__responsable = valor.strip()

    @property
    def telefono(self) -> str:
        return self.__telefono

    @telefono.setter
    def telefono(self, valor: str) -> None:
        if not isinstance(valor, str) or not valor.strip():
            raise ErrorNegocio("El teléfono de contacto es obligatorio.")
        telefono = valor.strip()
        if not re.fullmatch(r"[+0-9() -]+", telefono) or not any(
            caracter.isdigit() for caracter in telefono
        ):
            raise ErrorNegocio("El teléfono debe contener dígitos y separadores válidos.")
        self.__telefono = telefono

    @property
    def correo(self) -> str:
        return self.__correo

    @correo.setter
    def correo(self, valor: str) -> None:
        if not isinstance(valor, str):
            raise ErrorNegocio("El correo debe ser un texto.")
        correo = valor.strip().lower()
        if correo and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
            raise ErrorNegocio("El correo electrónico no tiene un formato válido.")
        self.__correo = correo


class ModalidadCobro(ABC):
    """Contrato común: cada modalidad calcula el importe de una estadía."""

    def __init__(self, tarifa: int) -> None:
        self.tarifa = tarifa

    @property
    def tarifa(self) -> int:
        return self.__tarifa

    @tarifa.setter
    def tarifa(self, valor: int) -> None:
        if type(valor) is not int or valor <= 0:
            raise ErrorNegocio("La tarifa debe ser un entero positivo en pesos chilenos.")
        self.__tarifa = valor

    @abstractmethod
    def calcular_importe(self, ingreso: datetime, salida: datetime) -> int:
        """Las clases concretas implementan sus propias reglas de cobro."""


class CobroPorMinuto(ModalidadCobro):
    def __init__(self, tarifa: int = 80) -> None:
        super().__init__(tarifa)

    def calcular_importe(self, ingreso: datetime, salida: datetime) -> int:
        return calcular_unidades(ingreso, salida, 60) * self.tarifa


class CobroDiario(ModalidadCobro):
    def __init__(self, tarifa: int = 12000) -> None:
        super().__init__(tarifa)

    def calcular_importe(self, ingreso: datetime, salida: datetime) -> int:
        return calcular_unidades(ingreso, salida, 24 * 60 * 60) * self.tarifa


class CobroMensual(ModalidadCobro):
    def __init__(self, tarifa: int = 90000) -> None:
        super().__init__(tarifa)

    @property
    def importe_contratacion(self) -> int:
        return self.tarifa

    def calcular_importe(self, ingreso: datetime, salida: datetime) -> int:
        # La contratación ya generó el pago; esta estadía cubierta no vuelve a cobrar.
        validar_fechas(ingreso, salida)
        return 0
