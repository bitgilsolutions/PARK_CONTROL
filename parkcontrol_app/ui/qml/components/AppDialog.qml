import QtQuick
import QtQuick.Controls.Basic
import ".."

// Diálogo modal base: título, contenido, mensaje de error y botones. Siempre se cierra con Esc.
Popup {
    id: root
    property string title: ""
    property string error: ""
    property int dialogWidth: 480
    default property alias content: slot.data
    property alias buttons: buttonsRow.data

    parent: Overlay.overlay
    anchors.centerIn: Overlay.overlay
    modal: true
    focus: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    width: dialogWidth
    padding: 28

    onAboutToShow: error = ""

    enter: Transition {
        ParallelAnimation {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 200; easing.type: Easing.OutCubic }
            NumberAnimation { property: "scale"; from: 0.94; to: 1; duration: 240; easing.type: Easing.OutBack }
        }
    }
    exit: Transition {
        ParallelAnimation {
            NumberAnimation { property: "opacity"; to: 0; duration: 140 }
            NumberAnimation { property: "scale"; to: 0.96; duration: 140 }
        }
    }
    Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.55) }

    background: Rectangle {
        radius: 22
        color: Theme.surface
        border.width: 1
        border.color: Theme.border
    }

    contentItem: Column {
        spacing: 16
        Text {
            width: parent.width
            text: root.title
            color: Theme.text
            wrapMode: Text.WordWrap
            font.family: Theme.fontFamily
            font.pixelSize: 22
            font.weight: Font.Bold
        }
        Column { id: slot; width: parent.width; spacing: 12 }
        Text {
            id: errorText
            width: parent.width
            visible: root.error !== ""
            text: root.error
            color: Theme.bad
            wrapMode: Text.WordWrap
            font.family: Theme.fontFamily
            font.pixelSize: 14
            onTextChanged: if (text !== "") flash.restart()
            SequentialAnimation {
                id: flash
                NumberAnimation { target: errorText; property: "opacity"; to: 0.3; duration: 90 }
                NumberAnimation { target: errorText; property: "opacity"; to: 1; duration: 200 }
            }
        }
        Row {
            id: buttonsRow
            spacing: 10
            anchors.right: parent.right
            layoutDirection: Qt.RightToLeft
        }
    }
}
