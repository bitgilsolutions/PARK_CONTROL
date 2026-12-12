# Guía de uso de ParkControl

## 1. Primer inicio

Al abrir el programa aparece la **portada**. Pulsa **Ingresar al sistema** para entrar.
Si pusiste una clave, el sistema te la pedirá.

Desde la portada también puedes:

- **🔑 Clave de acceso:** poner, cambiar o quitar la clave (mínimo 4 caracteres).
- **✏ Personalizar portada:** cambiar el nombre, la descripción y los créditos.

Antes de empezar revisa dos cosas en la parte de arriba:

- **💲 Tarifas:** el precio por hora de cada tipo de vehículo.
- **⚙ Capacidad:** cuántos espacios tiene tu parqueo (inicia en 40).

## 2. Dar entrada a un vehículo

Hay tres maneras, todas con la **hora de entrada automática**:

1. **Tarjeta «En parqueo ahora»:** haz clic, escribe la placa, elige el tipo y pulsa **⚡ Dar entrada ahora**. Nombre, cédula y teléfono son opcionales.
2. **Mapa del parqueo:** haz clic en un espacio **libre** (con el signo +). Se abre la misma ventana con ese espacio ya elegido.
3. **Registro y cobros → ⚡ Entrada ahora:** llena la placa (y los datos del cliente si quieres) y pulsa el botón.

También puedes registrar con **➕ Registrar** un vehículo con todos los datos. En ese caso la cédula debe tener 11 dígitos y el teléfono 10. Los botones **⏱ Entrada** y **⏱ Salida** ponen la hora actual.

Mientras escribes, el programa muestra el tiempo y el total a pagar en vivo.

## 3. Dar salida y cobrar

1. En el **mapa**, haz clic en el espacio **ocupado**; o en **Registro y cobros**, selecciona el vehículo y pulsa **🚪 Registrar salida y cobrar**.
2. El programa pone la hora de salida automáticamente y muestra el tiempo, las horas cobradas y el **total a pagar**.
3. Confirma, y aparece el **recibo**. Puedes copiarlo o guardarlo como archivo de texto.

**Cómo se cobra:** cada hora iniciada cuenta como hora completa, con un mínimo de una hora. Por ejemplo, 2 h 15 min en una jeepeta (RD$75 por hora) se cobran como 3 horas = RD$225.

## 4. Mapa del parqueo

| Elemento | Significado |
|---|---|
| Cuadro blanco con borde verde y **＋** | Espacio libre |
| Cuadro de color con icono y placa | Espacio ocupado (el color depende del tipo de vehículo) |
| Texto inferior del cuadro | Tiempo dentro y total estimado hasta ahora |
| Barra de ocupación | Cuántos espacios están en uso |

## 5. Registro y cobros

Lista de todos los vehículos con su espacio, hora de entrada, salida, tiempo y total. Los que siguen dentro aparecen como **En parqueo** y su total es un estimado (≈) que se actualiza solo.

- **🔍 Buscar:** por placa, nombre o cédula.
- **✏ Editar** (o doble clic): corrige cualquier dato, incluidas las fechas y el espacio.
- **🗑 Eliminar:** borra un registro.
- **⬇ Exportar CSV:** guarda todo en un archivo que abre Excel.

## 6. Reportes

Elige un día (con ◀ ▶, **Hoy** o escribiendo la fecha como `2026-12-14`) y verás las entradas, las salidas, los ingresos, el tiempo promedio, el desglose por tipo de vehículo y la lista de salidas. **⬇ Exportar el día** lo guarda en CSV.

## 7. Copia de seguridad

Todo está en el archivo `parkcontrol.db`, junto al programa. Copia ese archivo para respaldar tus datos y devuélvelo a la misma carpeta para restaurarlos.

## 8. Problemas frecuentes

| Problema | Solución |
|---|---|
| Olvidé la clave | Ejecuta `python parkcontrol.py --reset-clave` |
| «Parqueo lleno» | Sube la capacidad en **⚙ Capacidad** o registra la salida de algún vehículo |
| «Esta placa ya está dentro del parqueo» | Ese vehículo no tiene salida registrada; regístrasela primero |
| No puedo reducir la capacidad | Hay un vehículo en un espacio con número mayor; espera a que salga |
| En Linux no abre | Instala Tkinter: `sudo apt install python3-tk` |
