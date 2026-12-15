import QtQuick
import QtQuick.Layouts
import "."
import "components"

Item {
    id: root
    property string screenKey: "shell"
    property string seccion: "mapa"
    readonly property bool compacto: width < 1100
    readonly property bool puedeOperar: session.can("operar")
    function permitida(clave) {
        return session.sections.some(function (x) { return x.key === clave })
    }
    function archivo(clave) {
        return clave === "caja" ? "CajaView.qml" : clave === "reportes" ? "ReportesView.qml"
             : clave === "auditoria" ? "AuditoriaView.qml" : "AdminView.qml"
    }

    Shortcut {
        sequence: "Ctrl+N"
        enabled: root.puedeOperar
        onActivated: entrada.abrir(0)
    }

    Rectangle { anchors.fill: parent; color: Theme.bg }

    Rectangle {
        id: bar
        width: parent.width
        height: 68
        color: Theme.surface
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.border }

        // La barra se adapta al ancho: primero se quita el texto de la marca y el nombre del usuario,
        // luego se acortan los botones; las pestañas se desplazan si ya no caben. Nada se encima.
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 18
            anchors.rightMargin: 18
            spacing: 12

            Row {
                spacing: 10
                Layout.alignment: Qt.AlignVCenter
                Rectangle {
                    width: 38; height: 38; radius: 11
                    gradient: Gradient {
                        GradientStop { position: 0; color: Theme.accent }
                        GradientStop { position: 1; color: Theme.accentDeep }
                    }
                    Text { anchors.centerIn: parent; text: "P"; color: Theme.accentText; font.pixelSize: 21; font.weight: Font.Black; font.family: Theme.fontFamily }
                }
                Text {
                    visible: !root.compacto
                    anchors.verticalCenter: parent.verticalCenter
                    text: "ParkControl"
                    color: Theme.text
                    font.family: Theme.fontFamily
                    font.pixelSize: 21
                    font.weight: Font.Bold
                }
            }

            Flickable {
                id: tabsFlick
                Layout.fillWidth: true
                Layout.preferredHeight: 44
                Layout.alignment: Qt.AlignVCenter
                contentWidth: tabsRow.width
                contentHeight: height
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                flickableDirection: Flickable.HorizontalFlick
                Row {
                    id: tabsRow
                    spacing: 6
                    x: Math.max(0, (tabsFlick.width - width) / 2)
                    anchors.verticalCenter: parent.verticalCenter
                    Repeater {
                        model: session.sections
                        delegate: Rectangle {
                            id: tab
                            required property var modelData
                            readonly property bool activa: root.seccion === modelData.key
                            width: tabText.implicitWidth + (root.compacto ? 24 : 36)
                            height: 40
                            radius: 20
                            color: activa ? Theme.accent : (tabArea.containsMouse ? Theme.surface3 : "transparent")
                            Behavior on color { ColorAnimation { duration: Theme.fast } }
                            Text {
                                id: tabText
                                anchors.centerIn: parent
                                text: tab.modelData.title
                                color: tab.activa ? Theme.accentText : Theme.text
                                font.family: Theme.fontFamily
                                font.pixelSize: root.compacto ? 14 : 15
                                font.weight: Font.DemiBold
                            }
                            MouseArea {
                                id: tabArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.seccion = tab.modelData.key
                            }
                        }
                    }
                }
            }

            Row {
                spacing: 10
                Layout.alignment: Qt.AlignVCenter
                Column {
                    visible: !root.compacto
                    anchors.verticalCenter: parent.verticalCenter
                    Text { anchors.right: parent.right; text: session.userName; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 15; font.weight: Font.DemiBold }
                    Text { anchors.right: parent.right; text: session.roleText; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
                }
                AppButton {
                    visible: root.puedeOperar
                    implicitHeight: 40
                    implicitWidth: root.compacto ? 52 : 150
                    text: root.compacto ? "+ P" : "+ Nueva entrada"
                    onClicked: entrada.abrir(0)
                }
                AppButton {
                    primary: false
                    implicitHeight: 40
                    implicitWidth: root.compacto ? 56 : 120
                    text: root.compacto ? (Theme.dark ? "Claro" : "Oscuro") : (Theme.dark ? "Tema claro" : "Tema oscuro")
                    onClicked: Theme.dark = !Theme.dark
                }
                AppButton {
                    primary: false
                    danger: true
                    implicitHeight: 40
                    implicitWidth: root.compacto ? 64 : 90
                    text: "Salir"
                    onClicked: session.logout()
                }
            }
        }
    }

    Item {
        id: page
        anchors.top: bar.bottom
        anchors.bottom: parent.bottom
        width: parent.width

        MapaView {
            anchors.fill: parent
            opacity: root.seccion === "mapa" ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            onEspacioActivado: function (numero, ocupado, estadiaId, placa) {
                if (!root.puedeOperar) return
                if (ocupado) salida.abrir(estadiaId)
                else entrada.abrir(numero)
            }
        }
        RegistroView {
            anchors.fill: parent
            opacity: root.seccion === "registros" ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            onCobrarSolicitado: function (id) { salida.abrir(id) }
        }
        Repeater {
            model: ["caja", "reportes", "auditoria", "admin"]
            delegate: Loader {
                required property string modelData
                anchors.fill: parent
                active: root.permitida(modelData)
                source: root.archivo(modelData)
                opacity: root.seccion === modelData ? 1 : 0
                visible: opacity > 0.01
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            }
        }
    }

    EntradaDialog { id: entrada }
    SalidaDialog {
        id: salida
        onCobrado: function (texto, total) { recibo.mostrar(texto, total) }
    }
    ReciboDialog { id: recibo }
}
