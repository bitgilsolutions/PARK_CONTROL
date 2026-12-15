import QtQuick
import QtQuick.Controls.Basic
import ".."

// Espacio de motocicleta: igual que SpaceCard pero más bajo y compacto. Libre muestra una moto tenue.
Item {
    id: root
    property int numero: 0
    property string etiqueta: ""
    property bool ocupado: false
    property string placa: ""
    property string estado: "libre"
    property string tiempoTexto: ""
    property string totalTexto: ""
    property int index: 0
    property bool puedeAnular: false
    signal activated()
    signal anularSolicitado()
    HoverHandler { id: hh }

    implicitWidth: 120
    implicitHeight: 104

    readonly property color tone: estado === "excedido" ? Theme.bad
                                : estado === "largo" ? Theme.warn
                                : ocupado ? Theme.info : Theme.accent

    Rectangle {
        id: card
        anchors.fill: parent
        anchors.margins: 3
        radius: 14
        color: area.containsMouse ? Theme.surface3 : Theme.surface2
        border.width: root.ocupado ? 2 : 1
        border.color: root.ocupado ? root.tone : Qt.rgba(root.tone.r, root.tone.g, root.tone.b, 0.55)
        scale: area.pressed ? 0.97 : (area.containsMouse ? 1.04 : 1)
        Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        Behavior on border.color { ColorAnimation { duration: Theme.normal } }

        Rectangle {
            width: parent.width - 28; height: 3; radius: 1.5
            anchors.top: parent.top; anchors.topMargin: 6
            anchors.horizontalCenter: parent.horizontalCenter
            color: root.tone
            opacity: root.ocupado ? 0.9 : 0.35
        }
        Text {
            x: 10; y: 12
            text: root.etiqueta
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 12
            font.weight: Font.Bold
        }
        VehicleArt {
            id: moto
            width: 54; height: 36
            tipo: "Motocicleta"
            body: root.ocupado ? root.tone : Theme.accent
            anchors.horizontalCenter: parent.horizontalCenter
            y: 20
            opacity: root.ocupado ? 1 : 0.4
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        }
        Text {
            visible: !root.ocupado
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom; anchors.bottomMargin: 8
            text: "Libre"
            color: Theme.accent
            font.family: Theme.fontFamily
            font.pixelSize: 12
            font.weight: Font.DemiBold
        }
        Column {
            visible: root.ocupado
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom; anchors.bottomMargin: 6
            spacing: 0
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.placa; color: Theme.text
                   font.family: "Consolas"; font.pixelSize: 12; font.weight: Font.Bold; elide: Text.ElideRight; width: card.width - 12
                   horizontalAlignment: Text.AlignHCenter }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.tiempoTexto; color: root.tone
                   font.family: "Consolas"; font.pixelSize: 13; font.weight: Font.Black }
        }
        MouseArea {
            id: area
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.activated()
        }
        Rectangle {
            visible: root.ocupado && root.puedeAnular
            opacity: hh.hovered ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.fast } }
            anchors.top: parent.top; anchors.right: parent.right; anchors.margins: 6
            width: 22; height: 22; radius: 11
            color: anularArea.containsMouse ? Theme.bad : Theme.surface3
            border.width: 1
            border.color: Theme.bad
            Text { anchors.centerIn: parent; text: "✕"; font.pixelSize: 11; font.weight: Font.Bold
                   color: anularArea.containsMouse ? "white" : Theme.bad }
            MouseArea { id: anularArea; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: root.anularSolicitado() }
            ToolTip.visible: anularArea.containsMouse
            ToolTip.text: "Anular esta entrada"
        }
    }

    opacity: 0
    scale: 0.92
    Component.onCompleted: intro.start()
    SequentialAnimation {
        id: intro
        PauseAnimation { duration: Math.min(root.index, 40) * 14 }
        ParallelAnimation {
            NumberAnimation { target: root; property: "opacity"; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }
            NumberAnimation { target: root; property: "scale"; to: 1; duration: Theme.normal; easing.type: Easing.OutBack }
        }
    }
}
