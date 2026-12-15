import QtQuick
import ".."

// Selector de tipo de vehículo en fichas.
Flow {
    id: root
    property var tipos: []
    property string current: ""
    signal activated(string tipo)
    spacing: 8

    Repeater {
        model: root.tipos
        delegate: Rectangle {
            id: chip
            required property string modelData
            readonly property bool activo: root.current === modelData
            width: label.implicitWidth + 28
            height: 38
            radius: 19
            color: activo ? Theme.accent : (area.containsMouse ? Theme.surface3 : Theme.surface2)
            border.width: 1
            border.color: activo ? Theme.accent : Theme.border
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            scale: area.pressed ? 0.95 : 1
            Behavior on scale { NumberAnimation { duration: 90 } }
            Text {
                id: label
                anchors.centerIn: parent
                text: chip.modelData
                color: chip.activo ? Theme.accentText : Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }
            MouseArea {
                id: area
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: { root.current = chip.modelData; root.activated(chip.modelData) }
            }
        }
    }
}
