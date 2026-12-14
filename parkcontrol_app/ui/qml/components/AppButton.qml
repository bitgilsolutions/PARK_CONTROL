import QtQuick
import QtQuick.Controls.Basic
import ".."

Button {
    id: control
    property bool primary: true
    property bool danger: false
    readonly property color tone: danger ? Theme.bad : Theme.accent

    implicitHeight: 46
    implicitWidth: Math.max(120, label.implicitWidth + 40)
    font.family: Theme.fontFamily
    font.pixelSize: 15
    font.weight: Font.DemiBold
    scale: down ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: 90; easing.type: Easing.OutQuad } }

    contentItem: Text {
        id: label
        text: control.text
        font: control.font
        color: control.primary ? Theme.accentText : control.tone
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    background: Rectangle {
        radius: 13
        opacity: control.enabled ? 1 : 0.4
        color: control.primary ? (control.hovered ? Qt.lighter(control.tone, 1.12) : control.tone)
                               : (control.hovered ? Theme.surface3 : "transparent")
        border.width: control.primary ? 0 : 1
        border.color: control.tone
        Behavior on color { ColorAnimation { duration: Theme.fast } }
    }
}
