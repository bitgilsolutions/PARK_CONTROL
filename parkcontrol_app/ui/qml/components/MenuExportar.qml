import QtQuick
import QtQuick.Controls.Basic
import ".."

// Botón "Exportar" que despliega las opciones de formato. Emite elegido("pdf" | "excel" | "csv").
Item {
    id: root
    property var formatos: [{ clave: "pdf", texto: "PDF", icono: "📄" }, { clave: "excel", texto: "Excel", icono: "📊" }]
    property string texto: "⭳  Exportar"
    property bool habilitado: true
    signal elegido(string formato)
    implicitWidth: boton.implicitWidth
    implicitHeight: boton.implicitHeight

    AppButton {
        id: boton
        anchors.fill: parent
        text: root.texto
        primary: false
        enabled: root.habilitado
        implicitHeight: 42
        onClicked: menu.opened ? menu.close() : menu.open()
    }
    Popup {
        id: menu
        y: root.height + 6
        width: Math.max(root.width, 190)
        padding: 6
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        enter: Transition {
            ParallelAnimation {
                NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 140 }
                NumberAnimation { property: "y"; from: root.height - 4; to: root.height + 6; duration: 180; easing.type: Easing.OutCubic }
            }
        }
        background: Rectangle { radius: 14; color: Theme.surface; border.width: 1; border.color: Theme.border }
        contentItem: Column {
            spacing: 2
            Repeater {
                model: root.formatos
                delegate: Rectangle {
                    id: opcion
                    required property var modelData
                    width: menu.width - 12
                    height: 40
                    radius: 10
                    color: area.containsMouse ? Theme.surface3 : "transparent"
                    Text {
                        x: 14
                        anchors.verticalCenter: parent.verticalCenter
                        text: opcion.modelData.icono + "   " + opcion.modelData.texto
                        color: Theme.text
                        font.family: Theme.fontFamily
                        font.pixelSize: 15
                    }
                    MouseArea {
                        id: area
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: { menu.close(); root.elegido(opcion.modelData.clave) }
                    }
                }
            }
        }
    }
}
