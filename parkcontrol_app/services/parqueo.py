"""Servicio de parqueo: espacios, entradas, salidas, tarifas y capacidad."""
import math
from dataclasses import dataclass
from datetime import datetime

from ..core.cobro import TIPOS, Politica, estado_tiempo, info_cobro
from ..core.recibo import texto_recibo
from ..core.tiempo import FMT_F, FMT_H, minutos
from ..core.validacion import solo_digitos, validar
from . import auditoria
from .auth import PERMISOS
from .caja import turno_abierto_de

FMT_ENTRADA = f"{FMT_F} {FMT_H}"
CAPACIDAD_MAX = 500


@dataclass
class EspacioVista:
    numero: int
    zona: str
    estadia_id: int | None
    placa: str
    tipo: str
    entrada: datetime | None
    minutos: int
    total: float
    estado: str  # "libre", "normal", "largo" o "excedido"


@dataclass
class Recibo:
    texto: str
    total: float
    minutos: int
    horas: int


def _a_dt(txt):
    return datetime.strptime(txt, FMT_ENTRADA)


class ParqueoService:
    def __init__(self, con, parqueo_id=1):
        self.con = con
        self.pid = parqueo_id

    # ----- utilidades internas -----
    @staticmethod
    def _exigir(u, accion):
        if u is None or accion not in PERMISOS.get(u.rol, frozenset()):
            raise PermissionError("No tienes permiso para realizar esta acción.")

    def _cfg_num(self, clave, defecto, tipo=int):
        fila = self.con.execute("SELECT valor FROM config WHERE parqueo_id=? AND clave=?",
                                (self.pid, clave)).fetchone()
        try:
            return tipo(fila["valor"]) if fila else defecto
        except ValueError:
            return defecto

    def _politica(self):
        return Politica(tolerancia_min=self._cfg_num("tolerancia_min", 0),
                        maximo_diario=self._cfg_num("maximo_diario", None, float))

    def _umbrales(self):
        return self._cfg_num("largo_min", 240), self._cfg_num("excedido_min", 720)

    def _estadia(self, estadia_id):
        fila = self.con.execute("SELECT * FROM estadias WHERE id=? AND parqueo_id=?",
                                (estadia_id, self.pid)).fetchone()
        if fila is None:
            raise ValueError("Ese registro no existe.")
        return fila

    def _placa_dentro(self, placa, excluir=None):
        return self.con.execute("SELECT 1 FROM estadias WHERE parqueo_id=? AND placa=? AND salida IS NULL "
                                "AND id IS NOT ?", (self.pid, placa, excluir)).fetchone() is not None

    def _numeros_ocupados(self):
        return {r[0] for r in self.con.execute(
            "SELECT e.numero FROM estadias s JOIN espacios e ON e.id=s.espacio_id "
            "WHERE s.parqueo_id=? AND s.salida IS NULL", (self.pid,))}

    # ----- tarifas y capacidad -----
    def tarifas(self):
        t = {r["tipo"]: r["precio"] for r in self.con.execute(
            "SELECT tipo, precio FROM tarifas WHERE parqueo_id=?", (self.pid,))}
        return {tipo: t[tipo] for tipo in TIPOS if tipo in t}

    def set_tarifas(self, u, tarifas):
        self._exigir(u, "config")
        limpias = {}
        for tipo, precio in tarifas.items():
            if tipo not in TIPOS:
                raise ValueError(f"Tipo de vehículo desconocido: {tipo}.")
            try:
                p = float(precio)
            except (TypeError, ValueError):
                raise ValueError(f"La tarifa de {tipo} debe ser un número.") from None
            if math.isnan(p) or math.isinf(p) or p < 0:
                raise ValueError(f"La tarifa de {tipo} debe ser un número mayor o igual a 0.")
            limpias[tipo] = int(p) if p == int(p) else p
        for tipo, p in limpias.items():
            self.con.execute("UPDATE tarifas SET precio=? WHERE parqueo_id=? AND tipo=?", (p, self.pid, tipo))
        auditoria.registrar(self.con, u, "tarifas", ", ".join(f"{k}={v}" for k, v in limpias.items()))

    def capacidad(self):
        return self.con.execute("SELECT COUNT(*) FROM espacios WHERE parqueo_id=? AND activo=1",
                                (self.pid,)).fetchone()[0]

    def set_capacidad(self, u, n):
        self._exigir(u, "config")
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= CAPACIDAD_MAX:
            raise ValueError(f"La capacidad debe ser un número entero entre 1 y {CAPACIDAD_MAX}.")
        ocupados = self._numeros_ocupados()
        if ocupados and max(ocupados) > n:
            raise ValueError(f"Hay vehículos estacionados en espacios mayores que {n}. Libera esos espacios primero.")
        antes = self.capacidad()
        existentes = {r["numero"] for r in self.con.execute(
            "SELECT numero FROM espacios WHERE parqueo_id=?", (self.pid,))}
        zona = self.con.execute("SELECT MIN(id) FROM zonas WHERE parqueo_id=?", (self.pid,)).fetchone()[0]
        for numero in range(1, n + 1):
            if numero in existentes:
                self.con.execute("UPDATE espacios SET activo=1 WHERE parqueo_id=? AND numero=?", (self.pid, numero))
            else:
                self.con.execute("INSERT INTO espacios(parqueo_id, zona_id, numero) VALUES(?,?,?)",
                                 (self.pid, zona, numero))
        self.con.execute("UPDATE espacios SET activo=0 WHERE parqueo_id=? AND numero>?", (self.pid, n))
        auditoria.registrar(self.con, u, "capacidad", f"{antes} -> {n}")

    # ----- mapa -----
    def mapa(self, ahora=None):
        ahora = ahora or datetime.now()
        tarifas, politica, (largo, excedido) = self.tarifas(), self._politica(), self._umbrales()
        vistas = []
        for f in self.con.execute(
                "SELECT e.numero, z.nombre AS zona, s.id AS sid, s.placa, s.tipo, s.entrada "
                "FROM espacios e JOIN zonas z ON z.id=e.zona_id "
                "LEFT JOIN estadias s ON s.espacio_id=e.id AND s.salida IS NULL "
                "WHERE e.parqueo_id=? AND e.activo=1 ORDER BY e.numero", (self.pid,)).fetchall():
            if f["sid"] is None:
                vistas.append(EspacioVista(f["numero"], f["zona"], None, "", "", None, 0, 0, "libre"))
                continue
            ini = _a_dt(f["entrada"])
            info = info_cobro(ini, None, ahora, f["tipo"], tarifas, politica)
            vistas.append(EspacioVista(f["numero"], f["zona"], f["sid"], f["placa"], f["tipo"], ini,
                                       info.minutos, info.total, estado_tiempo(info.minutos, largo, excedido)))
        return vistas

    # ----- operaciones -----
    def entrada(self, u, datos, espacio=0, ahora=None):
        self._exigir(u, "operar")
        ahora = (ahora or datetime.now()).replace(second=0, microsecond=0)
        error, d = validar({**datos, "hora": ahora.strftime(FMT_H), "salida": ""}, estricto=False)
        if error:
            raise ValueError(error)
        if self._placa_dentro(d["placa"]):
            raise ValueError(f"El vehículo con placa {d['placa']} ya está dentro del parqueo.")
        libres = {v.numero for v in self.mapa(ahora) if v.estado == "libre"}
        if espacio:
            if espacio not in libres:
                raise ValueError(f"El espacio {espacio} no está disponible.")
            numero = espacio
        elif libres:
            numero = min(libres)
        else:
            raise ValueError("Parqueo lleno: no hay espacios libres.")
        espacio_id = self.con.execute("SELECT id FROM espacios WHERE parqueo_id=? AND numero=?",
                                      (self.pid, numero)).fetchone()[0]
        try:
            cur = self.con.execute(
                "INSERT INTO estadias(parqueo_id, placa, tipo, nombre, cedula, telefono, entrada, espacio_id) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (self.pid, d["placa"], d["tipo"], d["nombre"], d["cedula"], d["telefono"],
                 ahora.strftime(FMT_ENTRADA), espacio_id))
            auditoria.registrar(self.con, u, "entrada", f"{d['placa']} en espacio {numero}", ahora)
        except Exception:
            self.con.rollback()
            raise
        return cur.lastrowid

    def previsualizar_salida(self, estadia_id, ahora=None):
        """Lo que se cobraría ahora, sin cerrar la estadía ni tocar nada."""
        ahora = (ahora or datetime.now()).replace(second=0, microsecond=0)
        e = self._estadia(estadia_id)
        if e["salida"] is not None:
            raise ValueError("Ese vehículo ya salió del parqueo.")
        tarifas = self.tarifas()
        info = info_cobro(_a_dt(e["entrada"]), None, ahora, e["tipo"], tarifas, self._politica())
        numero = self.con.execute("SELECT numero FROM espacios WHERE id=?", (e["espacio_id"],)).fetchone()
        return {"placa": e["placa"], "tipo": e["tipo"], "entrada": _a_dt(e["entrada"]),
                "espacio": numero[0] if numero else 0, "minutos": info.minutos, "horas": info.horas,
                "tarifa": tarifas.get(e["tipo"], 0), "total": info.total}

    def salida(self, u, estadia_id, ahora=None):
        self._exigir(u, "operar")
        ahora = (ahora or datetime.now()).replace(second=0, microsecond=0)
        e = self._estadia(estadia_id)
        if e["salida"] is not None:
            raise ValueError("Ese vehículo ya salió del parqueo.")
        turno = turno_abierto_de(self.con, u.id, self.pid)
        if turno is None and u.rol == "cajero":
            raise ValueError("Abre tu turno de caja antes de cobrar.")
        tarifas = self.tarifas()
        info = info_cobro(_a_dt(e["entrada"]), None, ahora, e["tipo"], tarifas, self._politica())
        numero = self.con.execute("SELECT numero FROM espacios WHERE id=?", (e["espacio_id"],)).fetchone()
        negocio = self.con.execute("SELECT nombre FROM parqueos WHERE id=?", (self.pid,)).fetchone()[0]
        est = dict(e, espacio=numero[0] if numero else 0)
        try:
            self.con.execute("UPDATE estadias SET salida=?, total=?, cajero_id=?, turno_id=? WHERE id=?",
                             (ahora.strftime(FMT_ENTRADA), info.total, u.id, turno, estadia_id))
            auditoria.registrar(self.con, u, "salida", f"{e['placa']} cobro {info.total}", ahora)
        except Exception:
            self.con.rollback()
            raise
        texto = texto_recibo(negocio, est, ahora.strftime(FMT_F), ahora.strftime(FMT_H), info.minutos,
                             info.horas, tarifas.get(e["tipo"], 0), info.total)
        return Recibo(texto, info.total, info.minutos, info.horas)

    def editar(self, u, estadia_id, datos):
        self._exigir(u, "editar_registros")
        e = self._estadia(estadia_id)
        error, d = validar({"nombre": "", "cedula": "", "telefono": "", **datos,
                            "hora": _a_dt(e["entrada"]).strftime(FMT_H), "salida": ""}, estricto=False)
        if error:
            raise ValueError(error)
        if e["salida"] is None and self._placa_dentro(d["placa"], excluir=estadia_id):
            raise ValueError(f"El vehículo con placa {d['placa']} ya está dentro del parqueo.")
        total = e["total"]
        if e["salida"] is not None:
            total = info_cobro(_a_dt(e["entrada"]), _a_dt(e["salida"]), _a_dt(e["salida"]), d["tipo"],
                               self.tarifas(), self._politica()).total
        try:
            self.con.execute("UPDATE estadias SET placa=?, tipo=?, nombre=?, cedula=?, telefono=?, total=? "
                             "WHERE id=?", (d["placa"], d["tipo"], d["nombre"], d["cedula"], d["telefono"],
                                            total, estadia_id))
            auditoria.registrar(self.con, u, "editar", f"{e['placa']} -> {d['placa']} ({d['tipo']})")
        except Exception:
            self.con.rollback()
            raise

    def eliminar(self, u, estadia_id):
        self._exigir(u, "editar_registros")
        e = self._estadia(estadia_id)
        try:
            self.con.execute("DELETE FROM estadias WHERE id=?", (estadia_id,))
            auditoria.registrar(self.con, u, "eliminar", f"{e['placa']} entrada {e['entrada']}")
        except Exception:
            self.con.rollback()
            raise

    def buscar(self, filtro=""):
        filas = self.con.execute("SELECT * FROM estadias WHERE parqueo_id=? ORDER BY id DESC",
                                 (self.pid,)).fetchall()
        f = (filtro or "").strip().upper()
        if not f:
            return filas
        dig = solo_digitos(f)
        return [r for r in filas if f in r["placa"].upper() or f in r["nombre"].upper()
                or f in r["cedula"] or (dig and dig in solo_digitos(r["cedula"]))]
