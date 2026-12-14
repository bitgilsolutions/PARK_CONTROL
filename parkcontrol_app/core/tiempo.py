"""Utilidades de fecha, hora y formato (puras, sin dependencias de interfaz)."""
from datetime import datetime, timedelta

FMT_F, FMT_H = "%Y-%m-%d", "%H:%M"


def norm_hora(h):
    """'8:30' -> '08:30'. Devuelve None si no es una hora válida."""
    try:
        return datetime.strptime(h.strip(), FMT_H).strftime(FMT_H)
    except (ValueError, AttributeError):
        return None


def norm_fecha(f):
    """'2026-12-5' -> '2026-12-05'. Devuelve None si no es una fecha válida."""
    try:
        return datetime.strptime(f.strip(), FMT_F).strftime(FMT_F)
    except (ValueError, AttributeError):
        return None


def a_dt(fecha, hora):
    return datetime.strptime(f"{fecha} {hora}", f"{FMT_F} {FMT_H}")


def salida_manual(fecha, entrada, salida):
    """Hora de salida escrita a mano: si es menor que la de entrada, pasó la medianoche."""
    fin = a_dt(fecha, salida)
    if fin < a_dt(fecha, entrada):
        fin += timedelta(days=1)
    return fin


def minutos(inicio, fin):
    return max(0, int((fin - inicio).total_seconds() // 60))


def fmt_duracion(m):
    if m >= 1440:
        return f"{m // 1440} d {(m % 1440) // 60} h {m % 60:02d} min"
    return f"{m // 60} h {m % 60:02d} min"


def money(n):
    n = float(n)
    return f"RD${int(n):,}" if n == int(n) else f"RD${n:,.2f}"
