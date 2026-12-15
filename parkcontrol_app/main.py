"""Arranque de ParkControl 3.0."""
import os
import sys

from .db.conexion import abrir
from .db.migraciones import migrar

CARPETA_QML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "qml")
APP_ID = "BitGilSolutions.ParkControl.3"


def ruta_icono():
    """assets/parkcontrol.ico, tanto en el proyecto como dentro del .exe de PyInstaller (carpeta assets incluida)."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ico = os.path.join(base, "assets", "parkcontrol.ico")
    return ico if os.path.isfile(ico) else ""


def fijar_id_windows(plataforma=None, windll=None):
    """Da a la app su propio identificador en Windows: así la barra de tareas muestra el ícono de ParkControl
    y no el de Python. Si no es Windows o falla, la app abre igual."""
    if (plataforma or sys.platform) != "win32":
        return False
    try:
        if windll is None:
            import ctypes
            windll = ctypes.windll
        windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        return True
    except (OSError, AttributeError):
        return False


def ruta_db():
    """Junto al .exe (PyInstaller) o en la carpeta del proyecto; el mismo parkcontrol.db de la versión 2.0."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "parkcontrol.db")


def exponer(engine, **objetos):
    """Pone objetos de Python a disposición de QML y los mantiene vivos.

    QML no es dueño de lo que recibe con setContextProperty: si Python no guarda una referencia, el recolector
    de basura destruye el objeto y QML lo ve como null (listas vacías, botones que no responden).
    """
    for nombre, objeto in objetos.items():
        engine.rootContext().setContextProperty(nombre, objeto)
    engine._objetos_expuestos = dict(getattr(engine, "_objetos_expuestos", {}), **objetos)


def main(argv=None, ruta=None):
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QGuiApplication, QIcon
    from PySide6.QtQml import QQmlApplicationEngine
    from PySide6.QtQuickControls2 import QQuickStyle

    from .services.parqueo import ParqueoService
    from .ui.viewmodels.admin import AdminVM
    from .ui.viewmodels.mapa import MapaVM
    from .ui.viewmodels.operacion import OperacionVM
    from .ui.viewmodels.prefs import PrefsVM
    from .ui.viewmodels.session import SessionVM

    ruta = ruta or ruta_db()
    con = abrir(ruta)
    migrar(con, ruta)
    QQuickStyle.setStyle("Basic")
    fijar_id_windows()   # antes de crear la ventana
    app = QGuiApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("ParkControl")
    icono = ruta_icono()
    if icono:
        app.setWindowIcon(QIcon(icono))
    engine = QQmlApplicationEngine()
    sesion = SessionVM(con)
    servicio = ParqueoService(con)
    mapa = MapaVM(servicio)
    exponer(engine, session=sesion, mapa=mapa, operacion=OperacionVM(servicio, sesion, mapa),
            admin=AdminVM(con, servicio, sesion, mapa), prefs=PrefsVM(con))
    engine.load(QUrl.fromLocalFile(os.path.join(CARPETA_QML, "Main.qml")))
    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
