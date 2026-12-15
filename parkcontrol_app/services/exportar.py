"""Exportación de tablas a Excel (.xlsx) y PDF, sin librerías externas.

`columnas` es una lista de (clave, encabezado); `filas`, una lista de diccionarios; `resumen`, una lista de
(etiqueta, valor) que se escribe antes de la tabla. Si la ruta no se puede escribir, lanza OSError.
"""
import re
import zipfile
from datetime import datetime
from xml.sax.saxutils import escape

_EXT = {"pdf": ".pdf", "excel": ".xlsx", "xlsx": ".xlsx", "csv": ".csv"}
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _texto(valor):
    return "" if valor is None else str(valor)


def _es_numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# ----------------------------------------------------------------- Excel
_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_ESTILOS = (
    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="{_NS}">'
    '<fonts count="3"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font>'
    '<font><b/><sz val="14"/><name val="Calibri"/></font></fonts>'
    '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FFD9E7F5"/><bgColor indexed="64"/></patternFill></fill></fills>'
    '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
    '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
    '<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
    '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
    '<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/></cellXfs>'
    '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


def _col(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _celda(ref, valor, estilo=0):
    st = f' s="{estilo}"' if estilo else ""
    if _es_numero(valor):
        return f'<c r="{ref}"{st}><v>{valor}</v></c>'
    t = _CONTROL.sub("", _texto(valor))
    if t == "":
        return ""
    return f'<c r="{ref}"{st} t="inlineStr"><is><t xml:space="preserve">{escape(t)}</t></is></c>'


def exportar_xlsx(ruta, titulo, columnas, filas, resumen=None):
    filas_xml, n = [], 0

    def fila(celdas, estilo=0):
        nonlocal n
        n += 1
        cs = "".join(_celda(f"{_col(i)}{n}", v, estilo) for i, v in enumerate(celdas))
        filas_xml.append(f'<row r="{n}">{cs}</row>')

    fila([titulo], 2)
    for etiqueta, valor in resumen or []:
        fila([etiqueta, valor])
    if resumen:
        n += 1
    fila([c[1] for c in columnas], 1)
    for f in filas:
        fila([f.get(c[0]) for c in columnas])
    anchos = [min(60, max([len(_texto(c[1]))] + [len(_texto(f.get(c[0]))) for f in filas]) + 3) for c in columnas]
    cols = "".join(f'<col min="{i + 1}" max="{i + 1}" width="{a}" customWidth="1"/>' for i, a in enumerate(anchos))
    hoja = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="{_NS}">'
            f'<cols>{cols}</cols><sheetData>{"".join(filas_xml)}</sheetData></worksheet>')
    nombre = re.sub(r"[\[\]:*?/\\]", " ", titulo)[:31].strip() or "Hoja1"
    ns_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    partes = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>',
        "_rels/.rels": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{ns_rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="{_NS}" xmlns:r="{ns_rel}"><sheets><sheet name="{escape(nombre)}" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{ns_rel}/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{ns_rel}/styles" Target="styles.xml"/></Relationships>',
        "xl/styles.xml": _ESTILOS,
        "xl/worksheets/sheet1.xml": hoja,
    }
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        for nom, contenido in partes.items():
            z.writestr(nom, contenido)


# ------------------------------------------------------------------- PDF
_ANCHO, _ALTO, _MARGEN = 842, 595, 36   # A4 horizontal, en puntos
_FILA, _TAM = 16, 9


def _pdf_str(texto):
    b = _CONTROL.sub("", texto).encode("cp1252", "replace")
    return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _recortar(texto, ancho_pt, tam=_TAM):
    maximo = max(1, int((ancho_pt - 8) / (tam * 0.5)))
    return texto if len(texto) <= maximo else texto[:max(1, maximo - 3)] + "..."


def exportar_pdf(ruta, titulo, columnas, filas, resumen=None):
    util = _ANCHO - 2 * _MARGEN
    textos = [[_texto(f.get(c[0])) for c in columnas] for f in filas]
    ideal = [min(40, max([len(c[1])] + [len(t[i]) for t in textos])) * _TAM * 0.5 + 12 for i, c in enumerate(columnas)]
    escala = util / sum(ideal)
    anchos = [a * escala for a in ideal]
    xs = [_MARGEN + sum(anchos[:i]) for i in range(len(anchos))]

    paginas, cmd, y, hay_filas = [], [], 0, bool(textos)

    def texto_en(x, yy, s, negrita=False, tam=_TAM):
        cmd.append(b"BT /F%d %d Tf %.1f %.1f Td (" % (2 if negrita else 1, tam, x, yy) + _pdf_str(s) + b") Tj ET")

    def encabezado_tabla():
        nonlocal y
        cmd.append(b"0.85 0.91 0.96 rg %.1f %.1f %.1f %d re f 0 g" % (_MARGEN, y - 4, util, _FILA))
        for x, c in zip(xs, columnas):
            texto_en(x + 4, y, c[1], True)
        y -= _FILA

    def nueva_pagina(primera=False):
        nonlocal cmd, y
        if cmd:
            paginas.append(cmd)
        cmd = []
        y = _ALTO - _MARGEN - 14
        if primera:
            texto_en(_MARGEN, y, titulo, True, 16)
            y -= 22
            for etiqueta, valor in resumen or []:
                texto_en(_MARGEN, y, f"{etiqueta}: {valor}", False, 10)
                y -= 14
            y -= 8
        encabezado_tabla()

    nueva_pagina(True)
    for t in textos:
        if y < _MARGEN + 24:
            nueva_pagina()
        for i, (x, s) in enumerate(zip(xs, t)):
            s = _recortar(s, anchos[i])
            texto_en(x + 4, y, s)
        cmd.append(b"0.9 G %.1f %.1f m %.1f %.1f l S 0 G" % (_MARGEN, y - 4, _MARGEN + util, y - 4))
        y -= _FILA
    if not hay_filas:
        texto_en(_MARGEN + 4, y, "Sin registros en este período.")
    paginas.append(cmd)

    total = len(paginas)
    pie = datetime.now().strftime("Generado el %Y-%m-%d %H:%M")
    objetos = [b"<< /Type /Catalog /Pages 2 0 R >>", None,
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    kids = []
    for i, contenido in enumerate(paginas, 1):
        contenido = contenido + [b"BT /F1 8 Tf %d 18 Td (" % _MARGEN + _pdf_str(pie) + b") Tj ET",
                                 b"BT /F1 8 Tf %d 18 Td (" % (_ANCHO - _MARGEN - 80)
                                 + _pdf_str(f"Página {i} de {total}") + b") Tj ET"]
        flujo = b"\n".join(contenido)
        pagina_id = len(objetos) + 1
        kids.append(b"%d 0 R" % pagina_id)
        objetos.append(b"<< /Type /Page\n/Parent 2 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R "
                       b"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>" % (_ANCHO, _ALTO, pagina_id + 1))
        objetos.append(b"<< /Length %d >>\nstream\n" % len(flujo) + flujo + b"\nendstream")
    objetos[1] = b"<< /Type /Pages /Kids [" + b" ".join(kids) + b"] /Count %d >>" % total

    salida, posiciones = bytearray(b"%PDF-1.4\n"), []
    for n, o in enumerate(objetos, 1):
        posiciones.append(len(salida))
        salida += b"%d 0 obj\n" % n + o + b"\nendobj\n"
    inicio = len(salida)
    salida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    for p in posiciones:
        salida += b"%010d 00000 n \n" % p
    salida += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objetos) + 1, inicio)
    with open(ruta, "wb") as f:
        f.write(bytes(salida))


def exportar(formato, ruta, titulo, columnas, filas, resumen=None):
    """Escribe en el formato pedido ("pdf", "excel" o "csv"); agrega la extensión si falta y devuelve la ruta final."""
    ext = _EXT.get((formato or "").lower())
    if ext is None:
        raise ValueError("Elige el formato: PDF o Excel.")
    ruta = (ruta or "").strip()
    if not ruta:
        raise ValueError("Elige dónde guardar el archivo.")
    if not ruta.lower().endswith(ext):
        ruta += ext
    try:
        if ext == ".pdf":
            exportar_pdf(ruta, titulo, columnas, filas, resumen)
        elif ext == ".xlsx":
            exportar_xlsx(ruta, titulo, columnas, filas, resumen)
        else:
            from .reportes import exportar_csv
            exportar_csv([{c[1]: f.get(c[0]) for c in columnas} for f in filas], ruta)
    except OSError:
        raise ValueError("No se pudo guardar el archivo. Elige otra carpeta.") from None
    return ruta
