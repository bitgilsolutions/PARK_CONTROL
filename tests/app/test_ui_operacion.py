import os
from datetime import datetime, timedelta

import pytest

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


def armar(con, svc, reloj, usuario="caja1"):
    sesion = SessionVM(con)
    sesion.login(usuario, "secreto1")
    mapa = MapaVM(svc, reloj=reloj, auto=False)
    return OperacionVM(svc, sesion, mapa, reloj=reloj), sesion, mapa


@pytest.fixture
def op(con, svc, usuarios, reloj):
    return armar(con, svc, reloj)[0]


def abierta(con, eid):
    return con.execute("SELECT salida FROM estadias WHERE id=?", (eid,)).fetchone()[0] is None


def test_entrada_rapida_ok_devuelve_vacio_y_actualiza_el_mapa(con, svc, usuarios, reloj):
    op, _, mapa = armar(con, svc, reloj)
    assert op.entradaRapida("a1", "Carro", 0) == ""
    assert (mapa.ocupados, mapa.libres) == (1, 39)
    fila = con.execute("SELECT placa, entrada FROM estadias").fetchone()
    assert (fila["placa"], fila["entrada"]) == ("A1", "2026-12-14 19:00")


def test_entrada_placa_duplicada_devuelve_mensaje(op):
    assert op.entradaRapida("A1", "Carro", 0) == ""
    assert "ya está dentro" in op.entradaRapida(" a1 ", "Carro", 0)


def test_entrada_con_parqueo_lleno_devuelve_mensaje(con, svc, usuarios, reloj):
    svc.set_capacidad(usuarios["admin"], 1)
    op, _, _ = armar(con, svc, reloj)
    assert op.entradaRapida("A1", "Carro", 0) == ""
    assert "lleno" in op.entradaRapida("B2", "Carro", 0)


def test_entrada_con_datos_invalidos_devuelve_mensaje(op):
    assert op.entradaRapida("", "Carro", 0) == "Escribe la placa del vehículo."
    assert op.entradaRapida("A1", "", 0) == "Elige un tipo de vehículo."


def test_entrada_completa_guarda_dueno_y_espacio_pedido(con, op):
    datos = {"placa": "Z9", "tipo": "Jeepeta", "nombre": "Ana Pérez", "cedula": "00112345678",
             "telefono": "8095551234", "espacio": 7}
    assert op.entradaCompleta(datos) == ""
    fila = con.execute("SELECT s.nombre, s.cedula, e.numero FROM estadias s JOIN espacios e ON e.id=s.espacio_id").fetchone()
    assert (fila["nombre"], fila["cedula"], fila["numero"]) == ("Ana Pérez", "001-1234567-8", 7)
    assert "cédula" in op.entradaCompleta({**datos, "placa": "Y8", "cedula": "123", "espacio": 0})


def test_calcular_salida_previa_no_modifica_datos(con, op, reloj):
    op.entradaRapida("A1", "Carro", 0)
    eid = con.execute("SELECT id FROM estadias").fetchone()[0]
    reloj.ahora = T0 + timedelta(minutes=90, seconds=20)
    previa = op.calcularSalida(eid)
    assert (previa["minutos"], previa["horas"], previa["tarifa"], previa["total"]) == (90, 2, 50, 100)
    assert (previa["totalTexto"], previa["tiempoTexto"], previa["placa"]) == ("RD$100", "1:30:20", "A1")
    assert abierta(con, eid)


def test_calcular_salida_de_estadia_inexistente_devuelve_error(op):
    assert "no existe" in op.calcularSalida(999)["error"]


def test_confirmar_salida_devuelve_recibo_y_cierra(con, op, reloj):
    op.entradaRapida("A1", "Carro", 0)
    eid = con.execute("SELECT id FROM estadias").fetchone()[0]
    reloj.ahora = T0 + timedelta(minutes=90)
    r = op.confirmarSalida(eid)
    assert r["ok"] is True and r["total"] == 100 and r["totalTexto"] == "RD$100" and "A1" in r["texto"]
    assert not abierta(con, eid)
    assert "ya salió" in op.confirmarSalida(eid)["error"]


