import csv
from datetime import datetime, timedelta

import pytest

from parkcontrol_app.services.caja import CajaService
from parkcontrol_app.services.reportes import exportar_csv, reporte_dia

T0 = datetime(2026, 12, 14, 19, 0)


@pytest.fixture
def caja(con):
    return CajaService(con)


def test_abrir_turno_unico_por_cajero(caja, nuevo_cajero):
    c2 = nuevo_cajero("caja2")
    assert caja.turno_abierto(c2) is None
    tid = caja.abrir_turno(c2, 100)
    assert caja.turno_abierto(c2) == tid
    with pytest.raises(ValueError, match="Ya tienes un turno abierto"):
        caja.abrir_turno(c2)


def test_fondo_invalido_rechazado(caja, nuevo_cajero):
    c2 = nuevo_cajero("caja2")
    for malo in (-5, "x", float("nan")):
        with pytest.raises(ValueError, match="fondo"):
            caja.abrir_turno(c2, malo)


def test_supervisor_no_abre_turno(caja, usuarios):
    with pytest.raises(PermissionError):
        caja.abrir_turno(usuarios["supervisor"])


def test_salida_sin_turno_abierto_rechazada_para_cajero(con, svc, nuevo_cajero):
    c2 = nuevo_cajero("caja2")
    eid = svc.entrada(c2, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(ValueError, match="Abre tu turno"):
        svc.salida(c2, eid, ahora=T0 + timedelta(minutes=30))
    assert con.execute("SELECT salida FROM estadias WHERE id=?", (eid,)).fetchone()[0] is None


def test_admin_cobra_sin_turno(con, svc, usuarios):
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.salida(usuarios["admin"], eid, ahora=T0 + timedelta(minutes=30))
    fila = con.execute("SELECT turno_id, cajero_id FROM estadias WHERE id=?", (eid,)).fetchone()
    assert fila["turno_id"] is None and fila["cajero_id"] == usuarios["admin"].id


def test_salida_se_liga_al_turno_y_suma_en_resumen(svc, caja, usuarios):
    c = usuarios["cajero"]
    a = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    b = svc.entrada(c, {"placa": "B2", "tipo": "Camión"}, ahora=T0)
    svc.salida(c, a, ahora=T0 + timedelta(minutes=61))
    svc.salida(c, b, ahora=T0 + timedelta(minutes=30))
    r = caja.resumen(caja.turno_abierto(c))
    assert r == {"salidas": 2, "total": 250, "por_tipo": {"Carro": 100, "Camión": 150}}


def test_cierre_devuelve_resumen_y_exige_turno_nuevo(svc, caja, usuarios):
    c = usuarios["cajero"]
    tid = caja.turno_abierto(c)
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=10))
    r = caja.cerrar_turno(c, tid)
    assert r["salidas"] == 1 and r["total"] == 50 and caja.turno_abierto(c) is None
    e2 = svc.entrada(c, {"placa": "B2", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(ValueError, match="Abre tu turno"):
        svc.salida(c, e2, ahora=T0 + timedelta(minutes=10))
    assert caja.abrir_turno(c) != tid


def test_cierre_doble_rechazado(caja, usuarios):
    c = usuarios["cajero"]
    tid = caja.turno_abierto(c)
    caja.cerrar_turno(c, tid)
    with pytest.raises(ValueError, match="ya está cerrado"):
        caja.cerrar_turno(c, tid)


def test_cajero_no_cierra_turno_ajeno(caja, usuarios, nuevo_cajero):
    c2 = nuevo_cajero("caja2")
    tid = caja.turno_abierto(usuarios["cajero"])
    with pytest.raises(PermissionError):
        caja.cerrar_turno(c2, tid)
    assert caja.cerrar_turno(usuarios["admin"], tid)["salidas"] == 0  # el admin sí puede


def test_reporte_dia_cuenta_entradas_salidas_e_ingresos(svc, usuarios):
    c = usuarios["cajero"]
    a = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    b = svc.entrada(c, {"placa": "B2", "tipo": "Camión"}, ahora=T0)
    svc.entrada(c, {"placa": "C3", "tipo": "Carro"}, ahora=T0)
    svc.salida(c, a, ahora=T0 + timedelta(minutes=60))
    svc.salida(c, b, ahora=T0 + timedelta(minutes=30))
    r = reporte_dia(svc.con, "2026-12-14")
    assert r == {"entradas": 3, "salidas": 2, "ingresos": 200, "promedio_min": 45,
                 "por_tipo": {"Carro": 50, "Camión": 150}}


def test_reporte_dia_vacio_devuelve_ceros(con):
    assert reporte_dia(con, "2026-01-01") == {"entradas": 0, "salidas": 0, "ingresos": 0,
                                              "promedio_min": 0, "por_tipo": {}}


def test_reporte_separa_entrada_y_salida_en_dias_distintos(svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=datetime(2026, 12, 13, 23, 30))
    svc.salida(c, eid, ahora=datetime(2026, 12, 14, 0, 10))
    assert reporte_dia(svc.con, "2026-12-13")["entradas"] == 1
    assert reporte_dia(svc.con, "2026-12-13")["ingresos"] == 0
    r14 = reporte_dia(svc.con, "2026-12-14")
    assert r14["entradas"] == 0 and r14["salidas"] == 1 and r14["ingresos"] == 50 and r14["promedio_min"] == 40


def test_exportar_csv_con_bom_y_encabezados(tmp_path):
    ruta = str(tmp_path / "dia.csv")
    exportar_csv([{"placa": "A1", "nombre": 'Ana, "la" Pérez', "total": 50}], ruta)
    crudo = open(ruta, "rb").read()
    assert crudo.startswith(b"\xef\xbb\xbf")
    filas = list(csv.DictReader(open(ruta, encoding="utf-8-sig", newline="")))
    assert filas == [{"placa": "A1", "nombre": 'Ana, "la" Pérez', "total": "50"}]


def test_exportar_csv_vacio_crea_archivo(tmp_path):
    ruta = str(tmp_path / "vacio.csv")
    exportar_csv([], ruta)
    assert open(ruta, "rb").read() == b"\xef\xbb\xbf"


def test_fondo_acepta_formato_de_dinero_escrito_a_mano(con, usuarios):
    from parkcontrol_app.services.caja import CajaService
    from parkcontrol_app.services.auth import Auth
    c = CajaService(con)
    u = Auth(con).login("caja1", "secreto1")
    c.cerrar_turno(u, c.turno_abierto(u)) if c.turno_abierto(u) else None
    for escrito, esperado in (("1,500", 1500.0), (" RD$ 250.50 ", 250.5), ("500", 500.0)):
        tid = c.abrir_turno(u, escrito)
        assert con.execute("SELECT fondo FROM turnos_caja WHERE id=?", (tid,)).fetchone()[0] == esperado
        c.cerrar_turno(u, tid)
    import pytest
    with pytest.raises(ValueError, match="número"):
        c.abrir_turno(u, "mucho")
