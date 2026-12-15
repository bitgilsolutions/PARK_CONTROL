import QtQuick
import "."
import "components"

AuthScaffold {
    id: root
    property string screenKey: "login"
    signal olvido()
    subtitle: "Inicia sesión para continuar"
    error: session.error

    function enviar() {
        session.login(fUsuario.text, fClave.text)
        fClave.text = ""
        fClave.forceFocus()
    }

    AppField {
        id: fUsuario
        width: parent.width
        label: "Usuario"
        placeholder: "tu usuario"
        onAccepted: fClave.forceFocus()
    }
    AppField {
        id: fClave
        width: parent.width
        label: "Clave"
        placeholder: "tu clave"
        revealable: true
        onAccepted: root.enviar()
    }
    AppButton {
        width: parent.width
        text: "Entrar"
        enabled: fUsuario.text.trim().length > 0 && fClave.text.length > 0
        onClicked: root.enviar()
    }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        text: "¿Olvidaste tu contraseña?"
        color: link.containsMouse ? Theme.accent : Theme.info
        font.family: Theme.fontFamily
        font.pixelSize: 14
        font.underline: link.containsMouse
        MouseArea {
            id: link
            anchors.fill: parent
            anchors.margins: -6
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.olvido()
        }
    }
    Component.onCompleted: fUsuario.forceFocus()
}
