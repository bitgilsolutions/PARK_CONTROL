import QtQuick
import QtQuick.Controls.Basic
import ".."

// Un botón del menú: icono + título, con resaltado animado. Sirve en barra horizontal y en panel lateral.
Item {
    id: root
    property string titulo: ""
    property string icono: ""
    property bool activo: false
    property bool conTexto: true
    property bool lateral: true
    property int orden: 0
    signal clicked()

    implicitHeight: 44
    implicitWidth: lateral ? 200 : fila.implicitWidth + 28
    opacity: 0
    scale: area.pressed ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: 90 } }

    // entrada escalonada: cada botón aparece un poco después del anterior
    SequentialAnimation {
        running: true
        PauseAnimation { duration: 60 + root.orden * 55 }
        ParallelAnimation {
            NumberAnimation { target: root; property: "opacity"; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }
            NumberAnimation { target: fondo; property: "anchors.leftMargin"; from: -14; to: 0; duration: Theme.normal; easing.type: Easing.OutCubic }
        }
    }

    Rectangle {
        id: fondo
        anchors.fill: parent
        radius: root.lateral ? 12 : height / 2
        color: root.activo ? Theme.accent : (area.containsMouse ? Theme.surface3 : "transparent")
        Behavior on color { ColorAnimation { duration: Theme.fast } }
    }
    // barrita de la sección activa (solo en el panel lateral)
    Rectangle {
        visible: root.lateral
        x: -6
        width: 4
        radius: 2
        anchors.verticalCenter: parent.verticalCenter
        height: root.activo ? 24 : 0
        color: Theme.accent
        Behavior on height { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutBack } }
    }
    Row {
        id: fila
        anchors.verticalCenter: parent.verticalCenter
        x: root.lateral && !root.conTexto ? (parent.width - implicitWidth) / 2 : 14
        spacing: 10
        Behavior on x { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
        Text {
            text: root.icono
            color: root.activo ? Theme.accentText : Theme.text
            font.pixelSize: 18
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            visible: root.conTexto
            text: root.titulo
            color: root.activo ? Theme.accentText : Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: 15
            font.weight: Font.DemiBold
            anchors.verticalCenter: parent.verticalCenter
        }
    }
    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
    ToolTip.visible: area.containsMouse && !root.conTexto
    ToolTip.text: root.titulo
}
