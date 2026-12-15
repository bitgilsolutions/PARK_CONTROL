import QtQuick
import QtQuick.Controls.Basic
import "."
import "components"

// Quién hizo qué y cuándo, con filtro por fechas.
Item {
    id: root
    property var filas: []
    readonly property bool filtroValido: admin.fechaValida(desde.text) && admin.fechaValida(hasta.text)

    function recargar() { if (filtroValido) filas = admin.auditoria(desde.text, hasta.text) }
    Component.onCompleted: recargar()
    onVisibleChanged: if (visible) recargar()
    Connections {
        target: admin
        function onDatosCambiados() { root.recargar() }
    }

    Row {
        id: filtros
        x: 24; y: 16
        spacing: 14
        AppField { id: desde; width: 180; label: "Desde (AAAA-MM-DD)"; invalid: !admin.fechaValida(text); onTextChanged: root.recargar() }
        AppField { id: hasta; width: 180; label: "Hasta (AAAA-MM-DD)"; invalid: !admin.fechaValida(text); onTextChanged: root.recargar() }
        AppButton {
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 4
            text: "Limpiar"
            primary: false
            onClicked: { desde.text = ""; hasta.text = "" }
        }
    }
    Text {
        id: cuenta
        anchors.top: filtros.bottom
        x: 28
        text: !root.filtroValido ? "Escribe las fechas como AAAA-MM-DD, por ejemplo 2026-12-14."
                                 : root.filas.length + (root.filas.length === 1 ? " movimiento" : " movimientos")
        color: root.filtroValido ? Theme.muted : Theme.bad
        font.family: Theme.fontFamily
        font.pixelSize: 13
    }
    ListView {
        id: lista
        anchors.top: cuenta.bottom
        anchors.topMargin: 8
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 24
        anchors.rightMargin: 24
        spacing: 6
        clip: true
        model: root.filas
        ScrollBar.vertical: ScrollBar {}
        delegate: Rectangle {
            id: fila
            required property var modelData
            width: lista.width
            height: 52
            radius: 12
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            Row {
                anchors.verticalCenter: parent.verticalCenter
                x: 16
                spacing: 20
                Text { width: 160; text: fila.modelData.momento; color: Theme.muted; font.family: "Consolas"; font.pixelSize: 13 }
                Text { width: 110; text: fila.modelData.usuario; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 14; font.weight: Font.DemiBold }
                Rectangle {
                    width: acc.implicitWidth + 20; height: 26; radius: 13; color: Theme.surface3
                    Text { id: acc; anchors.centerIn: parent; text: fila.modelData.accion; color: Theme.info; font.family: Theme.fontFamily; font.pixelSize: 12; font.weight: Font.DemiBold }
                }
                Text { width: Math.max(120, fila.width - 520); text: fila.modelData.detalle; color: Theme.text; elide: Text.ElideRight; font.family: Theme.fontFamily; font.pixelSize: 13 }
            }
        }
        Text {
            anchors.centerIn: parent
            visible: root.filas.length === 0
            text: "No hay movimientos para ese período."
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 16
        }
    }
}
