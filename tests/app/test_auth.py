from datetime import datetime, timedelta

import pytest

from parkcontrol_app.services import auth as auth_mod
from parkcontrol_app.services import auditoria
from parkcontrol_app.services.auth import Auth, BloqueadoError, hash_clave, verificar_hash


@pytest.fixture(autouse=True)
def hash_rapido(monkeypatch):
    monkeypatch.setattr(auth_mod, "ITERACIONES", 1000)


@pytest.fixture
def auth(con):
    return Auth(con)


def test_primer_arranque_sin_usuarios(auth):
    assert auth.hay_usuarios() is False
    auth.crear_usuario("admin", "secreto1", "admin", "Administrador")
    assert auth.hay_usuarios() is True


def test_crear_y_login_correcto(auth):
    auth.crear_usuario("admin", "secreto1", "admin", "Administrador")
    u = auth.login("ADMIN", "secreto1")
    assert u.usuario == "admin" and u.rol == "admin" and u.nombre == "Administrador" and u.parqueo_id == 1


def test_clave_incorrecta_o_usuario_inexistente_devuelve_none(auth):
    auth.crear_usuario("admin", "secreto1", "admin")
    assert auth.login("admin", "otra-clave") is None
    assert auth.login("nadie", "secreto1") is None


def test_usuario_unico_ignora_mayusculas(auth):
    auth.crear_usuario("Ana", "secreto1", "cajero")
    with pytest.raises(ValueError, match="ya existe"):
        auth.crear_usuario("ana", "secreto2", "cajero")


def test_clave_corta_rechazada(auth):
    with pytest.raises(ValueError, match="al menos 8 caracteres"):
        auth.crear_usuario("ana", "abc12", "cajero")


def test_rol_y_usuario_invalidos_rechazados(auth):
    with pytest.raises(ValueError, match="rol"):
        auth.crear_usuario("ana", "secreto1", "jefe")
    with pytest.raises(ValueError, match="usuario"):
        auth.crear_usuario("  ", "secreto1", "cajero")
    with pytest.raises(ValueError, match="usuario"):
        auth.crear_usuario("a b", "secreto1", "cajero")


def test_hash_distinto_por_sal_y_verifica():
    h1, h2 = hash_clave("secreto1"), hash_clave("secreto1")
    assert h1 != h2 and h1.startswith("pbkdf2_sha256$")
    assert verificar_hash("secreto1", h1) and not verificar_hash("secreto2", h1)
    assert not verificar_hash("x", "formato-invalido")


def test_usuario_desactivado_no_entra(auth):
    auth.crear_usuario("admin", "secreto1", "admin")
    cid = auth.crear_usuario("caja", "secreto1", "cajero")
    auth.activar(cid, False)
    assert auth.login("caja", "secreto1") is None
    auth.activar(cid, True)
    assert auth.login("caja", "secreto1") is not None


def test_no_se_puede_desactivar_ni_degradar_al_ultimo_admin(auth):
    a1 = auth.crear_usuario("admin", "secreto1", "admin")
    with pytest.raises(ValueError, match="último administrador"):
        auth.activar(a1, False)
    with pytest.raises(ValueError, match="último administrador"):
        auth.cambiar_rol(a1, "cajero")
    a2 = auth.crear_usuario("admin2", "secreto1", "admin")
    auth.cambiar_rol(a1, "supervisor")  # ya hay otro admin: permitido
    with pytest.raises(ValueError, match="último administrador"):
        auth.activar(a2, False)


def test_cinco_fallos_bloquean_cinco_minutos(auth):
    auth.crear_usuario("admin", "secreto1", "admin")
    t0 = datetime(2026, 12, 14, 10, 0, 0)
    for _ in range(5):
        assert auth.login("admin", "mala", ahora=t0) is None
    with pytest.raises(BloqueadoError):
        auth.login("admin", "secreto1", ahora=t0 + timedelta(minutes=1))
    assert auth.login("admin", "secreto1", ahora=t0 + timedelta(minutes=5, seconds=1)) is not None


def test_login_exitoso_reinicia_intentos(auth):
    auth.crear_usuario("admin", "secreto1", "admin")
    t0 = datetime(2026, 12, 14, 10, 0, 0)
    for _ in range(4):
        auth.login("admin", "mala", ahora=t0)
    assert auth.login("admin", "secreto1", ahora=t0) is not None
    for _ in range(4):  # otros 4 fallos no bloquean porque el contador se reinició
        auth.login("admin", "mala", ahora=t0)
    assert auth.login("admin", "secreto1", ahora=t0) is not None


def test_cambiar_clave(auth):
    uid = auth.crear_usuario("ana", "secreto1", "cajero")
    auth.cambiar_clave(uid, "nueva-clave9")
    assert auth.login("ana", "secreto1") is None
    assert auth.login("ana", "nueva-clave9") is not None
    with pytest.raises(ValueError, match="al menos 8 caracteres"):
        auth.cambiar_clave(uid, "abc")


def test_matriz_de_permisos(auth):
    auth.crear_usuario("admin1", "secreto1", "admin")
    auth.crear_usuario("caja1", "secreto1", "cajero")
    auth.crear_usuario("super1", "secreto1", "supervisor")
    admin, cajero, sup = (auth.login(n, "secreto1") for n in ("admin1", "caja1", "super1"))
    assert all(auth.puede(admin, p) for p in auth_mod.ACCIONES)
    assert auth.puede(cajero, "operar") and auth.puede(cajero, "ver_mapa") and auth.puede(cajero, "reporte_propio")
    assert not auth.puede(cajero, "config") and not auth.puede(cajero, "editar_registros")
    assert not auth.puede(cajero, "usuarios") and not auth.puede(cajero, "reportes_completos")
    assert auth.puede(sup, "reportes_completos") and auth.puede(sup, "auditoria_ver") and auth.puede(sup, "ver_mapa")
    assert not auth.puede(sup, "operar") and not auth.puede(sup, "config")


def test_auditoria_guarda_y_lista_en_orden(con, auth):
    auth.crear_usuario("admin", "secreto1", "admin")
    u = auth.login("admin", "secreto1")
    auditoria.registrar(con, u, "entrada", "placa A1", ahora=datetime(2026, 12, 14, 9, 0, 0))
    auditoria.registrar(con, u, "salida", "placa A1", ahora=datetime(2026, 12, 14, 10, 0, 0))
    auditoria.registrar(con, None, "arranque", ahora=datetime(2026, 12, 15, 8, 0, 0))
    filas = auditoria.listar(con)
    assert [f["accion"] for f in filas] == ["arranque", "salida", "entrada"]
    assert filas[1]["usuario_id"] == u.id and filas[2]["detalle"] == "placa A1"
    assert [f["accion"] for f in auditoria.listar(con, desde="2026-12-15")] == ["arranque"]
    assert len(auditoria.listar(con, hasta="2026-12-14")) == 2
    assert len(auditoria.listar(con, limite=1)) == 1
