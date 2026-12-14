import QtQuick
import ".."

// Icono de estacionamiento: círculo verde con la "P", con un latido suave.
Item {
    id: root
    property color tone: Theme.accent
    property bool pulse: true
    implicitWidth: 56
    implicitHeight: 56

    Rectangle {
        id: halo
        anchors.centerIn: parent
        width: root.width
        height: width
        radius: width / 2
        color: root.tone
        opacity: 0.18
        SequentialAnimation on scale {
            running: root.pulse && root.visible
            loops: Animation.Infinite
            NumberAnimation { from: 0.9; to: 1.18; duration: 1500; easing.type: Easing.InOutSine }
            NumberAnimation { from: 1.18; to: 0.9; duration: 1500; easing.type: Easing.InOutSine }
        }
    }
    Rectangle {
        anchors.centerIn: parent
        width: root.width * 0.72
        height: width
        radius: width / 2
        color: root.tone
        Text {
            anchors.centerIn: parent
            text: "P"
            color: Theme.accentText
            font.family: Theme.fontFamily
            font.pixelSize: parent.width * 0.62
            font.weight: Font.Black
        }
    }
}
