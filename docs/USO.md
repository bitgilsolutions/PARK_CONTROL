# Guía de uso de ParkControl 3.0

## 1. Primer inicio

Abre ParkControl con `scripts\ABRIR_ParkControl.bat` (la primera vez prepara todo solo y necesita internet) o con `ParkControl.exe` si ya lo creaste.

- **Si es una instalación nueva**, la aplicación te pide crear el **administrador**: usuario, nombre y una clave de al menos 6 caracteres.
- **Si vienes de la versión 2.0**, en el primer arranque tus datos (vehículos, tarifas, capacidad) se actualizan solos y se guarda una copia `parkcontrol.db.bak`. La clave única de la 2.0 no se traslada: también se crea el administrador.

> Una vez actualizada, la base de datos ya no la puede abrir la versión 2.0.

Después, cada persona entra con su usuario y su clave. Quién puede hacer qué está en [`ROLES.md`](ROLES.md).

## 2. El mapa del parqueo

Es la pantalla principal. Arriba ves cuántos espacios hay **libres**, **ocupados**, las **salidas de hoy** y lo **cobrado hoy**.

| Lo que ves | Significa |
|---|---|
| Círculo verde con una **P** que late | Espacio libre |
| Un vehículo con la placa y un cronómetro | Espacio ocupado; el cronómetro y el total suben en vivo |
| Cronómetro azul → ámbar → rojo | Estadía normal → larga (4 h) → excedida (12 h) |

## 3. Dar entrada

1. Pulsa **+ Nueva entrada** (o `Ctrl+N`), o haz clic en un espacio **libre** para usar ese espacio.
2. Escribe la **placa** y elige el **tipo**. La **hora de entrada se pone sola**.
3. Si quieres, pulsa **Agregar datos del dueño** (nombre, cédula de 11 dígitos, teléfono de 10).
4. **Registrar entrada**. Con **Cancelar** o `Esc` no se guarda nada.

Si la placa ya está dentro o el parqueo está lleno, el mensaje aparece en la misma ventana.

## 4. Dar salida y cobrar

1. Haz clic en el espacio **ocupado** (o **Cobrar** en *Registros*).
2. La ventana muestra el tiempo y el **total a pagar en vivo**.
3. **Cobrar y generar recibo**: aparece el recibo, que puedes **copiar** o **guardar como .txt**.

Se cobra **cada hora iniciada**, con un mínimo de una hora. Un cajero necesita tener su **turno de caja abierto**.

## 5. Caja (turnos)

En **Caja** abres tu turno con el **fondo inicial** y ves cuánto llevas cobrado. Al terminar, **Cerrar turno** muestra el resumen por tipo de vehículo.

## 6. Registros

Lista de todos los vehículos con búsqueda por placa, nombre o cédula. Los administradores ven además **Editar** y **Eliminar** (con confirmación).

## 7. Reportes y auditoría

- **Reportes:** navega por día (anterior, siguiente, hoy), con entradas, salidas, ingresos, estadía promedio y barras por tipo. **Exportar CSV** abre en Excel.
- **Auditoría:** quién hizo qué y cuándo, con filtro por fechas (`AAAA-MM-DD`).

## 8. Administración (solo administradores)

Usuarios (crear, cambiar rol, restablecer clave, activar o desactivar), **tarifas**, **capacidad** (1 a 500 espacios) y **copia de seguridad** de toda la base.

## 9. Copia de seguridad

Usa **Administración → Crear copia de seguridad** y guarda el archivo fuera de la computadora del parqueo. Para restaurar, cierra ParkControl y reemplaza `parkcontrol.db` por la copia.

## Apariencia y menú

- **🎨 Apariencia** (en el menú): modo claro u oscuro, paleta de colores, fuente y posición del menú. Los cambios se ven al instante.
- **⇄ Mover menú**: pasa el menú de la izquierda a arriba, a abajo y otra vez a la izquierda. En el panel lateral, **« Contraer** lo deja solo con iconos.

## Claves y recuperación

- Una clave válida tiene al menos 8 caracteres, una letra y un número, y no es una clave común ni contiene tu usuario. Mientras escribes verás el medidor de fuerza y los requisitos; el ojito muestra u oculta lo escrito.
- En el inicio de sesión, **¿Olvidaste tu contraseña?** envía un código de 6 dígitos al correo registrado (vale 10 minutos).
- Para que funcione, un administrador debe configurar el correo en **Administración → Correo para recuperar claves** y cada usuario debe tener su correo (botón **Correo**). Usa **Enviar prueba** para comprobarlo.
- Si el único administrador olvida su clave antes de configurar el correo, no hay recuperación automática.

## 10. Problemas frecuentes

| Problema | Solución |
|---|---|
| «Usuario o clave incorrectos» 5 veces | La cuenta se bloquea 5 minutos; espera o pide a un administrador restablecer la clave |
| «Abre tu turno de caja antes de cobrar» | Ve a **Caja** y abre tu turno |
| «Parqueo lleno» | Registra salidas o sube la capacidad en **Administración** |
| No puedo reducir la capacidad | Hay un vehículo en un espacio con número mayor; espera a que salga |
| Se olvidó la clave del único administrador | Hay que restablecerla directamente en la base de datos; haz antes una copia del archivo `parkcontrol.db` |
