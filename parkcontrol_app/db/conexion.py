"""Apertura de la base de datos SQLite."""
import sqlite3


def abrir(ruta):
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con
