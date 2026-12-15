"""Preferencias de apariencia de este equipo: paleta, modo claro/oscuro, fuente y posición del menú."""
from PySide6.QtCore import QObject, Signal, Slot

PALETAS = ("esmeralda", "oceano", "atardecer", "violeta", "carbon", "rosa",
           "turquesa", "lima", "rubi", "indigo", "cobre", "grafito")
FUENTES = ("Segoe UI", "Calibri", "Arial", "Verdana", "Trebuchet MS", "Tahoma", "Georgia", "Consolas")
MENUS = ("izquierda", "arriba", "abajo")
DEFECTO = {"paleta": "esmeralda", "oscuro": True, "fuente": "Segoe UI", "menu": "izquierda"}
_PERMITIDOS = {"paleta": PALETAS, "fuente": FUENTES, "menu": MENUS}


class PrefsVM(QObject):
    menuCambiado = Signal(str)   # la posición del menú cambió (desde el diálogo, el panel o el restablecer)

    def __init__(self, con, parent=None):
        super().__init__(parent)
        self._con = con

    def _leer(self, clave):
        f = self._con.execute("SELECT valor FROM config WHERE parqueo_id=1 AND clave=?", ("pref_" + clave,)).fetchone()
        return f[0] if f else None

    @Slot(result="QVariantMap")
    def cargar(self):
        r = dict(DEFECTO)
        for clave, validos in _PERMITIDOS.items():
            v = self._leer(clave)
            if v in validos:
                r[clave] = v
        if self._leer("oscuro") in ("0", "1"):
            r["oscuro"] = self._leer("oscuro") == "1"
        return r

    @Slot(str, "QVariant", result=str)
    def guardar(self, clave, valor):
        """Devuelve "" si se guardó, o el motivo del rechazo."""
        if clave == "oscuro":
            if not isinstance(valor, bool):
                return "El modo debe ser claro u oscuro."
            texto = "1" if valor else "0"
        elif clave in _PERMITIDOS:
            if valor not in _PERMITIDOS[clave]:
                return "Esa opción no existe."
            texto = valor
        else:
            return "Preferencia desconocida."
        self._con.execute("INSERT OR REPLACE INTO config(parqueo_id, clave, valor) VALUES(1, ?, ?)", ("pref_" + clave, texto))
        self._con.commit()
        if clave == "menu":
            self.menuCambiado.emit(texto)
        return ""

    @Slot()
    def restablecer(self):
        self._con.execute("DELETE FROM config WHERE parqueo_id=1 AND clave LIKE 'pref_%'")
        self._con.commit()
        self.menuCambiado.emit(DEFECTO["menu"])
