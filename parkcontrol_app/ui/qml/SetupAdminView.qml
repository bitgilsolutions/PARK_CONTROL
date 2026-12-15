import QtQuick
import "."
import "components"

AuthScaffold {
    id: root
    property string screenKey: "setup"
    subtitle: "Primer arranque: crea el administrador"
    error: session.error

    function crear() {
        session.createAdmin(fUsuario.text, fNombre.text, fCorreo.text, fClave.text, fRepetir.text)
    }

    AppField { id: fUsuario; width: parent.width; label: "Usuario"; placeholder: "por ejemplo: admin"; onAccepted: fNombre.forceFocus() }
    AppField { id: fNombre; width: parent.width; label: "Nombre (opcional)"; placeholder: "tu nombre"; onAccepted: fCorreo.forceFocus() }
    AppField { id: fCorreo; width: parent.width; label: "Correo (para recuperar la clave)"; placeholder: "tu@correo.com"; onAccepted: fClave.forceFocus() }
    Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12
           text: "Sin correo no podrás recuperar la clave si la olvidas. Puedes agregarlo después en Administración." }
    AppField { id: fClave; width: parent.width; label: "Clave"; revealable: true; onAccepted: fRepetir.forceFocus() }
    ClaveHints { width: parent.width; clave: fClave.text; usuario: fUsuario.text }
    AppField { id: fRepetir; width: parent.width; label: "Repite la clave"; revealable: true; onAccepted: root.crear() }
    AppButton {
        width: parent.width
        text: "Crear administrador y entrar"
        enabled: fUsuario.text.trim().length > 0 && fClave.text.length > 0 && fRepetir.text.length > 0
        onClicked: root.crear()
    }
    Component.onCompleted: fUsuario.forceFocus()
}
