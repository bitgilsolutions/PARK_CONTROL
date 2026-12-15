# Historial de cambios

Todos los cambios importantes de ParkControl se anotan aquí.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones usan [SemVer](https://semver.org/lang/es/).

## [Sin publicar]

### Añadido (Fase 1)
- Barra superior con el usuario siempre en la esquina superior derecha: menú con foto, cambiar contraseña, apariencia rápida y cerrar sesión; botón pequeño "⇄" para mover el menú (la posición se recuerda).
- Menú lateral estilo Bravío OS: marca con logo y nombre del comprador (al tocarla abre el **Dashboard**), botón pequeño para contraer, sin "Nueva entrada". La app abre siempre en el Mapa.
- Dashboard de estadísticas (hoy, 7 días, mes, 12 meses, por tipo de vehículo).
- Mapa: bloque de 20 espacios para motos (M1–M20) bajo un separador; anular una entrada con motivo desde el espacio.
- Registros: filtro por rango de fechas, exportar a PDF/Excel y Basurero con restauración (eliminación lógica). Reportes: rango de fechas y exportación PDF/Excel (sin librerías nuevas).
- Cobro con factura a Consumidor Final o con RNC. Datos fiscales de la empresa y espacio para NCF/e-CF.
- Pestañas Administración/Configuración, menús desplegables, logo y nombre del comprador, foto de perfil. 12 paletas de color. Esquema v6.
- Logo nuevo, ícono multitamaño del .exe y de la ventana, e identificador propio de Windows para que la barra de tareas no use el ícono de Python.

### Añadido
- Clave segura: mínimo 8 caracteres con letra y número, sin claves comunes ni el nombre de usuario; medidor de fuerza y lista de requisitos en vivo; ojito para ver u ocultar la clave.
- "¿Olvidaste tu contraseña?": código de 6 dígitos por correo (vence en 10 minutos, 5 intentos). Correo por usuario y configuración del servidor SMTP en Administración (con envío de prueba). Esquema v4.
- Tipos de vehículo nuevos (SUV, Van, Furgoneta, Tráiler) y selector en lista desplegable. Esquema v5.
- Fondo animado del login con la ciudad al anochecer y el carrito que cruza la carretera (de ParkControl 2.0), también en la creación del administrador y en recuperar clave.
- Menú en panel lateral animado (se puede contraer) que se mueve a la izquierda, arriba o abajo con un botón.
- Apariencia: 6 paletas de color, modo claro/oscuro y 8 fuentes; se guardan en este equipo.
- Barra superior adaptable: en ventanas pequeñas se compacta y las pestañas se desplazan en lugar de encimarse.

### Corregido
- La lista de tipos de vehículo ahora es un desplegable propio que sí muestra las opciones.
- El diálogo de nueva entrada ya no deja botones fuera del cuadro.
- El fondo inicial de caja acepta "1,500" o "RD$ 250".

## [3.0.0] - 2026-12-14

Reescritura de la interfaz: ahora es una aplicación de escritorio moderna con **PySide6 (Qt Quick)**.

### Añadido
- Interfaz "garaje nocturno" con tema oscuro y claro, transiciones y animaciones.
- Mapa animado: el espacio libre es un icono **P** verde que se convierte en el vehículo con un cronómetro y el total en vivo.
- Inicio de sesión con roles: **administrador, cajero y supervisor**, con bloqueo de 5 minutos tras 5 intentos fallidos.
- Turnos de caja con fondo inicial y resumen de cierre.
- Auditoría de acciones, administración de usuarios, tarifas, capacidad y copia de seguridad.
- Reportes por día con gráfico de barras y exportación a CSV; recibo que se copia o se guarda como `.txt`.
- Base de datos preparada para varios parqueos (`parqueo_id`) para la fase 2.
- Pruebas automáticas de la lógica, los view-models y la carga de las pantallas.

### Cambiado
- La base de datos pasa al esquema v3; la de la versión 2.0 se migra sola y se guarda una copia `.bak`.
- La clave única de la 2.0 no se migra: el primer arranque crea el administrador.
- Lanzadores y empaquetado actualizados (`scripts/ABRIR_ParkControl.bat`, `scripts/CREAR_EXE_V3.bat`).

### Notas
- Una vez migrada, la base de datos ya no la abre la versión 2.0 (`parkcontrol.py` se conserva en el repositorio).

## [2.0.0] - 2026-12-12

### Añadido
- Mapa del parqueo con todos los espacios (libre u ocupado), icono y color por tipo de vehículo, placa y tiempo.
- Entrada inmediata: clic en «En parqueo ahora» o en un espacio libre; la hora se pone automáticamente.
- Botones ⏱ Entrada y ⏱ Salida, y botón «⚡ Entrada ahora» en el formulario.
- Tiempo y total en vivo para los vehículos que siguen dentro.
- Salida automática con cálculo del total y recibo que se puede copiar o guardar.
- Capacidad configurable (1 a 500 espacios) y barra de ocupación.
- Reportes por día (entradas, salidas, ingresos, tiempo promedio, desglose por tipo) y exportación a CSV.
- Fecha completa de entrada y salida: el cobro es correcto en estadías de más de un día.
- Pruebas automáticas y flujo de GitHub Actions para generar el `.exe` de Windows.

### Cambiado
- La interfaz se organiza en tres pestañas: Mapa del parqueo, Registro y cobros, Reportes.
- Las bases de datos de versiones anteriores se actualizan solas y se guarda una copia `.bak`.

## [1.0.0] - 2026-11-28

### Añadido
- Portada animada y acceso protegido con clave opcional.
- Registro de vehículos con nombre, cédula, teléfono, placa y tipo (Motocicleta, Carro, Jeepeta, Camioneta, Camión, Otro).
- Tarifas por hora editables y cobro por hora iniciada.
- Búsqueda, edición, eliminación y exportación a CSV.
