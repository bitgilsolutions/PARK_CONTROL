"""Fase 1: motores, anulación, borrado lógico, rangos de fecha y comprobante al cobrar."""
from datetime import datetime, timedelta

import pytest

from parkcontrol_app.db.migraciones import MOTOR_BASE, MOTORES_POR_DEFECTO
from parkcontrol_app.services.reportes import filas_rango, reporte_dia, reporte_rango

T0 = datetime(2026, 12, 14, 19, 0)


def espacio_de(con, eid):
    return con.execute("SELECT e.numero FROM estadias s JOIN espacios e ON e.id=s.espacio_id WHERE s.id=?",
                       (eid,)).fetchone()[0]


# ---------- esquema v6 ----------
def test_esquema_v6_crea_20_espacios_de_motores_separados(con):
    assert con.execute("PRAGMA user_version").fetchone()[0] >= 6
    motores = [r[0] for r in con.execute("SELECT numero FROM espacios WHERE tipo_espacio='motor' ORDER BY numero")]
    assert motores == list(range(MOTOR_BASE + 1, MOTOR_BASE + MOTORES_POR_DEFECTO + 1))
    assert con.execute("SELECT COUNT(*) FROM espacios WHERE tipo_espacio='vehiculo'").fetchone()[0] == 40


def test_la_capacidad_de_vehiculos_no_cuenta_los_motores(svc, usuarios):
    assert svc.capacidad() == 40
    svc.set_capacidad(usuarios["admin"], 10)
    assert svc.capacidad() == 10 and svc.capacidad_motores() == 20


# ---------- motores ----------
def test_la_motocicleta_va_a_un_espacio_de_motor_y_el_carro_nunca(con, svc, usuarios):
    c = usuarios["cajero"]
    m = svc.entrada(c, {"placa": "M1", "tipo": "Motocicleta"}, ahora=T0)
    k = svc.entrada(c, {"placa": "K1", "tipo": "Carro"}, ahora=T0)
    assert espacio_de(con, m) == MOTOR_BASE + 1 and espacio_de(con, k) == 1


def test_un_carro_no_puede_pedir_un_espacio_de_motor(svc, usuarios):
    with pytest.raises(ValueError, match="motocicletas"):
        svc.entrada(usuarios["cajero"], {"placa": "K1", "tipo": "Carro"}, espacio=MOTOR_BASE + 3, ahora=T0)


def test_motocicleta_usa_espacio_de_carro_si_los_motores_estan_llenos(con, svc, usuarios):
    c = usuarios["cajero"]
    for i in range(MOTORES_POR_DEFECTO):
        svc.entrada(c, {"placa": f"M{i}", "tipo": "Motocicleta"}, ahora=T0)
    extra = svc.entrada(c, {"placa": "EXTRA", "tipo": "Motocicleta"}, ahora=T0)
    assert espacio_de(con, extra) == 1


def test_el_mapa_lista_vehiculos_y_despues_motores(svc, usuarios):
    clases = [v.clase for v in svc.mapa(T0)]
    assert clases == ["vehiculo"] * 40 + ["motor"] * 20


# ---------- anular ----------
def test_anular_libera_el_espacio_y_guarda_el_motivo(con, svc, usuarios):
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.anular(usuarios["cajero"], eid, "  Placa mal escrita ", ahora=T0 + timedelta(minutes=2))
    f = con.execute("SELECT * FROM estadias WHERE id=?", (eid,)).fetchone()
    assert (f["anulada"], f["anulada_motivo"], f["total"]) == (1, "Placa mal escrita", 0)
    assert next(v for v in svc.mapa(T0) if v.numero == 1).estado == "libre"
    assert con.execute("SELECT detalle FROM auditoria WHERE accion='anular'").fetchone()[0].endswith("Placa mal escrita")


def test_anular_exige_motivo_y_permiso(svc, usuarios):
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(ValueError, match="motivo"):
        svc.anular(usuarios["cajero"], eid, "  ", ahora=T0)
    with pytest.raises(ValueError, match="motivo"):
        svc.anular(usuarios["cajero"], eid, "x", ahora=T0)
    with pytest.raises(PermissionError):
        svc.anular(usuarios["supervisor"], eid, "error de digitación", ahora=T0)


def test_no_se_anula_lo_que_ya_salio_ni_dos_veces(svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=30))
    with pytest.raises(ValueError, match="ya salió"):
        svc.anular(c, eid, "me equivoqué", ahora=T0)
    e2 = svc.entrada(c, {"placa": "B2", "tipo": "Carro"}, ahora=T0)
    svc.anular(c, e2, "me equivoqué", ahora=T0)
    with pytest.raises(ValueError):
        svc.anular(c, e2, "otra vez", ahora=T0)


