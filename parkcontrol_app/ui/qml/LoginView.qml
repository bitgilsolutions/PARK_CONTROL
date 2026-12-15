import QtQuick
import QtQuick.Controls.Basic
import "."
import "components"

AuthScaffold {
    id: root
    property string screenKey: "login"
    signal olvido()
    subtitle: "Inicia sesión para continuar"
    error: session.error

    function enviar() {
        session.loginRecordando(fUsuario.text, fClave.text, recordar.checked)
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
    CheckBox {
        id: recordar
        text: "Recordar usuario"
        checked: session.usuarioRecordado() !== ""
        font.family: Theme.fontFamily
        font.pixelSize: 14
        contentItem: Text {
            text: recordar.text
            color: Theme.text
            font: recordar.font
            leftPadding: recordar.indicator.width + 10
            verticalAlignment: Text.AlignVCenter
        }
        indicator: Rectangle {
            width: 22; height: 22; radius: 6
            y: (recordar.height - height) / 2
            color: recordar.checked ? Theme.accent : Theme.surface2
            border.width: 1
            border.color: recordar.checked ? Theme.accent : Theme.border
            Text { anchors.centerIn: parent; visible: recordar.checked; text: "✓"; color: Theme.accentText; font.pixelSize: 15; font.weight: Font.Black }
        }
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
    Component.onCompleted: {
        fUsuario.text = session.usuarioRecordado()
        if (fUsuario.text !== "") fClave.forceFocus(); else fUsuario.forceFocus()
    }
}
