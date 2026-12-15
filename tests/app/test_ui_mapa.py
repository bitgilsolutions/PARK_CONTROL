import os
from datetime import datetime, timedelta

import pytest

from parkcontrol_app.ui.viewmodels.mapa import MapaModel, MapaVM

T0 = datetime(2026, 12, 14, 19, 0)
QML_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "parkcontrol_app", "ui", "qml")


class Reloj:
    def __init__(self, ahora):
        self.ahora = ahora

    def __call__(self):
        return self.ahora


def valor(modelo, fila, rol):
    ids = {nombre.decode(): rid for rid, nombre in modelo.roleNames().items()}
    return modelo.data(modelo.index(fila, 0), ids[rol])


@pytest.fixture
def reloj():
    return Reloj(T0)


@pytest.fixture
def vm(svc, reloj):
    return MapaVM(svc, reloj=reloj, auto=False)


def test_modelo_expone_libres_y_ocupados(svc, usuarios, vm, reloj):
    svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    reloj.ahora = T0 + timedelta(minutes=10)
    vm.refresh()
    m = vm.model
    assert m.rowCount() == 60  # 40 espacios de vehículos + 20 de motores
    assert valor(m, 0, "ocupado") is True and valor(m, 0, "placa") == "A1" and valor(m, 0, "tipo") == "Carro"
    assert valor(m, 1, "ocupado") is False and valor(m, 1, "placa") == "" and valor(m, 1, "estado") == "libre"
    assert valor(m, 1, "tiempoTexto") == "" and valor(m, 1, "totalTexto") == ""
    assert (vm.libres, vm.ocupados, vm.capacidad) == (39, 1, 40)


def test_refresh_actualiza_fila_tras_entrada_sin_reiniciar_el_modelo(svc, usuarios, vm):
    eventos, resets = [], []
    vm.model.dataChanged.connect(lambda a, b, roles: eventos.append(a.row()))
    vm.model.modelReset.connect(lambda: resets.append(1))
    svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Camión"}, espacio=3, ahora=T0)
    vm.refresh()
    assert eventos == [2] and resets == []
    assert valor(vm.model, 2, "placa") == "A1"


def test_tick_avanza_tiempo_y_total(svc, usuarios, vm, reloj):
    svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    reloj.ahora = T0 + timedelta(seconds=30)
    vm.tick()
    assert valor(vm.model, 0, "tiempoTexto") == "0:00:30" and valor(vm.model, 0, "total") == 50
    reloj.ahora = T0 + timedelta(minutes=61, seconds=5)
    vm.tick()
    assert valor(vm.model, 0, "tiempoTexto") == "1:01:05"
    assert valor(vm.model, 0, "minutos") == 61 and valor(vm.model, 0, "total") == 100
    assert valor(vm.model, 0, "totalTexto") == "RD$100"


def test_tiempo_con_dias(svc, usuarios, vm, reloj):
    svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    reloj.ahora = T0 + timedelta(days=1, hours=3, minutes=5, seconds=9)
    vm.tick()
    assert valor(vm.model, 0, "tiempoTexto") == "1d 03:05:09"


def test_estado_cambia_a_largo_y_excedido(svc, usuarios, vm, reloj):
    svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    for horas, esperado in ((1, "normal"), (4, "largo"), (12, "excedido")):
        reloj.ahora = T0 + timedelta(hours=horas)
        vm.tick()
        assert valor(vm.model, 0, "estado") == esperado


def test_zonas_agrupan_espacios(con, vm):
    assert vm.zonas == ["General", "Motores"]
    con.execute("INSERT INTO zonas(id, parqueo_id, nombre) VALUES(9, 1, 'VIP')")
    con.execute("UPDATE espacios SET zona_id=9 WHERE numero<=5")
    con.commit()
    vm.refresh()
    assert vm.zonas == ["VIP", "General", "Motores"]
    assert valor(vm.model, 0, "zona") == "VIP" and valor(vm.model, 5, "zona") == "General"


def test_resumen_del_dia_libres_cobrado_y_salidas(svc, usuarios, vm, reloj):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.entrada(c, {"placa": "B2", "tipo": "Carro"}, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=30))
    reloj.ahora = T0 + timedelta(minutes=31)
    vm.refresh()
    assert (vm.ocupados, vm.libres, vm.salidasHoy, vm.cobradoHoy) == (1, 39, 1, 50)
    assert vm.cobradoHoyTexto == "RD$50"


def test_cambio_de_capacidad_reinicia_el_modelo(svc, usuarios, vm):
    resets = []
    vm.model.modelReset.connect(lambda: resets.append(1))
    svc.set_capacidad(usuarios["admin"], 10)
    vm.refresh()
    assert vm.model.rowCount() == 30 and vm.capacidad == 10 and resets == [1]  # 10 + 20 motores


def test_modelo_vacio_por_defecto():
    assert MapaModel().rowCount() == 0


def test_mapa_qml_carga_con_40_espacios(svc, usuarios, vm):
    """Carga MapaView.qml con Qt Quick real. Se omite donde no hay entorno gráfico."""
    pytest.importorskip("PySide6.QtQuick", exc_type=ImportError)
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlComponent, QQmlEngine
    from PySide6.QtQuickControls2 import QQuickStyle
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication.instance() or QGuiApplication([])
    svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    vm.refresh()
    engine = QQmlEngine()
    avisos = []
    engine.warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
    engine.rootContext().setContextProperty("mapa", vm)
    comp = QQmlComponent(engine, QUrl.fromLocalFile(os.path.abspath(os.path.join(QML_DIR, "MapaView.qml"))))
    obj = comp.create()
    app.processEvents()
    assert obj is not None, comp.errorString()
    assert avisos == []
