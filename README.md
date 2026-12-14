<p align="center">
  <img src="docs/banner.png" alt="ParkControl" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white">
  <img alt="Interfaz" src="https://img.shields.io/badge/Interfaz-PySide6%20(Qt%20Quick)-41cd52">
  <img alt="Base de datos" src="https://img.shields.io/badge/Datos-SQLite-003B57?logo=sqlite&logoColor=white">
  <img alt="Dependencias" src="https://img.shields.io/badge/Dependencias-PySide6-1e9e6a">
  <img alt="Licencia" src="https://img.shields.io/badge/Licencia-MIT-f5a623">
</p>

# ParkControl

**ParkControl** es un sistema de escritorio para controlar un parqueo: registra la entrada y la salida de cada vehículo, asigna un espacio, mide el tiempo que estuvo estacionado y calcula el cobro por hora. La versión **3.0** estrena una interfaz moderna hecha con **PySide6 (Qt Quick)** y guarda los datos en **SQLite**.

## Características

- **Mapa animado:** un espacio libre es un icono **P** verde; al entrar un vehículo se convierte en el carro con su placa, un **cronómetro en vivo** y el total que va subiendo.
- **Entrada rápida:** solo placa y tipo; la **hora de entrada se pone sola**. Los datos del dueño son opcionales.
- **Salida con total en vivo y recibo** que se puede copiar o guardar como `.txt`.
- **Roles:** administrador, cajero y supervisor, con bloqueo temporal tras intentos fallidos (ver [`docs/ROLES.md`](docs/ROLES.md)).
- **Turnos de caja** con fondo inicial y resumen de cierre.
- **Reportes por día** con gráfico por tipo de vehículo y exportación a CSV (abre en Excel).
- **Administración:** usuarios, tarifas, capacidad (1 a 500 espacios) y copia de seguridad.
- **Auditoría** de lo que hace cada usuario.
- **Tema oscuro y claro**, transiciones y animaciones.
- **Preparado para varios parqueos** (la base de datos ya lleva `parqueo_id`; la supervisión remota es la fase 2).
- **Actualización segura:** la base de datos de la versión 2.0 se migra sola y se guarda una copia `.bak`.

## Tipos de vehículo y tarifas iniciales

| Tipo | Precio por hora |
|---|---|
| Motocicleta | RD$25 |
| Carro | RD$50 |
| Jeepeta | RD$75 |
| Camioneta | RD$100 |
| Camión | RD$150 |
| Otro | RD$50 |

Se cambian en **Administración → Tarifas**. Se cobra cada hora iniciada, con un mínimo de una hora.

## Instalación y uso

### Windows (lo más fácil)

Doble clic a `scripts\ABRIR_ParkControl.bat`. La primera vez crea el entorno (`.venv`) e instala PySide6 solo; necesita internet y Python 3.12 o superior (si no lo encuentra, ofrece instalarlo).

### Con Python

```bash
git clone https://github.com/TU_USUARIO/ParkControl.git
cd ParkControl
python -m venv .venv
.venv\Scripts\activate          # en Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python iniciar_parkcontrol.py
```

### Primer arranque

Si no hay usuarios, ParkControl pide crear el **administrador**. Si ya tenías datos de la versión 2.0, se migran solos (la clave única de la 2.0 no se traslada). La guía paso a paso está en [`docs/USO.md`](docs/USO.md).

> La versión 2.0 (`parkcontrol.py`) se conserva en el repositorio, pero no puede abrir una base de datos ya migrada a 3.0.

## Cómo generar el .exe

**En tu computadora (Windows):** doble clic a `scripts\CREAR_EXE_V3.bat`. Tarda varios minutos (PySide6 es grande). Al terminar aparece `ParkControl.exe` en la carpeta del proyecto; el `.exe` usa el `parkcontrol.db` que tenga a su lado.

**Automático:** el flujo [`build-exe.yml`](.github/workflows/build-exe.yml) lo crea en GitHub al subir una etiqueta (`git tag v3.0.0 && git push origin v3.0.0`) o desde **Actions → Run workflow**.

## Estructura del proyecto

```text
ParkControl/
├── iniciar_parkcontrol.py    # Punto de entrada de la versión 3.0
├── parkcontrol_app/
│   ├── core/                 # Reglas puras: tiempo, cobro, validación, recibo
│   ├── db/                   # Conexión SQLite y migraciones (esquema v3)
│   ├── services/             # Auth/roles, parqueo, caja, reportes, auditoría
│   ├── ui/viewmodels/        # Puente Python <-> QML (sesión, mapa, operación, admin)
│   ├── ui/qml/               # Pantallas, diálogos y componentes
│   └── main.py
├── parkcontrol.py            # Versión 2.0 (Tkinter), conservada
├── assets/                   # Icono y logo
├── docs/                     # USO.md, ROLES.md, diseño y plan
├── scripts/                  # Lanzadores y creador del .exe (Windows)
├── tests/                    # Pruebas automáticas (pytest)
└── .github/workflows/        # Pruebas y generación del .exe
```

## Datos

Todo se guarda en un archivo `parkcontrol.db` (SQLite) junto al programa o al `.exe`. Para respaldar usa **Administración → Crear copia de seguridad**. Tablas principales: `parqueos`, `zonas`, `espacios`, `usuarios`, `estadias`, `tarifas`, `turnos_caja`, `auditoria` y `config`.

## Pruebas

```bash
pip install -r requirements-dev.txt
pytest
```

Cubren el cobro, las validaciones, la migración desde la 2.0, los roles, el parqueo, la caja, los reportes y los view-models. Las pruebas que cargan las pantallas con Qt Quick real se omiten solas donde no hay entorno gráfico. En GitHub se ejecutan con Python 3.12 a 3.14.

## Autor

**Fausto Ramón Díaz** · Estudiante de Ingeniería de Software · UAPA

## Licencia

Distribuido bajo la licencia [MIT](LICENSE).
