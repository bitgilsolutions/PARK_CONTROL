import QtQuick
import "."
import "components"

// Confirmación de acciones que no se pueden deshacer.
AppDialog {
    id: root
    property string mensaje: ""
    property string accion: "Confirmar"
    signal confirmado()
    dialogWidth: 440

    function preguntar(titulo, texto, boton) {
        title = titulo
        mensaje = texto
        accion = boton
        open()
    }

    Text { width: parent.width; text: root.mensaje; color: Theme.muted; wrapMode: Text.WordWrap
           font.family: Theme.fontFamily; font.pixelSize: 15 }

    buttons: [
        AppButton { text: root.accion; danger: true; onClicked: { root.close(); root.confirmado() } },
        AppButton { text: "Cancelar"; primary: false; onClicked: root.close() }
    ]
}
