# ParkControl 3.0 (PySide6) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reconstruir ParkControl como app de escritorio PySide6/Qt Quick, animada, con login por roles, mapa por zonas con vehículo animado y contador en vivo, caja por turno, auditoría y migración desde la versión 2.0.

**Architecture:** Paquete `parkcontrol_app/` en capas: `core/` (cobro, tiempos, validación, recibo; funciones puras), `db/` (SQLite con migraciones versionadas), `services/` (auth, parqueo, caja, reportes, auditoría; reciben el `Usuario` y aplican permisos), `ui/` (QML + view-models PySide6). El `parkcontrol.py` actual queda intacto como versión heredada.

**Tech Stack:** Python 3.14 (venv `.venv`), PySide6 6.12.1, SQLite, pytest. Pruebas de QML con `QT_QPA_PLATFORM=offscreen`.

**Spec:** `docs/superpowers/specs/2026-12-14-parkcontrol-pyside6-design.md`

## Global Constraints

- Windows de escritorio; sin internet ni nube; interfaz con Qt Quick (QML), lógica en Python.
- Roles exactos: `admin`, `cajero`, `supervisor`; permisos según la tabla del spec.
- Cobro por defecto idéntico a 2.0: hora iniciada, mínimo 1 hora; tolerancia, tarifa máxima diaria y alerta de estadía larga existen pero **apagadas por defecto**.
- Tarifas iniciales (RD$/hora): Motocicleta 25, Carro 50, Jeepeta 75, Camioneta 100, Camión 150, Otro 50. Capacidad por defecto 40, rango 1 a 500.
- Todas las tablas llevan `parqueo_id` (fase 2 usa varios parqueos). Textos de la interfaz en español.
- La migración desde 2.0 nunca pierde datos y deja copia `.bak` junto a la base.
- Paquete nombrado `parkcontrol_app` (no `parkcontrol`, porque chocaría con `parkcontrol.py`); nombre de módulos es decisión del constructor según el spec.
- Cada módulo se entrega completo: validaciones, cancelar/cerrar, mensajes de error y casos límite.

## Review Focus

- Estadía que cruza medianoche o dura varios días: cobra horas iniciadas y respeta la fecha de salida (Task 2).
- Placa repetida con vehículo aún dentro, escrita en minúsculas o con espacios: se rechaza (Task 6).
- Base 2.0 con vehículos activos sin espacio, o migración ejecutada dos veces: no duplica ni pierde nada (Task 4).
- Desactivar o degradar al último administrador, o iniciar sesión con usuario desactivado o tras 5 intentos fallidos: se impide (Task 5).
- Reducir la capacidad por debajo de un espacio ocupado, o dar entrada con parqueo lleno: error claro, sin cambios (Task 6).

> **Nota de ejecución:** correr pytest donde haya Python 3.12 o superior con PySide6 (el `.venv` de Windows del usuario, o un entorno equivalente). Los `git commit` en la carpeta del usuario necesitan permiso de borrado (archivos `.lock`); si no se concede, el usuario hace los commits.

---

### Task 1: Andamiaje del paquete

**Files:**
- Create: `parkcontrol_app/__init__.py`, `parkcontrol_app/core/__init__.py`, `parkcontrol_app/db/__init__.py`, `parkcontrol_app/services/__init__.py`, `parkcontrol_app/ui/__init__.py`, `requirements.txt`, `tests/app/__init__.py`, `tests/app/test_smoke.py`
- Modify: `.gitignore` (añadir `.venv/`, `__pycache__/`), `pytest.ini` (añadir `pythonpath = .`)

**Interfaces:**
- Produces: `parkcontrol_app.__version__: str = "3.0.0-dev"`

- [ ] **Step 1: Test** `tests/app/test_smoke.py::test_paquete_importable`: `import parkcontrol_app; assert parkcontrol_app.__version__ == "3.0.0-dev"`.
- [ ] **Step 2:** `.\.venv\Scripts\python -m pytest tests/app/test_smoke.py -v` → FALLA (`ModuleNotFoundError`).
- [ ] **Step 3:** Crear los paquetes vacíos, `requirements.txt` con `PySide6>=6.12`, y los ajustes de `.gitignore` y `pytest.ini`.
- [ ] **Step 4:** Correr la suite completa: las 10 pruebas heredadas más la nueva pasan (11).
- [ ] **Step 5: Commit** `git add -- parkcontrol_app tests/app requirements.txt .gitignore pytest.ini && git commit -m "andamiaje parkcontrol_app"`

