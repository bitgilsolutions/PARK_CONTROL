"""Caja, reportes, administración y auditoría para la interfaz.

Todo lo que puede fallar devuelve "" si salió bien o el mensaje del error; las pantallas lo muestran sin cerrarse.
"""
import math
import os
import sqlite3
from datetime import datetime, timedelta
from PySide6.QtCore import QObject, Signal, Slot

from ...core.cobro import TIPOS
from ...core.tiempo import fmt_duracion, money, norm_fecha
from ...db.migraciones import respaldo
from ...services import auditoria
from ...services.auth import PERMISOS, Auth
from ...services.caja import CajaService
from ...services.correo import Correo
from ...services.parqueo import CAPACIDAD_MAX, CAPACIDAD_MOTORES_MAX
from ...services import dashboard as dash
from ...services.empresa import Empresa
from ...services.exportar import exportar
from ...services.reportes import exportar_csv, filas_dia, filas_rango, reporte_dia, reporte_rango
from ._util import a_url, ruta_local
from .session import ROLES_TEXTO, SECCIONES

_SIN_PERMISO = "No tienes permiso para realizar esta acción."
COLUMNAS_REPORTE = [("placa", "Placa"), ("tipo", "Tipo"), ("entrada", "Entrada"), ("salida", "Salida"),
                    ("minutos", "Minutos"), ("total", "Total (RD$)"), ("cajero", "Cajero"), ("factura", "Factura")]


def _entero(valor):
    """Entero estricto: acepta 25, 25.0 y "25"; rechaza 3.5, "", "abc" y booleanos."""
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float):
        return int(valor) if math.isfinite(valor) and valor == int(valor) else None
    if isinstance(valor, str):
        try:
            return int(valor.strip())
        except ValueError:
            return None
    return None


_ruta = ruta_local


