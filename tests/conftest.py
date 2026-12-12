"""Prepara las pruebas: un tkinter simulado permite probar el programa sin pantalla (también en GitHub Actions)."""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for ruta in (RAIZ, os.path.join(RAIZ, "tests")):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

import tk_stub  # noqa: E402

LOG = tk_stub.instalar()  # mensajes que el programa mostraría en ventanas