### Task 2: Núcleo de tiempos y cobro

**Files:**
- Create: `parkcontrol_app/core/tiempo.py`, `parkcontrol_app/core/cobro.py`
- Test: `tests/app/test_cobro.py`

**Interfaces:**
- Produces (`tiempo.py`): `FMT_F="%Y-%m-%d"`, `FMT_H="%H:%M"`, `norm_hora(h:str)->str|None`, `norm_fecha(f:str)->str|None`, `a_dt(fecha:str, hora:str)->datetime`, `salida_manual(fecha:str, entrada:str, salida:str)->datetime` (si la salida es menor que la entrada suma un día), `minutos(inicio:datetime, fin:datetime)->int` (nunca negativo), `fmt_duracion(m:int)->str` ("2 h 05 min"; con días "1 d 3 h 05 min"), `money(n:float)->str` ("RD$1,250" o "RD$12.50").
- Produces (`cobro.py`): `TIPOS: tuple[str,...]` (los 6 tipos), `TARIFAS_INICIALES: dict[str,int]`, `@dataclass(frozen=True) Politica(tolerancia_min:int=0, maximo_diario:float|None=None)`, `calcular(tipo:str, m:int, tarifas:dict[str,float], politica:Politica=Politica())->tuple[int,float]` (horas cobradas, total), `@dataclass InfoCobro(minutos:int, horas:int, total:float)`, `info_cobro(entrada:datetime, salida:datetime|None, ahora:datetime, tipo:str, tarifas:dict, politica:Politica=Politica())->InfoCobro` (sin salida cuenta hasta `ahora`), `estado_tiempo(m:int, largo_min:int=240, excedido_min:int=720)->str` devuelve `"normal"|"largo"|"excedido"`.

- [ ] **Step 1: Tests** (con `T = TARIFAS_INICIALES`):
  - `test_calcular_minimo_una_hora`: `calcular("Carro",0,T)==(1,50)`
  - `test_calcular_hora_exacta_no_suma`: `calcular("Carro",60,T)==(1,50)`
  - `test_calcular_hora_iniciada`: `calcular("Carro",61,T)==(2,100)`
  - `test_tolerancia_se_descuenta_una_vez`: `Politica(tolerancia_min=10)`: `calcular("Carro",65,T,p)==(1,50)` y `calcular("Carro",71,T,p)==(2,100)`
  - `test_maximo_diario_por_dia_iniciado`: `Politica(maximo_diario=600)`; Camión, 1500 min (25 h): sin tope serían 3750; el tope es `600 * ceil(1500/1440) = 1200`. Assert `calcular("Camión",1500,T,p)==(25,1200)`
  - `test_estadia_de_dos_dias_cobra_horas_iniciadas` (Review Focus): entrada 2026-12-10 23:30, salida 2026-12-12 00:10, Carro → minutos 1480 → `(25,1250)`
  - `test_salida_manual_cruza_medianoche`: `salida_manual("2026-12-10","23:00","01:00")==datetime(2026,12,11,1,0)`
  - `test_minutos_nunca_negativo`, `test_fmt_duracion_con_dias`, `test_money_con_y_sin_centavos`, `test_estado_tiempo_umbrales` (59→normal, 240→largo, 720→excedido).
- [ ] **Step 2:** `pytest tests/app/test_cobro.py -v` → FALLA.
- [ ] **Step 3:** Portar de `parkcontrol.py` las funciones de fechas y cobro con las firmas de arriba; la tolerancia resta `tolerancia_min` una vez a `m` (mínimo 0) antes de redondear a horas; el tope diario aplica `min(total, maximo_diario*ceil(m/1440))`.
- [ ] **Step 4:** `pytest tests/app/test_cobro.py -v` → PASA.
- [ ] **Step 5: Commit** `git add -- parkcontrol_app/core tests/app/test_cobro.py && git commit -m "core: tiempos y cobro"`

### Task 3: Validación y recibo

**Files:**
- Create: `parkcontrol_app/core/validacion.py`, `parkcontrol_app/core/recibo.py`
- Test: `tests/app/test_validacion.py`

