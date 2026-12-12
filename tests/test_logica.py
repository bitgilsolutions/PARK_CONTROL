"""Pruebas de la lógica: cobro, validaciones, espacios, base de datos y migraciones."""
import os
import sqlite3
from datetime import datetime, timedelta

import parkcontrol as P

TARIFAS = P.TARIFAS_INICIALES


def nuevo(db, placa, esp, salida="", fecha_salida="", hora="08:00", tipo="Carro", total=0):
    db.insertar(dict(placa=placa, tipo=tipo, nombre="N", cedula="", telefono="", hora=hora, salida=salida,
                     total=total, fecha=P.hoy(), fecha_salida=fecha_salida, espacio=esp))


def test_cobro_por_hora_iniciada():
    assert P.calcular_min("Carro", 120, TARIFAS) == (2, 100)
    assert P.calcular_min("Carro", 121, TARIFAS) == (3, 150)      # cada hora iniciada se cobra
    assert P.calcular_min("Jeepeta", 0, TARIFAS) == (1, 75)       # mínimo una hora


def test_cobro_con_fechas_y_medianoche():
    a = datetime(2026, 12, 14, 8, 0)
    assert P.minutos(a, a + timedelta(days=1, hours=2, minutes=30)) == 1590
    assert P.calcular_min("Camioneta", 1590, TARIFAS) == (27, 2700)   # estadías de más de un día
    assert P.salida_manual("2026-12-14", "22:30", "01:15") == datetime(2026, 12, 15, 1, 15)
    assert P.salida_manual("2026-12-14", "08:00", "10:30") == datetime(2026, 12, 14, 10, 30)
    assert P.fmt_duracion(135) == "2 h 15 min" and P.fmt_duracion(1590) == "1 d 2 h 30 min"


def test_formatos():
    assert P.norm_hora("8:30") == "08:30" and P.norm_hora("25:00") is None
    assert P.norm_fecha("2026-12-5") == "2026-12-05" and P.norm_fecha("14/12/2026") is None
    assert P.fmt_cedula("00112345678") == "001-1234567-8" and P.fmt_cedula("123") is None
    assert P.fmt_tel("+1 (809) 555-1234") == "809-555-1234"
    assert P.money(100) == "RD$100" and P.money(1234.5) == "RD$1,234.50"


def test_validacion_estricta_y_rapida():
    base = dict(placa="a1", tipo="Carro", nombre="", cedula="", telefono="", hora="8:00", salida="")
    assert P.validar(base)[0]                                   # estricto: faltan nombre, cédula, teléfono
    error, dat = P.validar(base, estricto=False)                # entrada rápida: son opcionales
    assert error is None and dat["placa"] == "A1" and dat["hora"] == "08:00"
    assert P.validar({**base, "cedula": "123"}, estricto=False)[0]
    completo = {**base, "nombre": "X", "cedula": "00112345678", "telefono": "8095551234"}
    assert P.validar(completo)[0] is None
    assert P.validar({**completo, "hora": "99:99"})[0]
    assert P.validar({**completo, "fecha": "mal"})[0]


def test_espacios_y_capacidad(tmp_path):
    db = P.BaseDatos(str(tmp_path / "t.db"))
    assert db.capacidad() == 40 and db.espacios_libres() == list(range(1, 41))
    nuevo(db, "A1", db.espacio_libre())
    nuevo(db, "A2", db.espacio_libre())
    nuevo(db, "A3", db.espacio_libre(10))
    assert [r["espacio"] for r in db.listar()] == [1, 2, 10]
    assert db.espacio_libre(10) == 3 and db.espacio_libre(2) == 3     # ocupado -> primer libre
    assert db.hay_activo("A1") and db.max_espacio_activo() == 10
    db.registrar_salida(db.listar()[0]["id"], "10:00", P.hoy(), 100)
    assert not db.hay_activo("A1") and db.espacio_libre() == 1        # el espacio se libera
    db.set_capacidad(3)
    assert db.espacios_libres() == [1, 3]
    db.set_capacidad(2)
    nuevo(db, "B1", db.espacio_libre())
    assert db.espacio_libre() == 0                                    # parqueo lleno


