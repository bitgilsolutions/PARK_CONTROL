import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."
import "components"

// Menú de la aplicación, al estilo Bravío OS: panel lateral con la marca arriba (se contrae con un botón pequeño)
// o barra superior/inferior. Usuario, apariencia y salir viven en la barra superior (UserBar).
Item {
    id: root
    property string dock: "izquierda"
    property string seccion: "mapa"
    property bool colapsado: false
    property bool puedeDashboard: false
    property int reservaDerecha: 0       // espacio que ocupa la barra de usuario cuando se dibuja encima (menú arriba)
    property alias contenidoOpacity: contenido.opacity
    readonly property bool lateral: dock === "izquierda"
    readonly property bool angosto: width < 1100          // barra horizontal en ventana pequeña
    signal elegir(string clave)
    signal abrirDashboard()
    signal alternarColapso()

    readonly property var iconos: ({ "mapa": "🅿", "registros": "📋", "caja": "💵", "reportes": "📊", "auditoria": "🛡", "admin": "⚙", "dashboard": "📈" })

    Rectangle { anchors.fill: parent; color: Theme.surface }
    Rectangle {   // filete hacia el contenido
        color: Theme.border
        x: root.dock === "izquierda" ? parent.width - 1 : 0
        y: root.dock === "abajo" ? 0 : (root.dock === "arriba" ? parent.height - 1 : 0)
        width: root.lateral ? 1 : parent.width
        height: root.lateral ? parent.height : 1
    }

    Item {
        id: contenido
        anchors.fill: parent
        Loader {
            anchors.fill: parent
            sourceComponent: root.lateral ? lateralC : horizontalC
        }
    }

    Component {
        id: lateralC
        Item {
            BrandMark {
                id: marca
                x: root.colapsado ? (parent.width - tam) / 2 : 18
                y: 18
                tam: 42
                conTexto: !root.colapsado
                clicable: root.puedeDashboard
                onClicked: root.abrirDashboard()
                Behavior on x { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
            }
            // botón pequeño de contraer: a un lado y un poco más abajo del nombre
            Rectangle {
                id: botonColapso
                width: 28; height: 28; radius: 14
                x: root.colapsado ? (parent.width - width) / 2 : parent.width - width - 16
                y: 74
                color: colArea.containsMouse ? Theme.surface3 : Theme.surface2
                border.width: 1
                border.color: Theme.border
                Behavior on x { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
                Behavior on color { ColorAnimation { duration: Theme.fast } }
                Text {
                    anchors.centerIn: parent
                    text: "‹"
                    color: Theme.text
                    font.pixelSize: 18
                    font.weight: Font.Bold
                    rotation: root.colapsado ? 180 : 0
                    Behavior on rotation { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
                }
                MouseArea {
                    id: colArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.alternarColapso()
                }
                ToolTip.visible: colArea.containsMouse
                ToolTip.text: root.colapsado ? "Expandir el menú" : "Contraer el menú"
            }
            Flickable {
                anchors.top: botonColapso.bottom
                anchors.topMargin: 14
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 14
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.leftMargin: 14
                anchors.rightMargin: 14
                contentHeight: lista.height
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: lista
                    width: parent.width
                    spacing: 6
                    Repeater {
                        model: session.sections
                        delegate: NavItem {
                            required property var modelData
                            required property int index
                            width: lista.width
                            lateral: true
                            conTexto: !root.colapsado
                            titulo: modelData.title
                            icono: root.iconos[modelData.key] || "•"
                            orden: index
                            activo: root.seccion === modelData.key
                            onClicked: root.elegir(modelData.key)
                        }
                    }
                }
            }
        }
    }

    Component {
        id: horizontalC
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 18
            anchors.rightMargin: 18
            spacing: 12
            BrandMark {
                Layout.alignment: Qt.AlignVCenter
                tam: 38
                conTexto: !root.angosto
                clicable: root.puedeDashboard
                onClicked: root.abrirDashboard()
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
                        delegate: NavItem {
                            required property var modelData
                            required property int index
                            lateral: false
                            conTexto: true
                            titulo: modelData.title
                            icono: root.iconos[modelData.key] || "•"
                            orden: index
                            activo: root.seccion === modelData.key
                            onClicked: root.elegir(modelData.key)
                        }
                    }
                }
            }
            Item { Layout.preferredWidth: root.reservaDerecha; Layout.fillHeight: true }
        }
    }
}
