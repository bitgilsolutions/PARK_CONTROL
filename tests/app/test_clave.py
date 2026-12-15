import pytest

from parkcontrol_app.core.clave import evaluar


def cumple(r):
    return {x["texto"]: x["cumple"] for x in r["requisitos"]}


def test_clave_vacia_no_es_valida_y_tiene_fuerza_cero():
    r = evaluar("")
    assert r["valida"] is False and r["fuerza"] == 0 and r["etiqueta"] == ""
    assert "al menos 8 caracteres" in r["mensaje"]


def test_requisitos_obligatorios_y_recomendados():
    r = evaluar("abc")
    c = cumple(r)
    assert c["Al menos 8 caracteres"] is False and c["Una letra"] is True and c["Un número"] is False
    assert [x["obligatorio"] for x in r["requisitos"]] == [True, True, True, False, False, False, True]
    assert r["valida"] is False and r["fuerza"] == 1 and r["etiqueta"] == "Débil"


@pytest.mark.parametrize("clave, fuerza, etiqueta", [
    ("secreto1", 2, "Aceptable"),
    ("Secreto1", 3, "Buena"),
    ("Secreto1!", 4, "Excelente"),
    ("secreto12345", 3, "Buena"),
])
def test_fuerza_sube_con_los_requisitos_recomendados(clave, fuerza, etiqueta):
    r = evaluar(clave)
    assert r["valida"] is True and (r["fuerza"], r["etiqueta"]) == (fuerza, etiqueta) and r["mensaje"] == ""


@pytest.mark.parametrize("clave, trozo", [
    ("12345678", "letra"), ("abcdefgh", "número"), ("Ab1", "al menos 8"),
    ("password1", "común"), ("Contraseña1", "común"),
])
def test_claves_rechazadas_dicen_por_que(clave, trozo):
    r = evaluar(clave)
    assert r["valida"] is False and trozo in r["mensaje"]


def test_no_puede_contener_el_usuario():
    assert evaluar("admin1234", "admin")["valida"] is False
    assert "usuario" in evaluar("xxADMINxx9", "admin")["mensaje"]
    assert evaluar("secreto1", "admin")["valida"] is True
    assert evaluar("secreto1", "ab")["valida"] is True  # usuarios muy cortos no cuentan
