import QtQuick
import ".."

// Vehículo visto de lado, dibujado con formas. 'tipo' elige la silueta.
Item {
    id: root
    property string tipo: "Carro"
    property color body: Theme.info
    readonly property bool moto: tipo === "Motocicleta"
    readonly property bool grande: tipo === "Camión"
    readonly property bool alto: tipo === "Jeepeta" || tipo === "Camioneta"
    implicitWidth: 92
    implicitHeight: 52

    // Carrocería principal
    Rectangle {
        visible: !root.moto
        x: 0
        y: root.grande ? 8 : (root.alto ? 14 : 22)
        width: root.width
        height: root.grande ? 26 : (root.alto ? 22 : 16)
        radius: 7
        color: root.body
    }
    // Cabina / ventanas
    Rectangle {
        visible: !root.moto
        x: root.grande ? root.width * 0.62 : root.width * 0.2
        y: root.grande ? 12 : (root.alto ? 2 : 8)
        width: root.grande ? root.width * 0.32 : root.width * 0.55
        height: root.grande ? 18 : (root.alto ? 14 : 15)
        radius: 6
        color: Qt.darker(root.body, 1.25)
        Rectangle {
            anchors.fill: parent
            anchors.margins: 3
            radius: 4
            color: "#cfe7ff"
            opacity: 0.85
        }
    }
    // Moto: cuadro, asiento y manubrio
    Rectangle { visible: root.moto; x: root.width * 0.28; y: 24; width: root.width * 0.44; height: 7; radius: 3; color: root.body }
    Rectangle { visible: root.moto; x: root.width * 0.34; y: 17; width: root.width * 0.2; height: 8; radius: 4; color: Qt.darker(root.body, 1.3) }
    Rectangle { visible: root.moto; x: root.width * 0.66; y: 14; width: 4; height: 14; radius: 2; color: Qt.darker(root.body, 1.3); rotation: 18 }

    // Ruedas
    Repeater {
        model: root.moto ? [0.12, 0.74] : [0.17, 0.72]
        delegate: Rectangle {
            required property real modelData
            x: root.width * modelData
            y: root.moto ? 28 : 34
            width: root.moto ? 18 : 17
            height: width
            radius: width / 2
            color: "#10151f"
            border.width: 3
            border.color: "#5b6b82"
        }
    }
    // Faro
    Rectangle {
        visible: !root.moto
        x: root.width - 6
        y: root.grande ? 14 : (root.alto ? 20 : 27)
        width: 6
        height: 6
        radius: 3
        color: "#ffe9a3"
    }
}
