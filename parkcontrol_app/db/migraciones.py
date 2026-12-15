"""Esquema versionado (PRAGMA user_version) y migración desde ParkControl 2.0."""
import shutil
import sqlite3
from datetime import datetime

from ..core.cobro import TARIFAS_INICIALES, TIPOS
from ..core.tiempo import FMT_F, salida_manual

SCHEMA_VERSION = 6
CAPACIDAD_POR_DEFECTO = 40
MOTOR_BASE = 1000            # los espacios de motores se numeran 1001, 1002... (se muestran como M1, M2...)
MOTORES_POR_DEFECTO = 20

DDL_V3 = [
    "CREATE TABLE parqueos(id INTEGER PRIMARY KEY, nombre TEXT NOT NULL)",
    "CREATE TABLE zonas(id INTEGER PRIMARY KEY, parqueo_id INTEGER NOT NULL REFERENCES parqueos(id), "
    "nombre TEXT NOT NULL)",
    "CREATE TABLE espacios(id INTEGER PRIMARY KEY, parqueo_id INTEGER NOT NULL REFERENCES parqueos(id), "
    "zona_id INTEGER NOT NULL REFERENCES zonas(id), numero INTEGER NOT NULL, "
    "activo INTEGER NOT NULL DEFAULT 1, UNIQUE(parqueo_id, numero))",
    "CREATE TABLE usuarios(id INTEGER PRIMARY KEY, parqueo_id INTEGER REFERENCES parqueos(id), "
    "usuario TEXT NOT NULL UNIQUE COLLATE NOCASE, nombre TEXT NOT NULL DEFAULT '', "
    "rol TEXT NOT NULL CHECK(rol IN ('admin','cajero','supervisor')), clave_hash TEXT NOT NULL, "
    "activo INTEGER NOT NULL DEFAULT 1, intentos INTEGER NOT NULL DEFAULT 0, bloqueado_hasta TEXT)",
    "CREATE TABLE turnos_caja(id INTEGER PRIMARY KEY, parqueo_id INTEGER NOT NULL REFERENCES parqueos(id), "
    "cajero_id INTEGER NOT NULL REFERENCES usuarios(id), abierto TEXT NOT NULL, cerrado TEXT, "
    "fondo REAL NOT NULL DEFAULT 0, total_cobrado REAL)",
    "CREATE TABLE estadias(id INTEGER PRIMARY KEY, parqueo_id INTEGER NOT NULL REFERENCES parqueos(id), "
    "placa TEXT NOT NULL, tipo TEXT NOT NULL, nombre TEXT NOT NULL DEFAULT '', cedula TEXT NOT NULL DEFAULT '', "
    "telefono TEXT NOT NULL DEFAULT '', entrada TEXT NOT NULL, salida TEXT, "
    "espacio_id INTEGER REFERENCES espacios(id), total REAL NOT NULL DEFAULT 0, "
    "cajero_id INTEGER REFERENCES usuarios(id), turno_id INTEGER REFERENCES turnos_caja(id))",
    "CREATE TABLE tarifas(parqueo_id INTEGER NOT NULL REFERENCES parqueos(id), tipo TEXT NOT NULL, "
    "precio REAL NOT NULL, PRIMARY KEY(parqueo_id, tipo))",
    "CREATE TABLE auditoria(id INTEGER PRIMARY KEY, parqueo_id INTEGER NOT NULL, usuario_id INTEGER, "
    "accion TEXT NOT NULL, detalle TEXT NOT NULL DEFAULT '', momento TEXT NOT NULL)",
    "CREATE TABLE config(parqueo_id INTEGER NOT NULL REFERENCES parqueos(id), clave TEXT NOT NULL, "
    "valor TEXT NOT NULL, PRIMARY KEY(parqueo_id, clave))",
    "CREATE INDEX idx_estadias_activas ON estadias(parqueo_id, salida)",
    "CREATE INDEX idx_estadias_placa ON estadias(placa)",
]