def test_cajero_sin_turno_recibe_mensaje_al_cobrar(con, svc, usuarios, nuevo_cajero, reloj):
    nuevo_cajero("caja2")
    op, _, _ = armar(con, svc, reloj, "caja2")
    op.entradaRapida("A1", "Carro", 0)
    eid = con.execute("SELECT id FROM estadias").fetchone()[0]
    r = op.confirmarSalida(eid)
    assert r["ok"] is False and "Abre tu turno" in r["error"]
    assert abierta(con, eid)


def test_sin_sesion_no_se_puede_operar(con, svc, usuarios, reloj):
    op = OperacionVM(svc, SessionVM(con), None, reloj=reloj)
    assert "permiso" in op.entradaRapida("A1", "Carro", 0)


def test_guardar_recibo_escribe_txt_utf8(op, tmp_path):
    ruta = tmp_path / "recibo.txt"
    assert op.guardarRecibo("Camión — total RD$150\n", str(ruta)) is True
    assert ruta.read_bytes().decode("utf-8") == "Camión — total RD$150\n"
    url = (tmp_path / "otro.txt").as_uri()
    assert op.guardarRecibo("hola", url) is True and (tmp_path / "otro.txt").read_text(encoding="utf-8") == "hola"


def test_guardar_recibo_en_ruta_invalida_devuelve_false(op, tmp_path):
    assert op.guardarRecibo("x", str(tmp_path / "no_existe" / "r.txt")) is False


def test_buscar_devuelve_filas_con_estado(con, op, reloj):
    op.entradaRapida("A1", "Carro", 0)
    op.entradaRapida("B2", "Motocicleta", 0)
    eid = con.execute("SELECT id FROM estadias WHERE placa='A1'").fetchone()[0]
    reloj.ahora = T0 + timedelta(minutes=10)
    op.confirmarSalida(eid)
    filas = op.buscar("")
    assert [(f["placa"], f["estado"]) for f in filas] == [("B2", "dentro"), ("A1", "salió")]
    assert [f["placa"] for f in op.buscar("a1")] == ["A1"]
    assert filas[1]["total"] == 50 and filas[1]["entrada"] == "2026-12-14 19:00"


def test_editar_y_eliminar_solo_admin(con, svc, usuarios, reloj):
    cajero, _, _ = armar(con, svc, reloj)
    cajero.entradaRapida("A1", "Carro", 0)
    eid = con.execute("SELECT id FROM estadias").fetchone()[0]
    assert "permiso" in cajero.editar(eid, {"placa": "A2", "tipo": "Carro"})
    assert "permiso" in cajero.eliminar(eid)
    admin, sesion, _ = armar(con, svc, reloj, "admin1")
    assert sesion.can("editar_registros") is True
    assert admin.editar(eid, {"placa": "A2", "tipo": "Jeepeta", "nombre": "Ana"}) == ""
    assert con.execute("SELECT placa, tipo FROM estadias").fetchone()[:] == ("A2", "Jeepeta")
    assert admin.eliminar(eid) == ""
    assert con.execute("SELECT COUNT(*) FROM estadias").fetchone()[0] == 0


def test_tipos_y_tarifas_para_los_dialogos(op):
    assert op.tipos[:2] == ["Motocicleta", "Carro"] and len(op.tipos) == 10 and "SUV" in op.tipos
    assert op.tarifaDe("Carro") == 50 and op.tarifaDe("Camión") == 150


def test_dialogos_qml_cargan(con, svc, usuarios, reloj):
    """Compila los diálogos y carga RegistroView con Qt Quick real. Se omite sin entorno gráfico."""
    pytest.importorskip("PySide6.QtQuick", exc_type=ImportError)
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlComponent, QQmlEngine
    from PySide6.QtQuickControls2 import QQuickStyle
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication([])
    op, sesion, mapa = armar(con, svc, reloj)
    engine = QQmlEngine()
    avisos = []
    engine.warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
    ctx = engine.rootContext()
    ctx.setContextProperty("session", sesion)
    ctx.setContextProperty("mapa", mapa)
    ctx.setContextProperty("operacion", op)
    for nombre in ("EntradaDialog", "SalidaDialog", "ReciboDialog", "EditarDialog", "ConfirmDialog", "RegistroView"):
        comp = QQmlComponent(engine, QUrl.fromLocalFile(os.path.abspath(os.path.join(QML_DIR, nombre + ".qml"))))
        obj = comp.create()
        app.processEvents()
        assert obj is not None, comp.errorString()
    assert avisos == []
