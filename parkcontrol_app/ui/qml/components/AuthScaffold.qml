import QtQuick
import ".."

// Fondo animado + tarjeta central con logo, título, contenido y mensaje de error.
Item {
    id: root
    property string title: "ParkControl"
    property string subtitle: ""
    property string error: ""
    default property alias content: slot.data
    function shake() { shakeAnim.restart() }
    onErrorChanged: if (error !== "") shake()

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: Theme.bg }
            GradientStop { position: 1.0; color: Theme.bg2 }
        }
    }
    Rectangle {
        width: 560; height: 560; radius: 280
        color: Theme.accent; opacity: 0.08
        x: -160
        SequentialAnimation on y {
            loops: Animation.Infinite
            NumberAnimation { from: -200; to: -140; duration: 5200; easing.type: Easing.InOutSine }
            NumberAnimation { to: -200; duration: 5200; easing.type: Easing.InOutSine }
        }
    }
    Rectangle {
        width: 480; height: 480; radius: 240
        color: Theme.info; opacity: 0.07
        anchors.right: parent.right; anchors.rightMargin: -160
        anchors.bottom: parent.bottom
        SequentialAnimation on anchors.bottomMargin {
            loops: Animation.Infinite
            NumberAnimation { from: -200; to: -140; duration: 6100; easing.type: Easing.InOutSine }
            NumberAnimation { to: -200; duration: 6100; easing.type: Easing.InOutSine }
        }
    }

    Rectangle {
        id: card
        property real entrance: 28
        width: 440
        height: Math.min(column.implicitHeight + 64, root.height - 24)
        radius: 26
        color: Theme.surface
        border.width: 1
        border.color: Theme.border
        opacity: 0
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: entrance

        ParallelAnimation {
            id: enter
            NumberAnimation { target: card; property: "opacity"; to: 1; duration: Theme.slow; easing.type: Easing.OutCubic }
            NumberAnimation { target: card; property: "entrance"; to: 0; duration: Theme.slow; easing.type: Easing.OutCubic }
        }
        SequentialAnimation {
            id: shakeAnim
            NumberAnimation { target: card.anchors; property: "horizontalCenterOffset"; to: -12; duration: 60 }
            NumberAnimation { target: card.anchors; property: "horizontalCenterOffset"; to: 12; duration: 90 }
            NumberAnimation { target: card.anchors; property: "horizontalCenterOffset"; to: -8; duration: 80 }
            NumberAnimation { target: card.anchors; property: "horizontalCenterOffset"; to: 0; duration: 70 }
        }
        Component.onCompleted: enter.start()

        Flickable {
            anchors.fill: parent
            anchors.margins: 0
            contentHeight: column.implicitHeight + 64
            clip: true
            boundsBehavior: Flickable.StopAtBounds
        Column {
            id: column
            x: 32; y: 32
            width: card.width - 64
            spacing: 16

            Row {
                spacing: 14
                Rectangle {
                    width: 56; height: 56; radius: 16
                    gradient: Gradient {
                        GradientStop { position: 0; color: Theme.accent }
                        GradientStop { position: 1; color: Theme.accentDeep }
                    }
                    Text {
                        anchors.centerIn: parent
                        text: "P"
                        color: Theme.accentText
                        font.family: Theme.fontFamily
                        font.pixelSize: 30
                        font.weight: Font.Black
                    }
                }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 2
                    Text {
                        text: root.title
                        color: Theme.text
                        font.family: Theme.fontFamily
                        font.pixelSize: 26
                        font.weight: Font.Bold
                    }
                    Text {
                        text: root.subtitle
                        color: Theme.muted
                        font.family: Theme.fontFamily
                        font.pixelSize: 14
                    }
                }
            }
            Column { id: slot; width: parent.width; spacing: 14 }
            Text {
                width: parent.width
                visible: text !== ""
                text: root.error
                color: Theme.bad
                wrapMode: Text.WordWrap
                font.family: Theme.fontFamily
                font.pixelSize: 14
            }
        }
        }
    }
}