DDL_V4 = [
    "ALTER TABLE usuarios ADD COLUMN correo TEXT NOT NULL DEFAULT ''",
    "CREATE TABLE recuperaciones(id INTEGER PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuarios(id), "
    "codigo_hash TEXT NOT NULL, creado TEXT NOT NULL, expira TEXT NOT NULL, "
    "intentos INTEGER NOT NULL DEFAULT 0, usado INTEGER NOT NULL DEFAULT 0)",
    "CREATE INDEX idx_recuperaciones_usuario ON recuperaciones(usuario_id, usado)",
]


DDL_V6 = [
    "ALTER TABLE espacios ADD COLUMN tipo_espacio TEXT NOT NULL DEFAULT 'vehiculo'",
    "ALTER TABLE estadias ADD COLUMN anulada INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE estadias ADD COLUMN anulada_motivo TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE estadias ADD COLUMN anulada_en TEXT",
    "ALTER TABLE estadias ADD COLUMN anulada_por INTEGER",
    "ALTER TABLE estadias ADD COLUMN eliminada INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE estadias ADD COLUMN eliminada_en TEXT",
    "ALTER TABLE estadias ADD COLUMN eliminada_por INTEGER",
    "ALTER TABLE estadias ADD COLUMN fact_tipo TEXT NOT NULL DEFAULT 'consumidor_final'",
    "ALTER TABLE estadias ADD COLUMN fact_rnc TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE estadias ADD COLUMN fact_razon TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE usuarios ADD COLUMN foto TEXT NOT NULL DEFAULT ''",
    "CREATE INDEX IF NOT EXISTS idx_estadias_eliminada ON estadias(parqueo_id, eliminada)",
]


def _agregar_columnas(con, ddl):
    """Corre los ALTER ... ADD COLUMN que falten (si la columna ya existe, la salta) y los demás comandos."""
    for sql in ddl:
        partes = sql.split()
        if partes[:2] == ["ALTER", "TABLE"] and partes[3:5] == ["ADD", "COLUMN"]:
            if partes[5] in {r["name"] for r in con.execute(f"PRAGMA table_info({partes[2]})")}:
                continue
        con.execute(sql)


def _crear_motores(con, cantidad=MOTORES_POR_DEFECTO):
    """Zona 'Motores' con sus espacios, aparte del bloque de vehículos."""
    for (pid,) in con.execute("SELECT id FROM parqueos").fetchall():
        if con.execute("SELECT 1 FROM espacios WHERE parqueo_id=? AND tipo_espacio='motor'", (pid,)).fetchone():
            continue
        cur = con.execute("INSERT INTO zonas(parqueo_id, nombre) VALUES(?, 'Motores')", (pid,))
        con.executemany("INSERT INTO espacios(parqueo_id, zona_id, numero, tipo_espacio) VALUES(?,?,?, 'motor')",
                        [(pid, cur.lastrowid, MOTOR_BASE + n) for n in range(1, cantidad + 1)])


def _crear_base(con, nombre, capacidad, tarifas, config):
    for sql in DDL_V3:
        con.execute(sql)
    con.execute("INSERT INTO parqueos(id, nombre) VALUES(1, ?)", (nombre,))
    con.execute("INSERT INTO zonas(id, parqueo_id, nombre) VALUES(1, 1, 'General')")
    con.executemany("INSERT INTO espacios(parqueo_id, zona_id, numero) VALUES(1, 1, ?)",
                    [(n,) for n in range(1, capacidad + 1)])
    for tipo in TIPOS:
        con.execute("INSERT INTO tarifas VALUES(1, ?, ?)", (tipo, tarifas.get(tipo, TARIFAS_INICIALES[tipo])))
    con.executemany("INSERT INTO config VALUES(1, ?, ?)", list(config.items()))


