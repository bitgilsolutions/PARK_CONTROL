from parkcontrol_app.core.recibo import texto_recibo
from parkcontrol_app.core.validacion import fmt_cedula, fmt_tel, solo_digitos, validar


def base(**kw):
    d = dict(placa="A123456", tipo="Carro", nombre="", cedula="", telefono="", hora="08:30", salida="")
    d.update(kw)
    return d


def test_cedula_11_digitos():
    assert fmt_cedula("00112345678") == "001-1234567-8"
    assert fmt_cedula("0011234567") is None


def test_telefono_acepta_prefijo_1():
    assert fmt_tel("18095551234") == "809-555-1234"
    assert fmt_tel("809-555-1234") == "809-555-1234"
    assert fmt_tel("12345") is None


def test_solo_digitos():
    assert solo_digitos("809-555 1234") == "8095551234"
    assert solo_digitos(None) == ""


def test_validar_entrada_rapida_solo_placa_y_tipo():
    err, dat = validar(base(), estricto=False)
    assert err is None and dat["placa"] == "A123456" and dat["hora"] == "08:30"


def test_validar_estricto_exige_nombre_cedula_telefono():
    err, _ = validar(base())
    assert "nombre" in err.lower()
    err, _ = validar(base(nombre="Ana"))
    assert "cédula" in err.lower()
    err, _ = validar(base(nombre="Ana", cedula="00112345678"))
    assert "teléfono" in err.lower()
    err, dat = validar(base(nombre="Ana", cedula="00112345678", telefono="8095551234"))
    assert err is None and dat["cedula"] == "001-1234567-8" and dat["telefono"] == "809-555-1234"


def test_validar_placa_a_mayusculas_y_sin_espacios_extra():
    err, dat = validar(base(placa="  ab   123 "), estricto=False)
    assert err is None and dat["placa"] == "AB 123"


def test_validar_placa_vacia_y_tipo_invalido():
    assert validar(base(placa="  "), estricto=False)[0] == "Escribe la placa del vehículo."
    assert validar(base(tipo="Bicicleta"), estricto=False)[0] == "Elige un tipo de vehículo."


def test_validar_hora_invalida():
    err, dat = validar(base(hora="25:00"), estricto=False)
    assert "HH:MM" in err and dat is None
    err, _ = validar(base(salida="99:99"), estricto=False)
    assert "salida" in err


def test_validar_fechas_opcionales():
    err, dat = validar(base(fecha="2026-12-5", fecha_salida=""), estricto=False)
    assert err is None and dat["fecha"] == "2026-12-05" and dat["fecha_salida"] == ""
    err, _ = validar(base(fecha="5/12/2026"), estricto=False)
    assert "AAAA-MM-DD" in err


def test_recibo_contiene_total_y_cabe_en_42_columnas():
    est = dict(placa="A1", tipo="Carro", espacio=7, nombre="Ana", cedula="001-1234567-8",
               telefono="809-555-1234", entrada="2026-12-14 08:00")
    txt = texto_recibo("ParkControl", est, "2026-12-14", "09:01", 61, 2, 50, 100)
    assert "TOTAL A PAGAR    : RD$100" in txt
    assert "Horas cobradas   : 2 h × RD$50" in txt
    assert "Entrada          : 2026-12-14 08:00" in txt
    assert all(len(l) <= 42 for l in txt.splitlines())
