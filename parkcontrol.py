#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ParkControl - Sistema de control de parqueo
Programa de escritorio en Python (tkinter + SQLite).
No necesita instalar nada: usa solo librerías que ya vienen con Python 3.9+.

Qué hace:
  - Mapa del parqueo con todos los espacios (libre / ocupado) y capacidad configurable.
  - Entrada inmediata: toca "En parqueo ahora" o un espacio libre y el vehículo entra al instante,
    con la hora puesta automáticamente.
  - Iconos ⏱ que ponen la hora de entrada y de salida automáticamente, con el total por el tiempo parqueado.
  - Registro completo (nombre, cédula, teléfono), cobro por hora y recibo imprimible.
  - Reporte por día (entradas, salidas, ingresos), exportar a CSV y clave de acceso.

Ejecutar:        python parkcontrol.py
Olvidé la clave: python parkcontrol.py --reset-clave
Versión:         python parkcontrol.py --version
Los datos se guardan en el archivo parkcontrol.db (en la misma carpeta).
"""
import csv
import hashlib
import math
import os
import random
import re
import secrets
import shutil
import sqlite3
import sys
import tkinter as tk
import tkinter.font as tkfont
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox, ttk

__version__ = "2.0.0"

try:  # texto nítido en pantallas con escala en Windows
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# Si es un .exe (PyInstaller) los datos se guardan junto al .exe; si es .py, junto al script.
_CARPETA = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) \
    else os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(_CARPETA, "parkcontrol.db")

# ---------- Colores ----------
NAVY, NAVY2, PRI, PRI2 = "#0a3a57", "#1d6f96", "#0b6e99", "#0a4f73"
ACC, OK, BAD = "#f5a623", "#1e9e6a", "#d64545"
BG, CARD, INK, MUT, LINE = "#f3f6fa", "#ffffff", "#14213d", "#5b6b82", "#dbe3ee"

# ---------- Tipos de vehículo (icono), tarifa inicial por hora (RD$) y colores del mapa ----------
TIPOS = {"Motocicleta": "🏍", "Carro": "🚗", "Jeepeta": "🚙",
         "Camioneta": "🛻", "Camión": "🚚", "Otro": "🚐"}
TARIFAS_INICIALES = {"Motocicleta": 25, "Carro": 50, "Jeepeta": 75,
                     "Camioneta": 100, "Camión": 150, "Otro": 50}
COLOR_TIPO = {"Motocicleta": ("#fff1d6", "#e0a030"), "Carro": ("#d9edf8", "#4aa3d6"),
              "Jeepeta": ("#dcf3e5", "#4cb782"), "Camioneta": ("#ece5fb", "#8f72e0"),
              "Camión": ("#fbdcdc", "#e07070"), "Otro": ("#e9edf2", "#8ea0b5")}

DEFAULTS = {
    "nombre": "ParkControl",
    "subtitulo": "Sistema de control de parqueo: mapa de espacios, entradas y salidas con hora automática, "
                 "tiempo en el parqueo y cobro por hora, todo en un solo lugar.",
    "autor": "Desarrollado por Fausto Ramón Díaz · Ingeniería en Software · UAPA",
    "clave_hash": "",
    "capacidad": "40",
}
CAMPOS_PORTADA = ("nombre", "subtitulo", "autor")
FMT_F, FMT_H = "%Y-%m-%d", "%H:%M"


# =====================================================================
#  Utilidades (fecha, hora, dinero, cédula, teléfono)
# =====================================================================
def hoy():
    return datetime.now().strftime(FMT_F)


def ahora():
    return datetime.now().strftime(FMT_H)


def norm_hora(h):
    """'8:30' -> '08:30'. Devuelve None si no es una hora válida."""
    try:
        return datetime.strptime(h.strip(), FMT_H).strftime(FMT_H)
    except ValueError:
        return None


def norm_fecha(f):
    """'2026-12-5' -> '2026-12-05'. Devuelve None si no es una fecha válida."""
    try:
        return datetime.strptime(f.strip(), FMT_F).strftime(FMT_F)
    except ValueError:
        return None


def a_dt(fecha, hora):
    return datetime.strptime(f"{fecha} {hora}", f"{FMT_F} {FMT_H}")


def salida_manual(fecha, entrada, salida):
    """Fecha y hora de salida escritas a mano: si la hora es menor que la de entrada, pasó la medianoche."""
    fin = a_dt(fecha, salida)
    if fin < a_dt(fecha, entrada):
        fin += timedelta(days=1)
    return fin


def minutos(inicio, fin):
    return max(0, int((fin - inicio).total_seconds() // 60))


def calcular_min(tipo, m, tarifas):
    """Devuelve (horas_cobradas, total). Se cobra cada hora iniciada (mínimo 1)."""
    horas = max(1, math.ceil(m / 60))
    return horas, horas * tarifas.get(tipo, 0)


def fmt_duracion(m):
    if m >= 1440:
        return f"{m // 1440} d {(m % 1440) // 60} h {m % 60:02d} min"
    return f"{m // 60} h {m % 60:02d} min"


def money(n):
    n = float(n)
    return f"RD${int(n):,}" if n == int(n) else f"RD${n:,.2f}"


def fecha_de(r):
    return r["fecha"] or hoy()


def fin_de(r):
    """Fecha y hora de salida de un registro, o None si el vehículo sigue dentro."""
    if not r["salida"]:
        return None
    return a_dt(r["fecha_salida"] or fecha_de(r), r["salida"])


def info_cobro(r, tarifas, ahora_dt):
    """(minutos, horas_cobradas, total) de un registro; si sigue dentro cuenta hasta ahora."""
    ini = a_dt(fecha_de(r), r["hora"])
    fin = fin_de(r) or ahora_dt
    m = minutos(ini, fin)
    horas, total = calcular_min(r["tipo"], m, tarifas)
    return m, horas, total


def solo_digitos(t):
    return re.sub(r"\D", "", t or "")


def fmt_cedula(t):
    d = solo_digitos(t)
    return f"{d[:3]}-{d[3:10]}-{d[10:]}" if len(d) == 11 else None


def fmt_tel(t):
    d = solo_digitos(t)
    if len(d) == 11 and d[0] == "1":  # +1 809...
        d = d[1:]
    return f"{d[:3]}-{d[3:6]}-{d[6:]}" if len(d) == 10 else None


def validar(d, estricto=True):
    """Valida los datos de un vehículo. Devuelve (mensaje_de_error | None, datos_normalizados).
    estricto=False: nombre, cédula y teléfono son opcionales (entrada rápida)."""
    placa = d["placa"].strip().upper()
    nombre = " ".join(d.get("nombre", "").split())
    ced_txt, tel_txt = d.get("cedula", "").strip(), d.get("telefono", "").strip()
    cedula, tel = (fmt_cedula(ced_txt) if ced_txt else ""), (fmt_tel(tel_txt) if tel_txt else "")
    entrada = norm_hora(d["hora"])
    salida_txt = d.get("salida", "").strip()
    salida = norm_hora(salida_txt) if salida_txt else ""
    if d["tipo"] not in TIPOS:
        return "Elige un tipo de vehículo.", None
    if not placa:
        return "Escribe la placa del vehículo.", None
    if estricto and not nombre:
        return "Escribe el nombre del dueño del vehículo.", None
    if cedula is None or (estricto and not cedula):
        return "La cédula debe tener 11 dígitos (ej. 001-1234567-8).", None
    if tel is None or (estricto and not tel):
        return "El teléfono debe tener 10 dígitos (ej. 809-555-1234).", None
    if entrada is None:
        return "La hora de entrada debe tener el formato HH:MM (por ejemplo 08:30).", None
    if salida is None:
        return "La hora de salida debe tener el formato HH:MM (por ejemplo 17:45).", None
    dat = dict(placa=placa, tipo=d["tipo"], nombre=nombre, cedula=cedula,
               telefono=tel, hora=entrada, salida=salida)
    if "fecha" in d:
        f = norm_fecha(d["fecha"])
        if f is None:
            return "La fecha de entrada debe tener el formato AAAA-MM-DD (ej. 2026-12-14).", None
        dat["fecha"] = f
    if "fecha_salida" in d:
        fs_txt = d["fecha_salida"].strip()
        fs = norm_fecha(fs_txt) if fs_txt else ""
        if fs is None:
            return "La fecha de salida debe tener el formato AAAA-MM-DD (ej. 2026-12-14).", None
        dat["fecha_salida"] = fs
    return None, dat


def mezclar(c1, c2, t):
    """Mezcla dos colores #rrggbb (t de 0 a 1)."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def texto_recibo(negocio, r, fecha_salida, hora_salida, m, horas, tarifa, total):
    L = "=" * 42
    return "\n".join([
        negocio.upper().center(42), "RECIBO DE PARQUEO".center(42), L,
        f"Fecha de emisión : {fecha_salida} {hora_salida}",
        f"Placa            : {r['placa']}",
        f"Tipo de vehículo : {r['tipo']}",
        f"Espacio          : {r['espacio'] or '—'}",
        f"Cliente          : {r['nombre'] or '—'}",
        f"Cédula           : {r['cedula'] or '—'}",
        f"Teléfono         : {r['telefono'] or '—'}", L,
        f"Entrada          : {fecha_de(r)} {r['hora']}",
        f"Salida           : {fecha_salida} {hora_salida}",
        f"Tiempo parqueado : {fmt_duracion(m)}",
        f"Horas cobradas   : {horas} h × {money(tarifa)}", L,
        f"TOTAL A PAGAR    : {money(total)}", L,
        "¡Gracias por su visita!".center(42)])


