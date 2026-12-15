import os
from datetime import datetime, timedelta

import pytest

from parkcontrol_app.services import auditoria
from parkcontrol_app.services.auth import Auth
from parkcontrol_app.ui.viewmodels.admin import AdminVM
from parkcontrol_app.ui.viewmodels.mapa import MapaVM
from parkcontrol_app.ui.viewmodels.operacion import OperacionVM
from parkcontrol_app.ui.viewmodels.session import SessionVM

T0 = datetime(2026, 12, 14, 19, 0)
QML_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "parkcontrol_app", "ui", "qml")


class Reloj:
    def __init__(self):
        self.ahora = T0

    def __call__(self):
        return self.ahora


@pytest.fixture
def reloj():
    return Reloj()


def armar(con, svc, reloj, usuario):
    sesion = SessionVM(con)
    sesion.login(usuario, "secreto1")
    mapa = MapaVM(svc, reloj=reloj, auto=False)
    return AdminVM(con, svc, sesion, mapa, reloj=reloj), sesion, mapa


@pytest.fixture
def admin(con, svc, usuarios, reloj):
    return armar(con, svc, reloj, "admin1")[0]


@pytest.fixture
def cajero(con, svc, usuarios, reloj):
    return armar(con, svc, reloj, "caja1")[0]


def fila_usuario(con, nombre):
    return con.execute("SELECT * FROM usuarios WHERE usuario=?", (nombre,)).fetchone()


# ---------- usuarios ----------
def test_crear_usuario_desde_vm_valida_y_audita(con, admin):
    assert admin.crearUsuario({"usuario": "nuevo1", "nombre": "Ana", "clave": "secreto1", "rol": "cajero"}) == ""
    assert fila_usuario(con, "nuevo1")["rol"] == "cajero"
    assert auditoria.listar(con)[0]["accion"] == "crear_usuario"
    assert "al menos" in admin.crearUsuario({"usuario": "otro1", "clave": "123", "rol": "cajero"})
    assert "ya existe" in admin.crearUsuario({"usuario": "NUEVO1", "clave": "secreto1", "rol": "cajero"})
    assert "rol válido" in admin.crearUsuario({"usuario": "otro2", "clave": "secreto1", "rol": "dios"})


def test_listar_y_gestionar_usuarios_exige_permiso(con, admin, cajero):
    assert [u["usuario"] for u in admin.usuarios()] == ["admin1", "caja1", "super1"]
    assert admin.usuarios()[1]["rolTexto"] == "Cajero" and admin.usuarios()[1]["activo"] is True
    assert cajero.usuarios() == []
    assert "permiso" in cajero.crearUsuario({"usuario": "x_x", "clave": "secreto1", "rol": "admin"})
    uid = fila_usuario(con, "super1")["id"]
    assert "permiso" in cajero.cambiarRol(uid, "admin")
    assert "permiso" in cajero.activar(uid, False)
    assert "permiso" in cajero.resetClave(uid, "nueva123")


def test_cambiar_rol_activar_y_resetear_clave_auditan(con, admin):
    uid = fila_usuario(con, "caja1")["id"]
    assert admin.cambiarRol(uid, "supervisor") == "" and fila_usuario(con, "caja1")["rol"] == "supervisor"
    assert admin.activar(uid, False) == "" and fila_usuario(con, "caja1")["activo"] == 0
    assert admin.resetClave(uid, "otraclave1") == ""
    assert Auth(con).login("caja1", "otraclave1") is None  # sigue desactivado
    assert admin.activar(uid, True) == ""
    assert Auth(con).login("caja1", "otraclave1") is not None
    assert "al menos" in admin.resetClave(uid, "123")
    acciones = [f["accion"] for f in auditoria.listar(con)]
    assert {"cambiar_rol", "activar", "reset_clave"} <= set(acciones)


def test_no_degradar_ultimo_admin_devuelve_mensaje(con, svc, usuarios, reloj):
    otro, _, _ = armar(con, svc, reloj, "admin1")
    # Con un solo admin, el propio usuario y la regla del último admin protegen la cuenta.
    uid = fila_usuario(con, "admin1")["id"]
    assert otro.cambiarRol(uid, "cajero") != ""
    assert otro.activar(uid, False) != ""
    assert fila_usuario(con, "admin1")["rol"] == "admin" and fila_usuario(con, "admin1")["activo"] == 1


def test_no_puede_desactivar_ni_cambiar_el_rol_de_su_propia_cuenta(con, admin):
    Auth(con).crear_usuario("admin2", "secreto1", "admin")
    uid = fila_usuario(con, "admin1")["id"]
    assert "propia cuenta" in admin.activar(uid, False)
    assert "propio rol" in admin.cambiarRol(uid, "cajero")
    assert fila_usuario(con, "admin1")["activo"] == 1


# ---------- tarifas y capacidad ----------
def test_guardar_tarifas_rechaza_negativos_y_no_numericos(svc, admin):
    assert admin.guardarTarifas({"Carro": "75", "Camión": 200}) == ""
    assert svc.tarifas()["Carro"] == 75 and svc.tarifas()["Camión"] == 200
    assert "mayor o igual a 0" in admin.guardarTarifas({"Carro": -5})
    assert "número" in admin.guardarTarifas({"Carro": "abc"})
    assert "número" in admin.guardarTarifas({"Carro": ""})
    assert svc.tarifas()["Carro"] == 75


