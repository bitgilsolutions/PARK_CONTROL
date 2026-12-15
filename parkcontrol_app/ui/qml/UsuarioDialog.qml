import QtQuick
import "."
import "components"

// Crear usuario, cambiar el rol o restablecer la clave, según 'modo'.
AppDialog {
    id: root
    property string modo: "crear"   // "crear" | "rol" | "clave" | "correo"
    property int uid: 0
    readonly property var roles: ({ "Administrador": "admin", "Cajero": "cajero", "Supervisor": "supervisor" })
    title: modo === "crear" ? "Nuevo usuario" : (modo === "rol" ? "Cambiar rol" : (modo === "correo" ? "Correo del usuario" : "Restablecer clave"))

    function crear() {
        modo = "crear"; uid = 0
        fUsuario.text = ""; nombre.text = ""; correo.text = ""; fClave.text = ""; repetir.text = ""; rol.current = "Cajero"
        open()
    }
    function cambiarRol(fila) {
        modo = "rol"; uid = fila.id
        rol.current = fila.rolTexto
        open()
    }
    function clavePara(fila) {
        modo = "clave"; uid = fila.id
        fClave.text = ""; repetir.text = ""
        open()
    }
    function correoPara(fila) {
        modo = "correo"; uid = fila.id
        correo.text = fila.correo || ""
        open()
    }
    function guardar() {
        var msg = ""
        if ((modo === "crear" || modo === "clave") && fClave.text !== repetir.text) {
            error = "Las claves no coinciden."
            return
        }
        if (modo === "crear") msg = admin.crearUsuario({ usuario: fUsuario.text, nombre: nombre.text, clave: fClave.text, rol: roles[rol.current], correo: correo.text })
        else if (modo === "rol") msg = admin.cambiarRol(uid, roles[rol.current])
        else if (modo === "correo") msg = admin.guardarCorreoUsuario(uid, correo.text)
        else msg = admin.resetClave(uid, fClave.text)
        if (msg === "") close()
        else error = msg
    }
    onOpened: (modo === "crear" ? fUsuario : (modo === "correo" ? correo : fClave)).forceFocus()

    AppField { id: fUsuario; visible: root.modo === "crear"; width: parent.width; label: "Usuario"; placeholder: "3 a 32 caracteres, sin espacios"; onAccepted: nombre.forceFocus() }
    AppField { id: nombre; visible: root.modo === "crear"; width: parent.width; label: "Nombre (opcional)"; onAccepted: correo.forceFocus() }
    AppField { id: correo; visible: root.modo === "crear" || root.modo === "correo"; width: parent.width; label: "Correo (opcional, para recuperar la clave)"; placeholder: "usuario@correo.com"; onAccepted: root.modo === "correo" ? root.guardar() : fClave.forceFocus() }
    Column {
        visible: root.modo === "crear" || root.modo === "rol"
        width: parent.width
        spacing: 6
        Text { text: "Rol"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
        TypeChips { id: rol; width: parent.width; tipos: ["Administrador", "Cajero", "Supervisor"]; current: "Cajero" }
    }
    AppField { id: fClave; visible: root.modo === "crear" || root.modo === "clave"; width: parent.width; label: root.modo === "clave" ? "Nueva clave" : "Clave"; revealable: true; onAccepted: repetir.forceFocus() }
    ClaveHints { visible: fClave.visible; width: parent.width; clave: fClave.text; usuario: fUsuario.text }
    AppField { id: repetir; visible: root.modo === "crear" || root.modo === "clave"; width: parent.width; label: "Repite la clave"; revealable: true; onAccepted: root.guardar() }

    buttons: [
        AppButton { text: "Guardar"; onClicked: root.guardar() },
        AppButton { text: "Cancelar"; primary: false; onClicked: root.close() }
    ]
}
