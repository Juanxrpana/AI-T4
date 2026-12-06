"""Traza por petición de las herramientas invocadas (AI-TOOL).

El proveedor de IA es global y atiende peticiones concurrentes; guardar la
lista en `self` mezclaría turnos. El ContextVar aísla cada petición.
"""

from contextvars import ContextVar

_tools: ContextVar[list[str]] = ContextVar("tools_usadas", default=[])


def iniciar() -> None:
    _tools.set([])


def registrar(nombre: str) -> None:
    _tools.get().append(nombre)


def leer() -> list[str]:
    return list(_tools.get())
