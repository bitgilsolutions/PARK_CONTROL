"""Recuperar la clave con un código de 6 dígitos enviado al correo del usuario."""
import secrets
from datetime import datetime, timedelta
from types import SimpleNamespace

from . import auditoria
from .auth import FMT_DT, Auth, hash_clave, verificar_hash

VIGENCIA = timedelta(minutes=10)
ESPERA = timedelta(seconds=60)
MAX_INTENTOS = 5
RESPUESTA = ("Si los datos son correctos, te enviamos un código de 6 dígitos al correo registrado. "
             "Vence en 10 minutos.")
INVALIDO = "El código no es válido o ya venció. Pide uno nuevo."
AGOTADO = "Demasiados intentos. Pide un código nuevo."


class Recuperacion:
    def __init__(self, con, correo):
        self.con = con
        self.correo = correo
        self.auth = Auth(con)

    def solicitar(self, identificador, ahora=None):
        """Envía el código. Si el usuario no existe o no tiene correo responde igual, para no revelarlo."""
        ahora = ahora or datetime.now()
        if not self.correo.configurado():
            raise ValueError("El envío de correo no está configurado. Pide a un administrador que lo configure "
                             "en Administración.")
        u = self.auth.buscar_activo(identificador)
        if u is None:
            return RESPUESTA
        ultimo = self.con.execute("SELECT creado FROM recuperaciones WHERE usuario_id=? ORDER BY id DESC LIMIT 1",
                                  (u["id"],)).fetchone()
        if ultimo and ahora - datetime.strptime(ultimo[0], FMT_DT) < ESPERA:
            return RESPUESTA
        codigo = f"{secrets.randbelow(10 ** 6):06d}"
        cur = self.con.execute(
            "INSERT INTO recuperaciones(usuario_id, codigo_hash, creado, expira) VALUES(?,?,?,?)",
            (u["id"], hash_clave(codigo), ahora.strftime(FMT_DT), (ahora + VIGENCIA).strftime(FMT_DT)))
        nuevo = cur.lastrowid
        self.con.commit()
        try:
            self.correo.enviar(u["correo"], "Código para restablecer tu clave de ParkControl",
                               f"Hola {u['nombre'] or u['usuario']},\n\nTu código para restablecer la clave es:\n\n"
                               f"    {codigo}\n\nVence en 10 minutos. Si no lo pediste, ignora este mensaje: "
                               "tu clave sigue igual.\n\nParkControl")
        except ValueError:
            self.con.execute("DELETE FROM recuperaciones WHERE id=?", (nuevo,))
            self.con.commit()
            raise
        self.con.execute("UPDATE recuperaciones SET usado=1 WHERE usuario_id=? AND id<>? AND usado=0", (u["id"], nuevo))
        self.con.commit()
        return RESPUESTA

    def restablecer(self, identificador, codigo, nueva, ahora=None):
        ahora = ahora or datetime.now()
        u = self.auth.buscar_activo(identificador)
        fila = None if u is None else self.con.execute(
            "SELECT * FROM recuperaciones WHERE usuario_id=? AND usado=0 ORDER BY id DESC LIMIT 1",
            (u["id"],)).fetchone()
        if fila is None:
            raise ValueError(INVALIDO)
        if ahora > datetime.strptime(fila["expira"], FMT_DT):
            raise ValueError("El código venció. Pide uno nuevo.")
        if fila["intentos"] >= MAX_INTENTOS:
            raise ValueError(AGOTADO)
        if not verificar_hash((codigo or "").strip(), fila["codigo_hash"]):
            intentos = fila["intentos"] + 1
            self.con.execute("UPDATE recuperaciones SET intentos=? WHERE id=?", (intentos, fila["id"]))
            self.con.commit()
            quedan = MAX_INTENTOS - intentos
            if quedan <= 0:
                raise ValueError(AGOTADO)
            raise ValueError(f"Código incorrecto. Te quedan {quedan} intento{'s' if quedan != 1 else ''}.")
        self.auth.cambiar_clave(u["id"], nueva)  # si la clave es débil falla aquí y el código sigue vigente
        self.con.execute("UPDATE recuperaciones SET usado=1 WHERE usuario_id=?", (u["id"],))
        self.con.commit()
        auditoria.registrar(self.con, SimpleNamespace(id=u["id"], parqueo_id=u["parqueo_id"] or 1),
                            "recuperar_clave", f"{u['usuario']} restableció su clave con un código", ahora)
