import QtQuick
import QtQuick.Controls.Basic
import "."
import "components"

// Historial de registros con búsqueda. Editar y eliminar existen solo para administradores.
Item {
    id: root
    property var filas: []
    property string mensaje: ""
    signal cobrarSolicitado(int estadiaId)

    function recargar() { filas = operacion.buscar(buscador.text) }
    Component.onCompleted: recargar()
    Connections {
        target: operacion
        function onOperacionHecha() { root.recargar() }
    }

    EditarDialog { id: editar }
    ConfirmDialog {
        id: confirmar
        property int estadiaId: 0
        onConfirmado: {
            var msg = operacion.eliminar(estadiaId)
            root.mensaje = msg === "" ? "Registro eliminado." : msg
        }
    }

    TextField {
        id: buscador
        x: 24; y: 20
        width: parent.width - 48
        height: 48
        placeholderText: "Buscar por placa, nombre o cédula"
        placeholderTextColor: Theme.muted
        color: Theme.text
        selectByMouse: true
        font.family: Theme.fontFamily
        font.pixelSize: 16
        leftPadding: 16
        onTextChanged: root.recargar()
        background: Rectangle {
            radius: 14
            color: Theme.surface
            border.width: buscador.activeFocus ? 2 : 1
            border.color: buscador.activeFocus ? Theme.accent : Theme.border
        }
    }
    Text {
        id: aviso
        anchors.top: buscador.bottom
        anchors.topMargin: 6
        x: 28
        text: root.mensaje !== "" ? root.mensaje : root.filas.length + (root.filas.length === 1 ? " registro" : " registros")
        color: Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 13
    }

    ListView {
        id: lista
        anchors.top: aviso.bottom
        anchors.topMargin: 8
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 24
        anchors.rightMargin: 24
        spacing: 8
        clip: true
        model: root.filas
        ScrollBar.vertical: ScrollBar {}

        add: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 200 } }
        displaced: Transition { NumberAnimation { properties: "y"; duration: 200; easing.type: Easing.OutCubic } }

        delegate: Rectangle {
            id: fila
            required property var modelData
            width: lista.width
            height: 68
            radius: 14
            color: Theme.surface
            border.width: 1
            border.color: Theme.border

            Row {
                anchors.verticalCenter: parent.verticalCenter
                x: 18
                spacing: 24
                Column {
                    width: 150
                    Text { text: fila.modelData.placa; color: Theme.text; font.family: "Consolas"; font.pixelSize: 18; font.weight: Font.Bold }
                    Text { text: fila.modelData.tipo; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13 }
                }
                Column {
                    visible: lista.width >= 1000
                    width: 200
                    Text { text: fila.modelData.nombre !== "" ? fila.modelData.nombre : "—"; color: Theme.text
                           font.family: Theme.fontFamily; font.pixelSize: 15; elide: Text.ElideRight; width: parent.width }
                    Text { text: fila.modelData.cedula; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
                }
                Column {
                    width: 150
                    Text { text: "Entró " + fila.modelData.entrada; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 13 }
                    Text { text: fila.modelData.salida !== "" ? "Salió " + fila.modelData.salida : "Dentro del parqueo"
                           color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
                }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: fila.modelData.estado === "salió" ? "RD$" + Number(fila.modelData.total).toLocaleString(Qt.locale("es_DO"), "f", 0) : ""
                    color: Theme.accent
                    font.family: Theme.fontFamily
                    font.pixelSize: 17
                    font.weight: Font.Bold
                }
            }
            Row {
                anchors.verticalCenter: parent.verticalCenter
                anchors.right: parent.right
                anchors.rightMargin: 14
                spacing: 8
                AppButton {
                    visible: fila.modelData.estado === "dentro" && session.can("operar")
                    text: "Cobrar"; implicitHeight: 38
                    onClicked: root.cobrarSolicitado(fila.modelData.id)
                }
                AppButton {
                    visible: session.can("editar_registros")
                    text: "Editar"; primary: false; implicitHeight: 38
                    onClicked: editar.abrir(fila.modelData)
                }
                AppButton {
                    visible: session.can("editar_registros")
                    text: "Eliminar"; primary: false; danger: true; implicitHeight: 38
                    onClicked: {
                        confirmar.estadiaId = fila.modelData.id
                        confirmar.preguntar("Eliminar registro", "Se borrará el registro de " + fila.modelData.placa + ". Esta acción no se puede deshacer.", "Eliminar")
                    }
                }
            }
        }

        Text {
            anchors.centerIn: parent
            visible: root.filas.length === 0
            text: buscador.text !== "" ? "Sin resultados para esa búsqueda." : "Todavía no hay registros."
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 16
        }
    }
}
