"""Política de claves: qué se exige, qué se recomienda y qué tan fuerte es una clave."""

MINIMO = 8
COMUNES = frozenset({
    "12345678", "123456789", "1234567890", "11111111", "00000000", "87654321", "password", "password1",
    "password123", "contraseña1", "contraseña123", "qwerty123", "qwertyui", "abc12345", "abcd1234",
    "admin123", "admin1234", "iloveyou1", "letmein1", "bienvenido1", "parqueo123", "parkcontrol1",
})
ETIQUETAS = ("", "Débil", "Aceptable", "Buena", "Excelente")


def _es_comun(clave, usuario):
    c = clave.lower()
    u = (usuario or "").strip().lower()
    return c in COMUNES or (len(u) >= 3 and u in c)


def evaluar(clave, usuario=""):
    """Devuelve {valida, fuerza 0-4, etiqueta, mensaje, requisitos[{texto, cumple, obligatorio}]}."""
    clave = clave or ""
    letra = any(ch.isalpha() for ch in clave)
    numero = any(ch.isdigit() for ch in clave)
    mixta = any(ch.isupper() for ch in clave) and any(ch.islower() for ch in clave)
    simbolo = any(not ch.isalnum() and not ch.isspace() for ch in clave)
    comun = _es_comun(clave, usuario) if clave else False
    filas = [
        ("Al menos 8 caracteres", len(clave) >= MINIMO, True, "La clave debe tener al menos 8 caracteres."),
        ("Una letra", letra, True, "La clave debe incluir al menos una letra."),
        ("Un número", numero, True, "La clave debe incluir al menos un número."),
        ("Mayúscula y minúscula", mixta, False, ""),
        ("Un símbolo (por ejemplo ! ? # $ %)", simbolo, False, ""),
        ("12 caracteres o más", len(clave) >= 12, False, ""),
        ("No es una clave común ni contiene tu usuario", bool(clave) and not comun, True,
         "Esa clave es muy común o contiene tu usuario."),
    ]
    requisitos = [{"texto": t, "cumple": ok, "obligatorio": ob} for t, ok, ob, _ in filas]
    error = next((msg for _, ok, ob, msg in filas if ob and not ok), "")
    valida = error == ""
    recomendados = sum(1 for _, ok, ob, _ in filas if not ob and ok)
    fuerza = 0 if not clave else (1 if not valida else 2 + min(recomendados, 2))
    return {"valida": valida, "fuerza": fuerza, "etiqueta": ETIQUETAS[fuerza], "mensaje": error,
            "requisitos": requisitos}
