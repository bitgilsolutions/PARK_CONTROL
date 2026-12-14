import QtQuick
import ".."

// Barras horizontales animadas. items: [{ tipo, totalTexto, fraccion }]
Column {
    id: root
    property var items: []
    spacing: 10

    Repeater {
        model: root.items
        delegate: Item {
            id: fila
            required property var modelData
            width: root.width
            height: 34
            Text {
                id: etiqueta
                width: 110
                anchors.verticalCenter: parent.verticalCenter
                text: fila.modelData.tipo
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: 14
            }
            Rectangle {
                id: pista
                x: 120
                width: parent.width - 120 - 110
                height: 16
                radius: 8
                anchors.verticalCenter: parent.verticalCenter
                color: Theme.surface3
                Rectangle {
                    height: parent.height
                    radius: 8
                    color: Theme.accent
                    width: Math.max(8, pista.width * fila.modelData.fraccion)
                    Behavior on width { NumberAnimation { duration: Theme.slow; easing.type: Easing.OutCubic } }
                }
            }
            Text {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                text: fila.modelData.totalTexto
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: 15
                font.weight: Font.Bold
            }
        }
    }
    Text {
        visible: root.items.length === 0
        text: "Sin cobros en este día."
        color: Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 14
    }
}
