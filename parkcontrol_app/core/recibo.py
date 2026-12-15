"""Texto del recibo de parqueo (42 columnas, igual que ParkControl 2.0)."""
from .tiempo import fmt_duracion, money


def texto_recibo(negocio, est, fecha_salida, hora_salida, minutos, horas, tarifa, total, comprobante=None):
    """`est` es un mapeo con placa, tipo, espacio, nombre, cedula, telefono y entrada ("AAAA-MM-DD HH:MM")."""
    L = "=" * 42
    fact = []
    if comprobante:
        tipo, rnc, razon = comprobante
        fact = (["Factura          : Consumidor final"] if tipo != "rnc"
                else [f"Factura con RNC  : {rnc}", f"Razón social     : {razon}"]) + [L]
    return "\n".join([
        negocio.upper().center(42), "RECIBO DE PARQUEO".center(42), L,
        f"Fecha de emisión : {fecha_salida} {hora_salida}",
        f"Placa            : {est['placa']}",
        f"Tipo de vehículo : {est['tipo']}",
        f"Espacio          : {est['espacio'] or '—'}",
        f"Cliente          : {est['nombre'] or '—'}",
        f"Cédula           : {est['cedula'] or '—'}",
        f"Teléfono         : {est['telefono'] or '—'}", L,
        f"Entrada          : {est['entrada']}",
        f"Salida           : {fecha_salida} {hora_salida}",
        f"Tiempo parqueado : {fmt_duracion(minutos)}",
        f"Horas cobradas   : {horas} h × {money(tarifa)}", L,
        f"TOTAL A PAGAR    : {money(total)}", L, *fact,
        "¡Gracias por su visita!".center(42)])
