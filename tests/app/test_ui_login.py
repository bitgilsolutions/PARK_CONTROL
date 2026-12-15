import os

import pytest

from parkcontrol_app.services.auth import Auth
from parkcontrol_app.ui.viewmodels.session import SessionVM

QML_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "parkcontrol_app", "ui", "qml")


@pytest.fixture
def session(con):
    return SessionVM(con)


@pytest.fixture
def session_con_admin(con):
    Auth(con).crear_usuario("admin", "secreto1", "admin", "Administrador")
    return SessionVM(con)


def test_session_primer_arranque_pide_crear_admin(session):
    assert session.needsSetup is True and session.loggedIn is False


def test_create_admin_valida_claves_distintas(session):
    session.createAdmin("admin", "Admin", "", "secreto1", "secreto2")
    assert session.error == "Las claves no coinciden." and session.loggedIn is False and session.needsSetup is True


def test_create_admin_ok_inicia_sesion(session):
    session.createAdmin("admin", "Admin Uno", "", "secreto1", "secreto1")
    assert session.error == "" and session.loggedIn is True and session.needsSetup is False
    assert session.role == "admin" and session.userName == "Admin Uno"


def test_create_admin_muestra_errores_de_validacion(session):
    session.createAdmin("ad", "", "", "secreto1", "secreto1")
    assert "usuario" in session.error.lower() and session.loggedIn is False
    session.createAdmin("admin", "", "", "123", "123")
    assert "8 caracteres" in session.error


def test_create_admin_rechazado_si_ya_hay_usuarios(session_con_admin):
    session_con_admin.createAdmin("otro", "", "", "secreto1", "secreto1")
    assert "ya existe" in session_con_admin.error.lower() and session_con_admin.loggedIn is False


def test_login_correcto_marca_loggedIn_y_rol(session_con_admin):
    s = session_con_admin
    assert s.needsSetup is False
    s.login("admin", "secreto1")
    assert s.loggedIn is True and s.role == "admin" and s.userName == "Administrador" and s.error == ""
    assert s.usuario_actual().usuario == "admin"


def test_login_incorrecto_deja_mensaje(session_con_admin):
    s = session_con_admin
    s.login("admin", "mala")
    assert s.loggedIn is False and s.error == "Usuario o clave incorrectos."
    s.login("nadie", "secreto1")
    assert s.error == "Usuario o clave incorrectos."


def test_login_campos_vacios(session_con_admin):
    session_con_admin.login("  ", "")
    assert session_con_admin.error == "Escribe tu usuario y tu clave."


def test_login_bloqueado_muestra_mensaje(session_con_admin):
    for _ in range(5):
        session_con_admin.login("admin", "mala")
    session_con_admin.login("admin", "secreto1")
    assert session_con_admin.loggedIn is False and "Demasiados intentos" in session_con_admin.error


def test_logout_limpia_sesion(session_con_admin):
    s = session_con_admin
    s.login("admin", "secreto1")
    s.logout()
    assert s.loggedIn is False and s.userName == "" and s.role == "" and s.usuario_actual() is None


def test_can_segun_rol(con):
    a = Auth(con)
    a.crear_usuario("caja1", "secreto1", "cajero")
    s = SessionVM(con)
    assert s.can("operar") is False  # sin sesión nada se puede
    s.login("caja1", "secreto1")
    assert s.can("operar") is True and s.can("config") is False


def test_stateChanged_se_emite_al_entrar_y_salir(session_con_admin):
    s, eventos = session_con_admin, []
    s.stateChanged.connect(lambda: eventos.append(1))
    s.login("admin", "secreto1")
    s.logout()
    assert len(eventos) >= 2


def test_login_y_logout_quedan_en_auditoria(con, session_con_admin):
    from parkcontrol_app.services import auditoria
    session_con_admin.login("admin", "secreto1")
    session_con_admin.logout()
    assert [f["accion"] for f in auditoria.listar(con)][:2] == ["logout", "login"]


