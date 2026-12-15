import QtQuick
import QtQuick.Controls.Basic
import ".."

// Lista desplegable que se abre dentro del propio formulario (sin ventana flotante): la caja crece y muestra las
// opciones debajo. Interfaz: tipos + current + activated().
Item {
    id: root
    property var tipos: []
    property string current: ""
    property bool abierto: false
    signal activated(string valor)

    // copia a un arreglo normal de JS: así funciona con listas de Python, de QML o de cualquier origen
    readonly property var opciones: {
        var a = []
        var t = root.tipos
        var n = t ? t.length : 0
        for (var i = 0; i < n; i++) a.push(String(t[i]))
        return a
    }
    readonly property int altoLista: Math.min(opciones.length * 40 + 12, 252)

    implicitWidth: 240
    implicitHeight: 46 + (abierto ? altoLista + 6 : 0)
    Behavior on implicitHeight { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
    clip: true

    Rectangle {
        id: caja
        width: parent.width
        height: 46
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
            onClicked: root.abierto = !root.abierto
        }
    }

    Rectangle {
        y: 52
        width: parent.width
        height: root.altoLista
        radius: 12
        color: Theme.surface
        border.width: 1
        border.color: Theme.border
        visible: root.abierto
        Flickable {
            anchors.fill: parent
            anchors.margins: 6
            clip: true
            contentHeight: columna.height
            boundsBehavior: Flickable.StopAtBounds
            Column {
                id: columna
                width: parent.width
                Repeater {
                    model: root.opciones
                    delegate: Rectangle {
                        id: fila
                        required property string modelData
                        readonly property bool elegido: modelData === root.current
                        width: columna.width
                        height: 40
                        radius: 8
                        color: elegido ? Theme.accent : (filaArea.containsMouse ? Theme.surface3 : "transparent")
                        Behavior on color { ColorAnimation { duration: Theme.fast } }
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            x: 12
                            text: fila.modelData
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
                                root.current = fila.modelData
                                root.abierto = false
                                root.activated(fila.modelData)
                            }
                        }
                    }
                }
            }
        }
    }
}
