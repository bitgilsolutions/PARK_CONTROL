"""Recorre la interfaz completa con un tkinter simulado: entrada inmediata, salida con recibo, mapa, edición,
capacidad, tarifas, reportes y clave."""
import tk_stub
import parkcontrol as P
from conftest import LOG


def test_flujo_completo(tmp_path):
    ruta = str(tmp_path / "g.db")
    previo = P.BaseDatos.__init__.__defaults__
    P.BaseDatos.__init__.__defaults__ = (ruta,)
    dialogos, original = [], (P.Dialogo, P.Recibo)
    P.Dialogo = lambda m, t, campos, g, extra=None, boton="Guardar": dialogos.append((t, campos, g, extra))
    P.Recibo = lambda m, txt, nom: dialogos.append(("RECIBO", txt, nom))
    try:
        V = tk_stub.W()
        app = P.ParkControl(P.tk.Tk())
        app.cover.dibujar(); app.cover.dibujar_auto(); app.cover.animar()
        app.mostrar_app(); app.tick(); app.refrescar(); app.actualizar_total()

        # clic en "En parqueo ahora": entrada inmediata con hora automática
        app.entrada_rapida()
        t, campos, guardar, _ = dialogos[-1]
        d = {k: v for k, _l, v, _o in campos}
        assert guardar({**d, "placa": "a111", "tipo": "Jeepeta"}, V) is None
        r = app.db.listar()[0]
        assert r["placa"] == "A111" and r["espacio"] == 1 and r["hora"] == P.ahora() and not r["salida"]
        assert guardar({**d, "placa": "A111"}, V) is False                       # placa duplicada
        assert guardar({**d, "placa": "B222", "cedula": "12"}, V) is False       # cédula mal escrita
        assert guardar({**d, "placa": "B222", "espacio": "7"}, V) is None
        assert app.db.listar()[1]["espacio"] == 7

        # mapa: espacio libre abre la entrada; espacio ocupado cobra la salida
        app.clic_espacio(3)
        assert dialogos[-1][1][2][2] == "3"
        app.clic_espacio(1)
        assert LOG[-1][0] == "ask" and "TOTAL A PAGAR" in LOG[-1][1]
        assert app.db.listar()[0]["salida"] and dialogos[-1][0] == "RECIBO" and "A111" in dialogos[-1][1]
        assert app.db.espacio_libre() == 1                                      # el espacio vuelve a estar libre

        # formulario: salida manual con total, entrada automática y duplicados
        for k, val in dict(nombre="Fausto Diaz", cedula="00112345678", telefono="8095551234", placa="g9").items():
            app.v[k].set(val)
        app.v_tipo.set("Camioneta"); app.v["hora"].set("08:00"); app.v["salida"].set("10:30")
        app.actualizar_total(); app.registrar()
        assert app.db.listar()[-1]["total"] == 300
        app.v["placa"].set("z5"); app.registrar(auto=True)
        assert app.db.listar()[-1]["placa"] == "Z5"
        app.v["placa"].set("z5"); app.registrar(auto=True)
        assert len(app.db.listar()) == 4

        # lista: salida, editar, eliminar
        vid = app.db.listar()[1]["id"]
        app.tv._sel = (str(vid),); app.editar()
        t, campos, guardar, _ = dialogos[-1]
        d = {k: v for k, _l, v, _o in campos}
        assert guardar({**d, "hora": "99:99"}, V) is False and guardar({**d, "fecha": "mal"}, V) is False
        assert guardar({**d, "nombre": "Cambiado", "espacio": "20"}, V) is None
        assert app.db.obtener(vid)["espacio"] == 20
        app.eliminar(); assert app.db.obtener(vid) is None

        # configuración
        app.editar_tarifas(); t, campos, guardar, _ = dialogos[-1]
        d = {k: v for k, _l, v, _o in campos}
        assert guardar({**d, "Carro": "abc"}, V) is False and guardar({**d, "Carro": "70"}, V) is None
        assert app.tarifas["Carro"] == 70
        app.editar_capacidad(); t, campos, guardar, _ = dialogos[-1]
        assert guardar({"cap": "0"}, V) is False and guardar({"cap": "501"}, V) is False
        assert guardar({"cap": str(app.db.max_espacio_activo() - 1)}, V) is False    # hay un espacio ocupado más arriba
        assert guardar({"cap": "60"}, V) is None and app.db.capacidad() == 60

        # parqueo lleno
        while app.db.espacio_libre():
            app.db.insertar(dict(placa=f"L{app.db.espacio_libre()}", tipo="Carro", nombre="", cedula="", telefono="",
                                 hora="08:00", salida="", total=0, fecha=P.hoy(), fecha_salida="",
                                 espacio=app.db.espacio_libre()))
        app.refrescar(); app.entrada_rapida()
        assert LOG[-1][0] == "warn" and "no hay espacios" in LOG[-1][1].lower()

        # reportes y exportación
        app.tab_idx = 2
        app.refrescar_reporte(); app.mover_fecha(-1); app.mover_fecha(1); app.ir_a_fecha(P.hoy())
        app.v_fecha.set("xx"); app.refrescar_reporte()

        # clave de acceso
        app.configurar_clave(); t, campos, guardar, _ = dialogos[-1]
        assert guardar({"nueva": "abcd", "repetir": "abcd"}, V) is None and app.db.tiene_clave()
        app.entrar(); t, campos, guardar, _ = dialogos[-1]
        assert guardar({"clave": "mala"}, V) is False and guardar({"clave": "abcd"}, V) is None
    finally:
        P.BaseDatos.__init__.__defaults__ = previo
        P.Dialogo, P.Recibo = original
