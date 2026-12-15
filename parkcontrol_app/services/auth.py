"""Usuarios, claves, roles y permisos."""
import hashlib
import re
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta

from ..core.clave import evaluar

ROLES = ("admin", "cajero", "supervisor")
ACCIONES = ("operar", "ver_mapa", "editar_registros", "config", "reportes_completos",
            "reporte_propio", "usuarios", "auditoria_ver", "anular")
PERMISOS = {
    "admin": frozenset(ACCIONES),
    "cajero": frozenset({"operar", "ver_mapa", "reporte_propio", "anular"}),
    "supervisor": frozenset({"ver_mapa", "reportes_completos", "auditoria_ver"}),
}
ITERACIONES = 200_000
MAX_INTENTOS = 5
MINUTOS_BLOQUEO = 5
FMT_DT = "%Y-%m-%d %H:%M:%S"
_USUARIO_RE = re.compile(r"^[A-Za-z0-9._-]{3,32}$")


from .correo import correo_valido  # noqa: E402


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

    def _norm_correo(self, correo, excluir=None):
        correo = (correo or "").strip().lower()
        if not correo:
            return ""
        if not correo_valido(correo):
            raise ValueError("El correo no es válido (por ejemplo nombre@dominio.com).")
        if self.con.execute("SELECT 1 FROM usuarios WHERE lower(correo)=? AND id IS NOT ?", (correo, excluir)).fetchone():
            raise ValueError("Ese correo ya está en uso por otro usuario.")
        return correo

    def buscar_activo(self, identificador):
        """Usuario activo con correo, por nombre de usuario o por correo (o None)."""
        ident = (identificador or "").strip().lower()
        if not ident:
            return None
        return self.con.execute("SELECT * FROM usuarios WHERE activo=1 AND correo<>'' AND "
                                "(lower(usuario)=? OR lower(correo)=?)", (ident, ident)).fetchone()

    def foto_de(self, uid):
        f = self.con.execute("SELECT foto FROM usuarios WHERE id=?", (uid,)).fetchone()
        return f[0] if f else ""

    def cambiar_foto(self, uid, ruta):
        self._fila(uid)
        self.con.execute("UPDATE usuarios SET foto=? WHERE id=?", (ruta or "", uid))
        self.con.commit()

    def cambiar_correo(self, uid, correo):
        self._fila(uid)
        self.con.execute("UPDATE usuarios SET correo=? WHERE id=?", (self._norm_correo(correo, uid), uid))
        self.con.commit()

    def crear_usuario(self, usuario, clave, rol, nombre="", parqueo_id=1, correo=""):
        usuario = (usuario or "").strip()
        if not _USUARIO_RE.match(usuario):
            raise ValueError("El usuario debe tener de 3 a 32 caracteres: letras, números, punto, guion o guion bajo.")
        if rol not in ROLES:
            raise ValueError("Elige un rol válido (administrador, cajero o supervisor).")
        r = evaluar(clave, usuario)
        if not r["valida"]:
            raise ValueError(r["mensaje"])
        correo = self._norm_correo(correo)
        try:
            cur = self.con.execute(
                "INSERT INTO usuarios(parqueo_id, usuario, nombre, rol, clave_hash, correo) VALUES(?,?,?,?,?,?)",
                (parqueo_id, usuario, " ".join(nombre.split()), rol, hash_clave(clave), correo))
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
        fila = self._fila(uid)
        r = evaluar(nueva, fila["usuario"])
        if not r["valida"]:
            raise ValueError(r["mensaje"])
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
