# ParkControl 3.0: rediseño con PySide6 (diseño)

Fecha: 2026-12-14 · Estado: aprobado por Carlos (2026-12-14)

## Intención y por qué
Carlos ayuda a un amigo con su parqueo. ParkControl 2.0 funciona (Tkinter + SQLite) pero se ve básico, no tiene usuarios ni roles, y no está preparado para crecer. Se quiere una app de escritorio **espectacular**, fuera de lo común, con espacios bien organizados, transiciones y animaciones, y una gestión de tiempos y cobros más sólida. A futuro: varios parqueos en distintas ubicaciones, supervisados desde una computadora madre, celular o tablet.

## Metas
- App de escritorio Windows con PySide6, interfaz animada y fluida (objetivo 60 fps en un equipo modesto).
- Login con usuario y clave individuales y 3 roles: administrador, cajero, supervisor.
- Mapa de espacios organizado por zonas. Espacio libre: verde con icono de parqueo. Al dar entrada: aparece el vehículo (según tipo) con animación, placa y contador de tiempo en vivo; el color cambia según el tiempo dentro.
- Hora de entrada automática al registrar. Al salir: cálculo del total y recibo.
- Cierre de caja por turno y auditoría de acciones (quién, qué, cuándo).
- Conservar todos los datos de ParkControl 2.0 (migración automática con copia .bak).

## No metas (fase 1)
- Monitoreo desde celular/tablet, panel central multi-parqueo y sincronización: van en fase 2. Solo se deja el modelo de datos preparado.
- No depender de internet ni de la nube.
- No cambiar las reglas de cobro por defecto (hora iniciada, mínimo una hora).

## Antimetas (fracaso aunque "funcione")
- Perder o corromper datos existentes en la migración.
- Animaciones que traben la app o distraigan al cajero.
- Que cobre distinto que la versión 2.0 con la configuración por defecto.

## Enfoques considerados
1. CustomTkinter: rápido, pero animaciones limitadas y sin camino a móvil. Descartado.
2. **PySide6 con Qt Quick (QML) + lógica en Python (elegido).** Mejor motor de animación, aspecto profesional, reutiliza la lógica y pruebas actuales.
3. Híbrido escritorio + nube: dos interfaces que mantener. Descartado.
Dentro de PySide6, se elige Qt Quick sobre Qt Widgets por ser el que permite animaciones fluidas aceleradas por GPU (decisión del diseñador).

## Arquitectura
Paquete `parkcontrol/` separado por responsabilidades (hoy todo vive en `parkcontrol.py`, ~1,450 líneas):
- `core/`: cobro, tiempos, validaciones, formato de recibo (se portan de la versión actual con sus pruebas).
- `db/`: SQLite, migraciones versionadas, respaldos.
- `services/`: autenticación y permisos, parqueo (entradas/salidas), caja (turnos), reportes, auditoría.
- `ui/`: QML (pantallas y componentes) y *view-models* en Python.
- `app.py`: arranque. `parkcontrol.py` actual queda como versión heredada hasta tener paridad.

## Modelo de datos (preparado para varios parqueos)
Tablas: `parqueos`, `usuarios` (rol, clave con sal), `zonas`, `espacios`, `estadias` (vehículo, entrada, salida, total, espacio, usuario que cobró), `tarifas` (por parqueo y tipo), `turnos_caja`, `auditoria`, `config`. Todas con `parqueo_id`. Migración desde 2.0: crea un parqueo por defecto, conserva vehículos y tarifas; al primer arranque se crea el administrador.

## Roles y permisos
| Acción | Admin | Cajero | Supervisor |
|---|---|---|---|
| Entradas, salidas y cobro | sí | sí | no |
| Ver mapa | sí | sí | sí |
| Editar o eliminar registros | sí | no | no |
| Tarifas, capacidad, zonas | sí | no | no |
| Reportes completos y cierres | sí | solo su turno | sí |
| Gestionar usuarios y ver auditoría | sí | no | ver auditoría |

## Tiempos y cobro
Por defecto idéntico a 2.0. Nuevas opciones configurables, apagadas por defecto: minutos de tolerancia, tarifa máxima diaria, alerta de estadía larga. El contador en vivo y el total se calculan con la misma función que el cobro final.

## Pantallas
Login · Mapa (zonas, tarjetas de espacio animadas, resumen del día) · Registro y búsqueda · Salida y recibo · Caja y turnos · Reportes con gráficos · Administración (usuarios, tarifas, zonas, capacidad, respaldo) · Auditoría. Tema oscuro con alternativa clara.

## Dirección visual (propuesta mía, ajustable)
Estilo "garaje nocturno": fondo oscuro profundo, tarjetas con cristal translúcido, acento verde esmeralda (libre), ámbar (tiempo largo), rojo (excedido). Transiciones entre pantallas, entrada animada del vehículo, contadores que "ruedan", números del total con animación.

## Pruebas y calidad
pytest para core, servicios y migraciones (se reutilizan las pruebas de 2.0). Pruebas de arranque de QML sin pantalla. Cada módulo se entrega completo: validaciones, cancelar o cerrar, errores y casos límite.

## Entorno
Requiere Python 3.12 o 3.13 (PySide6 puede no soportar 3.15 aún) y PySide6. Empaquetado a `.exe` en una etapa posterior.

## Decisiones que quedan al constructor
Nombres de módulos, íconos y vehículos animados, paleta exacta, librería de gráficos (Qt Charts o propia).

## Decisiones del diseñador (a confirmar por Carlos al revisar)
1. **Caja:** un cajero sin turno abierto no puede cobrar (debe abrir turno); el administrador queda exento. Si se prefiere cobrar sin turno, se relaja esta regla.
2. **Claves:** la clave única de la versión 2.0 no se migra; al primer arranque se crea el administrador (usuario y clave nuevos). Las claves nuevas usan PBKDF2 con sal.
