import QtQuick
import ".."

// Columnas verticales animadas. items: [{ etiqueta, ingresosTexto, fraccion }]
Item {
    id: root
    property var items: []
    property int alto: 170
    implicitHeight: alto + 26

    Row {
        id: fila
        anchors.fill: parent
        spacing: Math.max(4, Math.min(14, (width - root.items.length * 18) / Math.max(1, root.items.length)))
        Repeater {
            model: root.items
            delegate: Item {
                id: col
                required property var modelData
                width: (fila.width - fila.spacing * (root.items.length - 1)) / Math.max(1, root.items.length)
                height: fila.height
                Rectangle {
                    id: barra
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.bottom: etiqueta.top
                    anchors.bottomMargin: 6
                    width: Math.min(46, parent.width)
                    radius: 6
                    color: area.containsMouse ? Theme.accent : Qt.rgba(Theme.accent.r, Theme.accent.g, Theme.accent.b, 0.78)
                    height: col.modelData.fraccion > 0 ? Math.max(6, root.alto * col.modelData.fraccion) : 3
                    Behavior on height { NumberAnimation { duration: Theme.slow; easing.type: Easing.OutCubic } }
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.bottom: barra.top
                    anchors.bottomMargin: 3
                    visible: area.containsMouse
                    text: col.modelData.ingresosTexto
                    color: Theme.text
                    font.family: Theme.fontFamily
                    font.pixelSize: 12
                    font.weight: Font.Bold
                }
                Text {
                    id: etiqueta
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.bottom: parent.bottom
                    text: col.modelData.etiqueta
                    color: Theme.muted
                    font.family: Theme.fontFamily
                    font.pixelSize: 11
                }
                MouseArea { id: area; anchors.fill: parent; hoverEnabled: true }
            }
        }
    }
}
