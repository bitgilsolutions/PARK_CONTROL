"""Caja por turnos: cada cajero abre su turno, cobra y lo cierra con un resumen."""
import math
from datetime import datetime

from . import auditoria
from .auth import PERMISOS

FMT_DT = "%Y-%m-%d %H:%M:%S"


def turno_abierto_de(con, usuario_id, parqueo_id=1):
    fila = con.execute("SELECT id FROM turnos_caja WHERE parqueo_id=? AND cajero_id=? AND cerrado IS NULL",
                       (parqueo_id, usuario_id)).fetchone()
    return fila["id"] if fila else None


class CajaService:
    def __init__(self, con, parqueo_id=1):
        self.con = con
        self.pid = parqueo_id

    def turno_abierto(self, u):
        return turno_abierto_de(self.con, u.id, self.pid)

    def abrir_turno(self, u, fondo=0.0):
        if u is None or "operar" not in PERMISOS.get(u.rol, frozenset()):
            raise PermissionError("No tienes permiso para abrir un turno de caja.")
        try:
            f = float(fondo.replace("RD$", "").replace(",", "").strip()) if isinstance(fondo, str) else float(fondo)
        except (TypeError, ValueError):
            raise ValueError("El fondo inicial debe ser un número.") from None
        if math.isnan(f) or math.isinf(f) or f < 0:
            raise ValueError("El fondo inicial debe ser un número mayor o igual a 0.")
        if self.turno_abierto(u) is not None:
            raise ValueError("Ya tienes un turno abierto.")
        ahora = datetime.now()
        cur = self.con.execute("INSERT INTO turnos_caja(parqueo_id, cajero_id, abierto, fondo) VALUES(?,?,?,?)",
                               (self.pid, u.id, ahora.strftime(FMT_DT), f))
        auditoria.registrar(self.con, u, "abrir_turno", f"fondo {f}", ahora)
        return cur.lastrowid

    def resumen(self, turno_id):
        filas = self.con.execute("SELECT tipo, total FROM estadias WHERE turno_id=? AND salida IS NOT NULL AND eliminada=0 AND anulada=0",
                                 (turno_id,)).fetchall()
        por_tipo = {}
        for f in filas:
            por_tipo[f["tipo"]] = por_tipo.get(f["tipo"], 0) + f["total"]
        return {"salidas": len(filas), "total": sum(por_tipo.values()), "por_tipo": por_tipo}

    def cerrar_turno(self, u, turno_id):
        t = self.con.execute("SELECT * FROM turnos_caja WHERE id=? AND parqueo_id=?", (turno_id, self.pid)).fetchone()
        if t is None:
            raise ValueError("Ese turno no existe.")
        if t["cerrado"] is not None:
            raise ValueError("Ese turno ya está cerrado.")
        if t["cajero_id"] != u.id and "config" not in PERMISOS.get(u.rol, frozenset()):
            raise PermissionError("Solo puedes cerrar tu propio turno.")
        r = self.resumen(turno_id)
        ahora = datetime.now()
        self.con.execute("UPDATE turnos_caja SET cerrado=?, total_cobrado=? WHERE id=?",
                         (ahora.strftime(FMT_DT), r["total"], turno_id))
        auditoria.registrar(self.con, u, "cerrar_turno", f"turno {turno_id} total {r['total']}", ahora)
        return {**r, "fondo": t["fondo"], "abierto": t["abierto"], "cerrado": ahora.strftime(FMT_DT)}
