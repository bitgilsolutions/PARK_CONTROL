"""Fase 1 en los view-models: secciones, perfil, anulación, papelera, exportación, dashboard y empresa."""
import os
import zipfile
from datetime import datetime, timedelta

import pytest

from parkcontrol_app.ui.viewmodels.admin import AdminVM
from parkcontrol_app.ui.viewmodels.mapa import MapaVM
from parkcontrol_app.ui.viewmodels.operacion import OperacionVM
from parkcontrol_app.ui.viewmodels.prefs import PALETAS
from parkcontrol_app.ui.viewmodels.session import SessionVM

T0 = datetime(2026, 12, 14, 19, 0)
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40


class Reloj:
    ahora = T0

    def __call__(self):
        return self.ahora


def armar(con, svc, usuario):
    reloj = Reloj()
    sesion = SessionVM(con)
    sesion.login(usuario, "secreto1")
    mapa = MapaVM(svc, reloj=reloj, auto=False)
    return (OperacionVM(svc, sesion, mapa, reloj=reloj), AdminVM(con, svc, sesion, mapa, reloj=reloj), sesion, mapa)


@pytest.fixture
def admin_(con, svc, usuarios):
    return armar(con, svc, "admin1")


@pytest.fixture
def cajero_(con, svc, usuarios):
    return armar(con, svc, "caja1")


# ---------- secciones y perfil ----------
def test_todos_entran_a_configuracion_y_solo_el_admin_a_administracion(con, usuarios):
    def titulo(usuario):
        s = SessionVM(con)
        s.login(usuario, "secreto1")
        return [x["title"] for x in s.sections if x["key"] == "admin"]
    assert titulo("admin1") == ["Administración"]
    assert titulo("caja1") == ["Configuración"] and titulo("super1") == ["Configuración"]


def test_solo_admin_y_supervisor_ven_el_dashboard(con, usuarios):
    flags = {}
    for u in ("admin1", "super1", "caja1"):
        s = SessionVM(con)
        s.login(u, "secreto1")
        flags[u] = s.canDashboard
    assert flags == {"admin1": True, "super1": True, "caja1": False}


def test_iniciales_y_foto_de_perfil(con, usuarios, tmp_path):
    s = SessionVM(con)
    s.login("admin1", "secreto1")
    assert s.userInitials == "A" and s.userPhoto == ""
    origen = tmp_path / "yo.png"
    origen.write_bytes(PNG)
    assert s.elegirFoto(str(origen)) == "" and s.userPhoto.startswith("file:")
    assert s.elegirFoto(str(tmp_path / "x.exe")) != ""
    assert s.quitarFoto() == "" and s.userPhoto == ""


def test_cambiar_mi_clave_valida_la_actual_y_la_politica(con, usuarios):
    s = SessionVM(con)
    s.login("caja1", "secreto1")
    assert "actual" in s.cambiarMiClave("mala", "Nueva-clave-2026", "Nueva-clave-2026")
    assert "no coinciden" in s.cambiarMiClave("secreto1", "Nueva-clave-2026", "otra")
    assert "distinta" in s.cambiarMiClave("secreto1", "secreto1", "secreto1")
    assert s.cambiarMiClave("secreto1", "abc", "abc") != ""
    assert s.cambiarMiClave("secreto1", "Nueva-clave-2026", "Nueva-clave-2026") == ""
    s2 = SessionVM(con)
    s2.login("caja1", "Nueva-clave-2026")
    assert s2.loggedIn


def test_hay_doce_paletas():
    assert len(PALETAS) == 12 and len(set(PALETAS)) == 12


# ---------- anular, buscar, papelera ----------
def test_anular_desde_el_vm_libera_el_espacio_y_refresca_el_mapa(con, cajero_):
    op, _, _, mapa = cajero_
    assert op.entradaRapida("A1", "Carro", 0) == ""
    eid = con.execute("SELECT id FROM estadias").fetchone()[0]
    assert mapa.ocupados == 1
    assert "motivo" in op.anular(eid, "")
    assert op.anular(eid, "Placa mal digitada") == "" and mapa.ocupados == 0
    fila = [f for f in op.buscar("A1", "", "") if f["id"] == eid][0]
    assert fila["estado"] == "anulado" and fila["motivo"] == "Placa mal digitada"


