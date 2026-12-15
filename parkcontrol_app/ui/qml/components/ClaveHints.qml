import QtQuick
import ".."

// Medidor de fuerza y lista de requisitos de la clave, en vivo.
Column {
    id: root
    property string clave: ""
    property string usuario: ""
    readonly property var r: session.evaluarClave(root.clave, root.usuario)
    readonly property color tono: r.fuerza <= 1 ? Theme.bad : (r.fuerza === 2 ? Theme.warn : Theme.accent)
    spacing: 8

    Row {
        spacing: 6
        Repeater {
            model: 4
            delegate: Rectangle {
                required property int index
                width: (root.width - 18) / 4
                height: 6
                radius: 3
                color: index < root.r.fuerza ? root.tono : Theme.surface3
                Behavior on color { ColorAnimation { duration: Theme.fast } }
            }
        }
    }
    Text {
        text: root.r.etiqueta === "" ? "Escribe una clave segura" : "Fuerza: " + root.r.etiqueta
        color: root.r.fuerza === 0 ? Theme.muted : root.tono
        font.family: Theme.fontFamily
        font.pixelSize: 13
        font.weight: Font.DemiBold
    }
    Repeater {
        model: root.r.requisitos
        delegate: Row {
            id: fila
            required property var modelData
            spacing: 8
            Text {
                text: fila.modelData.cumple ? "✓" : "○"
                color: fila.modelData.cumple ? Theme.accent : (fila.modelData.obligatorio ? Theme.muted : Theme.surface3)
                font.pixelSize: 14
                font.weight: Font.Bold
            }
            Text {
                width: root.width - 24
                text: fila.modelData.texto + (fila.modelData.obligatorio ? "" : " (recomendado)")
                color: fila.modelData.cumple ? Theme.text : Theme.muted
                wrapMode: Text.WordWrap
                font.family: Theme.fontFamily
                font.pixelSize: 13
            }
        }
    }
}
