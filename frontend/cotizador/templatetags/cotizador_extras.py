"""Filtros de plantilla para formatear precios y fechas en CLP / español."""

from datetime import date

from django import template
from dateutil import parser

register = template.Library()

MESES_ES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]

MESES_CORTOS = [
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
]


@register.filter
def clp(value):
    """Formatea un entero como precio CLP con puntos de miles: 1234567 -> $1.234.567."""
    if value is None:
        return "—"
    try:
        entero = int(value)
    except (TypeError, ValueError):
        return value
    return f"${entero:,}".replace(",", ".")


@register.filter
def fmt_fecha(value):
    """Convierte '2026-08-20' en '20 de agosto de 2026'."""
    if not value:
        return ""
    try:
        fecha = parser.parse(str(value)).date()
    except (ValueError, OverflowError):
        return value
    return f"{fecha.day} de {MESES_ES[fecha.month - 1]} de {fecha.year}"


@register.filter
def fmt_fecha_corta(value):
    """Convierte '2026-08-20' en '20 ago 2026'."""
    if not value:
        return ""
    try:
        fecha = parser.parse(str(value)).date()
    except (ValueError, OverflowError):
        return value
    return f"{fecha.day} {MESES_CORTOS[fecha.month - 1]} {fecha.year}"


@register.filter
def noches(fecha_ida, fecha_vuelta):
    """Devuelve la cantidad de noches entre dos fechas ISO."""
    return noches_entre(fecha_ida, fecha_vuelta)


def noches_entre(fecha_ida: str, fecha_vuelta: str) -> int:
    try:
        ida = date.fromisoformat(str(fecha_ida))
        vuelta = date.fromisoformat(str(fecha_vuelta))
        return max((vuelta - ida).days, 0)
    except ValueError:
        return 0
