import re
from pathlib import Path

from parkcontrol_app.ui.viewmodels.prefs import FUENTES, MENUS, PALETAS, PrefsVM

THEME_QML = Path(__file__).parents[2] / "parkcontrol_app" / "ui" / "qml" / "Theme.qml"


def test_valores_por_defecto(con):
    p = PrefsVM(con).cargar()
    assert p == {"paleta": "esmeralda", "oscuro": True, "fuente": "Segoe UI", "menu": "izquierda"}


def test_guardar_y_recargar_tras_reiniciar(con):
    vm = PrefsVM(con)
    assert vm.guardar("paleta", "oceano") == ""
    assert vm.guardar("oscuro", False) == ""
    assert vm.guardar("fuente", "Verdana") == ""
    assert vm.guardar("menu", "abajo") == ""
    assert PrefsVM(con).cargar() == {"paleta": "oceano", "oscuro": False, "fuente": "Verdana", "menu": "abajo"}


def test_valores_invalidos_se_rechazan_y_no_cambian_nada(con):
    vm = PrefsVM(con)
    for clave, valor in (("paleta", "neon"), ("fuente", "<script>"), ("menu", "centro"), ("oscuro", "tal vez"),
                         ("otra", "x")):
        assert vm.guardar(clave, valor) != ""
    assert vm.cargar()["paleta"] == "esmeralda"


def test_valor_guardado_corrupto_cae_al_por_defecto(con):
    con.execute("INSERT INTO config(parqueo_id, clave, valor) VALUES(1, 'pref_paleta', 'borrada')")
    assert PrefsVM(con).cargar()["paleta"] == "esmeralda"


def test_restablecer(con):
    vm = PrefsVM(con)
    vm.guardar("paleta", "rosa")
    vm.restablecer()
    assert vm.cargar()["paleta"] == "esmeralda"


def test_cada_paleta_y_cada_posicion_existe_en_el_tema_qml():
    src = THEME_QML.read_text(encoding="utf-8")
    for clave in PALETAS:
        assert re.search(rf'"{clave}"\s*:', src), clave
    assert set(MENUS) == {"izquierda", "arriba", "abajo"} and "Segoe UI" in FUENTES
