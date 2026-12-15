import QtQuick
import QtQuick.Controls.Basic
import ".."

// Un espacio del parqueo. Libre: icono P verde. Ocupado: vehículo, placa y cronómetro en vivo.
Item {
    id: root
    property int numero: 0
    property bool ocupado: false
    property string placa: ""
    property string tipo: ""
    property string estado: "libre"
    property string tiempoTexto: ""
    property string totalTexto: ""
    property string entradaTexto: ""
    property int index: 0
    property string etiqueta: ""
    property bool puedeAnular: false
    signal activated()
    signal anularSolicitado()
    HoverHandler { id: hh }

    implicitWidth: 168
    implicitHeight: 148

    readonly property color tone: estado === "excedido" ? Theme.bad
                                : estado === "largo" ? Theme.warn
                                : ocupado ? Theme.info : Theme.accent

    Rectangle {
        id: card
        anchors.fill: parent
        anchors.margins: 4
        radius: 18
        color: area.containsMouse ? Theme.surface3 : Theme.surface2
        border.width: root.ocupado ? 2 : 1
        border.color: root.ocupado ? root.tone : Qt.rgba(root.tone.r, root.tone.g, root.tone.b, 0.55)
        scale: area.pressed ? 0.97 : (area.containsMouse ? 1.03 : 1)
        Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        Behavior on border.color { ColorAnimation { duration: Theme.normal } }

        // Franja superior con el color del estado
        Rectangle {
            width: parent.width - 36
            height: 4
            radius: 2
            anchors.top: parent.top
            anchors.topMargin: 8
            anchors.horizontalCenter: parent.horizontalCenter
            color: root.tone
            opacity: root.ocupado ? 0.9 : 0.35
        }

        Text {
            x: 12; y: 16
            text: root.etiqueta !== "" ? root.etiqueta : root.numero
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 13
            font.weight: Font.Bold
        }

        // --- Libre ---
        ParkingBadge {
            id: badge
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -6
            width: 58; height: 58
            pulse: !root.ocupado
            opacity: root.ocupado ? 0 : 1
            scale: root.ocupado ? 0.4 : 1
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            Behavior on scale { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutBack } }
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 12
            text: "Libre"
            color: Theme.accent
            font.family: Theme.fontFamily
            font.pixelSize: 14
            font.weight: Font.DemiBold
            opacity: badge.opacity
            visible: opacity > 0.01
        }

        // --- Ocupado ---
        Item {
            id: ocupadoBox
            anchors.fill: parent
            opacity: root.ocupado ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }

            VehicleArt {
                id: art
                width: 84; height: 48
                tipo: root.tipo
                body: root.tone
                anchors.horizontalCenter: parent.horizontalCenter
                y: root.ocupado ? 24 : -40
                Behavior on y { NumberAnimation { duration: Theme.slow; easing.type: Easing.OutBack } }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 78
                text: root.placa
                color: Theme.text
                font.family: "Consolas"
                font.pixelSize: 16
                font.weight: Font.Bold
                elide: Text.ElideRight
                width: parent.width - 20
                horizontalAlignment: Text.AlignHCenter
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 98
                text: root.tiempoTexto
                color: root.tone
                font.family: "Consolas"
                font.pixelSize: 19
                font.weight: Font.Black
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 122
                text: root.totalTexto
                color: Theme.muted
                font.family: Theme.fontFamily
                font.pixelSize: 12
            }
        }

        MouseArea {
            id: area
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.activated()
        }
        // Anular la entrada directamente desde el espacio
        Rectangle {
            visible: root.ocupado && root.puedeAnular
            opacity: hh.hovered ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.fast } }
            anchors.top: parent.top
            anchors.right: parent.right
            anchors.margins: 8
            width: 26; height: 26; radius: 13
            color: anularArea.containsMouse ? Theme.bad : Theme.surface3
            border.width: 1
            border.color: Theme.bad
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            Text { anchors.centerIn: parent; text: "✕"; font.pixelSize: 12; font.weight: Font.Bold
                   color: anularArea.containsMouse ? "white" : Theme.bad }
            MouseArea {
                id: anularArea
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: root.anularSolicitado()
            }
            ToolTip.visible: anularArea.containsMouse
            ToolTip.text: "Anular esta entrada"
        }
    }

    // Entrada escalonada del tablero
    opacity: 0
    scale: 0.92
    Component.onCompleted: intro.start()
    SequentialAnimation {
        id: intro
        PauseAnimation { duration: Math.min(root.index, 40) * 18 }
        ParallelAnimation {
            NumberAnimation { target: root; property: "opacity"; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }
            NumberAnimation { target: root; property: "scale"; to: 1; duration: Theme.normal; easing.type: Easing.OutBack }
        }
    }
}
