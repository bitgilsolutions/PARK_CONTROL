"""Validación de datos de vehículos y clientes (mismos mensajes que ParkControl 2.0)."""
import re

from .cobro import TIPOS
from .tiempo import norm_fecha, norm_hora


def solo_digitos(t):
    return re.sub(r"\D", "", t or "")


def fmt_cedula(t):
    d = solo_digitos(t)
    return f"{d[:3]}-{d[3:10]}-{d[10:]}" if len(d) == 11 else None


def fmt_tel(t):
    d = solo_digitos(t)
    if len(d) == 11 and d[0] == "1":  # +1 809...
        d = d[1:]
    return f"{d[:3]}-{d[3:6]}-{d[6:]}" if len(d) == 10 else None


def validar(d, estricto=True):
    """Devuelve (mensaje_de_error | None, datos_normalizados).
    estricto=False: nombre, cédula y teléfono son opcionales (entrada rápida)."""
    placa = " ".join(d["placa"].split()).upper()
    nombre = " ".join(d.get("nombre", "").split())
    ced_txt, tel_txt = d.get("cedula", "").strip(), d.get("telefono", "").strip()
    cedula, tel = (fmt_cedula(ced_txt) if ced_txt else ""), (fmt_tel(tel_txt) if tel_txt else "")
    entrada = norm_hora(d["hora"])
    salida_txt = d.get("salida", "").strip()
    salida = norm_hora(salida_txt) if salida_txt else ""
    if d["tipo"] not in TIPOS:
        return "Elige un tipo de vehículo.", None
    if not placa:
        return "Escribe la placa del vehículo.", None
    if estricto and not nombre:
        return "Escribe el nombre del dueño del vehículo.", None
    if cedula is None or (estricto and not cedula):
        return "La cédula debe tener 11 dígitos (ej. 001-1234567-8).", None
    if tel is None or (estricto and not tel):
        return "El teléfono debe tener 10 dígitos (ej. 809-555-1234).", None
    if entrada is None:
        return "La hora de entrada debe tener el formato HH:MM (por ejemplo 08:30).", None
    if salida is None:
        return "La hora de salida debe tener el formato HH:MM (por ejemplo 17:45).", None
    dat = dict(placa=placa, tipo=d["tipo"], nombre=nombre, cedula=cedula,
               telefono=tel, hora=entrada, salida=salida)
    if "fecha" in d:
        f = norm_fecha(d["fecha"])
        if f is None:
            return "La fecha de entrada debe tener el formato AAAA-MM-DD (ej. 2026-12-14).", None
        dat["fecha"] = f
    if "fecha_salida" in d:
        fs_txt = d["fecha_salida"].strip()
        fs = norm_fecha(fs_txt) if fs_txt else ""
        if fs is None:
            return "La fecha de salida debe tener el formato AAAA-MM-DD (ej. 2026-12-14).", None
        dat["fecha_salida"] = fs
    return None, dat
