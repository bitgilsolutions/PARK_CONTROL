import QtQuick
import "."
import "components"

// Crear usuario, cambiar el rol o restablecer la clave, según 'modo'.
AppDialog {
    id: root
    property string modo: "crear"   // "crear" | "rol" | "clave"
    property int uid: 0
    readonly property var roles: ({ "Administrador": "admin", "Cajero": "cajero", "Supervisor": "supervisor" })
    title: modo === "crear" ? "Nuevo usuario" : (modo === "rol" ? "Cambiar rol" : "Restablecer clave")

    function crear() {
        modo = "crear"; uid = 0
        usuario.text = ""; nombre.text = ""; clave.text = ""; repetir.text = ""; rol.current = "Cajero"
        open()
    }
    function cambiarRol(fila) {
        modo = "rol"; uid = fila.id
        rol.current = fila.rolTexto
        open()
    }
    function clavePara(fila) {
        modo = "clave"; uid = fila.id
        clave.text = ""; repetir.text = ""
        open()
    }
    function guardar() {
        var msg = ""
        if (modo !== "rol" && clave.text !== repetir.text) {
            error = "Las claves no coinciden."
            return
        }
        if (modo === "crear") msg = admin.crearUsuario({ usuario: usuario.text, nombre: nombre.text, clave: clave.text, rol: roles[rol.current] })
        else if (modo === "rol") msg = admin.cambiarRol(uid, roles[rol.current])
        else msg = admin.resetClave(uid, clave.text)
        if (msg === "") close()
        else error = msg
    }
    onOpened: (modo === "crear" ? usuario : clave).forceFocus()

    AppField { id: usuario; visible: root.modo === "crear"; width: parent.width; label: "Usuario"; placeholder: "3 a 32 caracteres, sin espacios"; onAccepted: nombre.forceFocus() }
    AppField { id: nombre; visible: root.modo === "crear"; width: parent.width; label: "Nombre (opcional)"; onAccepted: clave.forceFocus() }
    Column {
        visible: root.modo !== "clave"
        width: parent.width
        spacing: 6
        Text { text: "Rol"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
        TypeChips { id: rol; width: parent.width; tipos: ["Administrador", "Cajero", "Supervisor"]; current: "Cajero" }
    }
    AppField { id: clave; visible: root.modo !== "rol"; width: parent.width; label: root.modo === "clave" ? "Nueva clave (mínimo 6)" : "Clave (mínimo 6)"; echoMode: TextInput.Password; onAccepted: repetir.forceFocus() }
    AppField { id: repetir; visible: root.modo !== "rol"; width: parent.width; label: "Repite la clave"; echoMode: TextInput.Password; onAccepted: root.guardar() }

    buttons: [
        AppButton { text: "Guardar"; onClicked: root.guardar() },
        AppButton { text: "Cancelar"; primary: false; onClicked: root.close() }
    ]
}
