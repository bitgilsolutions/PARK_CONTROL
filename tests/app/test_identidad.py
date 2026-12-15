"""Identidad de la app: el ícono y el identificador propio de Windows para que la barra de tareas no muestre el de Python."""
import os

import pytest

from parkcontrol_app import main as arranque


class _Shell32:
    def __init__(self):
        self.recibido = None

    def SetCurrentProcessExplicitAppUserModelID(self, valor):
        self.recibido = valor
        return 0


class _WinDLL:
    def __init__(self):
        self.shell32 = _Shell32()


def test_en_windows_se_fija_el_identificador_propio():
    win = _WinDLL()
    assert arranque.fijar_id_windows(plataforma="win32", windll=win) is True
    assert win.shell32.recibido == arranque.APP_ID


def test_fuera_de_windows_no_hace_nada():
    win = _WinDLL()
    assert arranque.fijar_id_windows(plataforma="linux", windll=win) is False
    assert win.shell32.recibido is None


def test_un_fallo_de_windows_no_impide_abrir_la_app():
    class Roto:
        @property
        def shell32(self):
            raise OSError("sin shell32")
    assert arranque.fijar_id_windows(plataforma="win32", windll=Roto()) is False


def test_la_app_trae_logo_e_icono_multitamano():
    ico = arranque.ruta_icono()
    assert ico and os.path.isfile(ico) and ico.endswith("parkcontrol.ico")
    assert os.path.isfile(os.path.join(os.path.dirname(ico), "logo.png"))
    Image = pytest.importorskip("PIL.Image")
    tamanos = Image.open(ico).info["sizes"]
    assert {(16, 16), (32, 32), (48, 48), (256, 256)} <= set(tamanos)
