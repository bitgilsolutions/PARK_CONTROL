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
