import QtQuick
import "."
import "components"

AuthScaffold {
    id: root
    property string screenKey: "login"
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
        echoMode: TextInput.Password
        onAccepted: root.enviar()
    }
    AppButton {
        width: parent.width
        text: "Entrar"
        enabled: fUsuario.text.trim().length > 0 && fClave.text.length > 0
        onClicked: root.enviar()
    }
    Component.onCompleted: fUsuario.forceFocus()
}
