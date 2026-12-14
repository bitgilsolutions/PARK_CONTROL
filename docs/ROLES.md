# Roles y permisos

ParkControl 3.0 tiene tres roles. Cada usuario tiene uno, y la aplicación solo muestra las pantallas que ese rol puede usar.

| Pantalla / acción | Administrador | Cajero | Supervisor |
|---|:---:|:---:|:---:|
| Ver el mapa y los registros | ✔ | ✔ | ✔ |
| Dar entrada y registrar salidas (cobrar) | ✔ | ✔ | — |
| Abrir y cerrar su turno de caja | ✔ | ✔ | — |
| Editar o eliminar registros | ✔ | — | — |
| Reportes por día y exportar a CSV | ✔ | — | ✔ |
| Auditoría (quién hizo qué y cuándo) | ✔ | — | ✔ |
| Tarifas, capacidad y copia de seguridad | ✔ | — | — |
| Crear usuarios, cambiar roles, restablecer claves | ✔ | — | — |

## Reglas importantes

- **Primer arranque:** si no hay usuarios, la aplicación pide crear el primer **administrador**. La clave única de la versión 2.0 no se traslada.
- **Turno de caja:** un cajero solo puede cobrar con un turno abierto (así cada cobro queda en el cierre de su caja). El administrador puede cobrar sin turno.
- **Claves:** mínimo 6 caracteres; se guardan con PBKDF2, nunca en texto. Tras 5 intentos fallidos la cuenta se bloquea 5 minutos.
- **Protecciones del administrador:** nadie puede desactivar ni degradar al último administrador activo, y un administrador no puede desactivar su propia cuenta ni cambiar su propio rol.
- **Auditoría:** se registran inicios y cierres de sesión, entradas, salidas, ediciones, eliminaciones, cambios de tarifas y capacidad, turnos, usuarios y copias de seguridad.
