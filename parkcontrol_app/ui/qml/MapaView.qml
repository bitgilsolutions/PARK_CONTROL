import QtQuick
import QtQuick.Controls.Basic
import "."
import "components"

// Tablero del parqueo: resumen arriba y la cuadrícula de espacios (cada uno con su zona en el modelo).
Item {
    id: root
    signal espacioActivado(int numero, bool ocupado, int estadiaId, string placa)
    signal anularSolicitado(int estadiaId, string placa)
    property bool puedeAnular: false   // lo decide quien lo aloja (AppShell)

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
                    { t: "Motores libres", v: mapa.motorLibres, c: Theme.accent },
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

        Column {
            x: 20
            width: scroll.availableWidth - 40
            spacing: 14
            bottomPadding: 28

            Flow {
                width: parent.width
                Repeater {
                    model: mapa.model
                    delegate: SpaceCard {
                        id: card
                        required property var model
                        visible: model.clase !== "motor"
                        width: visible ? implicitWidth : 0
                        height: visible ? implicitHeight : 0
                        index: model.index
                        numero: model.numero
                        etiqueta: model.etiqueta
                        ocupado: model.ocupado
                        placa: model.placa
                        tipo: model.tipo
                        estado: model.estado
                        tiempoTexto: model.tiempoTexto
                        totalTexto: model.totalTexto
                        entradaTexto: model.entradaTexto
                        puedeAnular: root.puedeAnular
                        onActivated: root.espacioActivado(model.numero, model.ocupado, model.estadiaId, model.placa)
                        onAnularSolicitado: root.anularSolicitado(model.estadiaId, model.placa)
                    }
                }
            }

            // Separador entre vehículos y motores
            Item {
                visible: mapa.motorCapacidad > 0
                width: parent.width
                height: visible ? 34 : 0
                Rectangle { anchors.verticalCenter: parent.verticalCenter; x: 0; width: 12; height: 1; color: Theme.border }
                Text {
                    id: tituloMotores
                    x: 22
                    anchors.verticalCenter: parent.verticalCenter
                    text: "🏍  Motores · " + mapa.motorOcupados + " de " + mapa.motorCapacidad + " ocupados"
                    color: Theme.muted
                    font.family: Theme.fontFamily
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                }
                Rectangle { anchors.verticalCenter: parent.verticalCenter; x: tituloMotores.x + tituloMotores.width + 12
                            width: parent.width - x; height: 1; color: Theme.border }
            }

            Flow {
                width: parent.width
                Repeater {
                    model: mapa.model
                    delegate: MotorCard {
                        required property var model
                        visible: model.clase === "motor"
                        width: visible ? implicitWidth : 0
                        height: visible ? implicitHeight : 0
                        index: model.index
                        numero: model.numero
                        etiqueta: model.etiqueta
                        ocupado: model.ocupado
                        placa: model.placa
                        estado: model.estado
                        tiempoTexto: model.tiempoTexto
                        totalTexto: model.totalTexto
                        puedeAnular: root.puedeAnular
                        onActivated: root.espacioActivado(model.numero, model.ocupado, model.estadiaId, model.placa)
                        onAnularSolicitado: root.anularSolicitado(model.estadiaId, model.placa)
                    }
                }
            }
        }
    }
}