def test_buscar_con_rango_y_basurero_en_el_vm(con, admin_):
    op, _, _, _ = admin_
    op.entradaRapida("A1", "Carro", 0)
    eid = con.execute("SELECT id FROM estadias").fetchone()[0]
    assert len(op.buscar("", "2026-12-14", "2026-12-14")) == 1 and op.buscar("", "2026-12-15", "2026-12-20") == []
    assert op.buscar("", "no-es-fecha", "") == []
    assert op.eliminar(eid) == "" and op.buscar("", "", "") == []
    assert [f["placa"] for f in op.basurero()] == ["A1"]
    assert op.restaurar(eid) == "" and len(op.buscar("", "", "")) == 1


def test_cajero_no_ve_ni_restaura_el_basurero(con, cajero_, admin_):
    admin_[0].entradaRapida("A1", "Carro", 0)
    eid = con.execute("SELECT id FROM estadias").fetchone()[0]
    admin_[0].eliminar(eid)
    op = cajero_[0]
    assert op.basurero() == [] and "permiso" in op.restaurar(eid)


# ---------- cobrar con comprobante ----------
def test_cobro_con_rnc_desde_el_vm(con, svc, usuarios):
    op, _, _, _ = armar(con, svc, "caja1")
    op.entradaRapida("A1", "Carro", 0)
    eid = con.execute("SELECT id FROM estadias").fetchone()[0]
    r = op.confirmarSalida(eid, {"tipo": "rnc", "rnc": "12", "razon": "X"})
    assert r["ok"] is False and "RNC" in r["error"]
    r = op.confirmarSalida(eid, {"tipo": "rnc", "rnc": "130123456", "razon": "Gil SRL"})
    assert r["ok"] and "130123456" in r["texto"]


# ---------- exportar ----------
def test_exportar_registros_a_pdf_y_excel(con, tmp_path, admin_):
    op, _, _, _ = admin_
    op.entradaRapida("A1", "Carro", 0)
    pdf, xlsx = str(tmp_path / "reg"), str(tmp_path / "reg.xlsx")
    assert op.exportarRegistros("", "", "", "pdf", pdf) == ""
    assert open(pdf + ".pdf", "rb").read().startswith(b"%PDF")
    assert op.exportarRegistros("", "", "", "excel", xlsx) == ""
    assert "A1" in zipfile.ZipFile(xlsx).read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert op.exportarRegistros("", "", "", "doc", pdf) != ""
    assert op.exportarRegistros("", "", "", "pdf", str(tmp_path / "no" / "x.pdf")) != ""


def test_cajero_no_exporta_registros(tmp_path, cajero_):
    assert "permiso" in cajero_[0].exportarRegistros("", "", "", "pdf", str(tmp_path / "x.pdf"))


def test_reporte_por_rango_y_exportacion_en_tres_formatos(con, svc, usuarios, tmp_path):
    op, adm, _, _ = armar(con, svc, "admin1")
    c = usuarios["cajero"]
    for dia in (10, 12):
        ini = datetime(2026, 12, dia, 9, 0)
        eid = svc.entrada(c, {"placa": f"D{dia}", "tipo": "Carro"}, ahora=ini)
        svc.salida(c, eid, ahora=ini + timedelta(hours=1))
    r = adm.reporteRango("2026-12-10", "2026-12-14")
    assert (r["salidas"], r["ingresos"], r["desde"], r["hasta"]) == (2, 100, "2026-12-10", "2026-12-14")
    assert "formato" in adm.reporteRango("2026-12-10", "ayer")["error"]
    for fmt, ext in (("pdf", ".pdf"), ("excel", ".xlsx"), ("csv", ".csv")):
        assert adm.exportarReporte("2026-12-10", "2026-12-14", fmt, str(tmp_path / "rep")) == ""
        assert os.path.getsize(str(tmp_path / ("rep" + ext))) > 0