**Interfaces:**
- Consumes: `core.tiempo.norm_hora/norm_fecha`, `core.cobro.TIPOS`
- Produces: `solo_digitos(t:str)->str`, `fmt_cedula(t:str)->str|None` ("001-1234567-8"), `fmt_tel(t:str)->str|None` ("809-555-1234"; acepta prefijo 1 de 11 dígitos), `validar(d:dict, estricto:bool=True)->tuple[str|None, dict|None]` con los mismos mensajes de error y claves que 2.0 (`placa, tipo, nombre, cedula, telefono, hora, salida` y opcionales `fecha, fecha_salida`), `texto_recibo(negocio:str, est:Mapping, fecha_salida:str, hora_salida:str, minutos:int, horas:int, tarifa:float, total:float)->str` (42 columnas, mismas líneas que 2.0).

- [ ] **Step 1: Tests:** `test_cedula_11_digitos` (`fmt_cedula("00112345678")=="001-1234567-8"`, 10 dígitos → `None`); `test_telefono_acepta_prefijo_1` (`"18095551234"→"809-555-1234"`); `test_validar_entrada_rapida_solo_placa_y_tipo` (`estricto=False`, sin nombre → sin error); `test_validar_estricto_exige_nombre_cedula_telefono`; `test_validar_placa_a_mayusculas_y_sin_espacios_extra` (`" ab 123 "`→`"AB 123"` conservando el espacio interno único); `test_validar_hora_invalida` ("25:00" → mensaje con "HH:MM"); `test_recibo_contiene_total` (contiene `"TOTAL A PAGAR    : RD$100"` y todas las líneas ≤ 42 caracteres).
- [ ] **Step 2:** correr → FALLA.
- [ ] **Step 3:** Portar `validar`, `fmt_*` y `texto_recibo` desde `parkcontrol.py` sin cambiar mensajes.
- [ ] **Step 4:** correr → PASA.
- [ ] **Step 5: Commit** `git add -- parkcontrol_app/core tests/app/test_validacion.py && git commit -m "core: validacion y recibo"`

### Task 4: Base de datos y migración

**Files:**
- Create: `parkcontrol_app/db/conexion.py`, `parkcontrol_app/db/migraciones.py`
- Test: `tests/app/test_migraciones.py`

**Interfaces:**
- Produces: `abrir(ruta:str)->sqlite3.Connection` (`row_factory=sqlite3.Row`, `PRAGMA foreign_keys=ON`), `SCHEMA_VERSION=3`, `migrar(con, ruta:str)->None` (usa `PRAGMA user_version`; idempotente), `respaldo(con, destino:str)->None` (copia consistente con `con.backup`).
- Esquema v3: `parqueos(id, nombre)`, `zonas(id, parqueo_id, nombre)`, `espacios(id, parqueo_id, zona_id, numero)`, `usuarios(id, parqueo_id NULL, usuario UNIQUE COLLATE NOCASE, nombre, rol, clave_hash, activo, intentos, bloqueado_hasta)`, `estadias(id, parqueo_id, placa, tipo, nombre, cedula, telefono, entrada TEXT "YYYY-MM-DD HH:MM", salida TEXT NULL, espacio_id, total REAL, cajero_id NULL, turno_id NULL)`, `tarifas(parqueo_id, tipo, precio, PK(parqueo_id,tipo))`, `turnos_caja(id, parqueo_id, cajero_id, abierto, cerrado NULL, fondo, total_cobrado NULL)`, `auditoria(id, parqueo_id, usuario_id NULL, accion, detalle, momento)`, `config(parqueo_id, clave, valor, PK(parqueo_id,clave))`.
- Migración 2.0 → 3: copia `ruta+".bak"`, crea el parqueo 1 (nombre desde `config.nombre` o "ParkControl"), una zona "General", espacios 1..capacidad (mín. el mayor `espacio` activo), convierte cada `vehiculos` a `estadias`, copia las tarifas, y asigna espacio libre a los activos con `espacio=0`. La clave única de 2.0 no se migra: el primer arranque pide crear el administrador.

