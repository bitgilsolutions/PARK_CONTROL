import os
import sqlite3

import pytest

from parkcontrol_app.db.conexion import abrir
from parkcontrol_app.db.migraciones import SCHEMA_VERSION, migrar, respaldo

TABLAS = {"parqueos", "zonas", "espacios", "usuarios", "estadias", "tarifas",
          "turnos_caja", "auditoria", "config"}

SQL_V2 = """
CREATE TABLE vehiculos(
    id INTEGER PRIMARY KEY AUTOINCREMENT, placa TEXT NOT NULL, tipo TEXT NOT NULL,
    nombre TEXT NOT NULL DEFAULT '', cedula TEXT NOT NULL DEFAULT '', telefono TEXT NOT NULL DEFAULT '',
    hora TEXT NOT NULL, salida TEXT NOT NULL DEFAULT '', total REAL NOT NULL DEFAULT 0,
    fecha TEXT NOT NULL DEFAULT '', fecha_salida TEXT NOT NULL DEFAULT '', espacio INTEGER NOT NULL DEFAULT 0);
CREATE TABLE config(clave TEXT PRIMARY KEY, valor TEXT NOT NULL);
CREATE TABLE tarifas(tipo TEXT PRIMARY KEY, precio REAL NOT NULL);
"""


@pytest.fixture
def ruta_v2(tmp_path):
    ruta = str(tmp_path / "parkcontrol.db")
    c = sqlite3.connect(ruta)
    c.executescript(SQL_V2)
    c.executemany("INSERT INTO vehiculos(placa,tipo,nombre,hora,salida,total,fecha,fecha_salida,espacio) "
                  "VALUES(?,?,?,?,?,?,?,?,?)", [
                      ("A1", "Carro", "Ana", "08:00", "10:30", 150, "2026-12-10", "2026-12-10", 3),
                      ("B2", "Camión", "", "09:00", "", 0, "2026-12-14", "", 5),
                      ("C3", "Motocicleta", "", "09:30", "", 0, "2026-12-14", "", 0)])
    c.executemany("INSERT INTO tarifas VALUES(?,?)", [("Carro", 60)])
    c.executemany("INSERT INTO config VALUES(?,?)", [("capacidad", "10"), ("nombre", "Mi Parqueo"),
                                                     ("clave_hash", "sal$abc")])
    c.commit()
    c.close()
    return ruta


def test_base_nueva_crea_esquema_v6(con):
    assert con.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 6
    nombres = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert TABLAS <= nombres
    assert con.execute("SELECT COUNT(*) FROM tarifas").fetchone()[0] == 10
    assert con.execute("SELECT COUNT(*) FROM espacios").fetchone()[0] == 60  # 40 vehículos + 20 motores


def test_migra_v2_conserva_vehiculos_y_tarifas(ruta_v2):
    con = abrir(ruta_v2)
    migrar(con, ruta_v2)
    filas = con.execute("SELECT * FROM estadias ORDER BY id").fetchall()
    assert [f["placa"] for f in filas] == ["A1", "B2", "C3"]
    a1 = filas[0]
    assert a1["entrada"] == "2026-12-10 08:00" and a1["salida"] == "2026-12-10 10:30" and a1["total"] == 150
    assert a1["nombre"] == "Ana"
    assert filas[1]["salida"] is None
    tarifas = {r["tipo"]: r["precio"] for r in con.execute("SELECT * FROM tarifas")}
    assert tarifas["Carro"] == 60 and tarifas["Camión"] == 150 and len(tarifas) == 10
    assert con.execute("SELECT nombre FROM parqueos WHERE id=1").fetchone()[0] == "Mi Parqueo"
    assert con.execute("SELECT COUNT(*) FROM espacios WHERE tipo_espacio='vehiculo'").fetchone()[0] == 10
    assert con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0  # la clave unica no se migra


