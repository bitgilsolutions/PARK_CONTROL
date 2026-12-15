import QtQuick
import "."
import "components"

// Cambio de la contraseña del usuario conectado (pide la actual y aplica la misma política que al crearla).
AppDialog {
    id: root
    property bool hecho: false
    title: "Cambiar contraseña"
    dialogWidth: 460

    function abrir() {
        actual.text = ""; nueva.text = ""; repetir.text = ""
        hecho = false
        open()
    }
    function guardar() {
        var msg = session.cambiarMiClave(actual.text, nueva.text, repetir.text)
        if (msg === "") { hecho = true; error = "" }
        else error = msg
    }
    onOpened: actual.forceFocus()

    Text {
        visible: root.hecho
        width: parent.width
        wrapMode: Text.WordWrap
        text: "Listo: tu contraseña se cambió. Úsala la próxima vez que inicies sesión."
        color: Theme.accent
        font.family: Theme.fontFamily
        font.pixelSize: 15
    }
    Column {
        width: parent.width
        spacing: 4
        visible: !root.hecho
        AppField { id: actual; width: parent.width; label: "Contraseña actual"; revealable: true; onAccepted: nueva.forceFocus() }
        AppField { id: nueva; width: parent.width; label: "Contraseña nueva"; revealable: true; onAccepted: repetir.forceFocus() }
        ClaveHints { width: parent.width; clave: nueva.text; usuario: session.userName }
        AppField { id: repetir; width: parent.width; label: "Repite la contraseña nueva"; revealable: true; onAccepted: root.guardar() }
    }

    buttons: [
        AppButton { visible: !root.hecho; text: "Cambiar contraseña"; onClicked: root.guardar() },
        AppButton { text: root.hecho ? "Cerrar" : "Cancelar"; primary: root.hecho; onClicked: root.close() }
    ]
}
