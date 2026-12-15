import QtQuick
import QtQuick.Controls.Basic
import ".."

// Fecha escrita como AAAA-MM-DD. El borde se pone rojo si no es una fecha válida (vacío vale).
Column {
    id: root
    property alias text: input.text
    property string label: ""
    readonly property bool valida: input.text.trim() === "" || admin.fechaValida(input.text)
    signal editado()
    spacing: 4
    width: 170

    Text {
        visible: root.label !== ""
        text: root.label
        color: Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 12
        font.weight: Font.Medium
    }
    TextField {
        id: input
        width: parent.width
        height: 42
        placeholderText: "AAAA-MM-DD"
        placeholderTextColor: Theme.muted
        color: Theme.text
        selectByMouse: true
        font.family: Theme.fontFamily
        font.pixelSize: 15
        leftPadding: 12
        maximumLength: 10
        inputMethodHints: Qt.ImhDigitsOnly | Qt.ImhNoPredictiveText
        onTextChanged: root.editado()
        background: Rectangle {
            radius: 12
            color: Theme.surface
            border.width: input.activeFocus ? 2 : 1
            border.color: !root.valida ? Theme.bad : (input.activeFocus ? Theme.accent : Theme.border)
        }
    }
}
