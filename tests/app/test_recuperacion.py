import re
import smtplib
from datetime import datetime, timedelta

import pytest

from parkcontrol_app.services import auditoria, correo
from parkcontrol_app.services.auth import Auth
from parkcontrol_app.services.recuperacion import Recuperacion

T0 = datetime(2026, 12, 14, 20, 0, 0)


class Buzon:
    """Sustituto del servicio de correo: guarda lo enviado."""
    def __init__(self, listo=True, falla=None):
        self.listo, self.falla, self.enviados = listo, falla, []

    def configurado(self):
        return self.listo

    def enviar(self, destino, asunto, cuerpo):
        if self.falla:
            raise ValueError(self.falla)
        self.enviados.append((destino, asunto, cuerpo))

    def ultimo_codigo(self):
        return re.search(r"\b(\d{6})\b", self.enviados[-1][2]).group(1)


@pytest.fixture
def buzon():
    return Buzon()


@pytest.fixture
def rec(con, buzon):
    Auth(con).crear_usuario("ana", "secreto1", "cajero", "Ana", correo="ana@ejemplo.com")
    Auth(con).crear_usuario("sin_correo", "secreto1", "cajero")
    return Recuperacion(con, buzon)


# ---------- correo en los usuarios ----------
def test_crear_usuario_valida_y_normaliza_el_correo(con):
    a = Auth(con)
    uid = a.crear_usuario("beto", "secreto1", "cajero", correo="  Beto@Ejemplo.COM ")
    assert con.execute("SELECT correo FROM usuarios WHERE id=?", (uid,)).fetchone()[0] == "beto@ejemplo.com"
    with pytest.raises(ValueError, match="correo"):
        a.crear_usuario("carla", "secreto1", "cajero", correo="no-es-correo")
    with pytest.raises(ValueError, match="en uso"):
        a.crear_usuario("dani", "secreto1", "cajero", correo="BETO@ejemplo.com")


def test_cambiar_y_quitar_correo(con):
    a = Auth(con)
    uid = a.crear_usuario("beto", "secreto1", "cajero")
    a.cambiar_correo(uid, "b@x.com")
    a.cambiar_correo(uid, "b@x.com")  # el mismo correo del mismo usuario no choca
    a.cambiar_correo(uid, "")
    assert con.execute("SELECT correo FROM usuarios WHERE id=?", (uid,)).fetchone()[0] == ""
    with pytest.raises(ValueError, match="correo"):
        a.cambiar_correo(uid, "mal")


def test_la_politica_de_claves_rige_en_el_servicio(con):
    a = Auth(con)
    with pytest.raises(ValueError, match="al menos 8"):
        a.crear_usuario("beto", "abc12", "cajero")
    with pytest.raises(ValueError, match="número"):
        a.crear_usuario("beto", "sololetras", "cajero")
    with pytest.raises(ValueError, match="usuario"):
        a.crear_usuario("beto", "beto12345", "cajero")
    uid = a.crear_usuario("beto", "secreto1", "cajero")
    with pytest.raises(ValueError, match="letra"):
        a.cambiar_clave(uid, "12345678")


# ---------- pedir el código ----------
def test_solicitar_envia_un_codigo_de_6_digitos_por_usuario_o_por_correo(rec, buzon):
    msg = rec.solicitar("ana", ahora=T0)
    assert "6 dígitos" in msg and "10 minutos" in msg
    destino, asunto, cuerpo = buzon.enviados[0]
    assert destino == "ana@ejemplo.com" and "ParkControl" in asunto and re.search(r"\b\d{6}\b", cuerpo)
    rec.solicitar("ANA@ejemplo.com", ahora=T0 + timedelta(minutes=2))
    assert len(buzon.enviados) == 2


def test_usuario_inexistente_o_sin_correo_recibe_la_misma_respuesta_y_no_se_envia_nada(rec, buzon):
    esperado = rec.solicitar("ana", ahora=T0)
    assert rec.solicitar("fantasma", ahora=T0) == esperado
    assert rec.solicitar("sin_correo", ahora=T0) == esperado
    assert rec.solicitar("", ahora=T0) == esperado
    assert len(buzon.enviados) == 1


def test_correo_sin_configurar_devuelve_mensaje_claro(con):
    r = Recuperacion(con, Buzon(listo=False))
    with pytest.raises(ValueError, match="no está configurado"):
        r.solicitar("ana", ahora=T0)


