"""Usuarios, claves, roles y permisos."""
import hashlib
import re
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta

ROLES = ("admin", "cajero", "supervisor")
ACCIONES = ("operar", "ver_mapa", "editar_registros", "config", "reportes_completos",
            "reporte_propio", "usuarios", "auditoria_ver")
PERMISOS = {
    "admin": frozenset(ACCIONES),
    "cajero": frozenset({"operar", "ver_mapa", "reporte_propio"}),
    "supervisor": frozenset({"ver_mapa", "reportes_completos", "auditoria_ver"}),
}
ITERACIONES = 200_000
MAX_INTENTOS = 5
MINUTOS_BLOQUEO = 5
CLAVE_MIN = 6
FMT_DT = "%Y-%m-%d %H:%M:%S"
_USUARIO_RE = re.compile(r"^[A-Za-z0-9._-]{3,32}$")


class BloqueadoError(Exception):
    """Demasiados intentos fallidos: el usuario está bloqueado temporalmente."""


@dataclass(frozen=True)
class Usuario:
    id: int
    usuario: str
    nombre: str
    rol: str
    parqueo_id: int


def hash_clave(clave, sal=None):
    sal = sal or secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal, ITERACIONES)
    return f"pbkdf2_sha256${ITERACIONES}${sal.hex()}${h.hex()}"


def verificar_hash(clave, guardado):
    try:
        alg, it, sal, h = guardado.split("$")
        if alg != "pbkdf2_sha256":
            return False
        calc = hashlib.pbkdf2_hmac("sha256", clave.encode(), bytes.fromhex(sal), int(it))
        return secrets.compare_digest(calc.hex(), h)
    except (ValueError, AttributeError):
        return False


class Auth:
    def __init__(self, con):
        self.con = con

    def hay_usuarios(self):
        return self.con.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone() is not None

    def _admins_activos(self, excluir=None):
        return self.con.execute("SELECT COUNT(*) FROM usuarios WHERE rol='admin' AND activo=1 AND id IS NOT ?",
                                (excluir,)).fetchone()[0]

    def _fila(self, uid):
        fila = self.con.execute("SELECT * FROM usuarios WHERE id=?", (uid,)).fetchone()
        if fila is None:
            raise ValueError("El usuario no existe.")
        return fila

    def crear_usuario(self, usuario, clave, rol, nombre="", parqueo_id=1):
        usuario = (usuario or "").strip()
        if not _USUARIO_RE.match(usuario):
            raise ValueError("El usuario debe tener de 3 a 32 caracteres: letras, números, punto, guion o guion bajo.")
        if rol not in ROLES:
            raise ValueError("Elige un rol válido (administrador, cajero o supervisor).")
        if len(clave or "") < CLAVE_MIN:
            raise ValueError(f"La clave debe tener al menos {CLAVE_MIN} caracteres.")
        try:
            cur = self.con.execute(
                "INSERT INTO usuarios(parqueo_id, usuario, nombre, rol, clave_hash) VALUES(?,?,?,?,?)",
                (parqueo_id, usuario, " ".join(nombre.split()), rol, hash_clave(clave)))
        except sqlite3.IntegrityError:
            raise ValueError("Ese usuario ya existe.") from None
        self.con.commit()
        return cur.lastrowid

    def login(self, usuario, clave, ahora=None):
        ahora = ahora or datetime.now()
        fila = self.con.execute("SELECT * FROM usuarios WHERE usuario=?", ((usuario or "").strip(),)).fetchone()
        if fila is None:
            verificar_hash(clave or "", hash_clave("x"))  # mismo costo: no revela si el usuario existe
            return None
        if fila["bloqueado_hasta"]:
            if ahora < datetime.strptime(fila["bloqueado_hasta"], FMT_DT):
                raise BloqueadoError("Demasiados intentos. Espera unos minutos e inténtalo de nuevo.")
            self.con.execute("UPDATE usuarios SET bloqueado_hasta=NULL, intentos=0 WHERE id=?", (fila["id"],))
        if not fila["activo"]:
            return None
        if verificar_hash(clave or "", fila["clave_hash"]):
            self.con.execute("UPDATE usuarios SET intentos=0, bloqueado_hasta=NULL WHERE id=?", (fila["id"],))
            self.con.commit()
            return Usuario(fila["id"], fila["usuario"], fila["nombre"], fila["rol"], fila["parqueo_id"] or 1)
        intentos = (0 if fila["bloqueado_hasta"] else fila["intentos"]) + 1
        if intentos >= MAX_INTENTOS:
            hasta = (ahora + timedelta(minutes=MINUTOS_BLOQUEO)).strftime(FMT_DT)
            self.con.execute("UPDATE usuarios SET intentos=0, bloqueado_hasta=? WHERE id=?", (hasta, fila["id"]))
        else:
            self.con.execute("UPDATE usuarios SET intentos=? WHERE id=?", (intentos, fila["id"]))
        self.con.commit()
        return None

    def cambiar_clave(self, uid, nueva):
        self._fila(uid)
        if len(nueva or "") < CLAVE_MIN:
            raise ValueError(f"La clave debe tener al menos {CLAVE_MIN} caracteres.")
        self.con.execute("UPDATE usuarios SET clave_hash=?, intentos=0, bloqueado_hasta=NULL WHERE id=?",
                         (hash_clave(nueva), uid))
        self.con.commit()

    def activar(self, uid, activo):
        fila = self._fila(uid)
        if not activo and fila["rol"] == "admin" and fila["activo"] and self._admins_activos(uid) == 0:
            raise ValueError("No se puede desactivar al último administrador.")
        self.con.execute("UPDATE usuarios SET activo=? WHERE id=?", (1 if activo else 0, uid))
        self.con.commit()

    def cambiar_rol(self, uid, rol):
        fila = self._fila(uid)
        if rol not in ROLES:
            raise ValueError("Elige un rol válido (administrador, cajero o supervisor).")
        if rol != "admin" and fila["rol"] == "admin" and fila["activo"] and self._admins_activos(uid) == 0:
            raise ValueError("No se puede cambiar el rol del último administrador.")
        self.con.execute("UPDATE usuarios SET rol=? WHERE id=?", (rol, uid))
        self.con.commit()

    def puede(self, usuario, accion):
        return usuario is not None and accion in PERMISOS.get(usuario.rol, frozenset())
