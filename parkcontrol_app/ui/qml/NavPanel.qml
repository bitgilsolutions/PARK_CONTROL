import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."
import "components"

// Menú de la aplicación. Se acopla a la izquierda (panel lateral que se puede contraer), arriba o abajo (barra).
Item {
    id: root
    property string dock: "izquierda"
    property string seccion: "mapa"
    property bool colapsado: false
    property bool puedeOperar: false
    property alias contenidoOpacity: contenido.opacity
    readonly property bool lateral: dock === "izquierda"
    readonly property bool angosto: width < 1100          // barra horizontal en ventana pequeña
    signal elegir(string clave)
    signal nuevaEntrada()
    signal moverMenu()
    signal abrirApariencia()
    signal alternarColapso()

    readonly property var iconos: ({ "mapa": "🅿", "registros": "📋", "caja": "💵", "reportes": "📊", "auditoria": "🛡", "admin": "⚙" })
    readonly property string siguiente: dock === "izquierda" ? "arriba" : (dock === "arriba" ? "abajo" : "izquierda")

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
            Row {
                id: marca
                x: 18; y: 18
                spacing: 12
                Rectangle {
                    width: 40; height: 40; radius: 12
                    gradient: Gradient {
                        GradientStop { position: 0; color: Theme.accent }
                        GradientStop { position: 1; color: Theme.accentDeep }
                    }
                    Text { anchors.centerIn: parent; text: "P"; color: Theme.accentText; font.pixelSize: 22; font.weight: Font.Black; font.family: Theme.fontFamily }
                }
                Text {
                    visible: !root.colapsado
                    anchors.verticalCenter: parent.verticalCenter
                    text: "ParkControl"
                    color: Theme.text
                    font.family: Theme.fontFamily
                    font.pixelSize: 20
                    font.weight: Font.Bold
                }
            }
            Flickable {
                anchors.top: marca.bottom
                anchors.topMargin: 22
                anchors.bottom: acciones.top
                anchors.bottomMargin: 10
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
            Column {
                id: acciones
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 16
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.leftMargin: 14
                anchors.rightMargin: 14
                spacing: 8
                Column {
                    visible: !root.colapsado
                    width: parent.width
                    leftPadding: 4
                    bottomPadding: 6
                    Text { text: session.userName; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 15; font.weight: Font.DemiBold; elide: Text.ElideRight; width: parent.width - 8 }
                    Text { text: session.roleText; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
                }
                AppButton {
                    visible: root.puedeOperar
                    width: parent.width; implicitHeight: 40
                    text: root.colapsado ? "+" : "+ Nueva entrada"
                    onClicked: root.nuevaEntrada()
                }
                AppButton { width: parent.width; implicitHeight: 38; primary: false; text: root.colapsado ? "🎨" : "🎨  Apariencia"; onClicked: root.abrirApariencia() }
                AppButton { width: parent.width; implicitHeight: 38; primary: false; text: root.colapsado ? "⇄" : "⇄  Mover menú"; onClicked: root.moverMenu()
                            ToolTip.visible: hovered; ToolTip.text: "Mover el menú: " + root.siguiente }
                AppButton { width: parent.width; implicitHeight: 38; primary: false; text: root.colapsado ? "»" : "«  Contraer"; onClicked: root.alternarColapso() }
                AppButton { width: parent.width; implicitHeight: 38; primary: false; danger: true; text: root.colapsado ? "⏻" : "Salir"; onClicked: session.logout() }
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
                    visible: !root.angosto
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
            Row {
                spacing: 8
                Layout.alignment: Qt.AlignVCenter
                Column {
                    visible: !root.angosto
                    anchors.verticalCenter: parent.verticalCenter
                    Text { anchors.right: parent.right; text: session.userName; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 15; font.weight: Font.DemiBold }
                    Text { anchors.right: parent.right; text: session.roleText; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
                }
                AppButton {
                    visible: root.puedeOperar
                    implicitHeight: 40
                    implicitWidth: root.angosto ? 52 : 150
                    text: root.angosto ? "+ P" : "+ Nueva entrada"
                    onClicked: root.nuevaEntrada()
                }
                AppButton { primary: false; implicitHeight: 40; implicitWidth: 52; text: "🎨"; onClicked: root.abrirApariencia()
                            ToolTip.visible: hovered; ToolTip.text: "Apariencia" }
                AppButton { primary: false; implicitHeight: 40; implicitWidth: 52; text: "⇄"; onClicked: root.moverMenu()
                            ToolTip.visible: hovered; ToolTip.text: "Mover el menú: " + root.siguiente }
                AppButton { primary: false; danger: true; implicitHeight: 40; implicitWidth: root.angosto ? 64 : 90; text: "Salir"; onClicked: session.logout() }
            }
        }
    }
}
