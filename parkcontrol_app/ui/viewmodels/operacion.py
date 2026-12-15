"""Operación diaria para la interfaz: entradas, salidas con vista previa, recibo y búsqueda.

Cada operación que puede fallar devuelve el mensaje del servicio como texto ("" si salió bien), de modo
que los diálogos lo muestran sin cerrarse.
"""
from datetime import datetime
from PySide6.QtCore import Property, QObject, Signal, Slot

from ...core.cobro import TIPOS
from ...services.auth import PERMISOS
from ...core.tiempo import money
from ...services.exportar import exportar
from .mapa import texto_tiempo
from ._util import ruta_local

_CAMPOS = ("placa", "tipo", "nombre", "cedula", "telefono")
COLUMNAS_REGISTROS = [("placa", "Placa"), ("tipo", "Tipo"), ("nombre", "Cliente"), ("cedula", "Cédula"),
                      ("entrada", "Entrada"), ("salida", "Salida"), ("total", "Total (RD$)"), ("estado", "Estado")]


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

    @Slot(int, "QVariantMap", result="QVariantMap")
    def confirmarSalida(self, estadia_id, comprobante=None):
        """Cobra y cierra la estadía. `comprobante`: {tipo: "rnc"|"consumidor_final", rnc, razon}."""
        try:
            r = self._svc.salida(self._usuario(), estadia_id, ahora=self._reloj(),
                                 comprobante=dict(comprobante) if comprobante else None)
        except (ValueError, PermissionError) as e:
            return {"ok": False, "error": str(e)}
        self._hecho()
        return {"ok": True, "texto": r.texto, "total": r.total, "totalTexto": money(r.total),
                "minutos": r.minutos, "horas": r.horas}

    # ----- registros -----
    @staticmethod
    def _registro(f):
        anulado = bool(f["anulada"])
        return {"id": f["id"], "placa": f["placa"], "tipo": f["tipo"], "nombre": f["nombre"],
                "cedula": f["cedula"], "telefono": f["telefono"], "entrada": f["entrada"],
                "salida": "" if anulado else (f["salida"] or ""), "total": f["total"] or 0,
                "estado": "anulado" if anulado else ("dentro" if f["salida"] is None else "salió"),
                "motivo": f["anulada_motivo"], "eliminadoEn": f["eliminada_en"] or ""}

    @Slot(str, str, str, result="QVariantList")
    def buscar(self, filtro, desde="", hasta=""):
        try:
            return [self._registro(f) for f in self._svc.buscar(filtro, desde, hasta)]
        except ValueError:
            return []

    @Slot(int, "QVariantMap", result=str)
    def editar(self, estadia_id, datos):
        return self._ejecutar(lambda: self._svc.editar(self._usuario(), estadia_id, _texto(datos)))

    @Slot(int, result=str)
    def eliminar(self, estadia_id):
        return self._ejecutar(lambda: self._svc.eliminar(self._usuario(), estadia_id, ahora=self._reloj()))

    @Slot(int, str, result=str)
    def anular(self, estadia_id, motivo):
        return self._ejecutar(lambda: self._svc.anular(self._usuario(), estadia_id, motivo, ahora=self._reloj()))

    @Slot(result="QVariantList")
    def basurero(self):
        try:
            return [self._registro(f) for f in self._svc.basurero(self._usuario())]
        except PermissionError:
            return []

    @Slot(int, result=str)
    def restaurar(self, estadia_id):
        return self._ejecutar(lambda: self._svc.restaurar(self._usuario(), estadia_id))

    @Slot(str, str, str, str, str, result=str)
    def exportarRegistros(self, filtro, desde, hasta, formato, ruta):
        """PDF o Excel con lo que muestra la lista (misma búsqueda y fechas)."""
        try:
            if "reportes_completos" not in PERMISOS.get(self._usuario().rol if self._usuario() else "", frozenset()):
                raise PermissionError("No tienes permiso para realizar esta acción.")
            filas = [self._registro(f) for f in self._svc.buscar(filtro, desde, hasta)]
            rango = f"{desde or '…'} a {hasta or '…'}" if (desde or hasta) else "todas las fechas"
            exportar(formato, ruta_local(ruta), "Registros de parqueo", COLUMNAS_REGISTROS,
                     [dict(f, total=f["total"] if f["estado"] == "salió" else "") for f in filas],
                     [("Fechas", rango), ("Registros", str(len(filas)))])
        except (ValueError, PermissionError) as e:
            return str(e)
        return ""

    # ----- recibo -----
    @Slot(str, str, result=bool)
    def guardarRecibo(self, texto, ruta):
        """Guarda el recibo como .txt UTF-8. Acepta una ruta normal o una URL file:// (FileDialog)."""
        ruta = ruta_local(ruta)
        try:
            with open(ruta, "w", encoding="utf-8", newline="") as f:
                f.write(texto)
        except OSError:
            return False
        return True
