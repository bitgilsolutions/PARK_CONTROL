"""Envío de correo por SMTP, con la configuración guardada en la tabla `config`."""
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import parseaddr

CAMPOS = {"host": "smtp_host", "puerto": "smtp_puerto", "usuario": "smtp_usuario", "clave": "smtp_clave",
          "seguridad": "smtp_seguridad", "remitente": "smtp_remitente"}
SEGURIDADES = ("starttls", "ssl", "ninguna")
_CORREO_RE = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")
_TIMEOUT = 15


def correo_valido(texto):
    return bool(_CORREO_RE.match((texto or "").strip()))


class Correo:
    def __init__(self, con, parqueo_id=1):
        self.con = con
        self.pid = parqueo_id

    def _cfg(self):
        return {r["clave"]: r["valor"] for r in self.con.execute(
            "SELECT clave, valor FROM config WHERE parqueo_id=? AND clave LIKE 'smtp_%'", (self.pid,))}

    def config(self):
        """La configuración para mostrarla: la clave del correo nunca sale, solo si existe."""
        c = self._cfg()
        return {"host": c.get("smtp_host", ""), "puerto": c.get("smtp_puerto", "587"),
                "usuario": c.get("smtp_usuario", ""), "seguridad": c.get("smtp_seguridad", "starttls"),
                "remitente": c.get("smtp_remitente", ""), "tieneClave": bool(c.get("smtp_clave"))}

    def configurado(self):
        c = self._cfg()
        return bool(c.get("smtp_host") and c.get("smtp_remitente"))

    def guardar(self, datos):
        host = str(datos.get("host") or "").strip()
        if not host:
            raise ValueError("Escribe el servidor de correo (por ejemplo smtp.gmail.com).")
        try:
            puerto = int(str(datos.get("puerto") or "").strip())
        except ValueError:
            puerto = 0
        if not 1 <= puerto <= 65535:
            raise ValueError("El puerto debe ser un número entre 1 y 65535 (por ejemplo 587).")
        seguridad = str(datos.get("seguridad") or "")
        if seguridad not in SEGURIDADES:
            raise ValueError("Elige el tipo de seguridad: STARTTLS, SSL o ninguna.")
        remitente = str(datos.get("remitente") or "").strip()
        if not correo_valido(parseaddr(remitente)[1]):
            raise ValueError("El remitente debe ser un correo válido (por ejemplo parqueo@midominio.com).")
        valores = {"smtp_host": host, "smtp_puerto": str(puerto), "smtp_seguridad": seguridad,
                   "smtp_usuario": str(datos.get("usuario") or "").strip(), "smtp_remitente": remitente}
        clave = str(datos.get("clave") or "")
        if clave:  # vacía = conservar la que ya estaba
            valores["smtp_clave"] = clave
        for k, v in valores.items():
            self.con.execute("INSERT OR REPLACE INTO config(parqueo_id, clave, valor) VALUES(?,?,?)", (self.pid, k, v))
        self.con.commit()

    def enviar(self, destino, asunto, cuerpo):
        if not self.configurado():
            raise ValueError("El envío de correo no está configurado. Un administrador debe configurarlo en Administración.")
        destino = (destino or "").strip()
        if not correo_valido(destino):
            raise ValueError("El correo del destinatario no es válido.")
        c = self._cfg()
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = c["smtp_remitente"], destino, asunto
        msg.set_content(cuerpo)
        host, puerto = c["smtp_host"], int(c.get("smtp_puerto") or 587)
        seguridad, usuario = c.get("smtp_seguridad", "starttls"), c.get("smtp_usuario", "")
        try:
            if seguridad == "ssl":
                servidor = smtplib.SMTP_SSL(host, puerto, timeout=_TIMEOUT, context=ssl.create_default_context())
            else:
                servidor = smtplib.SMTP(host, puerto, timeout=_TIMEOUT)
            with servidor as s:
                if seguridad == "starttls":
                    s.starttls(context=ssl.create_default_context())
                if usuario:
                    s.login(usuario, c.get("smtp_clave", ""))
                s.send_message(msg)
        except smtplib.SMTPAuthenticationError:
            raise ValueError("El servidor rechazó el usuario o la clave del correo.") from None
        except (smtplib.SMTPException, OSError):
            raise ValueError("No se pudo enviar el correo. Revisa la configuración o tu conexión a internet.") from None
