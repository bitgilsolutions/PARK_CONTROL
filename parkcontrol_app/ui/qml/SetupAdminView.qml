import QtQuick
import "."
import "components"

AuthScaffold {
    id: root
    property string screenKey: "setup"
    subtitle: "Primer arranque: crea el administrador"
    error: session.error

    function crear() {
        session.createAdmin(fUsuario.text, fNombre.text, fClave.text, fRepetir.text)
    }

    AppField { id: fUsuario; width: parent.width; label: "Usuario"; placeholder: "por ejemplo: admin"; onAccepted: fNombre.forceFocus() }
    AppField { id: fNombre; width: parent.width; label: "Nombre (opcional)"; placeholder: "tu nombre"; onAccepted: fClave.forceFocus() }
    AppField { id: fClave; width: parent.width; label: "Clave (mínimo 6 caracteres)"; echoMode: TextInput.Password; onAccepted: fRepetir.forceFocus() }
    AppField { id: fRepetir; width: parent.width; label: "Repite la clave"; echoMode: TextInput.Password; onAccepted: root.crear() }
    AppButton {
        width: parent.width
        text: "Crear administrador y entrar"
        enabled: fUsuario.text.trim().length > 0 && fClave.text.length > 0 && fRepetir.text.length > 0
        onClicked: root.crear()
    }
    Component.onCompleted: fUsuario.forceFocus()
}