def test_no_se_reenvia_antes_de_un_minuto(rec, buzon):
    rec.solicitar("ana", ahora=T0)
    rec.solicitar("ana", ahora=T0 + timedelta(seconds=30))
    assert len(buzon.enviados) == 1
    rec.solicitar("ana", ahora=T0 + timedelta(seconds=61))
    assert len(buzon.enviados) == 2


def test_usuario_desactivado_no_recibe_codigo(con, rec, buzon):
    Auth(con).activar(con.execute("SELECT id FROM usuarios WHERE usuario='ana'").fetchone()[0], False)
    rec.solicitar("ana", ahora=T0)
    assert buzon.enviados == []


def test_fallo_de_envio_devuelve_el_mensaje_y_no_deja_codigo(con, rec):
    r = Recuperacion(con, Buzon(falla="No se pudo enviar el correo."))
    with pytest.raises(ValueError, match="No se pudo enviar"):
        r.solicitar("ana", ahora=T0)
    assert con.execute("SELECT COUNT(*) FROM recuperaciones").fetchone()[0] == 0


# ---------- restablecer ----------
def test_restablecer_cambia_la_clave_desbloquea_audita_y_el_codigo_sirve_una_vez(con, rec, buzon):
    for _ in range(5):
        Auth(con).login("ana", "mala")  # la cuenta queda bloqueada
    rec.solicitar("ana", ahora=T0)
    codigo = buzon.ultimo_codigo()
    rec.restablecer("ana", codigo, "NuevaClave1!", ahora=T0 + timedelta(minutes=3))
    assert Auth(con).login("ana", "NuevaClave1!") is not None
    assert Auth(con).login("ana", "secreto1") is None
    assert "recuperar_clave" in [f["accion"] for f in auditoria.listar(con)]
    with pytest.raises(ValueError, match="no es válido"):
        rec.restablecer("ana", codigo, "OtraClave2!", ahora=T0 + timedelta(minutes=4))


def test_codigo_incorrecto_descuenta_intentos_y_se_invalida_al_quinto(rec, buzon):
    rec.solicitar("ana", ahora=T0)
    bueno = buzon.ultimo_codigo()
    malo = "000000" if bueno != "000000" else "111111"
    with pytest.raises(ValueError, match="Te quedan 4"):
        rec.restablecer("ana", malo, "NuevaClave1!", ahora=T0)
    for _ in range(3):
        with pytest.raises(ValueError):
            rec.restablecer("ana", malo, "NuevaClave1!", ahora=T0)
    with pytest.raises(ValueError, match="Demasiados intentos"):
        rec.restablecer("ana", malo, "NuevaClave1!", ahora=T0)
    with pytest.raises(ValueError, match="Demasiados intentos"):
        rec.restablecer("ana", bueno, "NuevaClave1!", ahora=T0)


def test_codigo_vencido_no_sirve(rec, buzon):
    rec.solicitar("ana", ahora=T0)
    with pytest.raises(ValueError, match="venció"):
        rec.restablecer("ana", buzon.ultimo_codigo(), "NuevaClave1!", ahora=T0 + timedelta(minutes=10, seconds=1))


def test_clave_debil_no_gasta_el_codigo(con, rec, buzon):
    rec.solicitar("ana", ahora=T0)
    codigo = buzon.ultimo_codigo()
    with pytest.raises(ValueError, match="letra"):
        rec.restablecer("ana", codigo, "12345678", ahora=T0)
    rec.restablecer("ana", codigo, "NuevaClave1!", ahora=T0)
    assert Auth(con).login("ana", "NuevaClave1!") is not None


def test_un_codigo_nuevo_anula_el_anterior(rec, buzon):
    rec.solicitar("ana", ahora=T0)
    viejo = buzon.ultimo_codigo()
    rec.solicitar("ana", ahora=T0 + timedelta(minutes=2))
    nuevo = buzon.ultimo_codigo()
    if viejo != nuevo:
        with pytest.raises(ValueError):
            rec.restablecer("ana", viejo, "NuevaClave1!", ahora=T0 + timedelta(minutes=2))
    rec.restablecer("ana", nuevo, "NuevaClave1!", ahora=T0 + timedelta(minutes=2))