class AdminVM(QObject):
    datosCambiados = Signal()
    turnoCambiado = Signal()
    empresaCambiada = Signal()

    def __init__(self, con, svc, sesion, mapa=None, reloj=datetime.now, parent=None):
        super().__init__(parent)
        self._con, self._svc, self._sesion, self._mapa, self._reloj = con, svc, sesion, mapa, reloj
        self._auth = Auth(con)
        self._caja = CajaService(con, svc.pid)
        self._correo = Correo(con, svc.pid)
        self._empresa = Empresa(con, svc.pid)

    # ----- helpers -----
    def _u(self):
        return self._sesion.usuario_actual()

    def _exigir(self, accion):
        if not self._auth.puede(self._u(), accion):
            raise PermissionError(_SIN_PERMISO)

    def _ejecutar(self, accion, fn, auditar=None):
        """Comprueba el permiso, corre fn() y audita. Devuelve "" o el mensaje de error."""
        try:
            self._exigir(accion)
            fn()
            if auditar:
                auditoria.registrar(self._con, self._u(), *auditar)
        except (ValueError, PermissionError, OSError, sqlite3.Error) as e:
            return str(e)
        self.datosCambiados.emit()
        return ""

    # ----- usuarios -----
    @Slot(result="QVariantList")
    def usuarios(self):
        if not self._auth.puede(self._u(), "usuarios"):
            return []
        yo = self._u().id
        return [{"id": f["id"], "usuario": f["usuario"], "nombre": f["nombre"], "rol": f["rol"],
                 "rolTexto": ROLES_TEXTO.get(f["rol"], f["rol"]), "activo": bool(f["activo"]),
                 "correo": f["correo"], "propio": f["id"] == yo}
                for f in self._con.execute("SELECT * FROM usuarios ORDER BY id")]

    @Slot("QVariantMap", result=str)
    def crearUsuario(self, datos):
        usuario, rol = str(datos.get("usuario") or ""), str(datos.get("rol") or "")
        return self._ejecutar("usuarios", lambda: self._auth.crear_usuario(
            usuario, str(datos.get("clave") or ""), rol, str(datos.get("nombre") or ""),
            correo=str(datos.get("correo") or "")),
            ("crear_usuario", f"{usuario.strip()} ({rol})"))

    @Slot(int, str, result=str)
    def cambiarRol(self, uid, rol):
        def hacer():
            if self._u() is not None and uid == self._u().id:
                raise ValueError("No puedes cambiar tu propio rol.")
            self._auth.cambiar_rol(uid, rol)
        return self._ejecutar("usuarios", hacer, ("cambiar_rol", f"usuario {uid} -> {rol}"))

    @Slot(int, bool, result=str)
    def activar(self, uid, activo):
        def hacer():
            if not activo and self._u() is not None and uid == self._u().id:
                raise ValueError("No puedes desactivar tu propia cuenta.")
            self._auth.activar(uid, activo)
        return self._ejecutar("usuarios", hacer, ("activar", f"usuario {uid} -> {'activo' if activo else 'inactivo'}"))

    @Slot(int, str, result=str)
    def resetClave(self, uid, nueva):
        return self._ejecutar("usuarios", lambda: self._auth.cambiar_clave(uid, nueva), ("reset_clave", f"usuario {uid}"))

    @Slot(int, str, result=str)
    def guardarCorreoUsuario(self, uid, correo):
        return self._ejecutar("usuarios", lambda: self._auth.cambiar_correo(uid, correo),
                              ("guardar_correo", f"usuario {uid}"))

    # ----- correo para recuperar claves -----
    @Slot(result="QVariantMap")
    def correoConfig(self):
        return self._correo.config() if self._auth.puede(self._u(), "config") else {}

    @Slot("QVariantMap", result=str)
    def guardarCorreoConfig(self, datos):
        return self._ejecutar("config", lambda: self._correo.guardar(dict(datos)), ("config_correo", "servidor de correo"))

    @Slot(str, result=str)
    def probarCorreo(self, destino):
        return self._ejecutar("config", lambda: self._correo.enviar(
            destino, "Prueba de ParkControl", "Si lees esto, el correo de ParkControl está bien configurado."))

    # ----- tarifas, capacidad, respaldo -----
    @Slot(result="QVariantMap")
    def tarifas(self):
        return {t: v for t, v in self._svc.tarifas().items()}

    @Slot(result="QVariantList")
    def tipos(self):
        return list(TIPOS)

    @Slot("QVariantMap", result=str)
    def guardarTarifas(self, tarifas):
        msg = self._ejecutar("config", lambda: self._svc.set_tarifas(self._u(), dict(tarifas)))
        if msg == "" and self._mapa is not None:
            self._mapa.refresh()
        return msg

    @Slot(result=int)
    def capacidad(self):
        return self._svc.capacidad()

    @Slot("QVariant", result=str)
    def guardarCapacidad(self, valor):
        def hacer():
            n = _entero(valor)
            if n is None:
                raise ValueError(f"La capacidad debe ser un número entero entre 1 y {CAPACIDAD_MAX}.")
            self._svc.set_capacidad(self._u(), n)
        msg = self._ejecutar("config", hacer)
        if msg == "" and self._mapa is not None:
            self._mapa.refresh()
        return msg

    @Slot(result=int)
    def capacidadMotores(self):
        return self._svc.capacidad_motores()

    @Slot("QVariant", result=str)
    def guardarCapacidadMotores(self, valor):
        def hacer():
            n = _entero(valor)
            if n is None:
                raise ValueError(f"Los espacios de motores deben ser un entero entre 0 y {CAPACIDAD_MOTORES_MAX}.")
            self._svc.set_capacidad_motores(self._u(), n)
        msg = self._ejecutar("config", hacer)
        if msg == "" and self._mapa is not None:
            self._mapa.refresh()
        return msg

    # ----- empresa (nombre, RNC, logo) -----
    @Slot(result="QVariantMap")
    def empresa(self):
        d = self._empresa.datos()
        return {**d, "logoUrl": a_url(d["logo"])}

    @Slot("QVariantMap", result=str)
    def guardarEmpresa(self, datos):
        msg = self._ejecutar("config", lambda: self._empresa.guardar(self._u(), dict(datos)))
        if msg == "":
            self.empresaCambiada.emit()
        return msg

    @Slot(str, result=str)
    def elegirLogo(self, ruta):
        msg = self._ejecutar("config", lambda: self._empresa.set_logo(self._u(), ruta_local(ruta)))
        if msg == "":
            self.empresaCambiada.emit()
        return msg

    @Slot(result=str)
    def quitarLogo(self):
        msg = self._ejecutar("config", lambda: self._empresa.quitar_logo(self._u()))
        if msg == "":
            self.empresaCambiada.emit()
        return msg

    @Slot(str, result=str)
    def respaldar(self, ruta):
        destino = _ruta(ruta)

        def hacer():
            if not destino:
                raise ValueError("Elige dónde guardar la copia.")
            en_uso = next((r[2] for r in self._con.execute("PRAGMA database_list") if r[1] == "main"), "")
            if en_uso and os.path.normcase(os.path.abspath(destino)) == os.path.normcase(os.path.abspath(en_uso)):
                raise ValueError("Elige un archivo distinto de la base de datos en uso.")
            try:
                respaldo(self._con, destino)
            except sqlite3.Error:
                raise ValueError("No se pudo crear la copia. Revisa que la carpeta exista y se pueda escribir.") from None
        return self._ejecutar("config", hacer, ("respaldo", os.path.basename(destino)))

    # ----- reportes -----
    @Slot(result=str)
    def hoy(self):
        return self._reloj().strftime("%Y-%m-%d")

    @Slot(str, int, result=str)
    def moverDia(self, fecha, delta):
        f = norm_fecha(fecha)
        if f is None:
            return self.hoy()
        return (datetime.strptime(f, "%Y-%m-%d") + timedelta(days=delta)).strftime("%Y-%m-%d")

    @Slot(str, result=bool)
    def fechaValida(self, texto):
        return not (texto or "").strip() or norm_fecha(texto) is not None

    @Slot(str, result="QVariantMap")
    def reporte(self, fecha):
        if not self._auth.puede(self._u(), "reportes_completos"):
            return {"error": _SIN_PERMISO}
        f = norm_fecha(fecha)
        if f is None:
            return {"error": "La fecha debe tener el formato AAAA-MM-DD."}
        r = reporte_dia(self._con, f, self._svc.pid)
        mayor = max(r["por_tipo"].values(), default=0)
        por_tipo = [{"tipo": t, "total": r["por_tipo"][t], "totalTexto": money(r["por_tipo"][t]),
                     "fraccion": (r["por_tipo"][t] / mayor) if mayor else 0.0}
                    for t in TIPOS if t in r["por_tipo"]]
        return {"fecha": f, "esHoy": f == self.hoy(), "entradas": r["entradas"], "salidas": r["salidas"],
                "ingresos": r["ingresos"], "ingresosTexto": money(r["ingresos"]),
                "promedioMin": r["promedio_min"], "promedioTexto": fmt_duracion(r["promedio_min"]),
                "porTipo": por_tipo}

    @Slot(str, str, result=str)
    def exportarCsv(self, fecha, ruta):
        def hacer():
            f = norm_fecha(fecha)
            if f is None:
                raise ValueError("La fecha debe tener el formato AAAA-MM-DD.")
            try:
                exportar_csv(filas_dia(self._con, f, self._svc.pid), _ruta(ruta))
            except OSError:
                raise ValueError("No se pudo guardar el archivo. Elige otra carpeta.") from None
        return self._ejecutar("reportes_completos", hacer, ("exportar", f"reporte {fecha}"))

    @Slot(str, str, result="QVariantMap")
    def reporteRango(self, desde, hasta):
        if not self._auth.puede(self._u(), "reportes_completos"):
            return {"error": _SIN_PERMISO}
        d, h = norm_fecha(desde), norm_fecha(hasta or desde)
        if d is None or h is None:
            return {"error": "Las fechas deben tener el formato AAAA-MM-DD."}
        r = reporte_rango(self._con, d, h, self._svc.pid)
        mayor = max(r["por_tipo"].values(), default=0)
        por_tipo = [{"tipo": t, "total": r["por_tipo"][t], "totalTexto": money(r["por_tipo"][t]),
                     "fraccion": (r["por_tipo"][t] / mayor) if mayor else 0.0}
                    for t in TIPOS if t in r["por_tipo"]]
        return {"desde": r["desde"], "hasta": r["hasta"], "esHoy": r["desde"] == r["hasta"] == self.hoy(),
                "unDia": r["desde"] == r["hasta"], "entradas": r["entradas"], "salidas": r["salidas"],
                "anuladas": r["anuladas"], "ingresos": r["ingresos"], "ingresosTexto": money(r["ingresos"]),
                "promedioMin": r["promedio_min"], "promedioTexto": fmt_duracion(r["promedio_min"]),
                "porTipo": por_tipo}

    @Slot(str, str, str, str, result=str)
    def exportarReporte(self, desde, hasta, formato, ruta):
        def hacer():
            d, h = norm_fecha(desde), norm_fecha(hasta or desde)
            if d is None or h is None:
                raise ValueError("Las fechas deben tener el formato AAAA-MM-DD.")
            r = reporte_rango(self._con, d, h, self._svc.pid)
            d, h = r["desde"], r["hasta"]
            exportar(formato, _ruta(ruta), f"Reporte de ingresos {d}" + ("" if d == h else f" a {h}"),
                     COLUMNAS_REPORTE, filas_rango(self._con, d, h, self._svc.pid),
                     [("Salidas", str(r["salidas"])), ("Entradas", str(r["entradas"])),
                      ("Anuladas", str(r["anuladas"])), ("Ingresos", money(r["ingresos"])),
                      ("Estadía promedio", fmt_duracion(r["promedio_min"]))])
        return self._ejecutar("reportes_completos", hacer, ("exportar", f"reporte {desde} a {hasta} ({formato})"))

    @Slot(result="QVariantList")
    def areasPorRol(self):
        """Qué áreas abre cada rol (solo informativo: los permisos de cada rol son fijos)."""
        filas = []
        for rol in ("admin", "cajero", "supervisor"):
            permisos = PERMISOS[rol]
            areas = []
            for clave, titulo, accion in SECCIONES:
                if accion not in permisos:
                    continue
                areas.append(("Configuración" if "config" not in permisos else "Administración") if clave == "admin" else titulo)
            if "reportes_completos" in permisos:
                areas.insert(1, "Dashboard")
            filas.append({"rol": rol, "rolTexto": ROLES_TEXTO[rol], "areas": areas})
        return filas

    @Slot(result="QVariantMap")
    def dashboard(self):
        if not self._auth.puede(self._u(), "reportes_completos"):
            return {"error": _SIN_PERMISO}
        d = dash.resumen(self._con, self._reloj().date(), self._svc.pid)
        dias_max = max((x["ingresos"] for x in d["dias"]), default=0)
        meses_max = max((x["ingresos"] for x in d["meses"]), default=0)
        tipos_max = max(d["por_tipo"].values(), default=0)
        return {
            "hoyIngresosTexto": money(d["hoy"]["ingresos"]), "hoySalidas": d["hoy"]["salidas"],
            "hoyEntradas": d["hoy"]["entradas"], "ocupados": d["hoy"]["ocupados"], "capacidad": d["hoy"]["capacidad"],
            "motorOcupados": d["hoy"]["motor_ocupados"], "motorCapacidad": d["hoy"]["motor_capacidad"],
            "semanaIngresosTexto": money(d["semana"]["ingresos"]), "semanaSalidas": d["semana"]["salidas"],
            "mesIngresosTexto": money(d["mes_actual"]["ingresos"]), "mesSalidas": d["mes_actual"]["salidas"],
            "anioIngresosTexto": money(d["anio"]["ingresos"]), "anioSalidas": d["anio"]["salidas"],
            "promedioMensualTexto": money(d["anio"]["promedio_mensual"]),
            "dias": [{"etiqueta": x["fecha"][5:], "ingresos": x["ingresos"], "ingresosTexto": money(x["ingresos"]),
                      "salidas": x["salidas"], "fraccion": (x["ingresos"] / dias_max) if dias_max else 0.0}
                     for x in d["dias"]],
            "meses": [{"etiqueta": x["mes"][2:], "ingresos": x["ingresos"], "ingresosTexto": money(x["ingresos"]),
                       "salidas": x["salidas"], "fraccion": (x["ingresos"] / meses_max) if meses_max else 0.0}
                      for x in d["meses"]],
            "tipos": [{"tipo": t, "totalTexto": money(v), "fraccion": (v / tipos_max) if tipos_max else 0.0}
                      for t, v in d["por_tipo"].items()],
        }

    # ----- auditoría -----
    @Slot(str, str, result="QVariantList")
    def auditoria(self, desde, hasta):
        if not self._auth.puede(self._u(), "auditoria_ver"):
            return []
        d, h = (norm_fecha(x) if (x or "").strip() else "" for x in (desde, hasta))
        if d is None or h is None:
            return []
        nombres = {f["id"]: f["usuario"] for f in self._con.execute("SELECT id, usuario FROM usuarios")}
        return [{"momento": f["momento"], "usuario": nombres.get(f["usuario_id"], "sistema"),
                 "accion": f["accion"], "detalle": f["detalle"]}
                for f in auditoria.listar(self._con, d or None, h or None, 500)]

    # ----- caja -----
    @Slot(result="QVariantMap")
    def estadoTurno(self):
        u = self._u()
        tid = self._caja.turno_abierto(u) if u is not None else None
        if tid is None:
            return {"abierto": False}
        t = self._con.execute("SELECT * FROM turnos_caja WHERE id=?", (tid,)).fetchone()
        r = self._caja.resumen(tid)
        return {"abierto": True, "desde": t["abierto"], "fondo": t["fondo"], "fondoTexto": money(t["fondo"]),
                "salidas": r["salidas"], "total": r["total"], "totalTexto": money(r["total"])}

    @Slot("QVariant", result=str)
    def abrirTurno(self, fondo):
        try:
            self._caja.abrir_turno(self._u(), fondo)
        except (ValueError, PermissionError) as e:
            return str(e)
        except sqlite3.Error:
            return "No se pudo abrir el turno: la base de datos no respondió. Intenta de nuevo."
        self.turnoCambiado.emit()
        return ""

    @Slot(result="QVariantMap")
    def cerrarTurno(self):
        u = self._u()
        tid = self._caja.turno_abierto(u) if u is not None else None
        if tid is None:
            return {"ok": False, "error": "No tienes un turno abierto."}
        try:
            r = self._caja.cerrar_turno(u, tid)
        except (ValueError, PermissionError) as e:
            return {"ok": False, "error": str(e)}
        self.turnoCambiado.emit()
        return {"ok": True, "salidas": r["salidas"], "total": r["total"], "totalTexto": money(r["total"]),
                "fondo": r["fondo"], "fondoTexto": money(r["fondo"]), "abierto": r["abierto"], "cerrado": r["cerrado"],
                "porTipo": [{"tipo": t, "totalTexto": money(v)} for t, v in r["por_tipo"].items()]}
