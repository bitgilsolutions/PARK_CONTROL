from datetime import datetime

from parkcontrol_app.core.cobro import (TARIFAS_INICIALES as T, TIPOS, InfoCobro, Politica,
                                        calcular, estado_tiempo, info_cobro)
from parkcontrol_app.core.tiempo import (fmt_duracion, minutos, money, norm_fecha, norm_hora,
                                         salida_manual)


def test_tipos_y_tarifas_iniciales():
    assert TIPOS == ("Motocicleta", "Carro", "Jeepeta", "SUV", "Camioneta", "Van", "Furgoneta", "Camión", "Tráiler", "Otro")
    assert T == {"Motocicleta": 25, "Carro": 50, "Jeepeta": 75, "SUV": 75, "Camioneta": 100, "Van": 100,
                 "Furgoneta": 100, "Camión": 150, "Tráiler": 250, "Otro": 50}


def test_calcular_minimo_una_hora():
    assert calcular("Carro", 0, T) == (1, 50)


def test_calcular_hora_exacta_no_suma():
    assert calcular("Carro", 60, T) == (1, 50)


def test_calcular_hora_iniciada():
    assert calcular("Carro", 61, T) == (2, 100)


def test_tolerancia_se_descuenta_una_vez():
    p = Politica(tolerancia_min=10)
    assert calcular("Carro", 65, T, p) == (1, 50)
    assert calcular("Carro", 71, T, p) == (2, 100)


def test_maximo_diario_por_dia_iniciado():
    p = Politica(maximo_diario=600)
    assert calcular("Camión", 1500, T, p) == (25, 1200)


def test_estadia_de_dos_dias_cobra_horas_iniciadas():
    ini = datetime(2026, 12, 10, 23, 30)
    fin = datetime(2026, 12, 12, 0, 10)
    assert minutos(ini, fin) == 1480
    info = info_cobro(ini, fin, fin, "Carro", T)
    assert info == InfoCobro(1480, 25, 1250)


def test_info_cobro_sin_salida_cuenta_hasta_ahora():
    ini = datetime(2026, 12, 14, 8, 0)
    ahora = datetime(2026, 12, 14, 9, 1)
    assert info_cobro(ini, None, ahora, "Jeepeta", T) == InfoCobro(61, 2, 150)


def test_salida_manual_cruza_medianoche():
    assert salida_manual("2026-12-10", "23:00", "01:00") == datetime(2026, 12, 11, 1, 0)


def test_minutos_nunca_negativo():
    assert minutos(datetime(2026, 12, 14, 10, 0), datetime(2026, 12, 14, 9, 0)) == 0


def test_normalizar_hora_y_fecha():
    assert norm_hora("8:30") == "08:30"
    assert norm_hora("25:00") is None
    assert norm_fecha("2026-12-5") == "2026-12-05"
    assert norm_fecha("14/12/2026") is None


def test_fmt_duracion_con_dias():
    assert fmt_duracion(125) == "2 h 05 min"
    assert fmt_duracion(1440 + 185) == "1 d 3 h 05 min"


def test_money_con_y_sin_centavos():
    assert money(1250) == "RD$1,250"
    assert money(12.5) == "RD$12.50"


def test_estado_tiempo_umbrales():
    assert estado_tiempo(59) == "normal"
    assert estado_tiempo(240) == "largo"
    assert estado_tiempo(720) == "excedido"
