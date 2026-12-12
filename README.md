<p align="center">
  <img src="docs/banner.png" alt="ParkControl" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white">
  <img alt="Interfaz" src="https://img.shields.io/badge/Interfaz-Tkinter-0b6e99">
  <img alt="Base de datos" src="https://img.shields.io/badge/Datos-SQLite-003B57?logo=sqlite&logoColor=white">
  <img alt="Dependencias" src="https://img.shields.io/badge/Dependencias-ninguna-1e9e6a">
  <img alt="Licencia" src="https://img.shields.io/badge/Licencia-MIT-f5a623">
</p>

# ParkControl

**ParkControl** es un sistema de escritorio para controlar un parqueo: registra la entrada y la salida de cada vehículo, asigna un espacio, mide el tiempo que estuvo estacionado y calcula el cobro por hora. Está hecho en **Python** con **Tkinter** y **SQLite**, y **no necesita instalar ninguna librería externa**.

## Características

- **Mapa del parqueo:** todos los espacios a la vista, libres u ocupados, con el icono y el color de cada tipo de vehículo, la placa y el tiempo que lleva dentro.
- **Entrada inmediata:** un clic en la tarjeta *En parqueo ahora* (o en un espacio libre del mapa) y el vehículo entra al instante, con la **hora puesta automáticamente**.
- **Hora automática:** botones ⏱ para la hora de entrada y de salida, y total a pagar en vivo según el tiempo parqueado.
- **Cobro por hora:** tarifa editable por tipo de vehículo; se cobra cada hora iniciada (mínimo una hora), también en estadías de más de un día.
- **Salida con recibo:** la salida registra la hora sola, calcula el total y genera un recibo que se puede copiar o guardar como `.txt`.
- **Registro completo:** nombre, cédula (11 dígitos), teléfono (10 dígitos), placa, tipo y espacio. La entrada rápida solo exige placa y tipo.
- **Reportes por día:** entradas, salidas, ingresos, tiempo promedio y desglose por tipo de vehículo, con exportación a CSV (se abre en Excel).
- **Capacidad configurable** de 1 a 500 espacios, con barra de ocupación y aviso de parqueo lleno.
- **Portada animada** y **clave de acceso** opcional.
- **Búsqueda** por placa, nombre o cédula; edición y eliminación de registros.
- **Actualización segura de datos:** las bases de datos de versiones anteriores se migran solas y se guarda una copia `.bak`.

## Tipos de vehículo y tarifas iniciales

| Tipo | Precio por hora |
|---|---|
| 🏍 Motocicleta | RD$25 |
| 🚗 Carro | RD$50 |
| 🚙 Jeepeta | RD$75 |
| 🛻 Camioneta | RD$100 |
| 🚚 Camión | RD$150 |
| 🚐 Otro | RD$50 |

Todas se pueden cambiar desde el botón **💲 Tarifas**.

## Instalación y uso

### Opción 1: ejecutable de Windows (sin instalar nada)

1. Entra a la sección **Releases** del repositorio y descarga `ParkControl.exe`.
2. Haz doble clic para abrirlo.

> Si no hay ninguna versión publicada todavía, mira [Cómo generar el .exe](#cómo-generar-el-exe).

### Opción 2: con Python

Necesitas **Python 3.9 o superior** con Tkinter (en Windows y macOS ya viene incluido con el instalador de [python.org](https://www.python.org/downloads/); en Linux: `sudo apt install python3-tk`).

```bash
git clone https://github.com/TU_USUARIO/ParkControl.git
cd ParkControl
python parkcontrol.py
```

En Windows también puedes dar doble clic a `scripts/ABRIR_ParkControl.bat`.

### Opciones de línea de comandos

| Comando | Qué hace |
|---|---|
| `python parkcontrol.py` | Abre el programa |
| `python parkcontrol.py --reset-clave` | Quita la clave de acceso si se olvidó |
| `python parkcontrol.py --version` | Muestra la versión |

La guía de uso paso a paso está en [`docs/USO.md`](docs/USO.md).

## Cómo generar el .exe

**Automático (recomendado):** el flujo [`build-exe.yml`](.github/workflows/build-exe.yml) crea `ParkControl.exe` en un servidor de Windows de GitHub.

```bash
git tag v2.0.0
git push origin v2.0.0
```

Al subir la etiqueta, el `.exe` queda publicado en **Releases**. También se puede lanzar a mano desde **Actions → Crear ParkControl.exe → Run workflow**.

**En tu computadora (Windows):** doble clic a `scripts/CREAR_EXE.bat`. Al terminar aparece `ParkControl.exe` en la carpeta del proyecto.

## Estructura del proyecto

```text
ParkControl/
├── parkcontrol.py            # El programa completo
├── assets/
│   ├── parkcontrol.ico       # Icono del .exe
│   └── logo.png
├── docs/
│   ├── banner.png
│   └── USO.md                # Guía de uso
├── scripts/
│   ├── ABRIR_ParkControl.bat # Abre el programa con doble clic (Windows)
│   └── CREAR_EXE.bat         # Genera ParkControl.exe (Windows)
├── tests/                    # Pruebas automáticas (pytest)
├── .github/workflows/
│   ├── tests.yml             # Ejecuta las pruebas en cada push
│   └── build-exe.yml         # Genera el .exe y lo publica en Releases
├── CHANGELOG.md
├── LICENSE
└── requirements-dev.txt
```

## Datos

Todo se guarda en un archivo `parkcontrol.db` (SQLite) junto al programa o al `.exe`. Para hacer una copia de seguridad basta con copiar ese archivo. Contiene tres tablas:

| Tabla | Contenido |
|---|---|
| `vehiculos` | Placa, tipo, cliente, fecha y hora de entrada y de salida, espacio y total cobrado |
| `tarifas` | Precio por hora de cada tipo de vehículo |
| `config` | Nombre y textos de la portada, capacidad y clave (guardada cifrada con SHA-256 y sal) |

## Pruebas

```bash
pip install -r requirements-dev.txt
pytest
```

Las pruebas cubren el cálculo de cobros, las validaciones, la asignación de espacios, las migraciones de base de datos y un recorrido completo de la interfaz (con Tkinter simulado, así que no necesitan pantalla). Se ejecutan automáticamente en GitHub con Python 3.9 a 3.12.

## Autor

**Fausto Ramón Díaz** · Estudiante de Ingeniería de Software · UAPA

## Licencia

Distribuido bajo la licencia [MIT](LICENSE).
