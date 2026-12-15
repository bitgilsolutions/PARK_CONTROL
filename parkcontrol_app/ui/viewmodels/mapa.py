"""View-model del mapa del parqueo: un modelo de lista por espacio y los totales del día."""
from datetime import datetime

from PySide6.QtCore import (Property, QAbstractListModel, QModelIndex, QObject, QTimer, Qt,
                            Signal, Slot)

from parkcontrol_app.core.tiempo import money
from parkcontrol_app.services.parqueo import ParqueoService
from parkcontrol_app.services.reportes import reporte_dia

_ROLES = ("numero", "etiqueta", "clase", "zona", "ocupado", "placa", "tipo", "estado", "minutos", "total",
          "totalTexto", "tiempoTexto", "entradaTexto", "estadiaId")
_LIBRE = {"ocupado": False, "placa": "", "tipo": "", "estado": "libre", "minutos": 0, "total": 0,
          "totalTexto": "", "tiempoTexto": "", "entradaTexto": "", "estadiaId": 0}


def texto_tiempo(segundos):
    """0:00:30, 1:01:05 o, con días, 1d 03:05:09."""
    s = max(0, int(segundos))
    d, resto = divmod(s, 86400)
    h, resto = divmod(resto, 3600)
    m, seg = divmod(resto, 60)
    return f"{d}d {h:02d}:{m:02d}:{seg:02d}" if d else f"{h}:{m:02d}:{seg:02d}"


def _fila(v, ahora):
    base = {"numero": v.numero, "etiqueta": ParqueoService.etiqueta(v.numero), "clase": v.clase, "zona": v.zona}
    if v.estadia_id is None:
        return {**base, **_LIBRE}
    return {**base, "ocupado": True, "placa": v.placa, "tipo": v.tipo,
            "estado": v.estado, "minutos": v.minutos, "total": v.total, "totalTexto": money(v.total),
            "tiempoTexto": texto_tiempo((ahora - v.entrada).total_seconds()),
            "entradaTexto": v.entrada.strftime("%I:%M %p").lstrip("0").lower(), "estadiaId": v.estadia_id}


class MapaModel(QAbstractListModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._filas = []

    def roleNames(self):
        return {Qt.UserRole + 1 + i: n.encode() for i, n in enumerate(_ROLES)}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._filas)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._filas):
            return None
        i = role - Qt.UserRole - 1
        return self._filas[index.row()][_ROLES[i]] if 0 <= i < len(_ROLES) else None

    def actualizar(self, filas):
        """Reinicia solo si cambian los espacios; si no, avisa fila por fila de lo que cambió."""
        if [f["numero"] for f in filas] != [f["numero"] for f in self._filas]:
            self.beginResetModel()
            self._filas = filas
            self.endResetModel()
            return
        for i, nueva in enumerate(filas):
            if nueva != self._filas[i]:
                self._filas[i] = nueva
                ix = self.index(i, 0)
                self.dataChanged.emit(ix, ix)


class MapaVM(QObject):
    changed = Signal()

    def __init__(self, svc, reloj=datetime.now, auto=True, parent=None):
        super().__init__(parent)
        self._svc, self._reloj = svc, reloj
        self._model = MapaModel(self)
        self._zonas, self._libres, self._ocupados = [], 0, 0
        self._motor_libres, self._motor_ocupados = 0, 0
        self._salidas, self._cobrado = 0, 0
        self.refresh()
        self._timer = None
        if auto:
            self._timer = QTimer(self)
            self._timer.setInterval(1000)
            self._timer.timeout.connect(self.tick)
            self._timer.start()

    def _filas(self):
        ahora = self._reloj()
        vistas = self._svc.mapa(ahora)
        filas = [_fila(v, ahora) for v in vistas]
        zonas = []
        for f in filas:
            if f["zona"] not in zonas:
                zonas.append(f["zona"])
        self._zonas = zonas
        autos = [f for f in filas if f["clase"] == "vehiculo"]
        motores = [f for f in filas if f["clase"] == "motor"]
        self._ocupados = sum(1 for f in autos if f["ocupado"])
        self._libres = len(autos) - self._ocupados
        self._motor_ocupados = sum(1 for f in motores if f["ocupado"])
        self._motor_libres = len(motores) - self._motor_ocupados
        self._model.actualizar(filas)

    @Slot()
    def tick(self):
        self._filas()
        self.changed.emit()

    @Slot()
    def refresh(self):
        self._filas()
        r = reporte_dia(self._svc.con, self._reloj().strftime("%Y-%m-%d"), self._svc.pid)
        self._salidas, self._cobrado = r["salidas"], r["ingresos"]
        self.changed.emit()

    model = Property(QObject, lambda s: s._model, constant=True)
    zonas = Property("QVariantList", lambda s: s._zonas, notify=changed)
    libres = Property(int, lambda s: s._libres, notify=changed)
    ocupados = Property(int, lambda s: s._ocupados, notify=changed)
    capacidad = Property(int, lambda s: s._libres + s._ocupados, notify=changed)
    motorLibres = Property(int, lambda s: s._motor_libres, notify=changed)
    motorOcupados = Property(int, lambda s: s._motor_ocupados, notify=changed)
    motorCapacidad = Property(int, lambda s: s._motor_libres + s._motor_ocupados, notify=changed)
    salidasHoy = Property(int, lambda s: s._salidas, notify=changed)
    cobradoHoy = Property(float, lambda s: s._cobrado, notify=changed)
    cobradoHoyTexto = Property(str, lambda s: money(s._cobrado), notify=changed)
