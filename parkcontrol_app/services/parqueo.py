"""Servicio de parqueo: espacios, entradas, salidas, tarifas y capacidad."""
import math
from dataclasses import dataclass
from datetime import datetime

from ..core.cobro import TIPOS, Politica, estado_tiempo, info_cobro
from ..core.recibo import texto_recibo
from ..core.tiempo import FMT_F, FMT_H, minutos, norm_fecha
from ..core.validacion import solo_digitos, validar
from ..db.migraciones import MOTOR_BASE
from . import auditoria
from .auth import PERMISOS
from .caja import turno_abierto_de

FMT_ENTRADA = f"{FMT_F} {FMT_H}"
CAPACIDAD_MAX = 500
CAPACIDAD_MOTORES_MAX = 100
TIPO_MOTOR = "Motocicleta"      # solo este tipo usa los espacios de motores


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
    clase: str = "vehiculo"  # "vehiculo" o "motor"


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

    def _estadia(self, estadia_id, eliminadas=False):
        fila = self.con.execute("SELECT * FROM estadias WHERE id=? AND parqueo_id=?",
                                (estadia_id, self.pid)).fetchone()
        if fila is None or (fila["eliminada"] and not eliminadas):
            raise ValueError("Ese registro no existe.")
        return fila

    def _placa_dentro(self, placa, excluir=None):
        return self.con.execute("SELECT 1 FROM estadias WHERE parqueo_id=? AND placa=? AND salida IS NULL "
                                "AND eliminada=0 AND id IS NOT ?", (self.pid, placa, excluir)).fetchone() is not None

    def _numeros_ocupados(self):
        return {r[0] for r in self.con.execute(
            "SELECT e.numero FROM estadias s JOIN espacios e ON e.id=s.espacio_id "
            "WHERE s.parqueo_id=? AND s.salida IS NULL AND s.eliminada=0 AND e.tipo_espacio='vehiculo'",
            (self.pid,))}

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
        return self.con.execute("SELECT COUNT(*) FROM espacios WHERE parqueo_id=? AND activo=1 "
                                "AND tipo_espacio='vehiculo'", (self.pid,)).fetchone()[0]

    def capacidad_motores(self):
        return self.con.execute("SELECT COUNT(*) FROM espacios WHERE parqueo_id=? AND activo=1 "
                                "AND tipo_espacio='motor'", (self.pid,)).fetchone()[0]

    def set_capacidad_motores(self, u, n):
        self._exigir(u, "config")
        if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n <= CAPACIDAD_MOTORES_MAX:
            raise ValueError(f"Los espacios de motores deben ser un entero entre 0 y {CAPACIDAD_MOTORES_MAX}.")
        ocupados = [r[0] for r in self.con.execute(
            "SELECT e.numero FROM estadias s JOIN espacios e ON e.id=s.espacio_id WHERE s.parqueo_id=? "
            "AND s.salida IS NULL AND s.eliminada=0 AND e.tipo_espacio='motor'", (self.pid,))]
        if ocupados and max(ocupados) - MOTOR_BASE > n:
            raise ValueError(f"Hay motores estacionados en espacios mayores que {n}. Libera esos espacios primero.")
        antes = self.capacidad_motores()
        zona = self.con.execute("SELECT id FROM zonas WHERE parqueo_id=? AND nombre='Motores'", (self.pid,)).fetchone()
        zona = zona[0] if zona else self.con.execute("INSERT INTO zonas(parqueo_id, nombre) VALUES(?, 'Motores')",
                                                     (self.pid,)).lastrowid
        existentes = {r[0] for r in self.con.execute(
            "SELECT numero FROM espacios WHERE parqueo_id=? AND tipo_espacio='motor'", (self.pid,))}
        for k in range(1, n + 1):
            if MOTOR_BASE + k in existentes:
                self.con.execute("UPDATE espacios SET activo=1 WHERE parqueo_id=? AND numero=?",
                                 (self.pid, MOTOR_BASE + k))
            else:
                self.con.execute("INSERT INTO espacios(parqueo_id, zona_id, numero, tipo_espacio) "
                                 "VALUES(?,?,?, 'motor')", (self.pid, zona, MOTOR_BASE + k))
        self.con.execute("UPDATE espacios SET activo=0 WHERE parqueo_id=? AND tipo_espacio='motor' AND numero>?",
                         (self.pid, MOTOR_BASE + n))
        auditoria.registrar(self.con, u, "capacidad_motores", f"{antes} -> {n}")

    def set_capacidad(self, u, n):
        self._exigir(u, "config")
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= CAPACIDAD_MAX:
            raise ValueError(f"La capacidad debe ser un número entero entre 1 y {CAPACIDAD_MAX}.")
        ocupados = self._numeros_ocupados()
        if ocupados and max(ocupados) > n:
            raise ValueError(f"Hay vehículos estacionados en espacios mayores que {n}. Libera esos espacios primero.")
        antes = self.capacidad()
        existentes = {r["numero"] for r in self.con.execute(
            "SELECT numero FROM espacios WHERE parqueo_id=? AND tipo_espacio='vehiculo'", (self.pid,))}
        zona = self.con.execute("SELECT MIN(id) FROM zonas WHERE parqueo_id=?", (self.pid,)).fetchone()[0]
        for numero in range(1, n + 1):
            if numero in existentes:
                self.con.execute("UPDATE espacios SET activo=1 WHERE parqueo_id=? AND numero=?", (self.pid, numero))
            else:
                self.con.execute("INSERT INTO espacios(parqueo_id, zona_id, numero) VALUES(?,?,?)",
                                 (self.pid, zona, numero))
        self.con.execute("UPDATE espacios SET activo=0 WHERE parqueo_id=? AND tipo_espacio='vehiculo' "
                         "AND numero>?", (self.pid, n))
        auditoria.registrar(self.con, u, "capacidad", f"{antes} -> {n}")

    # ----- mapa -----
    def mapa(self, ahora=None):
        ahora = ahora or datetime.now()
        tarifas, politica, (largo, excedido) = self.tarifas(), self._politica(), self._umbrales()
        vistas = []
        for f in self.con.execute(
                "SELECT e.numero, e.tipo_espacio, z.nombre AS zona, s.id AS sid, s.placa, s.tipo, s.entrada "
                "FROM espacios e JOIN zonas z ON z.id=e.zona_id "
                "LEFT JOIN estadias s ON s.espacio_id=e.id AND s.salida IS NULL AND s.eliminada=0 "
                "WHERE e.parqueo_id=? AND e.activo=1 ORDER BY (e.tipo_espacio='motor'), e.numero",
                (self.pid,)).fetchall():
            clase = f["tipo_espacio"]
            if f["sid"] is None:
                vistas.append(EspacioVista(f["numero"], f["zona"], None, "", "", None, 0, 0, "libre", clase))
                continue
            ini = _a_dt(f["entrada"])
            info = info_cobro(ini, None, ahora, f["tipo"], tarifas, politica)
            vistas.append(EspacioVista(f["numero"], f["zona"], f["sid"], f["placa"], f["tipo"], ini,
                                       info.minutos, info.total, estado_tiempo(info.minutos, largo, excedido),
                                       clase))
        return vistas

    @staticmethod
    def etiqueta(numero):
        """Lo que se ve en pantalla: 5 para un vehículo, M5 para un espacio de motor."""
        return f"M{numero - MOTOR_BASE}" if numero > MOTOR_BASE else str(numero)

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
        es_motor = d["tipo"] == TIPO_MOTOR
        libres_motor = {n for n in libres if n > MOTOR_BASE}
        libres_auto = libres - libres_motor
        if espacio:
            if espacio not in libres:
                raise ValueError(f"El espacio {self.etiqueta(espacio)} no está disponible.")
            if espacio > MOTOR_BASE and not es_motor:
                raise ValueError("Los espacios de motores son solo para motocicletas.")
            numero = espacio
        elif es_motor and libres_motor:
            numero = min(libres_motor)
        elif libres_auto:
            numero = min(libres_auto)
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
        self._exigir_dentro(e)
        tarifas = self.tarifas()
        info = info_cobro(_a_dt(e["entrada"]), None, ahora, e["tipo"], tarifas, self._politica())
        numero = self.con.execute("SELECT numero FROM espacios WHERE id=?", (e["espacio_id"],)).fetchone()
        return {"placa": e["placa"], "tipo": e["tipo"], "entrada": _a_dt(e["entrada"]),
                "espacio": numero[0] if numero else 0, "minutos": info.minutos, "horas": info.horas,
                "tarifa": tarifas.get(e["tipo"], 0), "total": info.total}

    @staticmethod
    def _exigir_dentro(e):
        if e["anulada"]:
            raise ValueError("Ese registro fue anulado.")
        if e["salida"] is not None:
            raise ValueError("Ese vehículo ya salió del parqueo.")

    @staticmethod
    def _comprobante(c):
        """Valida a quién se factura. Sin datos es Consumidor Final; con RNC pide el número y la razón social."""
        c = c or {}
        tipo = c.get("tipo") or "consumidor_final"
        if tipo == "consumidor_final":
            return "consumidor_final", "", ""
        if tipo != "rnc":
            raise ValueError("Elige si facturas con RNC o a Consumidor Final.")
        rnc = solo_digitos(str(c.get("rnc") or ""))
        if len(rnc) not in (9, 11):
            raise ValueError("El RNC debe tener 9 dígitos (o 11 si es una cédula).")
        razon = " ".join(str(c.get("razon") or "").split())
        if len(razon) < 2:
            raise ValueError("Escribe el nombre o la razón social para la factura con RNC.")
        return "rnc", rnc, razon[:80]

    def salida(self, u, estadia_id, ahora=None, comprobante=None):
        self._exigir(u, "operar")
        ahora = (ahora or datetime.now()).replace(second=0, microsecond=0)
        e = self._estadia(estadia_id)
        self._exigir_dentro(e)
        fact = self._comprobante(comprobante)
        turno = turno_abierto_de(self.con, u.id, self.pid)
        if turno is None and u.rol == "cajero":
            raise ValueError("Abre tu turno de caja antes de cobrar.")
        tarifas = self.tarifas()
        info = info_cobro(_a_dt(e["entrada"]), None, ahora, e["tipo"], tarifas, self._politica())
        numero = self.con.execute("SELECT numero FROM espacios WHERE id=?", (e["espacio_id"],)).fetchone()
        negocio = (self.con.execute("SELECT valor FROM config WHERE parqueo_id=? AND clave='empresa_nombre'",
                                    (self.pid,)).fetchone() or [""])[0] or \
            self.con.execute("SELECT nombre FROM parqueos WHERE id=?", (self.pid,)).fetchone()[0]
        est = dict(e, espacio=numero[0] if numero else 0)
        try:
            self.con.execute("UPDATE estadias SET salida=?, total=?, cajero_id=?, turno_id=?, fact_tipo=?, "
                             "fact_rnc=?, fact_razon=? WHERE id=?",
                             (ahora.strftime(FMT_ENTRADA), info.total, u.id, turno, *fact, estadia_id))
            auditoria.registrar(self.con, u, "salida", f"{e['placa']} cobro {info.total}", ahora)
        except Exception:
            self.con.rollback()
            raise
        texto = texto_recibo(negocio, est, ahora.strftime(FMT_F), ahora.strftime(FMT_H), info.minutos,
                             info.horas, tarifas.get(e["tipo"], 0), info.total, fact)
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

    def anular(self, u, estadia_id, motivo, ahora=None):
        """Anula una entrada registrada por error: libera el espacio, no cobra y deja el motivo."""
        self._exigir(u, "anular")
        ahora = (ahora or datetime.now()).replace(second=0, microsecond=0)
        motivo = " ".join(str(motivo or "").split())
        if len(motivo) < 3:
            raise ValueError("Escribe el motivo de la anulación (mínimo 3 letras).")
        if len(motivo) > 200:
            raise ValueError("El motivo de la anulación es demasiado largo (máximo 200 caracteres).")
        e = self._estadia(estadia_id)
        if e["anulada"]:
            raise ValueError("Ese registro ya fue anulado.")
        if e["salida"] is not None:
            raise ValueError("Ese vehículo ya salió del parqueo; solo se anulan entradas que siguen dentro.")
        marca = ahora.strftime(FMT_ENTRADA)
        try:
            self.con.execute("UPDATE estadias SET salida=?, total=0, anulada=1, anulada_motivo=?, anulada_en=?, "
                             "anulada_por=? WHERE id=?", (marca, motivo, marca, u.id, estadia_id))
            auditoria.registrar(self.con, u, "anular", f"{e['placa']}: {motivo}", ahora)
        except Exception:
            self.con.rollback()
            raise

    def eliminar(self, u, estadia_id, ahora=None):
        """Borrado lógico: el registro pasa al basurero y se puede restaurar."""
        self._exigir(u, "editar_registros")
        e = self._estadia(estadia_id, eliminadas=True)
        if e["eliminada"]:
            raise ValueError("Ese registro ya está en el basurero.")
        ahora = ahora or datetime.now()
        try:
            self.con.execute("UPDATE estadias SET eliminada=1, eliminada_en=?, eliminada_por=? WHERE id=?",
                             (ahora.strftime(FMT_ENTRADA), u.id, estadia_id))
            auditoria.registrar(self.con, u, "eliminar", f"{e['placa']} entrada {e['entrada']}", ahora)
        except Exception:
            self.con.rollback()
            raise

    def restaurar(self, u, estadia_id):
        self._exigir(u, "editar_registros")
        e = self._estadia(estadia_id, eliminadas=True)
        if not e["eliminada"]:
            raise ValueError("Ese registro no está en el basurero.")
        if e["salida"] is None:  # estaba dentro: su espacio y su placa tienen que seguir libres
            ocupado = self.con.execute("SELECT 1 FROM estadias WHERE parqueo_id=? AND espacio_id=? AND salida IS NULL "
                                       "AND eliminada=0 AND id!=?", (self.pid, e["espacio_id"], estadia_id)).fetchone()
            if ocupado:
                raise ValueError("No se puede restaurar: su espacio ya fue ocupado por otro vehículo.")
            if self._placa_dentro(e["placa"], excluir=estadia_id):
                raise ValueError(f"El vehículo con placa {e['placa']} ya está dentro del parqueo.")
        try:
            self.con.execute("UPDATE estadias SET eliminada=0, eliminada_en=NULL, eliminada_por=NULL WHERE id=?",
                             (estadia_id,))
            auditoria.registrar(self.con, u, "restaurar", f"{e['placa']} entrada {e['entrada']}")
        except Exception:
            self.con.rollback()
            raise

    def basurero(self, u):
        self._exigir(u, "editar_registros")
        return self.con.execute("SELECT * FROM estadias WHERE parqueo_id=? AND eliminada=1 "
                                "ORDER BY eliminada_en DESC, id DESC", (self.pid,)).fetchall()

    def buscar(self, filtro="", desde="", hasta=""):
        """Registros no eliminados, el más reciente primero. `desde`/`hasta` filtran por fecha de entrada."""
        d, h = (norm_fecha(x) if (x or "").strip() else "" for x in (desde, hasta))
        if d is None or h is None:
            raise ValueError("Las fechas deben tener el formato AAAA-MM-DD.")
        if d and h and d > h:
            d, h = h, d
        sql, args = "SELECT * FROM estadias WHERE parqueo_id=? AND eliminada=0", [self.pid]
        if d:
            sql += " AND substr(entrada,1,10) >= ?"
            args.append(d)
        if h:
            sql += " AND substr(entrada,1,10) <= ?"
            args.append(h)
        filas = self.con.execute(sql + " ORDER BY id DESC", args).fetchall()
        f = (filtro or "").strip().upper()
        if not f:
            return filas
        dig = solo_digitos(f)
        return [r for r in filas if f in r["placa"].upper() or f in r["nombre"].upper()
                or f in r["cedula"] or (dig and dig in solo_digitos(r["cedula"]))]
