from datetime import datetime, timedelta

import pytest

from parkcontrol_app.services import auditoria
from parkcontrol_app.services.parqueo import ParqueoService

T0 = datetime(2026, 12, 14, 19, 0)


def espacio_de(con, estadia_id):
    return con.execute("SELECT e.numero FROM estadias s JOIN espacios e ON e.id=s.espacio_id WHERE s.id=?",
                       (estadia_id,)).fetchone()[0]


def test_entrada_pone_hora_automatica(con, svc, usuarios):
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    fila = con.execute("SELECT * FROM estadias WHERE id=?", (eid,)).fetchone()
    assert fila["entrada"] == "2026-12-14 19:00" and fila["salida"] is None and fila["placa"] == "A1"
    assert espacio_de(con, eid) == 1


def test_entrada_asigna_primer_espacio_libre_o_el_pedido(con, svc, usuarios):
    c = usuarios["cajero"]
    a = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    b = svc.entrada(c, {"placa": "B2", "tipo": "Carro"}, espacio=7, ahora=T0)
    d = svc.entrada(c, {"placa": "C3", "tipo": "Carro"}, ahora=T0)
    assert [espacio_de(con, x) for x in (a, b, d)] == [1, 7, 2]
    with pytest.raises(ValueError, match="no está disponible"):
        svc.entrada(c, {"placa": "D4", "tipo": "Carro"}, espacio=7, ahora=T0)


def test_placa_duplicada_activa_rechazada_ignorando_mayusculas_y_espacios(svc, usuarios):
    c = usuarios["cajero"]
    svc.entrada(c, {"placa": "ab 123", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(ValueError, match="ya está dentro"):
        svc.entrada(c, {"placa": " AB  123 ", "tipo": "Jeepeta"}, ahora=T0)


def test_misma_placa_permitida_tras_salir(svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=30))
    assert svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0 + timedelta(hours=1)) > eid


