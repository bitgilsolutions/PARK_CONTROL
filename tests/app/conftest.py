import pytest

from parkcontrol_app.db.conexion import abrir
from parkcontrol_app.db.migraciones import migrar


@pytest.fixture
def con():
    """Base nueva en memoria con el esquema v3."""
    c = abrir(":memory:")
    migrar(c, ":memory:")
    yield c
    c.close()


@pytest.fixture(autouse=True)
def _hash_rapido(monkeypatch):
    from parkcontrol_app.services import auth as auth_mod
    monkeypatch.setattr(auth_mod, "ITERACIONES", 1000)


@pytest.fixture
def usuarios(con):
    """Un usuario por rol, ya autenticado: {'admin': Usuario, 'cajero': ..., 'supervisor': ...}."""
    from parkcontrol_app.services.auth import Auth
    a = Auth(con)
    for nombre, rol in (("admin1", "admin"), ("caja1", "cajero"), ("super1", "supervisor")):
        a.crear_usuario(nombre, "secreto1", rol)
    return {rol: a.login(nombre, "secreto1")
            for nombre, rol in (("admin1", "admin"), ("caja1", "cajero"), ("super1", "supervisor"))}


@pytest.fixture
def svc(con):
    from parkcontrol_app.services.parqueo import ParqueoService
    return ParqueoService(con)