def test_capacidad_fuera_de_rango_devuelve_mensaje(svc, admin):
    assert admin.guardarCapacidad(20) == "" and svc.capacidad() == 20
    assert admin.guardarCapacidad("25") == "" and svc.capacidad() == 25
    for malo in (0, -3, "abc", "", 10_000, 3.5, float("nan"), float("inf")):
        assert "entero entre 1 y" in admin.guardarCapacidad(malo)
    assert svc.capacidad() == 25


def test_capacidad_bajo_espacio_ocupado_devuelve_mensaje(con, svc, usuarios, admin):
    svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, espacio=30, ahora=T0)
    assert "Libera esos espacios" in admin.guardarCapacidad(10)


# ---------- respaldo y reportes ----------
def test_respaldo_crea_archivo(con, svc, usuarios, admin, tmp_path):
    destino = tmp_path / "copia.db"
    assert admin.respaldar(str(destino)) == "" and destino.stat().st_size > 0
    import sqlite3
    assert sqlite3.connect(destino).execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 3
    assert admin.respaldar((tmp_path / "otra.db").as_uri()) == ""
    assert admin.respaldar(str(tmp_path / "no_existe" / "x.db")) != ""
    assert admin.respaldar("") != ""


def test_reporte_del_dia_con_navegacion(con, svc, usuarios, reloj):
    adm, _, _ = armar(con, svc, reloj, "admin1")
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=90))
    r = adm.reporte("2026-12-14")
    assert (r["entradas"], r["salidas"], r["ingresos"], r["ingresosTexto"]) == (1, 1, 100, "RD$100")
    assert r["promedioTexto"] == "1 h 30 min"
    assert r["porTipo"] == [{"tipo": "Carro", "total": 100, "totalTexto": "RD$100", "fraccion": 1.0}]
    assert adm.reporte("2026-12-13")["salidas"] == 0
    assert adm.reporte("no es fecha")["error"] != ""
    assert adm.hoy() == "2026-12-14"
    assert adm.moverDia("2026-12-14", -1) == "2026-12-13" and adm.moverDia("2026-12-31", 1) == "2027-01-01"


def test_supervisor_ve_reportes_y_el_cajero_no(con, svc, usuarios, reloj):
    assert "salidas" in armar(con, svc, reloj, "super1")[0].reporte("2026-12-14")
    assert "permiso" in armar(con, svc, reloj, "caja1")[0].reporte("2026-12-14")["error"]


def test_exportar_csv_crea_archivo(con, svc, usuarios, admin, reloj, tmp_path):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "Z9", "tipo": "Camión"}, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=30))
    ruta = tmp_path / "dia.csv"
    assert admin.exportarCsv("2026-12-14", str(ruta)) == ""
    contenido = ruta.read_bytes().decode("utf-8")
    assert contenido.startswith("﻿") and "Z9" in contenido and "Camión" in contenido and "150" in contenido
    assert admin.exportarCsv("2026-12-14", str(tmp_path / "no" / "x.csv")) != ""
    assert admin.exportarCsv("mala", str(ruta)) != ""


# ---------- auditoría ----------
def test_auditoria_lista_con_nombre_de_usuario_y_filtra_por_fecha(con, admin):
    admin.crearUsuario({"usuario": "nuevo1", "clave": "secreto1", "rol": "cajero"})
    filas = admin.auditoria("", "")
    assert filas[0]["accion"] == "crear_usuario" and filas[0]["usuario"] == "admin1"
    hoy = datetime.now().strftime("%Y-%m-%d")
    assert admin.auditoria(hoy, hoy) and admin.auditoria("2001-01-01", "2001-01-02") == []
    assert admin.fechaValida("2026-12-14") and not admin.fechaValida("14/12/2026") and admin.fechaValida("")


def test_auditoria_exige_permiso(con, cajero):
    assert cajero.auditoria("", "") == []


# ---------- caja ----------
def test_turno_abrir_estado_y_cierre_devuelve_resumen(con, svc, usuarios, nuevo_cajero, reloj):
    nuevo_cajero("caja2")
    caj, _, _ = armar(con, svc, reloj, "caja2")
    assert caj.estadoTurno()["abierto"] is False
    assert "número" in caj.abrirTurno("abc") and "mayor o igual a 0" in caj.abrirTurno(-1)
    assert caj.abrirTurno("500") == ""
    assert "Ya tienes un turno abierto" in caj.abrirTurno(0)
    assert caj.estadoTurno()["abierto"] is True and caj.estadoTurno()["fondo"] == 500
    op = OperacionVM(svc, SessionVM(con), None, reloj=reloj)
    op._sesion.login("caja2", "secreto1")
    op.entradaRapida("A1", "Carro", 0)
    eid = con.execute("SELECT id FROM estadias").fetchone()[0]
    reloj.ahora = T0 + timedelta(minutes=30)
    assert op.confirmarSalida(eid)["ok"] is True
    r = caj.cerrarTurno()
    assert r["ok"] is True and r["salidas"] == 1 and r["total"] == 50 and r["totalTexto"] == "RD$50"
    assert r["fondoTexto"] == "RD$500" and r["porTipo"] == [{"tipo": "Carro", "totalTexto": "RD$50"}]
    assert caj.estadoTurno()["abierto"] is False
    assert caj.cerrarTurno()["ok"] is False and "no tienes" in caj.cerrarTurno()["error"].lower()


