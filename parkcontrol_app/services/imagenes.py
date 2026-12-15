"""Copia imágenes elegidas por el usuario (logo, foto de perfil) a la carpeta de datos, validándolas."""
import os
import shutil
import time

MAX_BYTES = 3 * 1024 * 1024
_FIRMAS = {".png": (b"\x89PNG\r\n\x1a\n",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",),
           ".gif": (b"GIF87a", b"GIF89a"), ".bmp": (b"BM",), ".webp": (b"RIFF",)}


def copiar_imagen(origen, carpeta, prefijo):
    """Devuelve la ruta de la copia. Lanza ValueError con un mensaje claro si no sirve."""
    origen = (origen or "").strip()
    if not origen or not os.path.isfile(origen):
        raise ValueError("No se encuentra el archivo de la imagen.")
    ext = os.path.splitext(origen)[1].lower()
    if ext not in _FIRMAS:
        raise ValueError("Elige una imagen PNG, JPG, BMP, GIF o WEBP.")
    if os.path.getsize(origen) > MAX_BYTES:
        raise ValueError(f"La imagen pesa más de {MAX_BYTES // (1024 * 1024)} MB. Elige una más liviana.")
    with open(origen, "rb") as f:
        cabecera = f.read(12)
    if not any(cabecera.startswith(sig) for sig in _FIRMAS[ext]) or (ext == ".webp" and cabecera[8:12] != b"WEBP"):
        raise ValueError("El archivo no es una imagen válida.")
    try:
        os.makedirs(carpeta, exist_ok=True)
        destino = os.path.join(carpeta, f"{prefijo}_{int(time.time() * 1000)}{ext}")
        shutil.copyfile(origen, destino)
    except OSError:
        raise ValueError("No se pudo guardar la imagen. Revisa que la carpeta del programa se pueda escribir.") from None
    return destino


def carpeta_datos(con):
    """Carpeta donde vive la base de datos (o una temporal si la base está en memoria)."""
    import tempfile
    en_uso = next((r[2] for r in con.execute("PRAGMA database_list") if r[1] == "main"), "")
    return os.path.dirname(os.path.abspath(en_uso)) if en_uso else os.path.join(tempfile.gettempdir(), "parkcontrol")


def borrar_si_existe(ruta):
    """Quita una copia anterior sin molestar si ya no está."""
    try:
        if ruta and os.path.isfile(ruta):
            os.remove(ruta)
    except OSError:
        pass
