import QtQuick
import QtQuick.Controls.Basic
import ".."

// Lista desplegable propia (sin ComboBox) para elegir un valor de 'tipos'. Interfaz: tipos + current + activated().
Item {
    id: root
    property var tipos: []
    property string current: ""
    signal activated(string valor)
    readonly property bool abierto: lista.visible

    implicitWidth: 240
    implicitHeight: 46

    function alternar() { if (lista.visible) lista.close(); else lista.open() }

    Rectangle {
        id: caja
        anchors.fill: parent
        radius: 12
        color: Theme.surface2
        border.width: root.abierto || area.containsMouse ? 2 : 1
        border.color: root.abierto ? Theme.accent : (area.containsMouse ? Theme.muted : Theme.border)
        Behavior on border.color { ColorAnimation { duration: Theme.fast } }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            x: 14
            width: parent.width - 48
            text: root.current !== "" ? root.current : "Elegir…"
            color: root.current !== "" ? Theme.text : Theme.muted
            elide: Text.ElideRight
            font.family: Theme.fontFamily
            font.pixelSize: 16
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            x: parent.width - 28
            text: "▼"
            color: Theme.muted
            font.pixelSize: 11
            rotation: root.abierto ? 180 : 0
            Behavior on rotation { NumberAnimation { duration: Theme.fast } }
        }
        MouseArea {
            id: area
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.alternar()
        }
    }

    Popup {
        id: lista
        y: root.height + 4
        width: root.width
        padding: 6
        height: Math.min(root.tipos.length * 40 + 12, 290)
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        enter: Transition {
            ParallelAnimation {
                NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 120 }
                NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: 140; easing.type: Easing.OutCubic }
            }
        }
        background: Rectangle { radius: 12; color: Theme.surface; border.width: 1; border.color: Theme.border }
        contentItem: Flickable {
            clip: true
            contentHeight: columna.height
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            Column {
                id: columna
                width: parent.width
                spacing: 0
                Repeater {
                    model: root.tipos
                    delegate: Rectangle {
                        id: fila
                        required property var modelData
                        readonly property bool elegido: String(modelData) === root.current
                        width: columna.width
                        height: 40
                        radius: 8
                        color: elegido ? Theme.accent : (filaArea.containsMouse ? Theme.surface3 : "transparent")
                        Behavior on color { ColorAnimation { duration: Theme.fast } }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            x: 12
                            text: String(fila.modelData)
                            color: fila.elegido ? Theme.accentText : Theme.text
                            font.family: Theme.fontFamily
                            font.pixelSize: 15
                            font.weight: fila.elegido ? Font.DemiBold : Font.Normal
                        }
                        MouseArea {
                            id: filaArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                root.current = String(fila.modelData)
                                root.activated(root.current)
                                lista.close()
                            }
                        }
                    }
                }
            }
        }
    }
}
