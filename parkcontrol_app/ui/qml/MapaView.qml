import QtQuick
import QtQuick.Controls.Basic
import "."
import "components"

// Tablero del parqueo: resumen arriba y la cuadrícula de espacios (cada uno con su zona en el modelo).
Item {
    id: root
    signal espacioActivado(int numero, bool ocupado, int estadiaId, string placa)

    Rectangle {
        id: resumen
        x: 24; y: 20
        width: parent.width - 48
        height: 84
        radius: 18
        color: Theme.surface
        border.width: 1
        border.color: Theme.border

        Row {
            anchors.centerIn: parent
            spacing: root.width < 1000 ? 26 : 56
            Repeater {
                model: [
                    { t: "Libres", v: mapa.libres, c: Theme.accent },
                    { t: "Ocupados", v: mapa.ocupados, c: Theme.info },
                    { t: "Salidas hoy", v: mapa.salidasHoy, c: Theme.muted },
                    { t: "Cobrado hoy", v: mapa.cobradoHoyTexto, c: Theme.warn }
                ]
                delegate: Column {
                    required property var modelData
                    spacing: 2
                    Text {
                        text: parent.modelData.v
                        color: parent.modelData.c
                        font.family: Theme.fontFamily
                        font.pixelSize: 28
                        font.weight: Font.Black
                        anchors.horizontalCenter: parent.horizontalCenter
                    }
                    Text {
                        text: parent.modelData.t
                        color: Theme.muted
                        font.family: Theme.fontFamily
                        font.pixelSize: 13
                        anchors.horizontalCenter: parent.horizontalCenter
                    }
                }
            }
        }
    }

    ScrollView {
        id: scroll
        anchors.top: resumen.bottom
        anchors.topMargin: 8
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        contentWidth: availableWidth
        clip: true

        Flow {
            x: 20
            width: scroll.availableWidth - 40
            spacing: 0
            padding: 0
            Repeater {
                model: mapa.model
                delegate: SpaceCard {
                    id: card
                    required property var model
                    index: model.index
                    numero: model.numero
                    ocupado: model.ocupado
                    placa: model.placa
                    tipo: model.tipo
                    estado: model.estado
                    tiempoTexto: model.tiempoTexto
                    totalTexto: model.totalTexto
                    entradaTexto: model.entradaTexto
                    onActivated: root.espacioActivado(model.numero, model.ocupado, model.estadiaId, model.placa)
                }
            }
        }
    }
}