def test_datos_invalidos_devuelven_mensaje(svc, usuarios):
    c = usuarios["cajero"]
    with pytest.raises(ValueError, match="placa"):
        svc.entrada(c, {"placa": " ", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(ValueError, match="tipo"):
        svc.entrada(c, {"placa": "A1", "tipo": "Bici"}, ahora=T0)


def test_parqueo_lleno_no_cambia_nada(con, svc, usuarios):
    svc.set_capacidad(usuarios["admin"], 2)
    c = usuarios["cajero"]
    svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.entrada(c, {"placa": "B2", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(ValueError, match="Parqueo lleno"):
        svc.entrada(c, {"placa": "C3", "tipo": "Carro"}, ahora=T0)
    assert con.execute("SELECT COUNT(*) FROM estadias").fetchone()[0] == 2


def test_reducir_capacidad_bajo_espacio_ocupado_falla(svc, usuarios):
    svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, espacio=10, ahora=T0)
    with pytest.raises(ValueError, match="mayores que 5"):
        svc.set_capacidad(usuarios["admin"], 5)
    assert svc.capacidad() == 40


def test_capacidad_reduce_y_vuelve_a_crecer_sin_perder_historial(con, svc, usuarios):
    c, a = usuarios["cajero"], usuarios["admin"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, espacio=7, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=10))
    svc.set_capacidad(a, 5)
    assert svc.capacidad() == 5 and len([e for e in svc.mapa(T0) if e.clase == 'vehiculo']) == 5
    assert espacio_de(con, eid) == 7  # el historial conserva su espacio
    svc.set_capacidad(a, 8)
    assert svc.capacidad() == 8 and [e.numero for e in svc.mapa(T0) if e.clase == 'vehiculo'] == list(range(1, 9))


def test_capacidad_fuera_de_rango(svc, usuarios):
    for n in (0, 501, -3, "x", True):
        with pytest.raises(ValueError, match="entre 1 y 500"):
            svc.set_capacidad(usuarios["admin"], n)


def test_salida_calcula_total_y_recibo(con, svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro", "nombre": "Ana"}, ahora=T0)
    r = svc.salida(c, eid, ahora=T0 + timedelta(minutes=61))
    assert (r.total, r.minutos, r.horas) == (100, 61, 2) and "RD$100" in r.texto and "A1" in r.texto
    fila = con.execute("SELECT * FROM estadias WHERE id=?", (eid,)).fetchone()
    assert fila["salida"] == "2026-12-14 20:01" and fila["total"] == 100 and fila["cajero_id"] == c.id


def test_salida_doble_y_estadia_inexistente(svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=5))
    with pytest.raises(ValueError, match="ya salió"):
        svc.salida(c, eid, ahora=T0 + timedelta(minutes=6))
    with pytest.raises(ValueError, match="no existe"):
        svc.salida(c, 999, ahora=T0)


def test_salida_usa_politica_de_config(con, svc, usuarios):
    con.execute("INSERT INTO config VALUES(1,'tolerancia_min','10')")
    con.commit()
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    assert svc.salida(c, eid, ahora=T0 + timedelta(minutes=65)).total == 50


def test_cajero_no_puede_editar_eliminar_ni_configurar(svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(PermissionError):
        svc.editar(c, eid, {"placa": "Z9", "tipo": "Carro"})
    with pytest.raises(PermissionError):
        svc.eliminar(c, eid)
    with pytest.raises(PermissionError):
        svc.set_tarifas(c, {"Carro": 80})
    with pytest.raises(PermissionError):
        svc.set_capacidad(c, 10)


def test_supervisor_no_puede_operar(svc, usuarios):
    s = usuarios["supervisor"]
    with pytest.raises(PermissionError):
        svc.entrada(s, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    eid = svc.entrada(usuarios["cajero"], {"placa": "B2", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(PermissionError):
        svc.salida(s, eid, ahora=T0)


def test_mapa_muestra_ocupado_con_minutos_y_estado(svc, usuarios):
    svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    mapa = svc.mapa(T0 + timedelta(hours=5))
    primero, segundo = mapa[0], mapa[1]
    assert (primero.numero, primero.placa, primero.minutos, primero.total, primero.estado) == (1, "A1", 300, 250, "largo")
    assert primero.zona == "General" and primero.entrada == T0 and primero.estadia_id is not None
    assert (segundo.numero, segundo.placa, segundo.estado, segundo.estadia_id) == (2, "", "libre", None)
    assert len(mapa) == 60 and len([e for e in mapa if e.clase == 'vehiculo']) == 40


def test_tarifas_se_validan_y_se_usan(svc, usuarios):
    a, c = usuarios["admin"], usuarios["cajero"]
    for malo in ({"Carro": -1}, {"Carro": "abc"}, {"Bici": 10}, {"Carro": float("nan")}):
        with pytest.raises(ValueError):
            svc.set_tarifas(a, malo)
    svc.set_tarifas(a, {"Carro": 80})
    assert svc.tarifas()["Carro"] == 80 and svc.tarifas()["Camión"] == 150
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    assert svc.salida(c, eid, ahora=T0 + timedelta(minutes=30)).total == 80


def test_editar_rechaza_placa_de_otro_vehiculo_dentro(svc, usuarios):
    a, c = usuarios["admin"], usuarios["cajero"]
    e1 = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.entrada(c, {"placa": "B2", "tipo": "Carro"}, ahora=T0)
    with pytest.raises(ValueError, match="ya está dentro"):
        svc.editar(a, e1, {"placa": "b2", "tipo": "Carro"})
    svc.editar(a, e1, {"placa": "a1", "tipo": "Carro", "nombre": "Ana"})  # misma placa propia: permitido


def test_editar_recalcula_total_de_estadia_cerrada(con, svc, usuarios):
    a, c = usuarios["admin"], usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "B2", "tipo": "Carro"}, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=50))
    svc.editar(a, eid, {"placa": "B2", "tipo": "Camión", "nombre": "Luis"})
    fila = con.execute("SELECT * FROM estadias WHERE id=?", (eid,)).fetchone()
    assert fila["tipo"] == "Camión" and fila["nombre"] == "Luis" and fila["total"] == 150


def test_eliminar(con, svc, usuarios):
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.eliminar(usuarios["admin"], eid)
    assert con.execute("SELECT eliminada FROM estadias").fetchone()[0] == 1  # borrado lógico: la fila sigue
    assert svc.buscar() == []
    with pytest.raises(ValueError, match="basurero"):
        svc.eliminar(usuarios["admin"], eid)


def test_buscar_por_placa_nombre_y_cedula(svc, usuarios):
    c = usuarios["cajero"]
    svc.entrada(c, {"placa": "ABC123", "tipo": "Carro", "nombre": "Ana Pérez", "cedula": "00112345678"}, ahora=T0)
    svc.entrada(c, {"placa": "XYZ999", "tipo": "Carro", "nombre": "Luis"}, ahora=T0)
    assert [r["placa"] for r in svc.buscar("abc")] == ["ABC123"]
    assert [r["placa"] for r in svc.buscar("luis")] == ["XYZ999"]
    assert [r["placa"] for r in svc.buscar("001-1234567")] == ["ABC123"]
    assert len(svc.buscar("")) == 2 and svc.buscar("zzz") == []


def test_operaciones_quedan_en_auditoria(con, svc, usuarios):
    c = usuarios["cajero"]
    eid = svc.entrada(c, {"placa": "A1", "tipo": "Carro"}, ahora=T0)
    svc.salida(c, eid, ahora=T0 + timedelta(minutes=5))
    acciones = [f["accion"] for f in auditoria.listar(con)]
    assert acciones[:2] == ["salida", "entrada"]
    assert auditoria.listar(con)[0]["usuario_id"] == c.id


def test_previsualizar_salida_no_cierra_y_coincide_con_el_cobro(con, svc, usuarios):
    t0 = datetime(2026, 12, 14, 19, 0)
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=t0)
    previa = svc.previsualizar_salida(eid, ahora=t0 + timedelta(minutes=90))
    assert (previa["minutos"], previa["horas"], previa["tarifa"], previa["total"]) == (90, 2, 50, 100)
    assert previa["placa"] == "A1" and previa["tipo"] == "Carro" and previa["espacio"] == 1
    assert con.execute("SELECT salida FROM estadias WHERE id=?", (eid,)).fetchone()[0] is None
    recibo = svc.salida(usuarios["cajero"], eid, ahora=t0 + timedelta(minutes=90))
    assert recibo.total == previa["total"]


def test_previsualizar_salida_de_estadia_cerrada_o_inexistente(svc, usuarios):
    t0 = datetime(2026, 12, 14, 19, 0)
    eid = svc.entrada(usuarios["cajero"], {"placa": "A1", "tipo": "Carro"}, ahora=t0)
    svc.salida(usuarios["cajero"], eid, ahora=t0 + timedelta(minutes=5))
    with pytest.raises(ValueError, match="ya salió"):
        svc.previsualizar_salida(eid)
    with pytest.raises(ValueError, match="no existe"):
        svc.previsualizar_salida(999)
