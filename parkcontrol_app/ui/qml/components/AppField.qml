import QtQuick
import QtQuick.Controls.Basic
import ".."

Item {
    id: root
    property alias text: input.text
    property bool revealable: false   // clave: muestra el ojito para verla u ocultarla
    property bool showing: false
    property alias readOnly: input.readOnly
    property string label: ""
    property string placeholder: ""
    property bool invalid: false
    signal accepted()
    function forceFocus() { input.forceActiveFocus() }

    implicitWidth: 320
    implicitHeight: 76

    Text {
        id: caption
        text: root.label
        color: Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 13
        font.weight: Font.Medium
    }
    TextField {
        id: input
        anchors.top: caption.bottom
        anchors.topMargin: 6
        width: parent.width
        height: 46
        color: Theme.text
        placeholderText: root.placeholder
        placeholderTextColor: Theme.muted
        selectByMouse: true
        font.family: Theme.fontFamily
        font.pixelSize: 16
        leftPadding: 14
        rightPadding: root.revealable ? 48 : 14
        echoMode: root.revealable && !root.showing ? TextInput.Password : TextInput.Normal
        onAccepted: root.accepted()
        background: Rectangle {
            radius: 12
            color: Theme.surface2
            border.width: input.activeFocus ? 2 : 1
            border.color: root.invalid ? Theme.bad : (input.activeFocus ? Theme.accent : Theme.border)
            Behavior on border.color { ColorAnimation { duration: Theme.fast } }
        }
    }
    MouseArea {
        visible: root.revealable
        anchors.right: input.right
        anchors.verticalCenter: input.verticalCenter
        width: 44
        height: 46
        cursorShape: Qt.PointingHandCursor
        hoverEnabled: true
        onClicked: { root.showing = !root.showing; input.forceActiveFocus() }
        EyeIcon {
            anchors.centerIn: parent
            slashed: root.showing
            tone: parent.containsMouse || root.showing ? Theme.accent : Theme.muted
        }
        ToolTip.visible: containsMouse
        ToolTip.text: root.showing ? "Ocultar la clave" : "Ver la clave"
    }
}
