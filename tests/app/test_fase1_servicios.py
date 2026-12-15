"""Fase 1: exportar PDF/Excel, dashboard, datos de la empresa y fotos."""
import zipfile
from datetime import date, datetime, timedelta

import pytest

from parkcontrol_app.services import dashboard
from parkcontrol_app.services.empresa import Empresa
from parkcontrol_app.services.exportar import exportar_pdf, exportar_xlsx
from parkcontrol_app.services.imagenes import copiar_imagen

COLS = [("placa", "Placa"), ("total", "Total"), ("nota", "Nota")]
FILAS = [{"placa": "A1", "total": 50, "nota": "Ñandú & <co>"}, {"placa": "B2", "total": 75.5, "nota": ""}]
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40


# ---------- exportar ----------
def test_xlsx_es_un_zip_valido_con_los_datos(tmp_path):
    ruta = str(tmp_path / "r.xlsx")
    exportar_xlsx(ruta, "Reporte", COLS, FILAS, [("Ingresos", "RD$125")])
    with zipfile.ZipFile(ruta) as z:
        assert z.testzip() is None
        hoja = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert "Placa" in hoja and "A1" in hoja and "RD$125" in hoja and "Ñandú &amp; &lt;co&gt;" in hoja
    assert "<v>75.5</v>" in hoja


