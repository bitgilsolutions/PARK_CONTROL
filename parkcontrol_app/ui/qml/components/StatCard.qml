import QtQuick
import ".."

Rectangle {
    id: root
    property string title: ""
    property string value: ""
    property color tone: Theme.text
    implicitWidth: 200
    implicitHeight: 92
    radius: 16
    color: Theme.surface
    border.width: 1
    border.color: Theme.border

    Column {
        anchors.centerIn: parent
        spacing: 2
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.value
            color: root.tone
            font.family: Theme.fontFamily
            font.pixelSize: 26
            font.weight: Font.Black
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.title
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 13
        }
    }
}