def test_supervisor_no_puede_abrir_turno(con, svc, usuarios, reloj):
    sup, _, _ = armar(con, svc, reloj, "super1")
    assert "permiso" in sup.abrirTurno(0)


# ---------- visibilidad por rol ----------
def secciones(con, usuario):
    s = SessionVM(con)
    s.login(usuario, "secreto1")
    return [x["key"] for x in s.sections]


def test_vistas_visibles_segun_rol(con, usuarios):
    assert secciones(con, "admin1") == ["mapa", "registros", "caja", "reportes", "auditoria", "admin"]
    assert secciones(con, "caja1") == ["mapa", "registros", "caja"]
    assert secciones(con, "super1") == ["mapa", "registros", "reportes", "auditoria"]
    assert SessionVM(con).sections == []


def test_vistas_qml_cargan(con, svc, usuarios, reloj):
    """Compila las pantallas con Qt Quick real. Se omite sin entorno gráfico."""
    pytest.importorskip("PySide6.QtQuick", exc_type=ImportError)
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlComponent, QQmlEngine
    from PySide6.QtQuickControls2 import QQuickStyle
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication([])
    adm, sesion, mapa = armar(con, svc, reloj, "admin1")
    engine = QQmlEngine()
    avisos = []
    engine.warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
    ctx = engine.rootContext()
    ctx.setContextProperty("session", sesion)
    ctx.setContextProperty("mapa", mapa)
    ctx.setContextProperty("operacion", OperacionVM(svc, sesion, mapa, reloj=reloj))
    ctx.setContextProperty("admin", adm)
    from parkcontrol_app.ui.viewmodels.prefs import PrefsVM
    ctx.setContextProperty("prefs", PrefsVM(con))
    for nombre in ("CajaView", "ReportesView", "AdminView", "AuditoriaView"):
        comp = QQmlComponent(engine, QUrl.fromLocalFile(os.path.abspath(os.path.join(QML_DIR, nombre + ".qml"))))
        obj = comp.create()
        app.processEvents()
        assert obj is not None, comp.errorString()
    assert avisos == []


# ---------- correo (recuperación de clave) ----------
CFG_SMTP = {"host": "smtp.ejemplo.com", "puerto": "587", "usuario": "yo@ejemplo.com", "clave": "claveSMTP",
            "seguridad": "starttls", "remitente": "ParkControl <yo@ejemplo.com>"}


def test_crear_usuario_con_correo_y_listarlo(con, admin):
    assert admin.crearUsuario({"usuario": "nuevo1", "clave": "secreto1", "rol": "cajero", "correo": "n@x.com"}) == ""
    assert [u["correo"] for u in admin.usuarios() if u["usuario"] == "nuevo1"] == ["n@x.com"]
    assert "correo" in admin.crearUsuario({"usuario": "nuevo2", "clave": "secreto1", "rol": "cajero", "correo": "mal"})


def test_guardar_correo_de_un_usuario_exige_permiso_y_audita(con, admin, cajero):
    uid = fila_usuario(con, "caja1")["id"]
    assert admin.guardarCorreoUsuario(uid, "caja@x.com") == ""
    assert fila_usuario(con, "caja1")["correo"] == "caja@x.com"
    assert "correo" in admin.guardarCorreoUsuario(uid, "mal")
    assert "permiso" in cajero.guardarCorreoUsuario(uid, "otro@x.com")
    assert "guardar_correo" in [f["accion"] for f in auditoria.listar(con)]


def test_config_smtp_se_guarda_sin_exponer_la_clave(con, admin, cajero):
    assert admin.correoConfig()["tieneClave"] is False
    assert admin.guardarCorreoConfig(CFG_SMTP) == ""
    cfg = admin.correoConfig()
    assert cfg["host"] == "smtp.ejemplo.com" and cfg["tieneClave"] is True and "clave" not in cfg
    assert "servidor" in admin.guardarCorreoConfig({**CFG_SMTP, "host": ""})
    assert "permiso" in cajero.guardarCorreoConfig(CFG_SMTP)
    assert cajero.correoConfig() == {}


def test_probar_correo_envia_y_traduce_errores(con, admin, monkeypatch):
    enviados = []
    monkeypatch.setattr(admin._correo, "enviar", lambda d, a, c: enviados.append(d))
    assert admin.probarCorreo("yo@x.com") == ""
    assert enviados == ["yo@x.com"]

    def falla(*a):
        raise ValueError("No se pudo enviar el correo.")
    monkeypatch.setattr(admin._correo, "enviar", falla)
    assert "No se pudo" in admin.probarCorreo("yo@x.com")