- [ ] **Step 1: Tests** (fixture que crea una base 2.0 con el `SQL_VEHICULOS` de `parkcontrol.py` y 3 vehículos: uno salido, dos activos, uno de ellos con `espacio=0`):
  - `test_base_nueva_crea_esquema_v3` (`PRAGMA user_version==3`, existen las 9 tablas, hay 6 tarifas y 40 espacios)
  - `test_migra_v2_conserva_vehiculos_y_tarifas` (3 estadías; el total y las fechas del salido idénticos; tarifa personalizada conservada)
  - `test_migracion_asigna_espacio_a_activos_sin_espacio` (Review Focus; todos los activos tienen `espacio_id` distinto)
  - `test_migracion_crea_bak` (existe `ruta + ".bak"`)
  - `test_migracion_idempotente` (migrar dos veces: mismo conteo, sin duplicados)
  - `test_respaldo_produce_base_abrible`.
- [ ] **Step 2:** correr → FALLA.
- [ ] **Step 3:** Implementar con una lista ordenada de pasos de migración por versión (`0→3` base nueva, `2→3` legado detectado por la tabla `vehiculos` sin `user_version`); toda migración dentro de una transacción.
- [ ] **Step 4:** correr → PASA.
- [ ] **Step 5: Commit** `git add -- parkcontrol_app/db tests/app/test_migraciones.py && git commit -m "db: esquema v3 y migracion"`

### Task 5: Autenticación, roles y auditoría

**Files:**
- Create: `parkcontrol_app/services/auth.py`, `parkcontrol_app/services/auditoria.py`
- Test: `tests/app/test_auth.py`

**Interfaces:**
- Consumes: `db.conexion.abrir`, `db.migraciones.migrar`
- Produces (`auth.py`): `ROLES=("admin","cajero","supervisor")`, `PERMISOS: dict[str, frozenset[str]]` con acciones `operar, ver_mapa, editar_registros, config, reportes_completos, reporte_propio, usuarios, auditoria_ver`, `@dataclass(frozen=True) Usuario(id:int, usuario:str, nombre:str, rol:str, parqueo_id:int)`, `hash_clave(clave:str, sal:bytes|None=None)->str` (formato `pbkdf2_sha256$iteraciones$salhex$hashhex`), `verificar_hash(clave:str, guardado:str)->bool`, `class BloqueadoError(Exception)`, `class Auth(con)` con `hay_usuarios()->bool`, `crear_usuario(usuario:str, clave:str, rol:str, nombre:str="", parqueo_id:int=1)->int`, `login(usuario:str, clave:str, ahora:datetime|None=None)->Usuario|None`, `cambiar_clave(id:int, nueva:str)->None`, `activar(id:int, activo:bool)->None`, `cambiar_rol(id:int, rol:str)->None`, `puede(u:Usuario, accion:str)->bool`.
- Produces (`auditoria.py`): `registrar(con, u:Usuario|None, accion:str, detalle:str="", ahora:datetime|None=None)->None`, `listar(con, desde:str|None=None, hasta:str|None=None, limite:int=200)->list[sqlite3.Row]` (más reciente primero).
- Reglas: clave mínima 6 caracteres; usuario único sin distinguir mayúsculas; 5 fallos consecutivos bloquean 5 minutos y `login` lanza `BloqueadoError`; un fallo no revela si el usuario existe.

- [ ] **Step 1: Tests:** `test_primer_arranque_sin_usuarios`; `test_crear_y_login_correcto`; `test_clave_incorrecta_devuelve_none`; `test_usuario_unico_ignora_mayusculas`; `test_clave_corta_rechazada`; `test_rol_invalido_rechazado`; `test_hash_distinto_por_sal_y_verifica`; `test_usuario_desactivado_no_entra` (Review Focus); `test_no_se_puede_desactivar_ni_degradar_al_ultimo_admin` (ValueError, Review Focus); `test_cinco_fallos_bloquean_cinco_minutos` (el 6.º intento lanza `BloqueadoError`; pasados 5 min con `ahora` inyectado vuelve a permitir); `test_matriz_de_permisos` (cajero: `operar` sí, `config` no; supervisor: `reportes_completos` sí, `operar` no; admin: todo); `test_auditoria_guarda_y_lista_en_orden`.
- [ ] **Step 2:** correr → FALLA.
- [ ] **Step 3:** Implementar con `hashlib.pbkdf2_hmac("sha256", ..., 200_000)` y `secrets.compare_digest`; la tabla de permisos sigue la del spec (supervisor además `auditoria_ver`; cajero `reporte_propio`).
- [ ] **Step 4:** correr → PASA.
- [ ] **Step 5: Commit** `git add -- parkcontrol_app/services tests/app/test_auth.py && git commit -m "services: auth, roles y auditoria"`