def test_busqueda_y_clave(tmp_path):
    db = P.BaseDatos(str(tmp_path / "t.db"))
    db.insertar(dict(placa="A1", tipo="Carro", nombre="Ana Perez", cedula="001-1234567-8", telefono="",
                     hora="08:00", salida="", total=0, fecha=P.hoy(), fecha_salida="", espacio=1))
    assert len(db.listar("ana")) == 1 and len(db.listar("0011234")) == 1 and db.listar("zzz") == []
    assert not db.tiene_clave()
    db.poner_clave("1234")
    assert db.tiene_clave() and db.verificar_clave("1234") and not db.verificar_clave("0000")
    db.set_cfg("nombre", "X")
    db.reset_cfg()
    assert db.cfg("nombre") == "ParkControl" and db.tiene_clave()     # restablecer portada no borra la clave
    db.poner_clave("")
    assert not db.tiene_clave()


def test_tarifas(tmp_path):
    db = P.BaseDatos(str(tmp_path / "t.db"))
    assert db.tarifas() == TARIFAS and set(db.tarifas()) == set(P.TIPOS)
    db.set_tarifas({"Carro": 60})
    assert db.tarifas()["Carro"] == 60


def test_migracion_desde_version_anterior(tmp_path):
    ruta = str(tmp_path / "v1.db")
    c = sqlite3.connect(ruta)
    c.executescript("""
        CREATE TABLE vehiculos(id INTEGER PRIMARY KEY AUTOINCREMENT, placa TEXT NOT NULL, tipo TEXT NOT NULL,
            nombre TEXT NOT NULL DEFAULT '', cedula TEXT NOT NULL DEFAULT '', telefono TEXT NOT NULL DEFAULT '',
            hora TEXT NOT NULL, salida TEXT NOT NULL DEFAULT '', total REAL NOT NULL DEFAULT 0);
        CREATE TABLE config(clave TEXT PRIMARY KEY, valor TEXT NOT NULL);
        INSERT INTO vehiculos(placa,tipo,nombre,hora,salida,total) VALUES
            ('X1','Carro','Ana','07:00','',0),('X2','Jeepeta','Luis','22:30','01:15',300),('X3','Motocicleta','Pepe','09:00','',0);
        INSERT INTO config VALUES('nombre','MiParqueo');""")
    c.commit()
    c.close()
    filas = P.BaseDatos(ruta).listar()
    assert [r["espacio"] for r in filas] == [1, 0, 2]             # los que están dentro reciben espacio
    manana = (datetime.strptime(P.hoy(), P.FMT_F) + timedelta(days=1)).strftime(P.FMT_F)
    assert filas[1]["fecha_salida"] == manana                      # su salida pasó la medianoche
    assert all(r["fecha"] == P.hoy() for r in filas)
    assert os.path.exists(ruta + ".bak")                           # copia de seguridad automática
    assert len(P.BaseDatos(ruta).listar()) == 3                    # abrirla otra vez no cambia nada


def test_migracion_desde_version_original(tmp_path):
    ruta = str(tmp_path / "v0.db")
    c = sqlite3.connect(ruta)
    c.executescript("CREATE TABLE vehiculos(id INTEGER PRIMARY KEY AUTOINCREMENT, placa TEXT NOT NULL UNIQUE, "
                    "tipo TEXT NOT NULL, hora TEXT NOT NULL); INSERT INTO vehiculos(placa,tipo,hora) VALUES('A111','Carro','07:15');")
    c.commit()
    c.close()
    r = P.BaseDatos(ruta).listar()[0]
    assert r["placa"] == "A111" and r["espacio"] == 1 and r["fecha"] == P.hoy() and not r["salida"]