# =====================================================================
#  Base de datos
# =====================================================================
SQL_VEHICULOS = """
CREATE TABLE vehiculos(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    placa TEXT NOT NULL,
    tipo TEXT NOT NULL,
    nombre TEXT NOT NULL DEFAULT '',
    cedula TEXT NOT NULL DEFAULT '',
    telefono TEXT NOT NULL DEFAULT '',
    hora TEXT NOT NULL,
    salida TEXT NOT NULL DEFAULT '',
    total REAL NOT NULL DEFAULT 0,
    fecha TEXT NOT NULL DEFAULT '',
    fecha_salida TEXT NOT NULL DEFAULT '',
    espacio INTEGER NOT NULL DEFAULT 0)"""
COLUMNAS = ["id", "placa", "tipo", "nombre", "cedula", "telefono", "hora", "salida",
            "total", "fecha", "fecha_salida", "espacio"]


class BaseDatos:
    def __init__(self, ruta=DB_PATH):
        self.c = sqlite3.connect(ruta)
        self.c.row_factory = sqlite3.Row
        self.migrar(ruta)
        self.c.executescript("""
            CREATE TABLE IF NOT EXISTS config(
                clave TEXT PRIMARY KEY, valor TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS tarifas(
                tipo TEXT PRIMARY KEY, precio REAL NOT NULL);""")
        for t, p in TARIFAS_INICIALES.items():
            self.c.execute("INSERT OR IGNORE INTO tarifas VALUES(?,?)", (t, p))
        self.c.commit()
        self.completar_fechas()
        self.asignar_espacios_pendientes()

    def migrar(self, ruta):
        """Crea la tabla o actualiza versiones anteriores (sin perder los datos)."""
        fila = self.c.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='vehiculos'").fetchone()
        if fila is None:
            self.c.execute(SQL_VEHICULOS)
            self.c.commit()
            return
        viejas = [r["name"] for r in self.c.execute("PRAGMA table_info(vehiculos)")]
        if "UNIQUE" not in fila["sql"].upper() and all(c in viejas for c in COLUMNAS):
            return
        try:  # copia de seguridad por si acaso
            shutil.copy2(ruta, ruta + ".bak")
        except OSError:
            pass
        comunes = ",".join(c for c in COLUMNAS if c in viejas)
        self.c.executescript(f"""
            ALTER TABLE vehiculos RENAME TO vehiculos_old;
            {SQL_VEHICULOS};
            INSERT INTO vehiculos({comunes}) SELECT {comunes} FROM vehiculos_old;
            DROP TABLE vehiculos_old;""")
        self.c.commit()

    def completar_fechas(self):
        """Registros de versiones anteriores (solo traían hora): les pone fecha de entrada y de salida."""
        self.c.execute("UPDATE vehiculos SET fecha=? WHERE fecha=''", (hoy(),))
        for r in self.c.execute("SELECT id,fecha,hora,salida FROM vehiculos "
                                "WHERE salida!='' AND fecha_salida=''").fetchall():
            try:
                fs = salida_manual(r["fecha"], r["hora"], r["salida"]).strftime(FMT_F)
            except ValueError:
                fs = r["fecha"]
            self.c.execute("UPDATE vehiculos SET fecha_salida=? WHERE id=?", (fs, r["id"]))
        self.c.commit()

    # ----- configuración de la portada -----
    def cfg(self, clave):
        r = self.c.execute("SELECT valor FROM config WHERE clave=?", (clave,)).fetchone()
        return r[0] if r else DEFAULTS[clave]

    def set_cfg(self, clave, valor):
        self.c.execute("INSERT OR REPLACE INTO config VALUES(?,?)", (clave, valor))
        self.c.commit()

    def reset_cfg(self):  # restablece solo los textos de la portada (no la clave ni la capacidad)
        self.c.executemany("DELETE FROM config WHERE clave=?", [(k,) for k in CAMPOS_PORTADA])
        self.c.commit()

    # ----- clave de acceso -----
    def tiene_clave(self):
        return bool(self.cfg("clave_hash"))

    def poner_clave(self, clave):
        if not clave:
            return self.set_cfg("clave_hash", "")
        sal = secrets.token_hex(8)
        self.set_cfg("clave_hash", f"{sal}${hashlib.sha256((sal + clave).encode()).hexdigest()}")

    def verificar_clave(self, clave):
        guardada = self.cfg("clave_hash")
        if not guardada:
            return True
        sal, h = guardada.split("$", 1)
        return secrets.compare_digest(h, hashlib.sha256((sal + clave).encode()).hexdigest())

    # ----- tarifas -----
    def tarifas(self):
        t = {r["tipo"]: r["precio"] for r in self.c.execute("SELECT * FROM tarifas")}
        return {k: t.get(k, TARIFAS_INICIALES[k]) for k in TIPOS}

    def set_tarifas(self, tarifas):
        self.c.executemany("INSERT OR REPLACE INTO tarifas VALUES(?,?)", list(tarifas.items()))
        self.c.commit()

    # ----- capacidad y espacios -----
    def capacidad(self):
        try:
            return min(500, max(1, int(self.cfg("capacidad"))))
        except ValueError:
            return 40

    def set_capacidad(self, n):
        self.set_cfg("capacidad", str(int(n)))

    def max_espacio_activo(self):
        r = self.c.execute("SELECT MAX(espacio) FROM vehiculos WHERE salida=''").fetchone()
        return r[0] or 0

    def espacios_ocupados(self, excluir=None):
        return {r[0] for r in self.c.execute(
            "SELECT espacio FROM vehiculos WHERE salida='' AND espacio>0 AND id IS NOT ?", (excluir,))}

    def espacio_libre(self, preferido=0, excluir=None):
        """Devuelve el espacio preferido si está libre; si no, el primer espacio libre. 0 = parqueo lleno."""
        ocup, cap = self.espacios_ocupados(excluir), self.capacidad()
        if preferido and 1 <= preferido <= cap and preferido not in ocup:
            return preferido
        for n in range(1, cap + 1):
            if n not in ocup:
                return n
        return 0

    def espacios_libres(self):
        ocup = self.espacios_ocupados()
        return [n for n in range(1, self.capacidad() + 1) if n not in ocup]

    def asignar_espacios_pendientes(self):
        for r in self.c.execute("SELECT id FROM vehiculos WHERE salida='' AND espacio=0 ORDER BY id").fetchall():
            n = self.espacio_libre()
            if not n:
                break
            self.c.execute("UPDATE vehiculos SET espacio=? WHERE id=?", (n, r["id"]))
        self.c.commit()

    # ----- vehículos (orden de llegada = orden del id) -----
    def listar(self, filtro=""):
        filas = self.c.execute("SELECT * FROM vehiculos ORDER BY id").fetchall()
        f = filtro.strip().upper()
        if not f:
            return filas
        dig = solo_digitos(f)
        return [r for r in filas if f in r["placa"].upper() or f in r["nombre"].upper()
                or f in r["cedula"] or (dig and dig in solo_digitos(r["cedula"]))]

    def obtener(self, vid):
        return self.c.execute("SELECT * FROM vehiculos WHERE id=?", (vid,)).fetchone()

    def hay_activo(self, placa, excluir=None):
        """¿Hay un vehículo con esa placa que todavía está dentro del parqueo?"""
        r = self.c.execute("SELECT id FROM vehiculos WHERE placa=? AND salida='' AND id IS NOT ?",
                           (placa, excluir)).fetchone()
        return r is not None

    def insertar(self, d):
        self.c.execute("INSERT INTO vehiculos(placa,tipo,nombre,cedula,telefono,hora,salida,total,"
                       "fecha,fecha_salida,espacio) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (d["placa"], d["tipo"], d["nombre"], d["cedula"], d["telefono"], d["hora"],
                        d["salida"], d["total"], d["fecha"], d["fecha_salida"], d["espacio"]))
        self.c.commit()

    def actualizar(self, vid, d):
        self.c.execute("UPDATE vehiculos SET placa=?,tipo=?,nombre=?,cedula=?,telefono=?,hora=?,salida=?,"
                       "total=?,fecha=?,fecha_salida=?,espacio=? WHERE id=?",
                       (d["placa"], d["tipo"], d["nombre"], d["cedula"], d["telefono"], d["hora"],
                        d["salida"], d["total"], d["fecha"], d["fecha_salida"], d["espacio"], vid))
        self.c.commit()

    def registrar_salida(self, vid, hora, fecha_salida, total):
        self.c.execute("UPDATE vehiculos SET salida=?,fecha_salida=?,total=? WHERE id=?",
                       (hora, fecha_salida, total, vid))
        self.c.commit()

    def eliminar(self, vid):
        self.c.execute("DELETE FROM vehiculos WHERE id=?", (vid,))
        self.c.commit()


# =====================================================================
#  Dibujo
# =====================================================================
def partir_nombre(nombre):
    """'ParkControl' -> ('Park ', 'Control'); la última parte va en color acento."""
    t = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", nombre.strip()).rsplit(" ", 1)
    return (t[0] + " ", t[1]) if len(t) == 2 else (t[0], "")


def rrect(c, x1, y1, x2, y2, r, **kw):
    p = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2, x2-r, y2,
         x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1]
    return c.create_polygon(p, smooth=True, **kw)


def logo(parent, size, fondo, relleno, borde):
    c = tk.Canvas(parent, width=size, height=size, bg=fondo, highlightthickness=0)
    rrect(c, 2, 2, size-2, size-2, size*0.25, fill=relleno, outline=borde, width=2)
    c.create_text(size/2, size/2, text="P", fill="white", font=("Segoe UI", int(size*0.5), "bold"))
    return c


