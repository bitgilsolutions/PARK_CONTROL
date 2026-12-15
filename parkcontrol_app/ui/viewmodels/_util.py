"""Ayudas compartidas por los view-models."""
from urllib.parse import urlparse
from urllib.request import url2pathname

from PySide6.QtCore import QUrl


def ruta_local(ruta):
    """Acepta una ruta normal o una URL file:// (lo que entrega FileDialog)."""
    ruta = (ruta or "").strip()
    if ruta.startswith("file:"):
        ruta = url2pathname(urlparse(ruta).path)
    return ruta


def a_url(ruta):
    """Ruta local -> URL file:// que QML puede usar como source. Vacío si no hay ruta."""
    return QUrl.fromLocalFile(ruta).toString() if ruta else ""
