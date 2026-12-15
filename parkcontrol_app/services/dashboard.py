"""Estadísticas del dashboard: corto plazo (hoy y 7 días) y largo plazo (12 meses)."""
from datetime import timedelta

_VALIDA = "eliminada=0 AND anulada=0"


def _meses(hoy, cantidad=12):
    base = hoy.year * 12 + hoy.month - 1
    return [f"{(base - k) // 12:04d}-{(base - k) % 12 + 1:02d}" for k in range(cantidad - 1, -1, -1)]


def resumen(con, hoy, parqueo_id=1):
    pid, hoy_s = parqueo_id, hoy.isoformat()

    def uno(sql, *args):
        return con.execute(sql, args).fetchone()

    entradas = uno(f"SELECT COUNT(*) FROM estadias WHERE parqueo_id=? AND {_VALIDA} AND substr(entrada,1,10)=?",
                   pid, hoy_s)[0]
    cobro = uno(f"SELECT COUNT(*), COALESCE(SUM(total),0) FROM estadias WHERE parqueo_id=? AND {_VALIDA} "
                "AND salida IS NOT NULL AND substr(salida,1,10)=?", pid, hoy_s)

    def ocupacion(clase):
        cap = uno("SELECT COUNT(*) FROM espacios WHERE parqueo_id=? AND activo=1 AND tipo_espacio=?", pid, clase)[0]
        ocu = uno("SELECT COUNT(*) FROM estadias s JOIN espacios e ON e.id=s.espacio_id WHERE s.parqueo_id=? "
                  "AND s.salida IS NULL AND s.eliminada=0 AND e.tipo_espacio=?", pid, clase)[0]
        return ocu, cap

    ocupados, capacidad = ocupacion("vehiculo")
    motor_ocupados, motor_capacidad = ocupacion("motor")

    fechas = [(hoy - timedelta(days=n)).isoformat() for n in range(6, -1, -1)]
    por_dia = {r[0]: (r[1], r[2]) for r in con.execute(
        f"SELECT substr(salida,1,10), COUNT(*), SUM(total) FROM estadias WHERE parqueo_id=? AND {_VALIDA} "
        "AND salida IS NOT NULL AND substr(salida,1,10) BETWEEN ? AND ? GROUP BY 1", (pid, fechas[0], hoy_s))}
    dias = [{"fecha": f, "salidas": por_dia.get(f, (0, 0))[0], "ingresos": por_dia.get(f, (0, 0))[1] or 0} for f in fechas]

    meses_ids = _meses(hoy)
    por_mes = {r[0]: (r[1], r[2]) for r in con.execute(
        f"SELECT substr(salida,1,7), COUNT(*), SUM(total) FROM estadias WHERE parqueo_id=? AND {_VALIDA} "
        "AND salida IS NOT NULL AND substr(salida,1,7) BETWEEN ? AND ? GROUP BY 1", (pid, meses_ids[0], meses_ids[-1]))}
    meses = [{"mes": m, "salidas": por_mes.get(m, (0, 0))[0], "ingresos": por_mes.get(m, (0, 0))[1] or 0}
             for m in meses_ids]
    total_anio = sum(m["ingresos"] for m in meses)
    desde30 = (hoy - timedelta(days=29)).isoformat()
    por_tipo = {r[0]: r[1] for r in con.execute(
        f"SELECT tipo, SUM(total) FROM estadias WHERE parqueo_id=? AND {_VALIDA} AND salida IS NOT NULL "
        "AND substr(salida,1,10) BETWEEN ? AND ? GROUP BY tipo ORDER BY 2 DESC", (pid, desde30, hoy_s))}
    return {
        "hoy": {"entradas": entradas, "salidas": cobro[0], "ingresos": cobro[1], "ocupados": ocupados,
                "capacidad": capacidad, "motor_ocupados": motor_ocupados, "motor_capacidad": motor_capacidad},
        "dias": dias,
        "semana": {"salidas": sum(d["salidas"] for d in dias), "ingresos": sum(d["ingresos"] for d in dias)},
        "mes_actual": {"salidas": meses[-1]["salidas"], "ingresos": meses[-1]["ingresos"]},
        "meses": meses,
        "anio": {"salidas": sum(m["salidas"] for m in meses), "ingresos": total_anio,
                 "promedio_mensual": round(total_anio / 12)},
        "por_tipo": por_tipo,
    }
