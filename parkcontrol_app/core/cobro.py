"""Cálculo de cobro. Por defecto igual a ParkControl 2.0: se cobra cada hora iniciada (mínimo 1)."""
import math
from dataclasses import dataclass

from .tiempo import minutos

TIPOS = ("Motocicleta", "Carro", "Jeepeta", "SUV", "Camioneta", "Van", "Furgoneta", "Camión", "Tráiler", "Otro")
TARIFAS_INICIALES = {"Motocicleta": 25, "Carro": 50, "Jeepeta": 75, "SUV": 75, "Camioneta": 100, "Van": 100,
                     "Furgoneta": 100, "Camión": 150, "Tráiler": 250, "Otro": 50}


@dataclass(frozen=True)
class Politica:
    tolerancia_min: int = 0          # minutos que se descuentan una vez del tiempo total
    maximo_diario: float | None = None  # tope por cada día (24 h) iniciado


@dataclass(frozen=True)
class InfoCobro:
    minutos: int
    horas: int
    total: float


def calcular(tipo, m, tarifas, politica=Politica()):
    """Devuelve (horas_cobradas, total)."""
    cobrable = max(0, m - politica.tolerancia_min)
    horas = max(1, math.ceil(cobrable / 60))
    total = horas * tarifas.get(tipo, 0)
    if politica.maximo_diario is not None:
        total = min(total, politica.maximo_diario * max(1, math.ceil(m / 1440)))
    return horas, total


def info_cobro(entrada, salida, ahora, tipo, tarifas, politica=Politica()):
    """Si el vehículo sigue dentro (salida None) cuenta hasta `ahora`."""
    m = minutos(entrada, salida or ahora)
    horas, total = calcular(tipo, m, tarifas, politica)
    return InfoCobro(m, horas, total)


def estado_tiempo(m, largo_min=240, excedido_min=720):
    if m >= excedido_min:
        return "excedido"
    if m >= largo_min:
        return "largo"
    return "normal"
