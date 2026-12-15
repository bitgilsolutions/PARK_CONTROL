import QtQuick
import ".."

// Tarjeta desplegable: el encabezado se toca para abrir o cerrar el contenido.
Rectangle {
    id: root
    property string titulo: ""
    property string icono: ""
    property string detalle: ""
    property bool abierto: false
    default property alias contenido: cuerpo.data

    width: parent ? parent.width : 400
    height: 62 + (abierto ? cuerpo.implicitHeight + 28 : 0)
    radius: 18
    color: Theme.surface
    border.width: 1
    border.color: abierto ? Qt.rgba(Theme.accent.r, Theme.accent.g, Theme.accent.b, 0.55) : Theme.border
    clip: true
    Behavior on height { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
    Behavior on border.color { ColorAnimation { duration: Theme.fast } }

    Item {
        id: cabecera
        width: parent.width
        height: 62
        Rectangle {
            anchors.fill: parent
            color: cab.containsMouse ? Theme.surface2 : "transparent"
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
        Text {
            x: 22
            anchors.verticalCenter: parent.verticalCenter
            text: root.icono
            font.pixelSize: 20
            color: Theme.accent
        }
        Text {
            x: root.icono !== "" ? 56 : 24
            anchors.verticalCenter: parent.verticalCenter
            text: root.titulo
            color: Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: 18
            font.weight: Font.Bold
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: flecha.left
            anchors.rightMargin: 14
            visible: root.detalle !== "" && parent.width > 640
            text: root.detalle
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 13
        }
        Text {
            id: flecha
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            anchors.rightMargin: 22
            text: "▾"
            color: Theme.muted
            font.pixelSize: 18
            rotation: root.abierto ? 180 : 0
            Behavior on rotation { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
        }
        MouseArea {
            id: cab
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.abierto = !root.abierto
        }
    }
    Column {
        id: cuerpo
        x: 24
        y: 62
        width: parent.width - 48
        spacing: 10
        opacity: root.abierto ? 1 : 0
        visible: opacity > 0.01
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
    }
}