### Task 6: Servicio de parqueo (espacios, entradas y salidas)

**Files:**
- Create: `parkcontrol_app/services/parqueo.py`
- Test: `tests/app/test_parqueo.py`

**Interfaces:**
- Consumes: `Auth.puede`, `auditoria.registrar`, `core.*` de las Tasks 2 y 3
- Produces: `@dataclass EspacioVista(numero:int, zona:str, estadia_id:int|None, placa:str, tipo:str, entrada:datetime|None, minutos:int, total:float, estado:str)` (`estado` = `"libre"` o lo que devuelve `estado_tiempo`), `@dataclass Recibo(texto:str, total:float, minutos:int, horas:int)`, `class ParqueoService(con, parqueo_id:int=1)` con `tarifas()->dict`, `set_tarifas(u, tarifas:dict)->None` (admin), `capacidad()->int`, `set_capacidad(u, n:int)->None` (admin; 1..500), `mapa(ahora:datetime|None=None)->list[EspacioVista]`, `entrada(u, datos:dict, espacio:int=0, ahora:datetime|None=None)->int` (id de estadía; la hora y la fecha salen de `ahora`), `salida(u, estadia_id:int, ahora:datetime|None=None)->Recibo`, `editar(u, estadia_id:int, datos:dict)->None` (admin), `eliminar(u, estadia_id:int)->None` (admin), `buscar(filtro:str)->list[sqlite3.Row]`.
- Reglas: `ValueError` con mensaje en español para datos inválidos, "Parqueo lleno", placa ya dentro, estadía ya cerrada, espacio ocupado; `PermissionError` si el rol no puede; cada operación exitosa queda en auditoría; todo cambio es atómico.

- [ ] **Step 1: Tests:** `test_entrada_pone_hora_automatica` (con `ahora` fija, `entrada=="2026-12-14 19:00"`); `test_entrada_asigna_primer_espacio_libre_o_el_pedido`; `test_placa_duplicada_activa_rechazada_ignorando_mayusculas_y_espacios` (Review Focus: `"ab 123"` vs `" AB 123 "`); `test_misma_placa_permitida_tras_salir`; `test_parqueo_lleno_no_cambia_nada` (Review Focus; capacidad 2, tercera entrada → "Parqueo lleno", conteo igual); `test_reducir_capacidad_bajo_espacio_ocupado_falla` (Review Focus; vehículo en el 10, `set_capacidad(u, 5)` → ValueError y capacidad intacta); `test_salida_calcula_total_y_recibo` (Carro, 61 min → total 100, texto contiene `RD$100`); `test_salida_doble_rechazada`; `test_cajero_no_puede_editar_ni_eliminar_ni_cambiar_tarifas` (PermissionError); `test_supervisor_no_puede_dar_entrada`; `test_mapa_muestra_ocupado_con_minutos_y_estado` (a 5 h → `"largo"`); `test_operaciones_quedan_en_auditoria`.
- [ ] **Step 2:** correr → FALLA.
- [ ] **Step 3:** Implementar. El espacio se elige igual que en 2.0 (el preferido si está libre, si no el primero libre); `salida` usa `info_cobro` con la `Politica` leída de `config` (todo apagado por defecto).
- [ ] **Step 4:** correr → PASA.
- [ ] **Step 5: Commit** `git add -- parkcontrol_app/services/parqueo.py tests/app/test_parqueo.py && git commit -m "services: parqueo"`

### Task 7: Caja por turnos y reportes

**Files:**
- Create: `parkcontrol_app/services/caja.py`, `parkcontrol_app/services/reportes.py`
- Modify: `parkcontrol_app/services/parqueo.py` (la `salida` de un cajero se liga a su turno abierto)
- Test: `tests/app/test_caja_reportes.py`

**Interfaces:**
- Produces (`caja.py`): `class CajaService(con, parqueo_id:int=1)` con `abrir_turno(u, fondo:float=0.0)->int` (un solo turno abierto por cajero; si ya hay → ValueError), `turno_abierto(u)->int|None`, `resumen(turno_id:int)->dict` (`salidas:int, total:float, por_tipo:dict[str,float]`), `cerrar_turno(u, turno_id:int)->dict` (devuelve el resumen y marca el cierre; cerrar dos veces → ValueError; un cajero solo cierra su turno).
- Produces (`reportes.py`): `reporte_dia(con, fecha:str, parqueo_id:int=1)->dict` (`entradas, salidas, ingresos, promedio_min, por_tipo`), `exportar_csv(filas:list[dict], ruta:str)->None` (UTF-8 con BOM para Excel).
- Regla: un cajero sin turno abierto no puede dar salida con cobro (`ValueError("Abre tu turno de caja")`); el administrador queda exento (decisión de diseño, marcada en el spec como pendiente de confirmar).

