import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import "."
import "components"

// Historial con búsqueda y rango de fechas, exportación a PDF/Excel y Basurero (borrado lógico con restauración).
Item {
    id: root
    property var filas: []
    property var papelera: []
    property string mensaje: ""
    property bool mensajeMalo: false
    property string tab: "registros"
    property string formatoPendiente: "pdf"
    readonly property bool puedeExportar: session.can("reportes_completos")
    readonly property bool puedeBasurero: session.can("editar_registros")
    readonly property bool fechasOk: desde.valida && hasta.valida
    signal cobrarSolicitado(int estadiaId)

    function recargar() {
        if (!fechasOk) { filas = []; return }
        filas = operacion.buscar(buscador.text, desde.text.trim(), hasta.text.trim())
        if (puedeBasurero) papelera = operacion.basurero()
    }
    function aviso(texto, malo) { mensaje = texto; mensajeMalo = !!malo; avisoTimer.restart() }
    Component.onCompleted: recargar()
    Connections {
        target: operacion
        function onOperacionHecha() { root.recargar() }
    }
    Timer { id: avisoTimer; interval: 5000; onTriggered: root.mensaje = "" }

    EditarDialog { id: editar }
    ConfirmDialog {
        id: confirmar
        property int estadiaId: 0
        onConfirmado: {
            var msg = operacion.eliminar(estadiaId)
            root.aviso(msg === "" ? "Registro enviado al Basurero. Puedes restaurarlo cuando quieras." : msg, msg !== "")
        }
    }
    FileDialog {
        id: guardarDlg
        fileMode: FileDialog.SaveFile
        defaultSuffix: root.formatoPendiente === "pdf" ? "pdf" : "xlsx"
        nameFilters: root.formatoPendiente === "pdf" ? ["PDF (*.pdf)"] : ["Excel (*.xlsx)"]
        currentFile: "file:///registros." + (root.formatoPendiente === "pdf" ? "pdf" : "xlsx")
        onAccepted: {
            var msg = operacion.exportarRegistros(buscador.text, desde.text.trim(), hasta.text.trim(),
                                                  root.formatoPendiente, selectedFile.toString())
            root.aviso(msg === "" ? "Archivo exportado." : msg, msg !== "")
        }
    }

    // ----- filtros -----
    Column {
        id: filtros
        x: 24; y: 16
        width: parent.width - 48
        spacing: 12

        TextField {
            id: buscador
            width: parent.width
            height: 46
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
                Behavior on border.color { ColorAnimation { duration: Theme.fast } }
            }
        }
        Flow {
            width: parent.width
            spacing: 14
            DateField { id: desde; label: "Desde"; onEditado: root.recargar() }
            DateField { id: hasta; label: "Hasta"; onEditado: root.recargar() }
            Column {
                spacing: 4
                Text { text: "Atajos"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12; font.weight: Font.Medium }
                RangoRapido {
                    height: 42
                    onRango: function (d, h) { desde.text = d; hasta.text = h }
                }
            }
            Column {
                visible: root.puedeExportar
                spacing: 4
                Text { text: " "; font.pixelSize: 12 }
                MenuExportar {
                    texto: "⭳  Exportar"
                    habilitado: root.tab === "registros" && root.filas.length > 0 && root.fechasOk
                    onElegido: function (fmt) { root.formatoPendiente = fmt; guardarDlg.open() }
                }
            }
        }
        Row {
            spacing: 8
            Repeater {
                model: root.puedeBasurero ? [["registros", "Registros"], ["basurero", "🗑  Basurero"]] : [["registros", "Registros"]]
                delegate: Rectangle {
                    id: pestana
                    required property var modelData
                    readonly property bool activa: root.tab === modelData[0]
                    width: tx.implicitWidth + 34; height: 38; radius: 19
                    color: activa ? Theme.accent : (pa.containsMouse ? Theme.surface3 : Theme.surface2)
                    border.width: 1; border.color: activa ? Theme.accent : Theme.border
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                    Text { id: tx; anchors.centerIn: parent
                           text: pestana.modelData[1] + (pestana.modelData[0] === "basurero" && root.papelera.length > 0 ? "  (" + root.papelera.length + ")" : "")
                           color: pestana.activa ? Theme.accentText : Theme.text
                           font.family: Theme.fontFamily; font.pixelSize: 14; font.weight: Font.DemiBold }
                    MouseArea { id: pa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: root.tab = pestana.modelData[0] }
                }
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                leftPadding: 10
                text: !root.fechasOk ? "Revisa las fechas: usa el formato AAAA-MM-DD."
                      : root.mensaje !== "" ? root.mensaje
                      : root.tab === "registros" ? root.filas.length + (root.filas.length === 1 ? " registro" : " registros")
                      : root.papelera.length + (root.papelera.length === 1 ? " registro eliminado" : " registros eliminados")
                color: !root.fechasOk || (root.mensaje !== "" && root.mensajeMalo) ? Theme.bad : (root.mensaje !== "" ? Theme.accent : Theme.muted)
                font.family: Theme.fontFamily
                font.pixelSize: 13
            }
        }
    }

    // ----- lista de registros -----
    ListView {
        id: lista
        visible: root.tab === "registros"
        anchors.top: filtros.bottom
        anchors.topMargin: 10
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
            readonly property bool anulado: modelData.estado === "anulado"
            width: lista.width
            height: 68
            radius: 14
            color: Theme.surface
            border.width: 1
            border.color: anulado ? Qt.rgba(Theme.bad.r, Theme.bad.g, Theme.bad.b, 0.5) : Theme.border

            Row {
                anchors.verticalCenter: parent.verticalCenter
                x: 18
                spacing: 24
                Column {
                    width: 150
                    Text { text: fila.modelData.placa; color: fila.anulado ? Theme.muted : Theme.text; font.family: "Consolas"; font.pixelSize: 18; font.weight: Font.Bold
                           font.strikeout: fila.anulado }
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
                    width: 170
                    Text { text: "Entró " + fila.modelData.entrada; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 13 }
                    Text { text: fila.anulado ? "Anulado: " + (fila.modelData.motivo || "")
                                 : fila.modelData.salida !== "" ? "Salió " + fila.modelData.salida : "Dentro del parqueo"
                           color: fila.anulado ? Theme.bad : Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12
                           elide: Text.ElideRight; width: 170 }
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
                    visible: session.can("editar_registros") && !fila.anulado
                    text: "Editar"; primary: false; implicitHeight: 38
                    onClicked: editar.abrir(fila.modelData)
                }
                AppButton {
                    visible: session.can("editar_registros")
                    text: "Eliminar"; primary: false; danger: true; implicitHeight: 38
                    onClicked: {
                        confirmar.estadiaId = fila.modelData.id
                        confirmar.preguntar("Enviar al Basurero", "El registro de " + fila.modelData.placa + " saldrá de la lista y de los reportes. Podrás restaurarlo desde la pestaña Basurero.", "Enviar al Basurero")
                    }
                }
            }
        }

        Text {
            anchors.centerIn: parent
            visible: root.filas.length === 0 && root.fechasOk
            text: buscador.text !== "" || desde.text !== "" || hasta.text !== "" ? "Sin resultados para esa búsqueda." : "Todavía no hay registros."
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 16
        }
    }

    // ----- basurero -----
    ListView {
        id: basurero
        visible: root.tab === "basurero"
        anchors.top: filtros.bottom
        anchors.topMargin: 10
        anchors.bottom: parent.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 24
        anchors.rightMargin: 24
        spacing: 8
        clip: true
        model: root.papelera
        ScrollBar.vertical: ScrollBar {}
        displaced: Transition { NumberAnimation { properties: "y"; duration: 200; easing.type: Easing.OutCubic } }
        remove: Transition { NumberAnimation { property: "opacity"; to: 0; duration: 160 } }

        delegate: Rectangle {
            id: borrada
            required property var modelData
            width: basurero.width
            height: 64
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
                    Text { text: borrada.modelData.placa; color: Theme.text; font.family: "Consolas"; font.pixelSize: 17; font.weight: Font.Bold }
                    Text { text: borrada.modelData.tipo; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13 }
                }
                Column {
                    Text { text: "Entró " + borrada.modelData.entrada; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 13 }
                    Text { text: "Eliminado " + borrada.modelData.eliminadoEn; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
                }
            }
            AppButton {
                anchors.verticalCenter: parent.verticalCenter
                anchors.right: parent.right
                anchors.rightMargin: 14
                text: "↩  Restaurar"; implicitHeight: 38
                onClicked: {
                    var msg = operacion.restaurar(borrada.modelData.id)
                    root.aviso(msg === "" ? "Registro restaurado." : msg, msg !== "")
                }
            }
        }
        Text {
            anchors.centerIn: parent
            visible: root.papelera.length === 0
            text: "El Basurero está vacío."
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 16
        }
    }
}
