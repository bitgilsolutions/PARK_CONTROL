"""Sesión de usuario para la interfaz: login, primer administrador, permisos."""
import os

from PySide6.QtCore import Property, QObject, Signal, Slot

from ...core.clave import evaluar
from ...services import auditoria
from ...services.auth import Auth, BloqueadoError, verificar_hash
from ...services.correo import Correo
from ...services.imagenes import borrar_si_existe, carpeta_datos, copiar_imagen
from ...services.recuperacion import Recuperacion
from ._util import a_url, ruta_local

ROLES_TEXTO = {"admin": "Administrador", "cajero": "Cajero", "supervisor": "Supervisor"}
# (clave, título, permiso que la muestra): la barra de la aplicación solo enseña lo que el rol puede usar.
SECCIONES = (("mapa", "Mapa", "ver_mapa"), ("registros", "Registros", "ver_mapa"), ("caja", "Caja", "operar"),
             ("reportes", "Reportes", "reportes_completos"), ("auditoria", "Auditoría", "auditoria_ver"),
             ("admin", "Administración", "ver_mapa"))   # todos entran; los no admin ven solo "Configuración"


class SessionVM(QObject):
    stateChanged = Signal()

    def __init__(self, con, parent=None, correo=None):
        super().__init__(parent)
        self._con = con
        self._auth = Auth(con)
        self._correo = correo or Correo(con)
        self._recuperacion = Recuperacion(con, self._correo)
        self._usuario = None
        self._error = ""
        self._needs_setup = not self._auth.hay_usuarios()

    # ----- propiedades para QML -----
    @Property(bool, notify=stateChanged)
    def needsSetup(self):
        return self._needs_setup

    @Property(bool, notify=stateChanged)
    def loggedIn(self):
        return self._usuario is not None

    @Property(str, notify=stateChanged)
    def userName(self):
        u = self._usuario
        return (u.nombre or u.usuario) if u else ""

    @Property(str, notify=stateChanged)
    def role(self):
        return self._usuario.rol if self._usuario else ""

    @Property(str, notify=stateChanged)
    def roleText(self):
        return ROLES_TEXTO.get(self.role, "")

    @Property("QVariantList", notify=stateChanged)
    def sections(self):
        return [{"key": k, "title": "Configuración" if k == "admin" and not self.can("config") else t}
                for k, t, accion in SECCIONES if self.can(accion)]

    @Property(bool, notify=stateChanged)
    def canDashboard(self):
        return self.can("reportes_completos")

    @Property(str, notify=stateChanged)
    def userInitials(self):
        u = self._usuario
        palabras = ((u.nombre or u.usuario) if u else "").split()
        return "".join(p[0] for p in palabras[:2]).upper()

    @Property(str, notify=stateChanged)
    def userPhoto(self):
        return a_url(self._auth.foto_de(self._usuario.id)) if self._usuario else ""

    @Property(str, notify=stateChanged)
    def error(self):
        return self._error

    # ----- acceso desde Python -----
    def usuario_actual(self):
        return self._usuario

    def _set(self, usuario=None, error=""):
        self._usuario, self._error = usuario, error
        self._needs_setup = not self._auth.hay_usuarios()
        self.stateChanged.emit()

    # ----- acciones -----
    @Slot(str, str)
    def login(self, usuario, clave):
        if not (usuario or "").strip() or not clave:
            return self._set(error="Escribe tu usuario y tu clave.")
        try:
            u = self._auth.login(usuario, clave)
        except BloqueadoError as e:
            return self._set(error=str(e))
        if u is None:
            return self._set(error="Usuario o clave incorrectos.")
        auditoria.registrar(self._con, u, "login")
        self._set(u)

    @Slot(str, str, str, str, str)
    def createAdmin(self, usuario, nombre, correo, clave, repetir):
        if self._auth.hay_usuarios():
            return self._set(error="Ya existe un administrador. Inicia sesión.")
        if clave != repetir:
            return self._set(error="Las claves no coinciden.")
        try:
            self._auth.crear_usuario(usuario, clave, "admin", nombre, correo=correo)
        except ValueError as e:
            return self._set(error=str(e))
        u = self._auth.login(usuario, clave)
        auditoria.registrar(self._con, u, "crear_admin", f"primer administrador {u.usuario}")
        self._set(u)

    @Slot(str, str, bool)
    def loginRecordando(self, usuario, clave, recordar):
        """Inicia sesión; si entra, guarda (o borra) el nombre de usuario recordado. Nunca guarda la clave."""
        self.login(usuario, clave)
        if self._usuario is None:
            return
        if recordar:
            self._con.execute("INSERT OR REPLACE INTO config(parqueo_id, clave, valor) VALUES(1, 'usuario_recordado', ?)",
                              (self._usuario.usuario,))
        else:
            self._con.execute("DELETE FROM config WHERE parqueo_id=1 AND clave='usuario_recordado'")
        self._con.commit()

    @Slot(result=str)
    def usuarioRecordado(self):
        f = self._con.execute("SELECT valor FROM config WHERE parqueo_id=1 AND clave='usuario_recordado'").fetchone()
        return f[0] if f else ""

    @Slot()
    def logout(self):
        if self._usuario:
            auditoria.registrar(self._con, self._usuario, "logout")
        self._set()

    @Slot(str, result=bool)
    def can(self, accion):
        return self._auth.puede(self._usuario, accion)

    # ----- perfil -----
    @Slot(str, result=str)
    def elegirFoto(self, ruta):
        """Copia la imagen elegida como foto de perfil del usuario. Devuelve "" o el motivo del rechazo."""
        if self._usuario is None:
            return "Inicia sesión primero."
        try:
            nueva = copiar_imagen(ruta_local(ruta), os.path.join(carpeta_datos(self._con), "personalizacion", "fotos"),
                                  f"usuario{self._usuario.id}")
        except ValueError as e:
            return str(e)
        anterior = self._auth.foto_de(self._usuario.id)
        self._auth.cambiar_foto(self._usuario.id, nueva)
        borrar_si_existe(anterior)
        self.stateChanged.emit()
        return ""

    @Slot(result=str)
    def quitarFoto(self):
        if self._usuario is None:
            return "Inicia sesión primero."
        anterior = self._auth.foto_de(self._usuario.id)
        self._auth.cambiar_foto(self._usuario.id, "")
        borrar_si_existe(anterior)
        self.stateChanged.emit()
        return ""

    @Slot(str, str, str, result=str)
    def cambiarMiClave(self, actual, nueva, repetir):
        """Cambia la clave del usuario conectado. Devuelve "" si salió bien o el mensaje de error."""
        u = self._usuario
        if u is None:
            return "Inicia sesión primero."
        guardado = self._con.execute("SELECT clave_hash FROM usuarios WHERE id=?", (u.id,)).fetchone()
        if guardado is None or not verificar_hash(actual or "", guardado[0]):
            return "La clave actual no es correcta."
        if nueva != repetir:
            return "Las claves no coinciden."
        if nueva == actual:
            return "La clave nueva debe ser distinta de la actual."
        try:
            self._auth.cambiar_clave(u.id, nueva)
        except ValueError as e:
            return str(e)
        auditoria.registrar(self._con, u, "cambiar_clave_propia")
        return ""

    # ----- clave: fuerza y recuperación -----
    @Slot(str, str, result="QVariantMap")
    def evaluarClave(self, clave, usuario=""):
        return evaluar(clave, usuario)

    @Slot(result=bool)
    def correoListo(self):
        return bool(self._correo.configurado())

    @Slot(str, result="QVariantMap")
    def pedirCodigo(self, identificador):
        try:
            return {"ok": True, "mensaje": self._recuperacion.solicitar(identificador)}
        except ValueError as e:
            return {"ok": False, "mensaje": str(e)}

    @Slot(str, str, str, str, result=str)
    def restablecerClave(self, identificador, codigo, nueva, repetir):
        """Devuelve "" si se cambió la clave, o el mensaje de error para mostrar."""
        if nueva != repetir:
            return "Las claves no coinciden."
        try:
            self._recuperacion.restablecer(identificador, codigo, nueva)
        except ValueError as e:
            return str(e)
        return ""