- [ ] **Step 1: Tests:** `test_abrir_turno_unico_por_cajero`; `test_salida_sin_turno_abierto_rechazada_para_cajero`; `test_salida_se_liga_al_turno_y_suma_en_resumen`; `test_cierre_doble_rechazado`; `test_cajero_no_cierra_turno_ajeno`; `test_reporte_dia_cuenta_entradas_salidas_e_ingresos`; `test_reporte_dia_vacio_devuelve_ceros`; `test_exportar_csv_con_bom_y_encabezados`.
- [ ] **Step 2:** correr → FALLA.
- [ ] **Step 3:** Implementar; el reporte agrupa por la fecha de la columna `entrada`/`salida`.
- [ ] **Step 4:** correr toda la suite → PASA.
- [ ] **Step 5: Commit** `git add -- parkcontrol_app/services tests/app/test_caja_reportes.py && git commit -m "services: caja y reportes"`

### Task 8: Cáscara de la app, tema y login

**Files:**
- Create: `parkcontrol_app/main.py`, `parkcontrol_app/ui/viewmodels/session.py`, `parkcontrol_app/ui/qml/Main.qml`, `Theme.qml` (singleton con colores, radios, duraciones), `LoginView.qml`, `SetupAdminView.qml`, `components/AppButton.qml`, `components/AppField.qml`, `parkcontrol_app/ui/qml/qmldir`
- Test: `tests/app/test_ui_login.py`

**Interfaces:**
- Consumes: `Auth`, `migrar`, `abrir`
- Produces: `main()->int` (abre/migra la base junto al programa, crea `QApplication`, expone `session` al QML, carga `Main.qml`), `class SessionVM(QObject)` con propiedades `needsSetup:bool`, `loggedIn:bool`, `userName:str`, `role:str`, `error:str`, `lockedMessage:str`; slots `login(usuario:str, clave:str)->None`, `createAdmin(usuario:str, nombre:str, clave:str, repetir:str)->None`, `logout()->None`, `can(accion:str)->bool`; signal `changed`.
- QML: `Main.qml` usa `StackView` con transiciones de deslizamiento y fundido; tema oscuro "garaje nocturno" con alternativa clara (`Theme.dark: bool`); el login muestra errores, bloquea el botón mientras procesa, y Enter envía.

- [ ] **Step 1: Tests** (offscreen): `test_main_qml_carga_sin_errores` (`QQmlApplicationEngine` con `Main.qml` → `rootObjects()` no vacío y sin warnings); `test_session_primer_arranque_pide_crear_admin` (`needsSetup is True`); `test_create_admin_valida_claves_distintas` (error "Las claves no coinciden."); `test_login_correcto_marca_loggedIn_y_rol`; `test_login_incorrecto_deja_mensaje`; `test_logout_limpia_sesion`.
- [ ] **Step 2:** correr → FALLA.
- [ ] **Step 3:** Implementar `SessionVM` sobre `Auth` y las vistas QML descritas.
- [ ] **Step 4:** correr → PASA.
- [ ] **Step 5 (verificación visual):** abrir `python -m parkcontrol_app.main`, ver el login y la creación del admin con captura de pantalla; ajustar con la skill `frontend-design`.
- [ ] **Step 6: Commit** `git add -- parkcontrol_app tests/app/test_ui_login.py && git commit -m "ui: tema, login y primer admin"`

### Task 9: Mapa animado de espacios

**Files:**
- Create: `parkcontrol_app/ui/viewmodels/mapa.py`, `parkcontrol_app/ui/qml/MapaView.qml`, `components/SpaceCard.qml`, `components/VehicleArt.qml`, `components/ZoneHeader.qml`, `components/StatTile.qml`
- Test: `tests/app/test_ui_mapa.py`

