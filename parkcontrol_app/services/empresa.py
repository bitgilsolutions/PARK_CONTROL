"""Datos de la empresa que compra el sistema: nombre, RNC, contacto, logo y modo de facturación."""
import os
import tempfile

from ..core.validacion import solo_digitos
from . import auditoria
from .auth import PERMISOS
from .imagenes import borrar_si_existe, copiar_imagen

CLAVES = ("nombre", "rnc", "direccion", "telefono", "logo", "fe_modo")
FE_MODOS = ("ninguno", "ncf", "ecf")   # reservado: hoy se factura sin comprobante fiscal electrónico
_MAX = {"nombre": 80, "direccion": 120, "telefono": 30}


class Empresa:
    def __init__(self, con, parqueo_id=1, carpeta=None):
        self.con, self.pid = con, parqueo_id
        if carpeta is None:
            en_uso = next((r[2] for r in con.execute("PRAGMA database_list") if r[1] == "main"), "")
            carpeta = os.path.dirname(os.path.abspath(en_uso)) if en_uso else os.path.join(tempfile.gettempdir(), "parkcontrol")
        self.carpeta = os.path.join(carpeta, "personalizacion")

    def _exigir(self, u):
        if u is None or "config" not in PERMISOS.get(u.rol, frozenset()):
            raise PermissionError("No tienes permiso para realizar esta acción.")

    def _leer(self, clave, defecto=""):
        f = self.con.execute("SELECT valor FROM config WHERE parqueo_id=? AND clave=?",
                             (self.pid, "empresa_" + clave)).fetchone()
        return f[0] if f else defecto

    def _poner(self, clave, valor):
        self.con.execute("INSERT OR REPLACE INTO config(parqueo_id, clave, valor) VALUES(?,?,?)",
                         (self.pid, "empresa_" + clave, valor))

    def datos(self):
        d = {c: self._leer(c) for c in CLAVES}
        d["fe_modo"] = d["fe_modo"] if d["fe_modo"] in FE_MODOS else "ninguno"
        if d["logo"] and not os.path.isfile(d["logo"]):
            d["logo"] = ""
        return d

    def guardar(self, u, datos):
        self._exigir(u)
        limpio = {}
        for clave in ("nombre", "direccion", "telefono"):
            if clave in datos:
                v = " ".join(str(datos[clave] or "").split())
                if len(v) > _MAX[clave]:
                    raise ValueError(f"El campo {clave} admite hasta {_MAX[clave]} caracteres.")
                limpio[clave] = v
        if "rnc" in datos:
            rnc = solo_digitos(str(datos["rnc"] or ""))
            if rnc and len(rnc) not in (9, 11):
                raise ValueError("El RNC debe tener 9 dígitos (o 11 si es una cédula).")
            limpio["rnc"] = rnc
        if "fe_modo" in datos:
            if datos["fe_modo"] not in FE_MODOS:
                raise ValueError("Ese modo de facturación no existe.")
            limpio["fe_modo"] = datos["fe_modo"]
        for k, v in limpio.items():
            self._poner(k, v)
        auditoria.registrar(self.con, u, "config_empresa", ", ".join(sorted(limpio)))

    def set_logo(self, u, origen):
        self._exigir(u)
        nuevo = copiar_imagen(origen, self.carpeta, "logo")
        anterior = self._leer("logo")
        self._poner("logo", nuevo)
        auditoria.registrar(self.con, u, "config_logo", os.path.basename(nuevo))
        borrar_si_existe(anterior)

    def quitar_logo(self, u):
        self._exigir(u)
        anterior = self._leer("logo")
        self._poner("logo", "")
        auditoria.registrar(self.con, u, "config_logo", "quitado")
        borrar_si_existe(anterior)