def test_xlsx_se_abre_con_openpyxl(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    ruta = str(tmp_path / "r.xlsx")
    exportar_xlsx(ruta, "Reporte: día/1", COLS, FILAS, [("Ingresos", "RD$125")])
    ws = openpyxl.load_workbook(ruta).active
    valores = [[c.value for c in fila] for fila in ws.iter_rows()]
    assert ["Placa", "Total", "Nota"] in valores and ["B2", 75.5, None] in valores or ["B2", 75.5, ""] in valores
    assert ws.title == "Reporte  día 1"


def test_xlsx_sin_filas_solo_lleva_encabezados(tmp_path):
    ruta = str(tmp_path / "v.xlsx")
    exportar_xlsx(ruta, "Vacío", COLS, [])
    with zipfile.ZipFile(ruta) as z:
        assert "Placa" in z.read("xl/worksheets/sheet1.xml").decode("utf-8")


def test_pdf_tiene_estructura_y_texto(tmp_path):
    ruta = str(tmp_path / "r.pdf")
    exportar_pdf(ruta, "Reporte de ingresos", COLS, FILAS, [("Ingresos", "RD$125")])
    datos = open(ruta, "rb").read()
    assert datos.startswith(b"%PDF-1.4") and datos.rstrip().endswith(b"%%EOF")
    assert b"/Type /Catalog" in datos and datos.count(b"/Type /Page\n") == 1
    assert b"Reporte de ingresos" in datos and b"Placa" in datos and b"A1" in datos
    assert "Ñandú".encode("cp1252") in datos


def test_pdf_pagina_cuando_hay_muchas_filas(tmp_path):
    ruta = str(tmp_path / "g.pdf")
    filas = [{"placa": f"P{i}", "total": i, "nota": "x"} for i in range(200)]
    exportar_pdf(ruta, "Grande", COLS, filas)
    datos = open(ruta, "rb").read()
    paginas = datos.count(b"/Type /Page\n")
    assert paginas >= 3 and f"Página {paginas} de {paginas}".encode("cp1252") in datos


def test_pdf_sin_filas_y_con_texto_largo(tmp_path):
    ruta = str(tmp_path / "v.pdf")
    exportar_pdf(ruta, "Vacío", COLS, [{"placa": "X" * 400, "total": 1, "nota": "(parén) \\ barra"}])
    assert open(ruta, "rb").read().startswith(b"%PDF")
    exportar_pdf(str(tmp_path / "v2.pdf"), "Vacío", COLS, [])
    assert b"Sin registros" in open(str(tmp_path / "v2.pdf"), "rb").read()


def test_exportar_a_una_carpeta_inexistente_da_oserror(tmp_path):
    with pytest.raises(OSError):
        exportar_pdf(str(tmp_path / "no" / "x.pdf"), "T", COLS, FILAS)
    with pytest.raises(OSError):
        exportar_xlsx(str(tmp_path / "no" / "x.xlsx"), "T", COLS, FILAS)


# ---------- dashboard ----------
def test_dashboard_corto_y_largo_plazo(con, svc, usuarios):
    c = usuarios["cajero"]
    hoy = datetime(2026, 12, 14, 12, 0)

    def cobrar(placa, dias_atras, horas=1):
        ini = hoy - timedelta(days=dias_atras)
        eid = svc.entrada(c, {"placa": placa, "tipo": "Carro"}, ahora=ini)
        svc.salida(c, eid, ahora=ini + timedelta(hours=horas))

    cobrar("A1", 0)
    cobrar("A2", 2, 2)
    cobrar("A3", 40)
    cobrar("A4", 200)
    svc.entrada(c, {"placa": "DENTRO", "tipo": "Carro"}, ahora=hoy)
    svc.entrada(c, {"placa": "MOTO", "tipo": "Motocicleta"}, ahora=hoy)
    d = dashboard.resumen(con, date(2026, 12, 14))
    assert d["hoy"]["ingresos"] == 50 and d["hoy"]["salidas"] == 1 and d["hoy"]["entradas"] == 3
    assert (d["hoy"]["ocupados"], d["hoy"]["capacidad"], d["hoy"]["motor_ocupados"], d["hoy"]["motor_capacidad"]) == (1, 40, 1, 20)
    assert [x["fecha"] for x in d["dias"]] == [(date(2026, 12, 14) - timedelta(days=n)).isoformat() for n in range(6, -1, -1)]
    assert d["dias"][-1]["ingresos"] == 50 and d["dias"][-3]["ingresos"] == 100
    assert d["semana"]["ingresos"] == 150 and d["mes_actual"]["ingresos"] == 150
    assert len(d["meses"]) == 12 and d["meses"][-1]["mes"] == "2026-12" and d["meses"][0]["mes"] == "2026-01"
    assert d["anio"]["ingresos"] == 150 + 50 + 50 and d["anio"]["salidas"] == 4
    assert d["por_tipo"] == {"Carro": 150}  # últimos 30 días


def test_dashboard_en_una_base_vacia_devuelve_ceros(con):
    d = dashboard.resumen(con, date(2026, 1, 5))
    assert d["hoy"]["ingresos"] == 0 and d["anio"]["promedio_mensual"] == 0 and len(d["meses"]) == 12
    assert d["meses"][0]["mes"] == "2025-02" and d["meses"][-1]["mes"] == "2026-01"


# ---------- empresa ----------
def test_empresa_guarda_y_lee_sus_datos(con, usuarios, tmp_path):
    e = Empresa(con, carpeta=str(tmp_path))
    assert e.datos()["nombre"] == "" and e.datos()["logo"] == ""
    e.guardar(usuarios["admin"], {"nombre": "  Inversiones Gil SRL ", "rnc": "1-30-12345-6", "telefono": "809-555-0000",
                                  "direccion": "Av. Principal 1"})
    d = e.datos()
    assert (d["nombre"], d["rnc"], d["telefono"]) == ("Inversiones Gil SRL", "130123456", "809-555-0000")


@pytest.mark.parametrize("datos", [{"nombre": "x" * 200}, {"rnc": "123"}, {"fe_modo": "inventado"}])
def test_empresa_rechaza_datos_invalidos(con, usuarios, tmp_path, datos):
    with pytest.raises(ValueError):
        Empresa(con, carpeta=str(tmp_path)).guardar(usuarios["admin"], datos)


def test_empresa_solo_la_configura_el_admin(con, usuarios, tmp_path):
    with pytest.raises(PermissionError):
        Empresa(con, carpeta=str(tmp_path)).guardar(usuarios["cajero"], {"nombre": "X"})


def test_logo_se_copia_a_la_carpeta_de_datos_y_se_puede_quitar(con, usuarios, tmp_path):
    origen = tmp_path / "mi logo.png"
    origen.write_bytes(PNG)
    datos = tmp_path / "datos"
    e = Empresa(con, carpeta=str(datos))
    e.set_logo(usuarios["admin"], str(origen))
    logo = e.datos()["logo"]
    assert logo.startswith(str(datos)) and open(logo, "rb").read() == PNG
    e.quitar_logo(usuarios["admin"])
    assert e.datos()["logo"] == ""


# ---------- imágenes ----------
def test_copiar_imagen_valida_tipo_tamano_y_contenido(tmp_path):
    ok = tmp_path / "a.png"
    ok.write_bytes(PNG)
    destino = copiar_imagen(str(ok), str(tmp_path / "out"), "foto")
    assert destino.endswith(".png") and open(destino, "rb").read() == PNG
    falsa = tmp_path / "b.png"
    falsa.write_bytes(b"esto no es una imagen")
    with pytest.raises(ValueError, match="imagen"):
        copiar_imagen(str(falsa), str(tmp_path / "out"), "foto")
    exe = tmp_path / "c.exe"
    exe.write_bytes(PNG)
    with pytest.raises(ValueError, match="PNG"):
        copiar_imagen(str(exe), str(tmp_path / "out"), "foto")
    grande = tmp_path / "d.png"
    grande.write_bytes(PNG + b"0" * (3 * 1024 * 1024))
    with pytest.raises(ValueError, match="pesa"):
        copiar_imagen(str(grande), str(tmp_path / "out"), "foto")
    with pytest.raises(ValueError, match="encuentra"):
        copiar_imagen(str(tmp_path / "nada.png"), str(tmp_path / "out"), "foto")


def test_foto_de_perfil_la_cambia_cada_quien_en_su_cuenta(con, usuarios, tmp_path):
    from parkcontrol_app.services.auth import Auth
    a = Auth(con)
    origen = tmp_path / "yo.png"
    origen.write_bytes(PNG)
    c = usuarios["cajero"]
    destino = copiar_imagen(str(origen), str(tmp_path / "fotos"), f"usuario{c.id}")
    a.cambiar_foto(c.id, destino)
    assert a.foto_de(c.id) == destino and a.foto_de(usuarios["admin"].id) == ""
    a.cambiar_foto(c.id, "")
    assert a.foto_de(c.id) == ""
