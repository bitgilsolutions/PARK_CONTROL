# Historial de cambios

Todos los cambios importantes de ParkControl se anotan aquí.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones usan [SemVer](https://semver.org/lang/es/).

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