def test_migracion_asigna_espacio_a_activos_sin_espacio(ruta_v2):
    con = abrir(ruta_v2)
    migrar(con, ruta_v2)
    activos = con.execute("SELECT e.numero FROM estadias s JOIN espacios e ON e.id=s.espacio_id "
                          "WHERE s.salida IS NULL ORDER BY s.id").fetchall()
    numeros = [r[0] for r in activos]
    assert len(numeros) == 2 and numeros[0] == 5 and numeros[1] != 5 and numeros[1] >= 1


def test_migracion_crea_bak(ruta_v2):
    migrar(abrir(ruta_v2), ruta_v2)
    assert os.path.exists(ruta_v2 + ".bak")
    viejo = sqlite3.connect(ruta_v2 + ".bak")
    assert viejo.execute("SELECT COUNT(*) FROM vehiculos").fetchone()[0] == 3
    viejo.close()


def test_migracion_idempotente(ruta_v2):
    con = abrir(ruta_v2)
    migrar(con, ruta_v2)
    antes = [con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in sorted(TABLAS)]
    migrar(con, ruta_v2)
    migrar(abrir(ruta_v2), ruta_v2)
    despues = [con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in sorted(TABLAS)]
    assert antes == despues


def test_migracion_con_mas_activos_que_capacidad_agranda_espacios(tmp_path):
    ruta = str(tmp_path / "x.db")
    c = sqlite3.connect(ruta)
    c.executescript(SQL_V2)
    c.execute("INSERT INTO config VALUES('capacidad','1')")
    c.executemany("INSERT INTO vehiculos(placa,tipo,hora,fecha,espacio) VALUES(?,?,?,?,?)",
                  [("P1", "Carro", "08:00", "2026-12-14", 0), ("P2", "Carro", "08:05", "2026-12-14", 0)])
    c.commit()
    c.close()
    con = abrir(ruta)
    migrar(con, ruta)
    espacios = [r[0] for r in con.execute(
        "SELECT e.numero FROM estadias s JOIN espacios e ON e.id=s.espacio_id")]
    assert sorted(espacios) == [1, 2]


def test_respaldo_produce_base_abrible(con, tmp_path):
    destino = str(tmp_path / "copia.db")
    respaldo(con, destino)
    c = sqlite3.connect(destino)
    assert c.execute("SELECT COUNT(*) FROM tarifas").fetchone()[0] == 10
    c.close()


def test_v4_agrega_correo_y_recuperaciones_sin_perder_usuarios(tmp_path):
    ruta = str(tmp_path / "v3.db")
    c = abrir(ruta)
    migrar(c, ruta)
    c.execute("INSERT INTO usuarios(usuario, rol, clave_hash) VALUES('ana','cajero','x')")
    c.execute("DROP TABLE recuperaciones")
    c.execute("ALTER TABLE usuarios DROP COLUMN correo")
    c.execute("PRAGMA user_version=3")
    c.commit()
    migrar(c, ruta)
    assert c.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert c.execute("SELECT usuario, correo FROM usuarios").fetchone()[:] == ("ana", "")
    assert c.execute("SELECT COUNT(*) FROM recuperaciones").fetchone()[0] == 0
    migrar(c, ruta)  # idempotente
    c.close()


def test_v5_agrega_los_tipos_nuevos_a_una_base_v4_sin_tocar_precios(tmp_path):
    ruta = str(tmp_path / "v4.db")
    c = abrir(ruta)
    migrar(c, ruta)
    c.execute("DELETE FROM tarifas WHERE tipo IN ('SUV','Van','Furgoneta','Tráiler')")
    c.execute("UPDATE tarifas SET precio=80 WHERE tipo='Carro'")
    c.execute("PRAGMA user_version=4")
    c.commit()
    migrar(c, ruta)
    t = {r["tipo"]: r["precio"] for r in c.execute("SELECT tipo, precio FROM tarifas")}
    assert len(t) == 10 and t["Carro"] == 80 and t["Tráiler"] == 250 and t["SUV"] == 75
    c.close()