class Portada(tk.Canvas):
    """Portada animada: ciudad al anochecer, carretera y un carro que pasa."""
    COLORES_AUTO = ["#e24a4a", ACC, "#2fb883", "#5a8dee", "#eef3f8", "#9b6bf0"]

    def __init__(self, master, app):
        super().__init__(master, bg=NAVY, highlightthickness=0)
        self.app = app
        self.car_x, self.off, self.color_i, self.R = -260, 0, 0, 500
        self.f_titulo = tkfont.Font(family="Segoe UI", size=40, weight="bold")
        self.f_chip = tkfont.Font(family="Segoe UI", size=10)

        self.btn_entrar = tk.Button(self, text="Ingresar al sistema", command=app.entrar, bg=ACC, fg="#1b1b1b",
                                    activebackground="#e0961c", relief="flat", bd=0, cursor="hand2",
                                    font=("Segoe UI", 13, "bold"), padx=38, pady=11)
        self.btn_entrar.bind("<Enter>", lambda e: self.btn_entrar.config(bg="#ffbd4a"))
        self.btn_entrar.bind("<Leave>", lambda e: self.btn_entrar.config(bg=ACC))
        peq = dict(bg="#245f80", fg="white", activebackground="#2d7499", activeforeground="white",
                   relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 10), padx=14, pady=6)
        self.btn_clave = tk.Button(self, text="🔑  Clave de acceso", command=app.configurar_clave, **peq)
        self.btn_pers = tk.Button(self, text="✏  Personalizar portada", command=app.personalizar, **peq)

        self.bind("<Configure>", lambda e: self.dibujar())
        self.after(40, self.animar)

    def refrescar(self):
        self.btn_entrar.config(text="🔒  Ingresar al sistema" if self.app.db.tiene_clave() else "Ingresar al sistema")
        self.dibujar()

    def dibujar(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 200 or h < 200:
            return
        self.delete("all")
        R = self.R = int(h * 0.80)
        rnd = random.Random(11)

        n = 48
        for i in range(n):
            col = mezclar("#06283c", NAVY2, i / (n - 1))
            self.create_rectangle(0, h * i / n, w, h * (i + 1) / n + 2, fill=col, outline=col)
        for _ in range(70):
            x, y = rnd.random() * w, rnd.random() * R * 0.55
            self.create_oval(x, y, x + 2, y + 2, fill="#cfe6f3", outline="")

        x = 0
        base = mezclar(NAVY2, "#000000", 0.55)
        while x < w:
            bw, bh = rnd.randint(50, 110), rnd.randint(int(R * .07), int(R * .19))
            self.create_rectangle(x, R - bh, x + bw, R, fill=base, outline="")
            for wy in range(R - bh + 10, R - 14, 18):
                for wx in range(x + 8, x + bw - 10, 16):
                    if rnd.random() < 0.3:
                        self.create_rectangle(wx, wy, wx + 6, wy + 8, fill="#b9a15a", outline="")
            x += bw + rnd.randint(2, 10)

        self.create_rectangle(0, R, w, h, fill="#1b2430", outline="")
        self.create_rectangle(0, R, w, R + 8, fill="#33445a", outline="")
        sx = int(w * 0.9)
        self.create_rectangle(sx - 3, R - 70, sx + 3, R + 8, fill="#9aa9b8", outline="")
        rrect(self, sx - 26, R - 118, sx + 26, R - 66, 8, fill="#1b6fd1", outline="white", width=2)
        self.create_text(sx, R - 92, text="P", fill="white", font=("Segoe UI", 26, "bold"))
        y_linea = R + (h - R) * 0.78
        for lx in range(-100, w + 200, 100):
            self.create_rectangle(lx, y_linea, lx + 56, y_linea + 5, fill="#e9eef5", outline="", tags="linea")
        self.off = 0

        cx = w / 2
        self.logo_portada(cx, R * 0.13)
        a, b = partir_nombre(self.app.db.cfg("nombre"))
        ancho = self.f_titulo.measure(a) + self.f_titulo.measure(b)
        x0, yt = cx - ancho / 2, R * 0.29
        self.create_text(x0, yt, text=a, anchor="w", fill="white", font=self.f_titulo)
        self.create_text(x0 + self.f_titulo.measure(a), yt, text=b, anchor="w", fill=ACC, font=self.f_titulo)
        self.create_text(cx, R * 0.43, text=self.app.db.cfg("subtitulo"), fill="#d6e6f0",
                         font=("Segoe UI", 12), width=min(560, w - 80), justify="center")
        self.chips(cx, R * 0.57, ["🅿 Mapa de espacios", "⚡ Entrada inmediata", "⏱ Hora automática", "🧾 Cobro y recibo"])
        self.create_window(cx, R * 0.70, window=self.btn_entrar)
        self.create_window(cx - 8, R * 0.83, window=self.btn_clave, anchor="e")
        self.create_window(cx + 8, R * 0.83, window=self.btn_pers, anchor="w")
        self.create_text(cx, h - 14, text=self.app.db.cfg("autor"), fill="#8fb2c7", font=("Segoe UI", 9))

        self.car_x = min(self.car_x, w + 40)
        self.dibujar_auto()

    def logo_portada(self, cx, cy):
        rrect(self, cx - 42, cy - 42, cx + 42, cy + 42, 20, fill=ACC, outline="white", width=3)
        self.create_text(cx, cy, text="P", fill=NAVY, font=("Segoe UI", 44, "bold"))

    def chips(self, cx, y, textos):
        anchos = [self.f_chip.measure(t) + 28 for t in textos]
        x = cx - (sum(anchos) + 10 * (len(textos) - 1)) / 2
        for t, a in zip(textos, anchos):
            rrect(self, x, y - 14, x + a, y + 14, 10, fill="#245f80", outline="#3a86ad")
            self.create_text(x + a / 2, y, text=t, fill="white", font=self.f_chip)
            x += a + 10

    def dibujar_auto(self):
        h, R = self.winfo_height(), self.R
        s = max(0.7, min(1.0, (h - R) / 150))
        g = R + (h - R) * 0.58
        x0, color = self.car_x, self.COLORES_AUTO[self.color_i % len(self.COLORES_AUTO)]

        def p(dx, dy):
            return x0 + dx * s, g + dy * s

        def rect(a, b, r, **kw):
            (x1, y1), (x2, y2) = p(*a), p(*b)
            rrect(self, x1, y1, x2, y2, r * s, **kw)

        rect((0, -44), (180, -12), 12, fill=color, outline="", tags="auto")
        self.create_polygon(*p(28, -44), *p(54, -78), *p(126, -78), *p(152, -44),
                            fill=color, outline="", tags="auto")
        self.create_polygon(*p(38, -46), *p(58, -72), *p(88, -72), *p(88, -46),
                            fill="#bfe3f5", outline="", tags="auto")
        self.create_polygon(*p(94, -72), *p(122, -72), *p(142, -46), *p(94, -46),
                            fill="#bfe3f5", outline="", tags="auto")
        self.create_oval(*p(170, -36), *p(181, -26), fill="#ffe9a8", outline="", tags="auto")
        self.create_oval(*p(-1, -36), *p(7, -26), fill="#ff5a5a", outline="", tags="auto")
        for cxr in (40, 140):
            self.create_oval(*p(cxr - 17, -29), *p(cxr + 17, 5), fill="#0d0d0d", outline="", tags="auto")
            self.create_oval(*p(cxr - 7, -19), *p(cxr + 7, -5), fill="#c9d3de", outline="", tags="auto")

    def animar(self):
        try:
            if self.winfo_ismapped() and self.winfo_width() > 200:
                self.move("auto", 5, 0)
                self.car_x += 5
                self.move("linea", -8, 0)
                self.off += 8
                if self.off >= 100:
                    self.move("linea", 100, 0)
                    self.off -= 100
                if self.car_x > self.winfo_width() + 40:
                    self.delete("auto")
                    self.car_x = -260
                    self.color_i += 1
                    self.dibujar_auto()
            self.after(33, self.animar)
        except tk.TclError:
            pass


class MapaParqueo(tk.Frame):
    """Mapa con todos los espacios del parqueo. Clic en uno libre = entrada inmediata; en uno ocupado = salida."""
    CW, CH, GAP = 124, 88, 10

    def __init__(self, master, al_hacer_clic):
        super().__init__(master, bg=CARD)
        self.al_hacer_clic = al_hacer_clic
        self.datos = (0, {}, {})
        self.cv = tk.Canvas(self, bg="#f7fafd", highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=sb.set)
        self.cv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.cv.bind("<Configure>", lambda e: self.dibujar())
        self.cv.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.cv.bind("<Button-4>", lambda e: self.cv.yview_scroll(-1, "units"))
        self.cv.bind("<Button-5>", lambda e: self.cv.yview_scroll(1, "units"))

    def actualizar(self, capacidad, ocupados, tarifas):
        self.datos = (capacidad, ocupados, tarifas)
        self.dibujar()

    def dibujar(self):
        cap, ocup, tarifas = self.datos
        w = self.cv.winfo_width()
        if w < 60:
            return
        self.cv.delete("all")
        cols = max(1, (w - self.GAP) // (self.CW + self.GAP))
        ahora_dt = datetime.now()
        for n in range(1, cap + 1):
            fila, col = divmod(n - 1, cols)
            x = self.GAP + col * (self.CW + self.GAP)
            y = self.GAP + fila * (self.CH + self.GAP)
            tag, r = f"e{n}", ocup.get(n)
            if r is None:
                rrect(self.cv, x, y, x + self.CW, y + self.CH, 14, fill="#ffffff", outline="#7cc9a0",
                      width=2, dash=(5, 3), tags=(tag,))
                self.cv.create_text(x + 12, y + 8, text=str(n), anchor="nw", fill="#2e8b57",
                                    font=("Segoe UI", 11, "bold"), tags=(tag,))
                self.cv.create_text(x + self.CW / 2, y + 40, text="＋", fill="#7cc9a0",
                                    font=("Segoe UI", 22, "bold"), tags=(tag,))
                self.cv.create_text(x + self.CW / 2, y + 68, text="LIBRE", fill="#2e8b57",
                                    font=("Segoe UI", 9, "bold"), tags=(tag,))
            else:
                fondo, borde = COLOR_TIPO.get(r["tipo"], COLOR_TIPO["Otro"])
                m, _, total = info_cobro(r, tarifas, ahora_dt)
                rrect(self.cv, x, y, x + self.CW, y + self.CH, 14, fill=fondo, outline=borde, width=3, tags=(tag,))
                self.cv.create_text(x + 12, y + 8, text=str(n), anchor="nw", fill=INK,
                                    font=("Segoe UI", 11, "bold"), tags=(tag,))
                self.cv.create_text(x + self.CW - 12, y + 6, text=TIPOS.get(r["tipo"], "🚐"), anchor="ne",
                                    font=("Segoe UI Emoji", 16), tags=(tag,))
                self.cv.create_text(x + self.CW / 2, y + 48, text=r["placa"], fill=INK,
                                    font=("Segoe UI", 12, "bold"), tags=(tag,))
                self.cv.create_text(x + self.CW / 2, y + 68, text=f"{m // 60}h {m % 60:02d}m · ≈{money(total)}",
                                    fill=MUT, font=("Segoe UI", 8), tags=(tag,))
            self.cv.tag_bind(tag, "<Button-1>", lambda e, n=n: self.al_hacer_clic(n))
            self.cv.tag_bind(tag, "<Enter>", lambda e: self.cv.config(cursor="hand2"))
            self.cv.tag_bind(tag, "<Leave>", lambda e: self.cv.config(cursor=""))
        filas = (cap + cols - 1) // cols
        self.cv.configure(scrollregion=(0, 0, w, self.GAP + filas * (self.CH + self.GAP)))


# =====================================================================
#  Ventanas auxiliares
# =====================================================================
class Dialogo(tk.Toplevel):
    """Ventana modal. campos = [(clave, etiqueta, valor, opciones | '*' para clave | None)]"""
    def __init__(self, master, titulo, campos, al_guardar, extra=None, boton="Guardar"):
        super().__init__(master, bg=CARD)
        self.title(titulo)
        self.resizable(False, False)
        self.transient(master)
        self.al_guardar, self.vars = al_guardar, {}
        tk.Label(self, text=titulo, bg=CARD, fg=INK, font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(18, 10))
        for i, (k, et, val, ops) in enumerate(campos, start=1):
            tk.Label(self, text=et, bg=CARD, fg=MUT, font=("Segoe UI", 9)).grid(
                row=i, column=0, sticky="e", padx=(20, 8), pady=5)
            v = tk.StringVar(value=val)
            self.vars[k] = v
            if ops == "*":
                w = ttk.Entry(self, textvariable=v, width=40, show="•")
            elif ops:
                w = ttk.Combobox(self, textvariable=v, values=ops, state="readonly", width=38)
            else:
                w = ttk.Entry(self, textvariable=v, width=40)
            w.grid(row=i, column=1, padx=(0, 20), pady=5)
            if i == 1:
                w.focus_set()
        fila = tk.Frame(self, bg=CARD)
        fila.grid(row=len(campos) + 1, column=0, columnspan=2, sticky="e", padx=20, pady=(12, 18))
        if extra:
            ttk.Button(fila, text=extra[0], command=lambda: (extra[1](), self.destroy())).pack(side="left", padx=4)
        ttk.Button(fila, text="Cancelar", command=self.destroy).pack(side="left", padx=4)
        ttk.Button(fila, text=boton, style="Pri.TButton", command=self.guardar).pack(side="left", padx=4)
        self.bind("<Return>", lambda e: self.guardar())
        self.bind("<Escape>", lambda e: self.destroy())
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_rooty() + (master.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()

    def guardar(self):
        if self.al_guardar({k: v.get().strip() for k, v in self.vars.items()}, self) is not False:
            self.destroy()


class Recibo(tk.Toplevel):
    """Recibo de salida: se puede copiar o guardar como archivo de texto."""
    def __init__(self, master, texto, nombre_archivo):
        super().__init__(master, bg=CARD)
        self.title("🧾 Recibo de parqueo")
        self.resizable(False, False)
        self.transient(master)
        self.texto, self.nombre_archivo = texto, nombre_archivo
        t = tk.Text(self, width=46, height=22, font=("Consolas", 10), bg="#fffef8", relief="flat", padx=14, pady=12)
        t.insert("1.0", texto)
        t.config(state="disabled")
        t.pack(padx=18, pady=(18, 8))
        fila = tk.Frame(self, bg=CARD)
        fila.pack(fill="x", padx=18, pady=(0, 16))
        ttk.Button(fila, text="Cerrar", command=self.destroy).pack(side="right", padx=4)
        ttk.Button(fila, text="💾 Guardar", command=self.guardar).pack(side="right", padx=4)
        ttk.Button(fila, text="📋 Copiar", command=self.copiar).pack(side="right", padx=4)
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_rooty() + (master.winfo_height() - self.winfo_height()) // 4
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()

    def copiar(self):
        self.clipboard_clear()
        self.clipboard_append(self.texto)

    def guardar(self):
        ruta = filedialog.asksaveasfilename(parent=self, defaultextension=".txt", initialfile=self.nombre_archivo,
                                            filetypes=[("Texto", "*.txt")])
        if ruta:
            try:
                with open(ruta, "w", encoding="utf-8") as f:
                    f.write(self.texto)
            except OSError as e:
                messagebox.showerror("No se pudo guardar", str(e), parent=self)


# =====================================================================
#  Aplicación
# =====================================================================
class ParkControl:
    def __init__(self, root):
        self.root, self.db = root, BaseDatos()
        self.tarifas = self.db.tarifas()
        self.seg, self.tab_idx = 0, 0
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w, h = min(1280, sw - 40), min(840, sh - 90)
        root.geometry(f"{w}x{h}+{max((sw - w) // 2, 0)}+{max((sh - h) // 3, 0)}")
        root.minsize(min(1000, w), min(700, h))
        root.configure(bg=BG)
        self.estilos()
        self.cover = Portada(root, self)
        self.app = self.construir_app()
        self.refrescar_portada()
        self.mostrar_portada()
        self.tick()

    # ---------- estilos ----------
    def estilos(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TButton", font=("Segoe UI", 10), padding=(12, 7), background="#e7edf5", foreground=INK, borderwidth=0)
        s.map("TButton", background=[("active", "#d5dfec")])
        s.configure("Pri.TButton", background=PRI, foreground="white", font=("Segoe UI", 10, "bold"))
        s.map("Pri.TButton", background=[("active", PRI2)])
        s.configure("Ok.TButton", background=OK, foreground="white", font=("Segoe UI", 10, "bold"))
        s.map("Ok.TButton", background=[("active", "#17805a")])
        s.configure("Del.TButton", foreground=BAD)
        s.configure("Mini.TButton", padding=(8, 4), font=("Segoe UI", 9))
        s.configure("TEntry", padding=6, fieldbackground=BG)
        s.configure("TCombobox", padding=6, fieldbackground=BG)
        s.configure("Treeview", rowheight=30, font=("Segoe UI", 10), background=CARD, fieldbackground=CARD, borderwidth=0)
        s.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background=CARD, foreground=MUT, relief="flat")
        s.map("Treeview", background=[("selected", "#cfe6f3")], foreground=[("selected", INK)])
        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(18, 8), background="#e7edf5", foreground=MUT)
        s.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", PRI)])
        s.configure("Ocup.Horizontal.TProgressbar", troughcolor="#e3eaf2", background=ACC, thickness=14)

    # ---------- portada / clave ----------
    def refrescar_portada(self):
        n = self.db.cfg("nombre")
        self.root.title(f"{n} – Sistema de control de parqueo")
        if hasattr(self, "h_nombre"):
            self.h_nombre.config(text=n)
        self.cover.refrescar()

    def personalizar(self):
        campos = [("nombre", "Nombre del programa", self.db.cfg("nombre"), None),
                  ("subtitulo", "Descripción de la portada", self.db.cfg("subtitulo"), None),
                  ("autor", "Créditos (pie de portada)", self.db.cfg("autor"), None)]

        def guardar(d, ventana):
            if not d["nombre"]:
                messagebox.showwarning("Nombre vacío", "Escribe un nombre para el programa.", parent=ventana)
                return False
            for k in CAMPOS_PORTADA:
                self.db.set_cfg(k, d[k] or DEFAULTS[k])
            self.refrescar_portada()

        def restablecer():
            self.db.reset_cfg()
            self.refrescar_portada()
        Dialogo(self.root, "Personalizar portada", campos, guardar, extra=("Restablecer", restablecer))

    def entrar(self):
        if not self.db.tiene_clave():
            return self.mostrar_app()

        def guardar(d, ventana):
            if not self.db.verificar_clave(d["clave"]):
                messagebox.showwarning("Clave incorrecta", "La clave no es correcta. Inténtalo de nuevo.", parent=ventana)
                return False
            self.mostrar_app()
        Dialogo(self.root, "🔒 Acceso al sistema", [("clave", "Clave de acceso", "", "*")], guardar, boton="Entrar")

    def configurar_clave(self):
        tiene = self.db.tiene_clave()
        campos = ([("actual", "Clave actual", "", "*")] if tiene else []) + [
            ("nueva", "Nueva clave (vacía = quitar clave)", "", "*"), ("repetir", "Repite la nueva clave", "", "*")]

        def guardar(d, ventana):
            if tiene and not self.db.verificar_clave(d["actual"]):
                messagebox.showwarning("Clave incorrecta", "La clave actual no es correcta.", parent=ventana)
                return False
            if d["nueva"] != d["repetir"]:
                messagebox.showwarning("No coinciden", "Las dos claves nuevas no son iguales.", parent=ventana)
                return False
            if d["nueva"] and len(d["nueva"]) < 4:
                messagebox.showwarning("Clave muy corta", "Usa al menos 4 caracteres.", parent=ventana)
                return False
            self.db.poner_clave(d["nueva"])
            self.refrescar_portada()
            if d["nueva"]:
                messagebox.showinfo("Clave guardada", "Listo. Desde ahora se pedirá la clave al ingresar.", parent=ventana)
            elif tiene:
                messagebox.showinfo("Clave eliminada", "El sistema ya no pedirá clave al ingresar.", parent=ventana)
        Dialogo(self.root, "🔑 Clave de acceso", campos, guardar)

    # ---------- pantalla principal ----------
    def tarjeta(self, parent, col, clave, ico, titulo, color, fondo, comando=None, pista=""):
        parent.columnconfigure(col, weight=1, uniform="s")
        card = tk.Frame(parent, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 6, 0 if col == 3 else 6))
        tk.Label(card, text=ico, bg=fondo, fg=color, font=("Segoe UI Emoji", 16), width=2, pady=4).pack(side="left", padx=12, pady=10)
        centro = tk.Frame(card, bg=CARD)
        centro.pack(side="left")
        n = tk.Label(centro, text="0", bg=CARD, fg=INK, font=("Segoe UI", 18, "bold"))
        n.pack(anchor="w")
        tk.Label(centro, text=titulo, bg=CARD, fg=MUT, font=("Segoe UI", 9)).pack(anchor="w")
        if pista:
            tk.Label(centro, text=pista, bg=CARD, fg=color, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        if comando:
            def activar(w):
                w.configure(cursor="hand2")
                w.bind("<Button-1>", lambda e: comando())
                for hijo in w.winfo_children():
                    activar(hijo)
            activar(card)
            card.configure(highlightbackground=color)
        self.stat[clave] = n

    def construir_app(self):
        f = tk.Frame(self.root, bg=BG)
        self.estado = tk.Label(f, text="", bg=BG, font=("Segoe UI", 10, "bold"), anchor="w")
        self.estado.pack(side="bottom", fill="x", padx=22, pady=(0, 8))
        cont = tk.Frame(f, bg=BG)
        cont.pack(fill="both", expand=True, padx=22, pady=(14, 4))

        # encabezado
        h = tk.Frame(cont, bg=BG)
        h.pack(fill="x", pady=(0, 10))
        logo(h, 44, BG, PRI, PRI).pack(side="left")
        t = tk.Frame(h, bg=BG)
        t.pack(side="left", padx=12)
        self.h_nombre = tk.Label(t, text=self.db.cfg("nombre"), bg=BG, fg=INK, font=("Segoe UI", 16, "bold"))
        self.h_nombre.pack(anchor="w")
        self.reloj_lbl = tk.Label(t, text="", bg=BG, fg=MUT, font=("Segoe UI", 9))
        self.reloj_lbl.pack(anchor="w")
        ttk.Button(h, text="Portada", command=self.mostrar_portada).pack(side="right")
        ttk.Button(h, text="⚙ Capacidad", command=self.editar_capacidad).pack(side="right", padx=8)
        ttk.Button(h, text="💲 Tarifas", command=self.editar_tarifas).pack(side="right")

        # tarjetas de estadísticas (la primera da entrada inmediata)
        est = tk.Frame(cont, bg=BG)
        est.pack(fill="x", pady=(0, 10))
        self.stat = {}
        self.tarjeta(est, 0, "dentro", "🚘", "En parqueo ahora", "#c07a00", "#fdf0d9",
                     comando=self.entrada_rapida, pista="➕ Clic para dar entrada")
        self.tarjeta(est, 1, "libres", "🅿", "Espacios disponibles", "#1e9e6a", "#d9f1e7")
        self.tarjeta(est, 2, "sal", "🚪", "Salidas de hoy", "#7a5af8", "#e9e4fe")
        self.tarjeta(est, 3, "cobro", "💰", "Cobrado hoy", "#0b6e99", "#dcecf4")

        self.nb = ttk.Notebook(cont)
        self.nb.pack(fill="both", expand=True)
        self.tab_mapa = tk.Frame(self.nb, bg=CARD)
        self.tab_reg = tk.Frame(self.nb, bg=BG)
        self.tab_rep = tk.Frame(self.nb, bg=BG)
        self.nb.add(self.tab_mapa, text="🅿  Mapa del parqueo")
        self.nb.add(self.tab_reg, text="📋  Registro y cobros")
        self.nb.add(self.tab_rep, text="📊  Reportes")
        self.nb.bind("<<NotebookTabChanged>>", self.al_cambiar_tab)
        self.construir_mapa(self.tab_mapa)
        self.construir_registro(self.tab_reg)
        self.construir_reportes(self.tab_rep)
        return f

    def al_cambiar_tab(self, _e=None):
        self.tab_idx = self.nb.index("current")
        self.refrescar()
        if self.tab_idx == 2:
            self.refrescar_reporte()

    # ----- pestaña 1: mapa -----
    def construir_mapa(self, tab):
        top = tk.Frame(tab, bg=CARD)
        top.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(top, text="💲  Precio por hora", bg=CARD, fg=INK, font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 10))
        ttk.Button(top, text="✏ Editar tarifas", style="Mini.TButton", command=self.editar_tarifas).pack(side="right")
        self.fr_tarifas = tk.Frame(top, bg=CARD)
        self.fr_tarifas.pack(side="left", fill="x", expand=True)

        oc = tk.Frame(tab, bg=CARD)
        oc.pack(fill="x", padx=14, pady=(2, 4))
        self.lbl_ocup = tk.Label(oc, text="", bg=CARD, fg=INK, font=("Segoe UI", 10, "bold"), width=34, anchor="w")
        self.lbl_ocup.pack(side="left")
        self.barra = ttk.Progressbar(oc, style="Ocup.Horizontal.TProgressbar", maximum=100, mode="determinate")
        self.barra.pack(side="left", fill="x", expand=True)
        tk.Label(tab, text="Toca un espacio LIBRE para dar entrada al instante (hora automática) "
                           "o un espacio OCUPADO para registrar la salida y cobrar.",
                 bg=CARD, fg=MUT, font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=14, pady=(0, 6))
        self.mapa = MapaParqueo(tab, self.clic_espacio)
        self.mapa.pack(fill="both", expand=True, padx=14, pady=(0, 12))

    # ----- pestaña 2: registro y cobros -----
    def construir_registro(self, tab):
        cont = tk.Frame(tab, bg=BG)
        cont.pack(fill="both", expand=True, pady=(10, 0))
        reg = tk.Frame(cont, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        reg.pack(fill="x", pady=(0, 10))
        for c in range(4):
            reg.columnconfigure(c, weight=1, uniform="f")
        tk.Label(reg, text="➕  Registrar vehículo", bg=CARD, fg=INK, font=("Segoe UI", 12, "bold")).grid(
            row=0, column=0, columnspan=4, sticky="w", padx=16, pady=(12, 6))
        self.v = {k: tk.StringVar() for k in ("nombre", "cedula", "telefono", "placa", "hora", "salida")}
        self.v_tipo = tk.StringVar(value="Carro")
        self.v_espacio = tk.StringVar(value="Auto")

        def campo(fila, col, texto, widget):
            tk.Label(reg, text=texto, bg=CARD, fg=MUT, font=("Segoe UI", 9)).grid(
                row=fila, column=col, sticky="w", padx=(16, 4))
            widget.grid(row=fila + 1, column=col, sticky="w", padx=(16, 4), pady=(0, 10))

        def hora_widget(var, texto_boton):
            fr = tk.Frame(reg, bg=CARD)
            ttk.Entry(fr, textvariable=var, width=7).pack(side="left")
            ttk.Button(fr, text=texto_boton, style="Mini.TButton",
                       command=lambda: var.set(ahora())).pack(side="left", padx=(6, 0))
            return fr

        self.entradas = []
        for col, (k, et, ancho) in enumerate([("nombre", "Nombre completo", 28), ("cedula", "Cédula", 16),
                                              ("telefono", "Teléfono", 16), ("placa", "Placa", 14)]):
            e = ttk.Entry(reg, textvariable=self.v[k], width=ancho)
            campo(1, col, et, e)
            self.entradas.append(e)
        self.entradas[1].bind("<FocusOut>", lambda e: self.formatear(self.v["cedula"], fmt_cedula))
        self.entradas[2].bind("<FocusOut>", lambda e: self.formatear(self.v["telefono"], fmt_tel))

        fr_tipo = tk.Frame(reg, bg=CARD)
        ttk.Combobox(fr_tipo, textvariable=self.v_tipo, values=list(TIPOS), state="readonly", width=14).pack(side="left")
        self.lbl_ico = tk.Label(fr_tipo, text=TIPOS["Carro"], bg=CARD, font=("Segoe UI Emoji", 18))
        self.lbl_ico.pack(side="left", padx=(8, 0))
        campo(3, 0, "Tipo de vehículo", fr_tipo)
        campo(3, 1, "Hora de entrada (HH:MM)", hora_widget(self.v["hora"], "⏱ Entrada"))
        campo(3, 2, "Hora de salida (vacía si sigue dentro)", hora_widget(self.v["salida"], "⏱ Salida"))
        self.cb_espacio = ttk.Combobox(reg, textvariable=self.v_espacio, values=["Auto"], state="readonly", width=10)
        campo(3, 3, "Espacio", self.cb_espacio)

        self.lbl_total = tk.Label(reg, text="", bg=CARD, fg=PRI, font=("Segoe UI", 12, "bold"), anchor="w")
        self.lbl_total.grid(row=5, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 12))
        bt = tk.Frame(reg, bg=CARD)
        bt.grid(row=5, column=2, columnspan=2, sticky="e", padx=16, pady=(0, 12))
        ttk.Button(bt, text="Limpiar", command=self.limpiar_form).pack(side="left", padx=(0, 6))
        ttk.Button(bt, text="⚡ Entrada ahora", style="Ok.TButton", command=lambda: self.registrar(auto=True)).pack(side="left", padx=(0, 6))
        ttk.Button(bt, text="➕ Registrar", style="Pri.TButton", command=self.registrar).pack(side="left")
        for e in self.entradas:
            e.bind("<Return>", lambda ev: self.registrar())
        for var in (self.v_tipo, self.v["hora"], self.v["salida"]):
            var.trace_add("write", lambda *a: self.actualizar_total())
        self.v_tipo.trace_add("write", lambda *a: self.lbl_ico.config(text=TIPOS.get(self.v_tipo.get(), "🚐")))

        lis = tk.Frame(cont, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        lis.pack(fill="both", expand=True)
        cab = tk.Frame(lis, bg=CARD)
        cab.pack(fill="x", padx=16, pady=(10, 6))
        tk.Label(cab, text="📋  Vehículos y cobros", bg=CARD, fg=INK, font=("Segoe UI", 12, "bold")).pack(side="left")
        self.v_busca = tk.StringVar()
        self.v_busca.trace_add("write", lambda *a: self.refrescar())
        ttk.Entry(cab, textvariable=self.v_busca, width=24).pack(side="right")
        tk.Label(cab, text="🔍 Buscar placa, nombre o cédula:", bg=CARD, fg=MUT, font=("Segoe UI", 9)).pack(side="right", padx=(0, 6))
        barra = tk.Frame(lis, bg=CARD)
        barra.pack(fill="x", padx=16, pady=(0, 8))
        ttk.Button(barra, text="🚪 Registrar salida y cobrar", style="Pri.TButton", command=self.registrar_salida).pack(side="left")
        ttk.Button(barra, text="⬇ Exportar CSV", command=lambda: self.exportar(self.db.listar(), "vehiculos_parqueo.csv")).pack(side="right")
        ttk.Button(barra, text="🗑 Eliminar", style="Del.TButton", command=self.eliminar).pack(side="right", padx=8)
        ttk.Button(barra, text="✏ Editar", command=self.editar).pack(side="right")
        marco = tk.Frame(lis, bg=CARD)
        marco.pack(fill="both", expand=True, padx=16, pady=(0, 14))
        cols = (("n", "#", 34, "center"), ("esp", "ESP.", 46, "center"), ("placa", "PLACA", 80, "w"),
                ("tipo", "TIPO", 118, "w"), ("nombre", "NOMBRE", 140, "w"), ("cedula", "CÉDULA", 105, "w"),
                ("tel", "TELÉFONO", 98, "w"), ("hora", "ENTRADA", 66, "center"), ("salida", "SALIDA", 82, "center"),
                ("tiempo", "TIEMPO", 90, "center"), ("total", "TOTAL", 92, "e"))
        self.tv = ttk.Treeview(marco, columns=[c[0] for c in cols], show="headings", selectmode="browse")
        for c, t, w, a in cols:
            self.tv.heading(c, text=t, anchor=a)
            self.tv.column(c, width=w, minwidth=30, anchor=a, stretch=c in ("nombre", "tipo"))
        sb = ttk.Scrollbar(marco, orient="vertical", command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        self.tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tv.tag_configure("par", background="#f7fafd")
        self.tv.tag_configure("dentro", foreground="#b06a00")
        self.tv.bind("<Double-1>", lambda e: self.editar())
        self.tv.bind("<Delete>", lambda e: self.eliminar())

    # ----- pestaña 3: reportes -----
    def construir_reportes(self, tab):
        cont = tk.Frame(tab, bg=BG)
        cont.pack(fill="both", expand=True, pady=(10, 0))
        ctl = tk.Frame(cont, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        ctl.pack(fill="x", pady=(0, 10))
        tk.Label(ctl, text="📊  Reporte del día", bg=CARD, fg=INK, font=("Segoe UI", 12, "bold")).pack(side="left", padx=16, pady=12)
        self.v_fecha = tk.StringVar(value=hoy())
        ttk.Button(ctl, text="⬇ Exportar el día (CSV)", command=self.exportar_dia).pack(side="right", padx=12)
        ttk.Button(ctl, text="Hoy", style="Mini.TButton", command=lambda: self.ir_a_fecha(hoy())).pack(side="right", padx=4)
        ttk.Button(ctl, text="▶", style="Mini.TButton", command=lambda: self.mover_fecha(1)).pack(side="right", padx=2)
        e = ttk.Entry(ctl, textvariable=self.v_fecha, width=12, justify="center")
        e.pack(side="right", padx=2)
        e.bind("<Return>", lambda ev: self.refrescar_reporte())
        ttk.Button(ctl, text="◀", style="Mini.TButton", command=lambda: self.mover_fecha(-1)).pack(side="right", padx=2)
        tk.Label(ctl, text="Fecha (AAAA-MM-DD):", bg=CARD, fg=MUT, font=("Segoe UI", 9)).pack(side="right", padx=(0, 6))

        est = tk.Frame(cont, bg=BG)
        est.pack(fill="x", pady=(0, 10))
        for i, (k, ico, tit, c, cl) in enumerate([("r_ent", "⬇", "Entradas del día", "#0b6e99", "#dcecf4"),
                                                  ("r_sal", "⬆", "Salidas del día", "#7a5af8", "#e9e4fe"),
                                                  ("r_ing", "💰", "Ingresos del día", "#1e9e6a", "#d9f1e7"),
                                                  ("r_prom", "⏱", "Tiempo promedio", "#c07a00", "#fdf0d9")]):
            self.tarjeta(est, i, k, ico, tit, c, cl)

        cuerpo = tk.Frame(cont, bg=BG)
        cuerpo.pack(fill="both", expand=True)
        izq = tk.Frame(cuerpo, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        izq.pack(side="left", fill="y", padx=(0, 10))
        tk.Label(izq, text="Por tipo de vehículo", bg=CARD, fg=INK, font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(10, 6))
        self.tv_tipo = ttk.Treeview(izq, columns=("tipo", "ent", "sal", "ing"), show="headings", height=7)
        for c, t, w, a in (("tipo", "TIPO", 120, "w"), ("ent", "ENTRADAS", 70, "center"),
                           ("sal", "SALIDAS", 70, "center"), ("ing", "INGRESOS", 100, "e")):
            self.tv_tipo.heading(c, text=t, anchor=a)
            self.tv_tipo.column(c, width=w, anchor=a, stretch=False)
        self.tv_tipo.pack(padx=14, pady=(0, 14))
        der = tk.Frame(cuerpo, bg=CARD, highlightbackground=LINE, highlightthickness=1)
        der.pack(side="left", fill="both", expand=True)
        tk.Label(der, text="Salidas del día", bg=CARD, fg=INK, font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(10, 6))
        marco = tk.Frame(der, bg=CARD)
        marco.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        cols = (("placa", "PLACA", 80, "w"), ("tipo", "TIPO", 110, "w"), ("nombre", "NOMBRE", 130, "w"),
                ("hora", "ENTRADA", 70, "center"), ("salida", "SALIDA", 70, "center"),
                ("tiempo", "TIEMPO", 90, "center"), ("total", "TOTAL", 90, "e"))
        self.tv_rep = ttk.Treeview(marco, columns=[c[0] for c in cols], show="headings")
        for c, t, w, a in cols:
            self.tv_rep.heading(c, text=t, anchor=a)
            self.tv_rep.column(c, width=w, minwidth=30, anchor=a, stretch=c == "nombre")
        sb = ttk.Scrollbar(marco, orient="vertical", command=self.tv_rep.yview)
        self.tv_rep.configure(yscrollcommand=sb.set)
        self.tv_rep.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    # ---------- navegación ----------
    def mostrar_portada(self):
        self.app.pack_forget()
        self.cover.pack(fill="both", expand=True)

    def mostrar_app(self):
        self.cover.pack_forget()
        self.app.pack(fill="both", expand=True)
        self.v["hora"].set(ahora())
        self.refrescar_tarifas()
        self.refrescar()
        self.actualizar_total()

    def tick(self):
        """Reloj en pantalla; actualiza el tiempo en curso y cada 30 s los cobros y el mapa."""
        self.seg += 1
        self.reloj_lbl.config(text=datetime.now().strftime("%d/%m/%Y   🕒 %H:%M:%S"))
        if self.app.winfo_ismapped():
            if self.tab_idx == 1:
                self.actualizar_total()
            if self.seg % 30 == 0:
                self.refrescar()
        self.root.after(1000, self.tick)

    # ---------- utilidades de pantalla ----------
    def aviso(self, texto, ok=True):
        self.estado.config(text=texto, fg=OK if ok else BAD)
        self.root.after(7000, lambda: self.estado.config(text=""))

    def formatear(self, var, fn):
        nuevo = fn(var.get())
        if nuevo:
            var.set(nuevo)

    def refrescar_tarifas(self):
        for w in self.fr_tarifas.winfo_children():
            w.destroy()
        for i, (tipo, ico) in enumerate(TIPOS.items()):
            self.fr_tarifas.columnconfigure(i % 3, weight=1, uniform="t")
            tk.Label(self.fr_tarifas, text=f"{ico}  {tipo}:  {money(self.tarifas[tipo])} / hora", bg="#eef4fa", fg=INK,
                     font=("Segoe UI", 9, "bold"), padx=10, pady=3, anchor="w").grid(
                row=i // 3, column=i % 3, sticky="ew", padx=3, pady=2)

    def actualizar_total(self):
        """Tiempo y total a pagar del formulario, en vivo (si no hay hora de salida cuenta hasta ahora)."""
        tipo = self.v_tipo.get()
        entrada = norm_hora(self.v["hora"].get())
        salida_txt = self.v["salida"].get().strip()
        if entrada is None:
            return self.lbl_total.config(text="Total a pagar: revisa la hora de entrada (HH:MM)")
        ini = a_dt(hoy(), entrada)
        if salida_txt:
            if norm_hora(salida_txt) is None:
                return self.lbl_total.config(text="Total a pagar: revisa la hora de salida (HH:MM)")
            fin, prefijo = salida_manual(hoy(), entrada, norm_hora(salida_txt)), "Total a pagar"
        else:
            fin, prefijo = datetime.now(), "En curso · total si sale ahora"
        m = minutos(ini, fin)
        horas, total = calcular_min(tipo, m, self.tarifas)
        self.lbl_total.config(text=f"{prefijo}: {money(total)}   ({fmt_duracion(m)} → {horas} h × "
                                   f"{money(self.tarifas.get(tipo, 0))})")

    def limpiar_form(self):
        for k in ("nombre", "cedula", "telefono", "placa", "salida"):
            self.v[k].set("")
        self.v["hora"].set(ahora())
        self.v_espacio.set("Auto")
        self.entradas[0].focus_set()

    def refrescar(self):
        todos = self.db.listar()
        cap, hoy_, ahora_dt = self.db.capacidad(), hoy(), datetime.now()
        activos = [r for r in todos if not r["salida"]]
        dentro = len(activos)
        sal_hoy = [r for r in todos if r["salida"] and (r["fecha_salida"] or fecha_de(r)) == hoy_]
        for k, val in (("dentro", str(dentro)), ("libres", str(max(0, cap - dentro))),
                       ("sal", str(len(sal_hoy))), ("cobro", money(sum(r["total"] for r in sal_hoy)))):
            self.stat[k].config(text=val)

        # mapa y ocupación
        ocupados = {r["espacio"]: r for r in activos if r["espacio"] > 0}
        self.mapa.actualizar(cap, ocupados, self.tarifas)
        pct = min(100, round(dentro * 100 / cap)) if cap else 0
        self.barra["value"] = pct
        sin_esp = sum(1 for r in activos if r["espacio"] == 0)
        extra = f"  ·  {sin_esp} sin espacio asignado" if sin_esp else ""
        self.lbl_ocup.config(text=f"Ocupación: {dentro} de {cap} espacios ({pct}%){extra}")
        libres = self.db.espacios_libres()
        self.cb_espacio.configure(values=["Auto"] + [str(n) for n in libres])

        # lista
        seleccion = self.tv.selection()
        self.tv.delete(*self.tv.get_children())
        num = {r["id"]: i for i, r in enumerate(todos, 1)}
        for r in self.db.listar(self.v_busca.get()):
            m, _, t = info_cobro(r, self.tarifas, ahora_dt)
            if r["salida"]:
                salida, total, tags = r["salida"], money(r["total"]), []
            else:
                salida, total, tags = "En parqueo", "≈ " + money(t), ["dentro"]
            if num[r["id"]] % 2 == 0:
                tags.append("par")
            self.tv.insert("", "end", iid=str(r["id"]), tags=tags, values=(
                num[r["id"]], r["espacio"] if (r["espacio"] and not r["salida"]) else "—", r["placa"],
                f'{TIPOS.get(r["tipo"], "🚐")}  {r["tipo"]}', r["nombre"] or "—", r["cedula"] or "—",
                r["telefono"] or "—", r["hora"], salida, fmt_duracion(m), total))
        for iid in seleccion:
            if self.tv.exists(iid):
                self.tv.selection_set(iid)
        if self.tab_idx == 2:
            self.refrescar_reporte()

    # ---------- entradas ----------
    def entrada_rapida(self, espacio=0):
        """Entrada inmediata: pide solo placa y tipo; la hora de entrada se pone automáticamente."""
        libres = self.db.espacios_libres()
        if not libres:
            return messagebox.showwarning("Parqueo lleno", "No hay espacios disponibles en este momento.")
        campos = [("placa", "Placa", "", None), ("tipo", "Tipo de vehículo", "Carro", list(TIPOS)),
                  ("espacio", "Espacio", str(espacio) if espacio else "Auto", ["Auto"] + [str(n) for n in libres]),
                  ("nombre", "Nombre (opcional)", "", None), ("cedula", "Cédula (opcional)", "", None),
                  ("telefono", "Teléfono (opcional)", "", None)]

        def guardar(d, ventana):
            hora = ahora()
            error, dat = validar(dict(placa=d["placa"], tipo=d["tipo"], nombre=d["nombre"], cedula=d["cedula"],
                                      telefono=d["telefono"], hora=hora, salida=""), estricto=False)
            if error:
                messagebox.showwarning("Datos incorrectos", error, parent=ventana)
                return False
            if self.db.hay_activo(dat["placa"]):
                messagebox.showwarning("Placa duplicada", "Esa placa ya está dentro del parqueo.", parent=ventana)
                return False
            esp = self.db.espacio_libre(int(d["espacio"]) if d["espacio"].isdigit() else 0)
            if not esp:
                messagebox.showwarning("Parqueo lleno", "No hay espacios disponibles.", parent=ventana)
                return False
            dat.update(fecha=hoy(), fecha_salida="", total=0, espacio=esp)
            self.db.insertar(dat)
            self.refrescar()
            self.aviso(f"⚡ Entrada registrada: {dat['placa']} a las {hora} en el espacio {esp}.")
        Dialogo(self.root, "⚡ Entrada inmediata", campos, guardar, boton="⚡ Dar entrada ahora")

    def clic_espacio(self, n):
        r = self.db.c.execute("SELECT id FROM vehiculos WHERE salida='' AND espacio=?", (n,)).fetchone()
        if r is None:
            self.entrada_rapida(n)
        else:
            self.salida_de(r["id"])

    def registrar(self, auto=False):
        d = {k: v.get() for k, v in self.v.items()}
        d["tipo"] = self.v_tipo.get()
        if auto or not d["hora"].strip():
            d["hora"] = ahora()
        if auto:
            d["salida"] = ""
        error, dat = validar(d, estricto=not auto)
        if error:
            return self.aviso(error, False)
        dat["fecha"] = hoy()
        if dat["salida"]:
            fin = salida_manual(dat["fecha"], dat["hora"], dat["salida"])
            m = minutos(a_dt(dat["fecha"], dat["hora"]), fin)
            dat.update(fecha_salida=fin.strftime(FMT_F), total=calcular_min(dat["tipo"], m, self.tarifas)[1], espacio=0)
        else:
            if self.db.hay_activo(dat["placa"]):
                return self.aviso("Esta placa ya está dentro del parqueo.", False)
            esp_txt = self.v_espacio.get()
            esp = self.db.espacio_libre(int(esp_txt) if esp_txt.isdigit() else 0)
            if not esp:
                return self.aviso("El parqueo está lleno: no hay espacios disponibles.", False)
            dat.update(fecha_salida="", total=0, espacio=esp)
        self.db.insertar(dat)
        if dat["salida"]:
            self.aviso(f"Vehículo registrado. Total a pagar: {money(dat['total'])}")
        else:
            self.aviso(f"Entrada registrada: {dat['placa']} a las {dat['hora']} en el espacio {dat['espacio']}.")
        self.limpiar_form()
        self.refrescar()

    # ---------- salidas, edición, eliminación ----------
    def seleccionado(self):
        sel = self.tv.selection()
        if not sel:
            messagebox.showinfo("Selecciona un vehículo", "Primero selecciona un vehículo de la lista.")
            return None
        return int(sel[0])

    def registrar_salida(self):
        vid = self.seleccionado()
        if vid is not None:
            self.salida_de(vid)

    def salida_de(self, vid):
        """Salida inmediata: pone la hora de salida automáticamente y calcula el total por el tiempo parqueado."""
        r = self.db.obtener(vid)
        if r is None:
            return
        if r["salida"]:
            return messagebox.showinfo("Ya salió", f"El vehículo {r['placa']} ya salió a las {r['salida']} "
                                                    f"y pagó {money(r['total'])}.")
        ahora_dt = datetime.now()
        m, horas, total = info_cobro(r, self.tarifas, ahora_dt)
        tarifa = self.tarifas.get(r["tipo"], 0)
        resumen = (f"Placa: {r['placa']}  ({r['tipo']})   Espacio: {r['espacio'] or '—'}\n"
                   f"Dueño: {r['nombre'] or '—'}\n"
                   f"Entrada: {fecha_de(r)} {r['hora']}\nSalida:  {ahora_dt.strftime('%Y-%m-%d %H:%M')}  (automática)\n"
                   f"Tiempo parqueado: {fmt_duracion(m)}  →  {horas} h × {money(tarifa)}\n\n"
                   f"TOTAL A PAGAR: {money(total)}\n\n¿Registrar la salida y cobrar?")
        if not messagebox.askyesno("🚪 Registrar salida y cobrar", resumen):
            return
        fecha_s, hora_s = ahora_dt.strftime(FMT_F), ahora_dt.strftime(FMT_H)
        self.db.registrar_salida(vid, hora_s, fecha_s, total)
        self.refrescar()
        self.aviso(f"🚪 Salida registrada: {r['placa']} a las {hora_s}. Total cobrado: {money(total)}")
        Recibo(self.root, texto_recibo(self.db.cfg("nombre"), r, fecha_s, hora_s, m, horas, tarifa, total),
               f"recibo_{r['placa']}_{fecha_s}.txt")

    def editar(self):
        vid = self.seleccionado()
        if vid is None:
            return
        r = self.db.obtener(vid)
        libres = [str(n) for n in self.db.espacios_libres()]
        campos = [("placa", "Placa", r["placa"], None), ("tipo", "Tipo de vehículo", r["tipo"], list(TIPOS)),
                  ("nombre", "Nombre completo", r["nombre"], None), ("cedula", "Cédula", r["cedula"], None),
                  ("telefono", "Teléfono", r["telefono"], None),
                  ("fecha", "Fecha de entrada (AAAA-MM-DD)", fecha_de(r), None),
                  ("hora", "Hora de entrada (HH:MM)", r["hora"], None),
                  ("fecha_salida", "Fecha de salida (vacía si sigue dentro)", r["fecha_salida"], None),
                  ("salida", "Hora de salida (vacía si sigue dentro)", r["salida"], None)]
        if not r["salida"]:
            campos.append(("espacio", "Espacio", str(r["espacio"]) if r["espacio"] else "Auto",
                           ["Auto"] + sorted(set(libres + ([str(r["espacio"])] if r["espacio"] else [])), key=int)))

        def guardar(d, ventana):
            error, dat = validar(d, estricto=False)
            if error:
                messagebox.showwarning("Datos incorrectos", error, parent=ventana)
                return False
            if not dat["salida"]:
                if self.db.hay_activo(dat["placa"], excluir=vid):
                    messagebox.showwarning("Placa duplicada", "Esa placa ya está dentro del parqueo.", parent=ventana)
                    return False
                pref = int(d["espacio"]) if d.get("espacio", "").isdigit() else 0
                esp = self.db.espacio_libre(pref, excluir=vid)
                if not esp:
                    messagebox.showwarning("Parqueo lleno", "No hay espacios disponibles.", parent=ventana)
                    return False
                dat.update(fecha_salida="", total=0, espacio=esp)
            else:
                fin = salida_manual(dat["fecha"], dat["hora"], dat["salida"]) if not dat["fecha_salida"] \
                    else a_dt(dat["fecha_salida"], dat["salida"])
                dat["fecha_salida"] = fin.strftime(FMT_F)
                m = minutos(a_dt(dat["fecha"], dat["hora"]), fin)
                dat.update(total=calcular_min(dat["tipo"], m, self.tarifas)[1], espacio=r["espacio"])
            self.db.actualizar(vid, dat)
            self.refrescar()
            self.aviso("Vehículo actualizado correctamente.")
        Dialogo(self.root, f"Editar vehículo {r['placa']}", campos, guardar)

    def eliminar(self):
        vid = self.seleccionado()
        if vid is None:
            return
        r = self.db.obtener(vid)
        if r and messagebox.askyesno("Eliminar vehículo", f"¿Eliminar el registro del vehículo {r['placa']}?"):
            self.db.eliminar(vid)
            self.refrescar()
            self.aviso("Registro eliminado correctamente.")

    # ---------- configuración ----------
    def editar_tarifas(self):
        campos = [(t, f"{ico}  {t}", f"{self.tarifas[t]:g}", None) for t, ico in TIPOS.items()]

        def guardar(d, ventana):
            nuevas = {}
            for t in TIPOS:
                try:
                    precio = float(d[t].replace(",", "."))
                    if precio <= 0 or precio > 1_000_000:
                        raise ValueError
                except ValueError:
                    messagebox.showwarning("Precio incorrecto", f"Escribe un precio válido para {t} (ej. 50).", parent=ventana)
                    return False
                nuevas[t] = precio
            self.db.set_tarifas(nuevas)
            self.tarifas = self.db.tarifas()
            self.refrescar_tarifas()
            self.refrescar()
            self.actualizar_total()
        Dialogo(self.root, "💲 Precio por hora (RD$)", campos, guardar)

    def editar_capacidad(self):
        def guardar(d, ventana):
            try:
                n = int(d["cap"])
                if not 1 <= n <= 500:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Cantidad incorrecta", "Escribe un número de espacios entre 1 y 500.", parent=ventana)
                return False
            minimo = self.db.max_espacio_activo()
            if n < minimo:
                messagebox.showwarning("No se puede reducir", f"El espacio {minimo} está ocupado ahora mismo. "
                                       f"La capacidad mínima en este momento es {minimo}.", parent=ventana)
                return False
            self.db.set_capacidad(n)
            self.refrescar()
            self.aviso(f"Capacidad actualizada: {n} espacios.")
        Dialogo(self.root, "⚙ Capacidad del parqueo",
                [("cap", "Cantidad total de espacios", str(self.db.capacidad()), None)], guardar)

    # ---------- reportes ----------
    def ir_a_fecha(self, f):
        self.v_fecha.set(f)
        self.refrescar_reporte()

    def mover_fecha(self, dias):
        f = norm_fecha(self.v_fecha.get()) or hoy()
        self.ir_a_fecha((datetime.strptime(f, FMT_F) + timedelta(days=dias)).strftime(FMT_F))

    def filas_del_dia(self, f):
        todos = self.db.listar()
        entradas = [r for r in todos if fecha_de(r) == f]
        salidas = [r for r in todos if r["salida"] and (r["fecha_salida"] or fecha_de(r)) == f]
        return entradas, salidas

    def refrescar_reporte(self):
        f = norm_fecha(self.v_fecha.get())
        if f is None:
            return self.aviso("La fecha debe tener el formato AAAA-MM-DD (ej. 2026-12-14).", False)
        self.v_fecha.set(f)
        entradas, salidas = self.filas_del_dia(f)
        ahora_dt = datetime.now()
        mins = [info_cobro(r, self.tarifas, ahora_dt)[0] for r in salidas]
        for k, val in (("r_ent", str(len(entradas))), ("r_sal", str(len(salidas))),
                       ("r_ing", money(sum(r["total"] for r in salidas))),
                       ("r_prom", fmt_duracion(round(sum(mins) / len(mins))) if mins else "—")):
            self.stat[k].config(text=val)
        self.tv_tipo.delete(*self.tv_tipo.get_children())
        for t, ico in TIPOS.items():
            e = sum(1 for r in entradas if r["tipo"] == t)
            s = [r for r in salidas if r["tipo"] == t]
            self.tv_tipo.insert("", "end", values=(f"{ico}  {t}", e, len(s), money(sum(r["total"] for r in s))))
        self.tv_rep.delete(*self.tv_rep.get_children())
        for r in salidas:
            m = info_cobro(r, self.tarifas, ahora_dt)[0]
            self.tv_rep.insert("", "end", values=(r["placa"], f'{TIPOS.get(r["tipo"], "🚐")}  {r["tipo"]}',
                                                  r["nombre"] or "—", r["hora"], r["salida"],
                                                  fmt_duracion(m), money(r["total"])))

    def exportar_dia(self):
        f = norm_fecha(self.v_fecha.get()) or hoy()
        entradas, salidas = self.filas_del_dia(f)
        vistos, filas = set(), []
        for r in entradas + salidas:
            if r["id"] not in vistos:
                vistos.add(r["id"])
                filas.append(r)
        self.exportar(sorted(filas, key=lambda r: r["id"]), f"reporte_parqueo_{f}.csv")

    def exportar(self, filas, nombre):
        ruta = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=nombre,
                                            filetypes=[("CSV (Excel)", "*.csv")])
        if not ruta:
            return
        try:
            with open(ruta, "w", newline="", encoding="utf-8-sig") as fh:
                w = csv.writer(fh)
                w.writerow(["N", "Fecha entrada", "Hora entrada", "Fecha salida", "Hora salida", "Espacio",
                            "Placa", "Tipo", "Nombre", "Cédula", "Teléfono", "Tiempo", "Total (RD$)"])
                ahora_dt = datetime.now()
                for i, r in enumerate(filas, 1):
                    m, _, t = info_cobro(r, self.tarifas, ahora_dt)
                    w.writerow([i, fecha_de(r), r["hora"], r["fecha_salida"] if r["salida"] else "",
                                r["salida"] or "En parqueo", r["espacio"] or "", r["placa"], r["tipo"], r["nombre"],
                                r["cedula"], r["telefono"], fmt_duracion(m),
                                f"{r['total']:g}" if r["salida"] else f"{t:g} (estimado)"])
        except OSError as e:
            return messagebox.showerror("No se pudo exportar", str(e))
        self.aviso("Archivo exportado correctamente.")


if __name__ == "__main__":
    if "--version" in sys.argv:
        print(f"ParkControl {__version__}")
        sys.exit(0)
    if "--reset-clave" in sys.argv:
        BaseDatos().poner_clave("")
        print("Clave eliminada. Ya puedes entrar al programa sin clave.")
        sys.exit(0)
    ventana = tk.Tk()
    ParkControl(ventana)
    ventana.mainloop()
