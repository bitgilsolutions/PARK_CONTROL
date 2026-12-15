import QtQuick
import "."
import "components"

// Recuperar la clave: paso 1 pide el código por correo, paso 2 lo escribe con la clave nueva.
AuthScaffold {
    id: root
    property string screenKey: "recuperar"
    property int paso: 1
    property string aviso: ""
    signal volver()
    title: "Recuperar clave"
    subtitle: paso === 1 ? "Te enviaremos un código por correo" : "Escribe el código y tu clave nueva"

    function pedir() {
        const r = session.pedirCodigo(fIdent.text)
        if (r.ok) { root.error = ""; root.aviso = r.mensaje; root.paso = 2; fCodigo.forceFocus() }
        else root.error = r.mensaje
    }
    function cambiar() {
        const msg = session.restablecerClave(fIdent.text, fCodigo.text, fNueva.text, fRepetir.text)
        if (msg === "") { root.error = ""; root.aviso = "Listo: tu clave fue cambiada. Ya puedes iniciar sesión."; root.paso = 3 }
        else root.error = msg
    }
    Component.onCompleted: fIdent.forceFocus()

    AppField {
        id: fIdent
        visible: root.paso < 3
        width: parent.width
        label: "Usuario o correo"
        placeholder: "tu usuario o tu@correo.com"
        onAccepted: root.paso === 1 ? root.pedir() : fCodigo.forceFocus()
    }
    Text {
        visible: root.aviso !== ""
        width: parent.width
        wrapMode: Text.WordWrap
        text: root.aviso
        color: root.paso === 3 ? Theme.accent : Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 13
    }
    AppButton {
        visible: root.paso === 1
        width: parent.width
        text: "Enviar código"
        enabled: fIdent.text.trim().length > 0
        onClicked: root.pedir()
    }
    AppField { id: fCodigo; visible: root.paso === 2; width: parent.width; label: "Código de 6 dígitos"; placeholder: "123456"; onAccepted: fNueva.forceFocus() }
    AppField { id: fNueva; visible: root.paso === 2; width: parent.width; label: "Clave nueva"; revealable: true; onAccepted: fRepetir.forceFocus() }
    ClaveHints { visible: root.paso === 2; width: parent.width; clave: fNueva.text; usuario: fIdent.text }
    AppField { id: fRepetir; visible: root.paso === 2; width: parent.width; label: "Repite la clave"; revealable: true; onAccepted: root.cambiar() }
    AppButton {
        visible: root.paso === 2
        width: parent.width
        text: "Cambiar clave"
        enabled: fCodigo.text.length > 0 && fNueva.text.length > 0 && fRepetir.text.length > 0
        onClicked: root.cambiar()
    }
    AppButton {
        visible: root.paso === 2
        width: parent.width
        text: "Pedir otro código"
        primary: false
        onClicked: root.pedir()
    }
    AppButton {
        width: parent.width
        text: root.paso === 3 ? "Ir a iniciar sesión" : "Volver"
        primary: root.paso === 3
        onClicked: root.volver()
    }
}
