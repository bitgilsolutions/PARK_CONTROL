import QtQuick
import "."
import "components"

// Dos pestañas: Administración (solo el administrador) y Configuración (todos).
Item {
    id: root
    readonly property bool esAdmin: session.can("config")
    property string tab: esAdmin ? "admin" : "config"

    Row {
        id: pestanas
        x: 24; y: 16
        spacing: 8
        visible: root.esAdmin
        Repeater {
            model: [["admin", "⚙  Administración"], ["config", "🎛  Configuración"]]
            delegate: Rectangle {
                id: p
                required property var modelData
                readonly property bool activa: root.tab === modelData[0]
                width: tx.implicitWidth + 40; height: 42; radius: 21
                color: activa ? Theme.accent : (pa.containsMouse ? Theme.surface3 : Theme.surface2)
                border.width: 1; border.color: activa ? Theme.accent : Theme.border
                Behavior on color { ColorAnimation { duration: Theme.fast } }
                Text { id: tx; anchors.centerIn: parent; text: p.modelData[1]; color: p.activa ? Theme.accentText : Theme.text
                       font.family: Theme.fontFamily; font.pixelSize: 15; font.weight: Font.DemiBold }
                MouseArea { id: pa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.tab = p.modelData[0] }
            }
        }
    }

    Item {
        anchors.top: root.esAdmin ? pestanas.bottom : parent.top
        anchors.topMargin: root.esAdmin ? 8 : 0
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right

        Loader {
            anchors.fill: parent
            active: root.esAdmin
            source: "AdminView.qml"
            opacity: root.tab === "admin" ? 1 : 0
            visible: opacity > 0.01
            transform: Translate { y: root.tab === "admin" ? 0 : 12; Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        }
        ConfiguracionView {
            anchors.fill: parent
            opacity: root.tab === "config" ? 1 : 0
            visible: opacity > 0.01
            transform: Translate { y: root.tab === "config" ? 0 : 12; Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        }
    }
}
