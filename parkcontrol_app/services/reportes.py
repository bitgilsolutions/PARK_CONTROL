"""Reportes por día o por rango de fechas y exportación a CSV."""
import csv
from datetime import datetime

FMT_ENTRADA = "%Y-%m-%d %H:%M"
_VALIDA = "eliminada=0 AND anulada=0"   # lo anulado o eliminado no cuenta como movimiento ni ingreso


def _orden(desde, hasta):
    desde, hasta = desde or hasta, hasta or desde
    return (hasta, desde) if desde > hasta else (desde, hasta)


def reporte_rango(con, desde, hasta, parqueo_id=1):
    """Entradas (por fecha de entrada), salidas e ingresos (por fecha de salida) entre dos fechas, inclusive."""
    desde, hasta = _orden(desde, hasta)
    entradas = con.execute(f"SELECT COUNT(*) FROM estadias WHERE parqueo_id=? AND {_VALIDA} "
                           "AND substr(entrada,1,10) BETWEEN ? AND ?", (parqueo_id, desde, hasta)).fetchone()[0]
    anuladas = con.execute("SELECT COUNT(*) FROM estadias WHERE parqueo_id=? AND eliminada=0 AND anulada=1 "
                           "AND substr(entrada,1,10) BETWEEN ? AND ?", (parqueo_id, desde, hasta)).fetchone()[0]
    salidas = con.execute(f"SELECT tipo, total, entrada, salida FROM estadias WHERE parqueo_id=? AND {_VALIDA} "
                          "AND salida IS NOT NULL AND substr(salida,1,10) BETWEEN ? AND ?",
                          (parqueo_id, desde, hasta)).fetchall()
    por_tipo, duraciones = {}, []
    for s in salidas:
        por_tipo[s["tipo"]] = por_tipo.get(s["tipo"], 0) + s["total"]
        ini, fin = (datetime.strptime(s[k], FMT_ENTRADA) for k in ("entrada", "salida"))
        duraciones.append(max(0, int((fin - ini).total_seconds() // 60)))
    return {"desde": desde, "hasta": hasta, "entradas": entradas, "salidas": len(salidas), "anuladas": anuladas,
            "ingresos": sum(por_tipo.values()),
            "promedio_min": round(sum(duraciones) / len(duraciones)) if duraciones else 0,
            "por_tipo": por_tipo}


def reporte_dia(con, fecha, parqueo_id=1):
    r = reporte_rango(con, fecha, fecha, parqueo_id)
    return {k: r[k] for k in ("entradas", "salidas", "ingresos", "promedio_min", "por_tipo")}


def filas_rango(con, desde, hasta, parqueo_id=1):
    """Una fila por vehículo que salió en el rango, lista para exportar."""
    desde, hasta = _orden(desde, hasta)
    filas = con.execute(
        "SELECT s.placa, s.tipo, s.entrada, s.salida, s.total, s.fact_tipo, s.fact_rnc, "
        "COALESCE(u.usuario, '') AS cajero FROM estadias s LEFT JOIN usuarios u ON u.id=s.cajero_id "
        "WHERE s.parqueo_id=? AND s.eliminada=0 AND s.anulada=0 AND s.salida IS NOT NULL "
        "AND substr(s.salida,1,10) BETWEEN ? AND ? ORDER BY s.salida, s.id", (parqueo_id, desde, hasta)).fetchall()
    out = []
    for f in filas:
        ini, fin = (datetime.strptime(f[k], FMT_ENTRADA) for k in ("entrada", "salida"))
        out.append({"placa": f["placa"], "tipo": f["tipo"], "entrada": f["entrada"], "salida": f["salida"],
                    "minutos": max(0, int((fin - ini).total_seconds() // 60)), "total": f["total"],
                    "cajero": f["cajero"], "factura": "RNC " + f["fact_rnc"] if f["fact_tipo"] == "rnc"
                    else "Consumidor final"})
    return out


def filas_dia(con, fecha, parqueo_id=1):
    return filas_rango(con, fecha, fecha, parqueo_id)


def exportar_csv(filas, ruta):
    """Escribe UTF-8 con BOM (Excel lo abre bien). Sin filas: solo el BOM."""
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        f.write("\ufeff")
        if filas:
            w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
            w.writeheader()
            w.writerows(filas)