def test_main_qml_carga_sin_errores(con):
    """Carga Main.qml con Qt Quick real. Se omite donde no hay entorno gráfico (p. ej. sin libEGL)."""
    pytest.importorskip("PySide6.QtQuick", exc_type=ImportError)
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuickControls2 import QQuickStyle

    from parkcontrol_app.services.parqueo import ParqueoService
    from parkcontrol_app.ui.viewmodels.admin import AdminVM
    from parkcontrol_app.ui.viewmodels.mapa import MapaVM
    from parkcontrol_app.ui.viewmodels.operacion import OperacionVM
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication([])
    engine = QQmlApplicationEngine()
    avisos = []
    engine.warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
    sesion = SessionVM(con)
    engine.rootContext().setContextProperty("session", sesion)
    mapa = MapaVM(ParqueoService(con), auto=False)
    engine.rootContext().setContextProperty("mapa", mapa)
    engine.rootContext().setContextProperty("operacion", OperacionVM(ParqueoService(con), sesion, mapa))
    engine.rootContext().setContextProperty("admin", AdminVM(con, ParqueoService(con), sesion, mapa))
    from parkcontrol_app.ui.viewmodels.prefs import PrefsVM
    engine.rootContext().setContextProperty("prefs", PrefsVM(con))
    engine.load(QUrl.fromLocalFile(os.path.abspath(os.path.join(QML_DIR, "Main.qml"))))
    app.processEvents()
    assert engine.rootObjects(), avisos
    assert avisos == []
    sesion.createAdmin("admin", "Admin", "", "secreto1", "secreto1")
    app.processEvents()
    assert avisos == []


# ---------- recuperación de clave y política en la sesión ----------
class _Buzon:
    def __init__(self):
        self.enviados = []

    def configurado(self):
        return True

    def enviar(self, destino, asunto, cuerpo):
        self.enviados.append((destino, asunto, cuerpo))


def _sesion_con_correo(con):
    from parkcontrol_app.ui.viewmodels.session import SessionVM
    buzon = _Buzon()
    s = SessionVM(con, correo=buzon)
    s.createAdmin("admin", "Admin", "admin@ejemplo.com", "secreto1", "secreto1")
    s.logout()
    return s, buzon


def test_create_admin_guarda_el_correo_y_lo_valida(con):
    from parkcontrol_app.ui.viewmodels.session import SessionVM
    s = SessionVM(con, correo=_Buzon())
    s.createAdmin("admin", "", "malo", "secreto1", "secreto1")
    assert "correo" in s.error and s.loggedIn is False
    s.createAdmin("admin", "", "a@x.com", "secreto1", "secreto1")
    assert s.loggedIn and con.execute("SELECT correo FROM usuarios").fetchone()[0] == "a@x.com"


def test_evaluar_clave_devuelve_requisitos_para_la_interfaz(con):
    from parkcontrol_app.ui.viewmodels.session import SessionVM
    r = SessionVM(con, correo=_Buzon()).evaluarClave("abc", "admin")
    assert r["valida"] is False and r["fuerza"] == 1 and len(r["requisitos"]) == 7


def test_pedir_codigo_y_restablecer_desde_la_pantalla(con):
    s, buzon = _sesion_con_correo(con)
    assert s.correoListo() is True
    r = s.pedirCodigo("admin")
    assert r["ok"] is True and "6 dígitos" in r["mensaje"]
    import re
    codigo = re.search(r"\b(\d{6})\b", buzon.enviados[0][2]).group(1)
    assert s.restablecerClave("admin", codigo, "Nueva1234", "otra") == "Las claves no coinciden."
    assert "letra" in s.restablecerClave("admin", codigo, "12345678", "12345678")
    assert s.restablecerClave("admin", codigo, "Nueva1234", "Nueva1234") == ""
    s.login("admin", "Nueva1234")
    assert s.loggedIn is True


def test_pedir_codigo_sin_correo_configurado_explica_que_hacer(con):
    from parkcontrol_app.ui.viewmodels.session import SessionVM
    s = SessionVM(con)  # correo real, sin configurar
    s.createAdmin("admin", "", "", "secreto1", "secreto1")
    s.logout()
    assert s.correoListo() is False
    r = s.pedirCodigo("admin")
    assert r["ok"] is False and "no está configurado" in r["mensaje"]
    assert "no es válido" in s.restablecerClave("", "123456", "Nueva1234", "Nueva1234")


# ---------- recordar usuario ----------
def test_recordar_usuario_solo_si_el_login_funciona_y_se_puede_olvidar(con):
    from parkcontrol_app.ui.viewmodels.session import SessionVM
    s = SessionVM(con, correo=_Buzon())
    s.createAdmin("admin", "", "", "secreto1", "secreto1")
    s.logout()
    assert s.usuarioRecordado() == ""
    s.loginRecordando("admin", "mala", True)
    assert s.loggedIn is False and s.usuarioRecordado() == ""
    s.loginRecordando("admin", "secreto1", True)
    assert s.loggedIn and s.usuarioRecordado() == "admin"
    s.logout()
    assert SessionVM(con, correo=_Buzon()).usuarioRecordado() == "admin"  # sobrevive al reinicio
    assert "secreto1" not in str(con.execute("SELECT * FROM config").fetchall())  # nunca guarda la clave
    s.loginRecordando("admin", "secreto1", False)
    assert s.usuarioRecordado() == ""
