import QtQuick
import "."
import "components"

Item {
    id: root
    property string screenKey: "shell"
    property string seccion: "mapa"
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

        Row {
            anchors.verticalCenter: parent.verticalCenter
            anchors.left: parent.left
            anchors.leftMargin: 24
            spacing: 12
            Rectangle {
                width: 38; height: 38; radius: 11
                gradient: Gradient {
                    GradientStop { position: 0; color: Theme.accent }
                    GradientStop { position: 1; color: Theme.accentDeep }
                }
                Text { anchors.centerIn: parent; text: "P"; color: Theme.accentText; font.pixelSize: 21; font.weight: Font.Black; font.family: Theme.fontFamily }
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: "ParkControl"
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: 21
                font.weight: Font.Bold
            }
        }

        Row {
            anchors.centerIn: parent
            spacing: 8
            Repeater {
                model: session.sections
                delegate: Rectangle {
                    id: tab
                    required property var modelData
                    readonly property bool activa: root.seccion === modelData.key
                    width: tabText.implicitWidth + 36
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
                        font.pixelSize: 15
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

        Row {
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            anchors.rightMargin: 24
            spacing: 14
            Column {
                anchors.verticalCenter: parent.verticalCenter
                Text { anchors.right: parent.right; text: session.userName; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 15; font.weight: Font.DemiBold }
                Text { anchors.right: parent.right; text: session.roleText; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
            }
            AppButton {
                visible: root.puedeOperar
                implicitHeight: 40
                text: "+ Nueva entrada"
                onClicked: entrada.abrir(0)
            }
            AppButton {
                primary: false
                implicitHeight: 40
                text: Theme.dark ? "Tema claro" : "Tema oscuro"
                onClicked: Theme.dark = !Theme.dark
            }
            AppButton {
                primary: false
                danger: true
                implicitHeight: 40
                text: "Salir"
                onClicked: session.logout()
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