**Interfaces:**
- Consumes: `ParqueoService.mapa/entrada`, `SessionVM.can`
- Produces: `class MapaModel(QAbstractListModel)` con roles `numero, zona, ocupado, placa, tipo, minutos, total, estado, tiempoTexto`; `refresh()->None`; `class MapaVM(QObject)` con propiedades `libres:int, ocupados:int, cobradoHoy:float, salidasHoy:int` y slot `tick()->None` (timer de 1 s que recalcula minutos, total y estado sin reconstruir el modelo).
- QML `SpaceCard`: libre = verde con icono de parqueo y "+"; al ocupar, el icono se transforma y el vehículo del tipo (`VehicleArt`) entra deslizándose con rebote, aparece la placa y el contador; el borde cambia de verde (normal) a ámbar (largo) y rojo (excedido) con transición de color; al salir, el vehículo se va y la tarjeta vuelve a verde; hover con elevación; el contador y el total "ruedan". Clic en libre abre entrada rápida; clic en ocupado abre salida.

- [ ] **Step 1: Tests:** `test_modelo_expone_libres_y_ocupados` (rowCount == capacidad; el espacio ocupado tiene `ocupado=True` y la placa correcta); `test_refresh_actualiza_fila_tras_entrada` (señal `dataChanged` emitida sobre esa fila); `test_tick_avanza_minutos_y_total` (con reloj inyectado: +61 min pasa de total 50 a 100); `test_estado_cambia_a_largo_y_excedido`; `test_zonas_agrupan_espacios`; `test_mapa_qml_carga_con_40_espacios` (offscreen).
- [ ] **Step 2:** correr → FALLA.
- [ ] **Step 3:** Implementar el modelo y los componentes; el timer actualiza solo las filas ocupadas (`dataChanged` con los roles `minutos,total,estado,tiempoTexto`).
- [ ] **Step 4:** correr → PASA.
- [ ] **Step 5 (verificación visual):** abrir con 40 espacios y 8 ocupados de distintos tipos y tiempos; confirmar fluidez (sin tirones al abrir/cerrar) y colores; ajustar.
- [ ] **Step 6: Commit** `git add -- parkcontrol_app/ui tests/app/test_ui_mapa.py && git commit -m "ui: mapa animado"`

### Task 10: Registro, salida y recibo

**Files:**
- Create: `parkcontrol_app/ui/viewmodels/operacion.py`, `qml/EntradaDialog.qml`, `qml/SalidaDialog.qml`, `qml/ReciboDialog.qml`, `qml/RegistroView.qml`
- Test: `tests/app/test_ui_operacion.py`

**Interfaces:**
- Consumes: `ParqueoService`, `CajaService`, `SessionVM`
- Produces: `class OperacionVM(QObject)` con slots `entradaRapida(placa:str, tipo:str, espacio:int)->str` (devuelve `""` si ok o el mensaje de error), `entradaCompleta(datos:dict)->str`, `calcularSalida(estadiaId:int)->dict` (vista previa: minutos, horas, tarifa, total), `confirmarSalida(estadiaId:int)->dict` (texto del recibo), `buscar(filtro:str)->list`, `guardarRecibo(texto:str, ruta:str)->bool`; los diálogos tienen siempre botón Cancelar y cierre con Esc.
- Comportamiento: entrada rápida pide solo placa y tipo y pone la hora sola; el diálogo de salida muestra tiempo y total en vivo antes de confirmar; el recibo se puede copiar o guardar como `.txt`; los botones de editar y eliminar solo existen para admin; errores del servicio se muestran en el diálogo sin cerrarlo.

- [ ] **Step 1: Tests:** `test_entrada_rapida_ok_devuelve_vacio`; `test_entrada_placa_duplicada_devuelve_mensaje`; `test_entrada_con_parqueo_lleno_devuelve_mensaje`; `test_calcular_salida_previa_no_modifica_datos` (la estadía sigue abierta); `test_confirmar_salida_devuelve_recibo_y_cierra`; `test_guardar_recibo_escribe_txt_utf8`; `test_cajero_sin_turno_recibe_mensaje_al_cobrar`; `test_dialogos_qml_cargan` (offscreen).
- [ ] **Step 2:** correr → FALLA.
- [ ] **Step 3:** Implementar `OperacionVM` delegando en los servicios y capturando `ValueError`/`PermissionError` como texto.
- [ ] **Step 4:** correr → PASA.
- [ ] **Step 5 (verificación visual):** recorrer entrada → ver el vehículo aparecer → salida → recibo, con captura.
- [ ] **Step 6: Commit** `git add -- parkcontrol_app/ui tests/app/test_ui_operacion.py && git commit -m "ui: entrada, salida y recibo"`

