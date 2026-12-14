"""Reportes por día y exportación a CSV."""
import csv
from datetime import datetime

FMT_ENTRADA = "%Y-%m-%d %H:%M"


def reporte_dia(con, fecha, parqueo_id=1):
    """Entradas del día (por fecha de entrada) y salidas e ingresos del día (por fecha de salida)."""
    entradas = con.execute("SELECT COUNT(*) FROM estadias WHERE parqueo_id=? AND substr(entrada,1,10)=?",
                           (parqueo_id, fecha)).fetchone()[0]
    salidas = con.execute("SELECT tipo, total, entrada, salida FROM estadias "
                          "WHERE parqueo_id=? AND salida IS NOT NULL AND substr(salida,1,10)=?",
                          (parqueo_id, fecha)).fetchall()
    por_tipo, duraciones = {}, []
    for s in salidas:
        por_tipo[s["tipo"]] = por_tipo.get(s["tipo"], 0) + s["total"]
        ini, fin = (datetime.strptime(s[k], FMT_ENTRADA) for k in ("entrada", "salida"))
        duraciones.append(max(0, int((fin - ini).total_seconds() // 60)))
    return {"entradas": entradas, "salidas": len(salidas), "ingresos": sum(por_tipo.values()),
            "promedio_min": round(sum(duraciones) / len(duraciones)) if duraciones else 0,
            "por_tipo": por_tipo}


def filas_dia(con, fecha, parqueo_id=1):
    """Una fila por vehículo que salió ese día, lista para exportar."""
    filas = con.execute(
        "SELECT s.placa, s.tipo, s.entrada, s.salida, s.total, COALESCE(u.usuario, '') AS cajero "
        "FROM estadias s LEFT JOIN usuarios u ON u.id=s.cajero_id "
        "WHERE s.parqueo_id=? AND s.salida IS NOT NULL AND substr(s.salida,1,10)=? ORDER BY s.salida",
        (parqueo_id, fecha)).fetchall()
    out = []
    for f in filas:
        ini, fin = (datetime.strptime(f[k], FMT_ENTRADA) for k in ("entrada", "salida"))
        out.append({"placa": f["placa"], "tipo": f["tipo"], "entrada": f["entrada"], "salida": f["salida"],
                    "minutos": max(0, int((fin - ini).total_seconds() // 60)), "total": f["total"],
                    "cajero": f["cajero"]})
    return out


def exportar_csv(filas, ruta):
    """Escribe UTF-8 con BOM (Excel lo abre bien). Sin filas: solo el BOM."""
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        f.write("\ufeff")
        if filas:
            w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
            w.writeheader()
            w.writerows(filas)