def _migrar_desde_v2(con):
    hoy = datetime.now().strftime(FMT_F)
    cols = {r["name"] for r in con.execute("PRAGMA table_info(vehiculos)")}
    cfg = {r["clave"]: r["valor"] for r in con.execute("SELECT clave, valor FROM config")} \
        if con.execute("SELECT 1 FROM sqlite_master WHERE name='config'").fetchone() else {}
    tarifas = {r["tipo"]: r["precio"] for r in con.execute("SELECT tipo, precio FROM tarifas")} \
        if con.execute("SELECT 1 FROM sqlite_master WHERE name='tarifas'").fetchone() else {}
    viejos = con.execute("SELECT * FROM vehiculos ORDER BY id").fetchall()
    for t in ("vehiculos", "config", "tarifas"):
        con.execute(f"ALTER TABLE {t} RENAME TO {t}_v2")

    def campo(r, k, defecto=""):
        return r[k] if k in cols and r[k] is not None else defecto

    activos = [r for r in viejos if not campo(r, "salida")]
    try:
        cap = min(500, max(1, int(cfg.get("capacidad", CAPACIDAD_POR_DEFECTO))))
    except ValueError:
        cap = CAPACIDAD_POR_DEFECTO
    cap = max(cap, len(activos), max([campo(r, "espacio", 0) for r in activos] or [0]))
    portada = {k: cfg[k] for k in ("nombre", "subtitulo", "autor") if k in cfg}
    _crear_base(con, cfg.get("nombre", "ParkControl"), cap, tarifas, portada)

    ids_espacio = {r["numero"]: r["id"] for r in con.execute("SELECT id, numero FROM espacios")}
    ocupados = set()
    for r in activos:  # primero respetar los espacios válidos y únicos
        n = campo(r, "espacio", 0)
        if n and n in ids_espacio and n not in ocupados:
            ocupados.add(n)
    libres = iter(n for n in sorted(ids_espacio) if n not in ocupados)
    usados = set()
    for r in viejos:
        fecha = campo(r, "fecha") or hoy
        salida_txt = campo(r, "salida")
        salida = None
        if salida_txt:
            fs = campo(r, "fecha_salida")
            if not fs:
                try:
                    fs = salida_manual(fecha, r["hora"], salida_txt).strftime(FMT_F)
                except ValueError:
                    fs = fecha
            salida = f"{fs} {salida_txt}"
        n = campo(r, "espacio", 0)
        if not salida_txt:  # activo: espacio válido, único y libre; si no, el primer libre
            if not (n in ids_espacio and n not in usados):
                n = next(libres)
            usados.add(n)
        espacio_id = ids_espacio.get(n)
        con.execute("INSERT INTO estadias(parqueo_id, placa, tipo, nombre, cedula, telefono, entrada, salida, "
                    "espacio_id, total) VALUES(1,?,?,?,?,?,?,?,?,?)",
                    (r["placa"], r["tipo"], campo(r, "nombre"), campo(r, "cedula"), campo(r, "telefono"),
                     f"{fecha} {r['hora']}", salida, espacio_id, campo(r, "total", 0)))
    for t in ("vehiculos", "config", "tarifas"):
        con.execute(f"DROP TABLE {t}_v2")


def migrar(con, ruta):
    """Lleva la base a la versión actual. Idempotente. Desde 2.0 deja copia `ruta + '.bak'`."""
    version = con.execute("PRAGMA user_version").fetchone()[0]
    if version >= SCHEMA_VERSION:
        return
    legado = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='vehiculos'").fetchone()
    if legado and ruta != ":memory:":
        shutil.copy2(ruta, ruta + ".bak")
    con.execute("BEGIN")
    try:
        if version < 3:
            if legado:
                _migrar_desde_v2(con)
            else:
                _crear_base(con, "ParkControl", CAPACIDAD_POR_DEFECTO, {}, {})
        if version < 4:
            for sql in DDL_V4:
                con.execute(sql)
        if version < 5:  # tipos de vehículo nuevos (SUV, Van, Furgoneta, Tráiler): no toca los precios existentes
            for tipo in TIPOS:
                con.execute("INSERT OR IGNORE INTO tarifas SELECT 1, ?, ? WHERE NOT EXISTS "
                            "(SELECT 1 FROM tarifas WHERE tipo=?)", (tipo, TARIFAS_INICIALES[tipo], tipo))
        if version < 6:  # motores, anulación, borrado lógico, comprobante y foto de perfil
            _agregar_columnas(con, DDL_V6)
            _crear_motores(con)
        con.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        con.commit()
    except Exception:
        con.rollback()
        raise


def respaldo(con, destino):
    """Copia consistente de la base abierta."""
    copia = sqlite3.connect(destino)
    try:
        con.backup(copia)
    finally:
        copia.close()
