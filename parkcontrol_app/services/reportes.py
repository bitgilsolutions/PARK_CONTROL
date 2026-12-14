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


def exportar_csv(filas, ruta):
    """Escribe UTF-8 con BOM (Excel lo abre bien). Sin filas: solo el BOM."""
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        f.write("\ufeff")
        if filas:
            w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
            w.writeheader()
            w.writerows(filas)