def test_la_placa_anulada_puede_volver_a_entrar(svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.anular(c, eid, "tipo equivocado", ahora=T0)
    assert svc.entrada(c, {"placa": "A1", "tipo": "Jeepeta"}, ahora=T0)


# ---------- borrado lógico y basurero ----------
def test_eliminar_es_logico_y_restaurar_lo_devuelve(con, svc, usuarios):
    a = usuarios["admin"]
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.eliminar(a, eid, ahora=T0)
    assert con.execute("SELECT COUNT(*) FROM estadias").fetchone()[0] == 1
    assert svc.buscar() == [] and [r["placa"] for r in svc.basurero(a)] == ["A1"]
    assert next(v for v in svc.mapa(T0) if v.numero == 1).estado == "libre"
    svc.restaurar(a, eid)
    assert [r["placa"] for r in svc.buscar()] == ["A1"] and svc.basurero(a) == []


def test_no_se_elimina_dos_veces_ni_se_restaura_lo_que_no_esta_en_el_basurero(svc, usuarios):
    a = usuarios["admin"]
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(ValueError, match="no está en el basurero"):
        svc.restaurar(a, eid)
    svc.eliminar(a, eid, ahora=T0)
    with pytest.raises(ValueError, match="basurero"):
        svc.eliminar(a, eid, ahora=T0)


def test_restaurar_falla_si_el_espacio_o_la_placa_ya_estan_ocupados(svc, usuarios):
    a, c = usuarios["admin"], usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.eliminar(a, eid, ahora=T0)
    svc.entrada(c, {"placa": "B2", "tipo": "Carro"}, espacio=1, ahora=T0)
    with pytest.raises(ValueError, match="espacio"):
        svc.restaurar(a, eid)
    e2 = svc.entrada(c, {"placa": "C3", "tipo": "Carro"}, ahora=T0)
    svc.eliminar(a, e2, ahora=T0)
    svc.entrada(c, {"placa": "C3", "tipo": "Carro"}, espacio=9, ahora=T0)
    with pytest.raises(ValueError, match="ya está dentro"):
        svc.restaurar(a, e2)


def test_solo_el_admin_ve_y_restaura_el_basurero(svc, usuarios):
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.eliminar(usuarios["admin"], eid, ahora=T0)
    with pytest.raises(PermissionError):
        svc.restaurar(usuarios["cajero"], eid)
    with pytest.raises(PermissionError):
        svc.basurero(usuarios["cajero"])


# ---------- buscar con rango ----------
def test_buscar_por_rango_de_fechas_de_entrada(svc, usuarios):
    c = usuarios["cajero"]
    for i, dia in enumerate((10, 12, 14)):
        svc.entrada(c, {"placa": f"P{i}", "tipo": "Carro"}, ahora=datetime(2026, 12, dia, 9, 0))
    assert [r["placa"] for r in svc.buscar("", "2026-12-11", "2026-12-14")] == ["P2", "P1"]
    assert [r["placa"] for r in svc.buscar("", "2026-12-12", "")] == ["P2", "P1"]
    assert [r["placa"] for r in svc.buscar("", "", "2026-12-10")] == ["P0"]
    assert [r["placa"] for r in svc.buscar("p1", "2026-12-01", "2026-12-31")] == ["P1"]


def test_buscar_con_rango_al_reves_lo_reordena(svc, usuarios):
    svc.entrada(usuarios["cajero"], {"placa": "P0", "tipo": "Carro"}, ahora=datetime(2026, 12, 12, 9, 0))
    assert len(svc.buscar("", "2026-12-14", "2026-12-10")) == 1


# ---------- comprobante ----------
def test_cobrar_como_consumidor_final_por_defecto(con, svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    r = svc.salida(c, eid, ahora=T0 + timedelta(minutes=30))
    f = con.execute("SELECT fact_tipo, fact_rnc FROM estadias WHERE id=?", (eid,)).fetchone()
    assert (f[0], f[1]) == ("consumidor_final", "") and "Consumidor final" in r.texto


def test_cobrar_con_rnc_guarda_y_muestra_el_rnc(con, svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    r = svc.salida(c, eid, ahora=T0 + timedelta(minutes=30),
                   comprobante={"tipo": "rnc", "rnc": "1-30-12345-6", "razon": "Ferretería Gil SRL"})
    f = con.execute("SELECT fact_tipo, fact_rnc, fact_razon FROM estadias WHERE id=?", (eid,)).fetchone()
    assert tuple(f) == ("rnc", "130123456", "Ferretería Gil SRL")
    assert "130123456" in r.texto and "Ferretería Gil SRL" in r.texto


@pytest.mark.parametrize("rnc,razon", [("", "X SRL"), ("12345", "X SRL"), ("abcdefghi", "X SRL"), ("130123456", "")])
def test_cobrar_con_rnc_invalido_no_cierra_la_estadia(con, svc, usuarios, rnc, razon):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(ValueError):
        svc.salida(c, eid, ahora=T0, comprobante={"tipo": "rnc", "rnc": rnc, "razon": razon})
    assert con.execute("SELECT salida FROM estadias WHERE id=?", (eid,)).fetchone()[0] is None


# ---------- reportes por rango ----------
def _cobrar(svc, c, placa, dia, minutos=60):
    ini = datetime(2026, 12, dia, 10, 0)
    eid = svc.entrada(c, {"placa": placa, "tipo": "Carro"}, ahora=ini)
    svc.salida(c, eid, ahora=ini + timedelta(minutes=minutos))
    return eid


def test_reporte_rango_suma_dias_y_excluye_anuladas_y_eliminadas(con, svc, usuarios):
    c, a = usuarios["cajero"], usuarios["admin"]
    _cobrar(svc, c, "A1", 10)
    e2 = _cobrar(svc, c, "A2", 11)
    _cobrar(svc, c, "A3", 12)
    svc.eliminar(a, e2, ahora=T0)
    anul = svc.entrada(c, {"placa": "ERR", "tipo": "Carro"}, ahora=datetime(2026, 12, 11, 8, 0))
    svc.anular(c, anul, "equivocación", ahora=datetime(2026, 12, 11, 8, 1))
    r = reporte_rango(con, "2026-12-10", "2026-12-12")
    assert (r["salidas"], r["ingresos"], r["entradas"], r["anuladas"]) == (2, 100, 2, 1)
    assert reporte_dia(con, "2026-12-10")["ingresos"] == 50
    assert [f["placa"] for f in filas_rango(con, "2026-12-10", "2026-12-12")] == ["A1", "A3"]


def test_reporte_rango_al_reves_se_ordena(con, svc, usuarios):
    _cobrar(svc, usuarios["cajero"], "A1", 10)
    assert reporte_rango(con, "2026-12-12", "2026-12-10")["salidas"] == 1