### Task 11: Caja, reportes, administración y auditoría (pantallas)

**Files:**
- Create: `parkcontrol_app/ui/viewmodels/admin.py`, `qml/CajaView.qml`, `qml/ReportesView.qml`, `qml/AdminView.qml` (usuarios, tarifas, capacidad y zonas, respaldo), `qml/AuditoriaView.qml`, `qml/components/BarChart.qml`
- Test: `tests/app/test_ui_admin.py`

**Interfaces:**
- Consumes: `CajaService`, `reportes`, `Auth`, `ParqueoService`, `auditoria`, `db.migraciones.respaldo`
- Produces: `class AdminVM(QObject)` con slots `usuarios()->list`, `crearUsuario(datos:dict)->str`, `cambiarRol(id:int, rol:str)->str`, `activar(id:int, activo:bool)->str`, `resetClave(id:int, nueva:str)->str`, `guardarTarifas(tarifas:dict)->str`, `guardarCapacidad(n:int)->str`, `respaldar(ruta:str)->str`, `auditoria(desde:str, hasta:str)->list`, `reporte(fecha:str)->dict`, `exportarCsv(fecha:str, ruta:str)->str`, `abrirTurno(fondo:float)->str`, `cerrarTurno()->dict` (todos devuelven `""` o el mensaje de error). Las vistas se muestran según `session.can(...)`: el cajero no ve Admin; el supervisor ve Reportes y Auditoría pero no Entrada.
- Reportes con navegación por día (anterior/siguiente/hoy), tarjetas de resumen y gráfico de barras por tipo; todo con transiciones.

- [ ] **Step 1: Tests:** `test_crear_usuario_desde_vm_valida_y_audita`; `test_no_degradar_ultimo_admin_devuelve_mensaje`; `test_guardar_tarifas_rechaza_negativos_y_no_numericos`; `test_capacidad_fuera_de_rango_devuelve_mensaje`; `test_respaldo_crea_archivo`; `test_exportar_csv_crea_archivo`; `test_cierre_de_turno_devuelve_resumen`; `test_vistas_visibles_segun_rol` (la tabla de visibilidad por rol devuelve lo esperado); `test_vistas_qml_cargan` (offscreen).
- [ ] **Step 2:** correr → FALLA.
- [ ] **Step 3:** Implementar `AdminVM` y las vistas; las tarifas y la capacidad se validan antes de llamar al servicio.
- [ ] **Step 4:** correr → PASA.
- [ ] **Step 5 (verificación visual):** capturas de cada pantalla con cada rol.
- [ ] **Step 6: Commit** `git add -- parkcontrol_app/ui tests/app/test_ui_admin.py && git commit -m "ui: caja, reportes, administracion y auditoria"`

### Task 12: Documentación, lanzadores y CI

**Files:**
- Modify: `README.md`, `CHANGELOG.md` (entrada 3.0.0), `docs/USO.md`, `scripts/ABRIR_ParkControl.bat` (usa `.venv`), `.github/workflows/tests.yml` (Python 3.12 a 3.14, `pip install PySide6 pytest`, `QT_QPA_PLATFORM=offscreen`)
- Create: `scripts/CREAR_EXE_V3.bat` (PyInstaller sobre `parkcontrol_app/main.py` con `--collect-all PySide6` y el icono de `assets/`), `docs/ROLES.md`

- [ ] **Step 1:** Actualizar README (instalación con venv, roles, capturas), CHANGELOG `3.0.0` y la guía de uso con el flujo nuevo.
- [ ] **Step 2:** Verificar el lanzador: `scripts\ABRIR_ParkControl.bat` abre la app en una máquina con el `.venv` creado.
- [ ] **Step 3:** Correr la suite completa (`pytest`) → todo en verde, incluidas las 10 pruebas heredadas.
- [ ] **Step 4:** Construir el `.exe` con el script y abrirlo; comprobar login, entrada, salida y migración de una copia de la base 2.0 real del usuario.
- [ ] **Step 5: Commit** `git add -- README.md CHANGELOG.md docs scripts .github && git commit -m "docs y empaque 3.0"`
