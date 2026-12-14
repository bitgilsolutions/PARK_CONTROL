"""Operación diaria para la interfaz: entradas, salidas con vista previa, recibo y búsqueda.

Cada operación que puede fallar devuelve el mensaje del servicio como texto ("" si salió bien), de modo
que los diálogos lo muestran sin cerrarse.
"""
from datetime import datetime
from urllib.parse import urlparse
from urllib.request import url2pathname

from PySide6.QtCore import Property, QObject, Signal, Slot

from ...core.cobro import TIPOS
from ...core.tiempo import money
from .mapa import texto_tiempo

_CAMPOS = ("placa", "tipo", "nombre", "cedula", "telefono")


def _texto(datos):
    return {k: str(datos.get(k) or "") for k in _CAMPOS}


class OperacionVM(QObject):
    operacionHecha = Signal()

    def __init__(self, svc, sesion, mapa=None, reloj=datetime.now, parent=None):
        super().__init__(parent)
        self._svc, self._sesion, self._mapa, self._reloj = svc, sesion, mapa, reloj

    # ----- helpers -----
    def _hecho(self):
        if self._mapa is not None:
            self._mapa.refresh()
        self.operacionHecha.emit()

    def _ejecutar(self, fn):
        """Corre fn() y devuelve "" si salió bien o el mensaje del error; refresca el mapa al terminar bien."""
        try:
            fn()
        except (ValueError, PermissionError) as e:
            return str(e)
        self._hecho()
        return ""

    def _usuario(self):
        return self._sesion.usuario_actual()

    tipos = Property("QVariantList", lambda s: list(TIPOS), constant=True)

    @Slot(str, result=float)
    def tarifaDe(self, tipo):
        return float(self._svc.tarifas().get(tipo, 0))

    # ----- entradas -----
    @Slot(str, str, int, result=str)
    def entradaRapida(self, placa, tipo, espacio):
        return self._ejecutar(lambda: self._svc.entrada(
            self._usuario(), {"placa": placa, "tipo": tipo}, espacio, ahora=self._reloj()))

    @Slot("QVariantMap", result=str)
    def entradaCompleta(self, datos):
        espacio = int(datos.get("espacio") or 0)
        return self._ejecutar(lambda: self._svc.entrada(
            self._usuario(), _texto(datos), espacio, ahora=self._reloj()))

    # ----- salidas -----
    @Slot(int, result="QVariantMap")
    def calcularSalida(self, estadia_id):
        ahora = self._reloj()
        try:
            p = self._svc.previsualizar_salida(estadia_id, ahora)
        except ValueError as e:
            return {"error": str(e)}
        return {"placa": p["placa"], "tipo": p["tipo"], "espacio": p["espacio"], "minutos": p["minutos"],
                "horas": p["horas"], "tarifa": p["tarifa"], "total": p["total"],
                "totalTexto": money(p["total"]), "tarifaTexto": money(p["tarifa"]),
                "tiempoTexto": texto_tiempo((ahora - p["entrada"]).total_seconds()),
                "entradaTexto": p["entrada"].strftime("%Y-%m-%d %H:%M")}

    @Slot(int, result="QVariantMap")
    def confirmarSalida(self, estadia_id):
        try:
            r = self._svc.salida(self._usuario(), estadia_id, ahora=self._reloj())
        except (ValueError, PermissionError) as e:
            return {"ok": False, "error": str(e)}
        self._hecho()
        return {"ok": True, "texto": r.texto, "total": r.total, "totalTexto": money(r.total),
                "minutos": r.minutos, "horas": r.horas}

    # ----- registros -----
    @Slot(str, result="QVariantList")
    def buscar(self, filtro):
        return [{"id": f["id"], "placa": f["placa"], "tipo": f["tipo"], "nombre": f["nombre"],
                 "cedula": f["cedula"], "telefono": f["telefono"], "entrada": f["entrada"],
                 "salida": f["salida"] or "", "total": f["total"] or 0,
                 "estado": "dentro" if f["salida"] is None else "salió"}
                for f in self._svc.buscar(filtro)]

    @Slot(int, "QVariantMap", result=str)
    def editar(self, estadia_id, datos):
        return self._ejecutar(lambda: self._svc.editar(self._usuario(), estadia_id, _texto(datos)))

    @Slot(int, result=str)
    def eliminar(self, estadia_id):
        return self._ejecutar(lambda: self._svc.eliminar(self._usuario(), estadia_id))

    # ----- recibo -----
    @Slot(str, str, result=bool)
    def guardarRecibo(self, texto, ruta):
        """Guarda el recibo como .txt UTF-8. Acepta una ruta normal o una URL file:// (FileDialog)."""
        if ruta.startswith("file:"):
            ruta = url2pathname(urlparse(ruta).path)
        try:
            with open(ruta, "w", encoding="utf-8", newline="") as f:
                f.write(texto)
        except OSError:
            return False
        return True