def test_restablecer_con_usuario_desconocido_o_sin_codigo_da_el_mismo_mensaje(rec):
    for ident in ("fantasma", "ana", ""):
        with pytest.raises(ValueError, match="no es válido"):
            rec.restablecer(ident, "123456", "NuevaClave1!", ahora=T0)


def test_el_codigo_se_guarda_cifrado(con, rec, buzon):
    rec.solicitar("ana", ahora=T0)
    assert buzon.ultimo_codigo() not in con.execute("SELECT codigo_hash FROM recuperaciones").fetchone()[0]


# ---------- envío por SMTP ----------
class FakeSMTP:
    instancias = []
    fallo = None

    def __init__(self, host, puerto, timeout=None, context=None):
        self.args, self.pasos, self.mensajes = (host, puerto, context is not None), [], []
        FakeSMTP.instancias.append(self)
        if FakeSMTP.fallo:
            raise FakeSMTP.fallo

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self, context=None):
        self.pasos.append("starttls")

    def login(self, u, c):
        self.pasos.append(("login", u, c))

    def send_message(self, m):
        self.mensajes.append(m)


@pytest.fixture
def smtp(monkeypatch):
    FakeSMTP.instancias, FakeSMTP.fallo = [], None
    monkeypatch.setattr(correo.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(correo.smtplib, "SMTP_SSL", FakeSMTP)
    return FakeSMTP


CFG = {"host": "smtp.ejemplo.com", "puerto": "587", "usuario": "yo@ejemplo.com", "clave": "claveSMTP",
       "seguridad": "starttls", "remitente": "ParkControl <yo@ejemplo.com>"}


def test_correo_no_esta_configurado_hasta_guardar(con):
    c = correo.Correo(con)
    assert c.configurado() is False
    with pytest.raises(ValueError, match="no está configurado"):
        c.enviar("a@x.com", "Hola", "Cuerpo")
    c.guardar(CFG)
    assert c.configurado() is True and c.config()["host"] == "smtp.ejemplo.com"
    assert "clave" not in c.config() and c.config()["tieneClave"] is True


def test_guardar_valida_los_campos(con):
    c = correo.Correo(con)
    for malo, trozo in (({"host": ""}, "servidor"), ({"puerto": "abc"}, "puerto"), ({"puerto": "70000"}, "puerto"),
                        ({"seguridad": "x"}, "seguridad"), ({"remitente": "sin-arroba"}, "remitente")):
        with pytest.raises(ValueError, match=trozo):
            c.guardar({**CFG, **malo})
    c.guardar(CFG)
    c.guardar({**CFG, "clave": ""})  # clave vacía = conservar la anterior
    assert c._cfg()["smtp_clave"] == "claveSMTP"


def test_enviar_usa_starttls_login_y_el_remitente(con, smtp):
    c = correo.Correo(con)
    c.guardar(CFG)
    c.enviar("ana@ejemplo.com", "Tu código", "Cuerpo con ñ")
    s = smtp.instancias[0]
    assert s.args[:2] == ("smtp.ejemplo.com", 587) and s.pasos == ["starttls", ("login", "yo@ejemplo.com", "claveSMTP")]
    m = s.mensajes[0]
    assert m["To"] == "ana@ejemplo.com" and m["Subject"] == "Tu código" and "ParkControl" in m["From"]
    assert "Cuerpo con ñ" in m.get_content()


def test_enviar_por_ssl_sin_login_si_no_hay_usuario(con, smtp):
    c = correo.Correo(con)
    c.guardar({**CFG, "puerto": "465", "seguridad": "ssl", "usuario": "", "clave": ""})
    c.enviar("ana@ejemplo.com", "x", "y")
    assert smtp.instancias[0].pasos == [] and smtp.instancias[0].args[1] == 465


def test_errores_de_envio_se_traducen(con, smtp):
    c = correo.Correo(con)
    c.guardar(CFG)
    smtp.fallo = smtplib.SMTPAuthenticationError(535, b"no")
    with pytest.raises(ValueError, match="rechazó el usuario o la clave"):
        c.enviar("a@x.com", "x", "y")
    smtp.fallo = OSError("sin red")
    with pytest.raises(ValueError, match="No se pudo enviar"):
        c.enviar("a@x.com", "x", "y")
    with pytest.raises(ValueError, match="correo del destinatario"):
        c.enviar("mal", "x", "y")