def test_cajero_no_ve_reportes_ni_dashboard(cajero_):
    adm = cajero_[1]
    assert "error" in adm.reporteRango("2026-12-10", "2026-12-14") and "error" in adm.dashboard()
    assert "permiso" in adm.exportarReporte("2026-12-10", "2026-12-14", "pdf", "x.pdf")


def test_dashboard_da_textos_y_barras(con, svc, usuarios):
    _, adm, _, _ = armar(con, svc, "admin1")
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0 - timedelta(hours=3))
    svc.salida(c, eid, ahora=T0 - timedelta(hours=2))
    d = adm.dashboard()
    assert d["hoyIngresosTexto"] == "RD$50" and d["ocupados"] == 0 and d["capacidad"] == 40
    assert len(d["dias"]) == 7 and d["dias"][-1]["fraccion"] == 1.0 and d["dias"][0]["fraccion"] == 0.0
    assert len(d["meses"]) == 12 and d["meses"][-1]["ingresosTexto"] == "RD$50"
    assert d["tipos"][0]["tipo"] == "Carro"


# ---------- empresa y capacidad de motores ----------
def test_empresa_la_ve_cualquiera_y_la_cambia_el_admin(con, svc, usuarios, tmp_path):
    _, adm, _, _ = armar(con, svc, "admin1")
    assert adm.guardarEmpresa({"nombre": "Inversiones Gil", "rnc": "130123456"}) == ""
    assert adm.empresa()["nombre"] == "Inversiones Gil" and adm.empresa()["logoUrl"] == ""
    origen = tmp_path / "logo.png"
    origen.write_bytes(PNG)
    assert adm.elegirLogo(str(origen)) == "" and adm.empresa()["logoUrl"].startswith("file:")
    assert adm.quitarLogo() == "" and adm.empresa()["logoUrl"] == ""
    _, caj, _, _ = armar(con, svc, "caja1")
    assert caj.empresa()["nombre"] == "Inversiones Gil"
    assert "permiso" in caj.guardarEmpresa({"nombre": "Hack"})


def test_capacidad_de_motores_desde_admin(con, svc, usuarios):
    _, adm, _, mapa = armar(con, svc, "admin1")
    assert adm.capacidadMotores() == 20 and adm.guardarCapacidadMotores(8) == ""
    assert adm.capacidadMotores() == 8 and mapa.motorCapacidad == 8
    assert adm.guardarCapacidadMotores("abc") != "" and adm.guardarCapacidadMotores(500) != ""


def test_el_mapa_cuenta_motores_aparte(con, svc, usuarios):
    op, _, _, mapa = armar(con, svc, "caja1")
    op.entradaRapida("M1", "Motocicleta", 0)
    op.entradaRapida("A1", "Carro", 0)
    assert (mapa.ocupados, mapa.libres, mapa.motorOcupados, mapa.motorLibres, mapa.motorCapacidad) == (1, 39, 1, 19, 20)


def test_prefs_avisa_cuando_cambia_la_posicion_del_menu(con):
    from parkcontrol_app.ui.viewmodels.prefs import PrefsVM
    p = PrefsVM(con)
    vistos = []
    p.menuCambiado.connect(vistos.append)
    p.guardar("menu", "abajo")
    p.guardar("paleta", "rubi")
    p.restablecer()
    assert vistos == ["abajo", "izquierda"]


def test_areas_por_rol_describe_que_ve_cada_rol(con, admin_):
    _, vm, _, _ = admin_
    filas = {f["rol"]: f for f in vm.areasPorRol()}
    assert set(filas) == {"admin", "cajero", "supervisor"}
    assert "Administración" in filas["admin"]["areas"] and "Dashboard" in filas["admin"]["areas"]
    assert "Caja" in filas["cajero"]["areas"] and "Reportes" not in filas["cajero"]["areas"]
    assert "Configuración" in filas["cajero"]["areas"] and "Administración" not in filas["cajero"]["areas"]
    assert "Dashboard" in filas["supervisor"]["areas"] and "Caja" not in filas["supervisor"]["areas"]
    assert filas["cajero"]["rolTexto"] == "Cajero"
