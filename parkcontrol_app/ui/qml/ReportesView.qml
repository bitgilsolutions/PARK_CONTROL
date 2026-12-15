import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import "."
import "components"

// Reporte de ingresos por rango de fechas (de un día a otro), con resumen, barras por tipo y exportación a PDF/Excel.
ScrollView {
    id: root
    contentWidth: availableWidth
    clip: true
    property var datos: ({})
    property string aviso: ""
    property bool avisoMalo: false
    property string formatoPendiente: "pdf"
    readonly property bool fechasOk: desde.valida && hasta.valida && desde.text.trim() !== ""

    function recargar() {
        if (!fechasOk) { datos = ({ error: desde.text.trim() === "" ? "Escribe la fecha de inicio (AAAA-MM-DD)." : "Revisa las fechas: usa el formato AAAA-MM-DD." }); return }
        datos = admin.reporteRango(desde.text.trim(), hasta.text.trim() === "" ? desde.text.trim() : hasta.text.trim())
        contenido.opacity = 0.35
        entrada.restart()
    }
    Component.onCompleted: { desde.text = admin.hoy(); hasta.text = admin.hoy() }
    Connections {
        target: operacion
        function onOperacionHecha() { root.recargar() }
    }
    NumberAnimation { id: entrada; target: contenido; property: "opacity"; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }

    FileDialog {
        id: guardarDlg
        fileMode: FileDialog.SaveFile
        defaultSuffix: root.formatoPendiente === "pdf" ? "pdf" : "xlsx"
        nameFilters: root.formatoPendiente === "pdf" ? ["PDF (*.pdf)"] : ["Excel (*.xlsx)"]
        currentFile: "file:///reporte-" + desde.text + (hasta.text !== desde.text ? "_a_" + hasta.text : "") + "." + (root.formatoPendiente === "pdf" ? "pdf" : "xlsx")
        onAccepted: {
            var msg = admin.exportarReporte(desde.text.trim(), hasta.text.trim(), root.formatoPendiente, selectedFile.toString())
            root.avisoMalo = msg !== ""
            root.aviso = msg === "" ? "Reporte exportado." : msg
        }
    }

    Column {
        x: 24
        width: root.availableWidth - 48
        topPadding: 16
        bottomPadding: 28
        spacing: 16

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
                    conTodo: false
                    onRango: function (d, h) { desde.text = d; hasta.text = h }
                }
            }
            Column {
                spacing: 4
                Text { text: " "; font.pixelSize: 12 }
                MenuExportar {
                    habilitado: root.datos.error === undefined && root.fechasOk
                    onElegido: function (fmt) { root.formatoPendiente = fmt; guardarDlg.open() }
                }
            }
        }
        Text {
            visible: root.aviso !== ""
            text: root.aviso
            color: root.avisoMalo ? Theme.bad : Theme.accent
            font.family: Theme.fontFamily
            font.pixelSize: 13
        }

        Column {
            id: contenido
            width: parent.width
            spacing: 20
            Text { visible: root.datos.error !== undefined; text: root.datos.error || ""; color: Theme.bad
                   font.family: Theme.fontFamily; font.pixelSize: 16 }
            Text {
                visible: root.datos.error === undefined && root.datos.desde !== undefined
                text: root.datos.unDia ? "Día " + root.datos.desde + (root.datos.esHoy ? " (hoy)" : "") : "Del " + root.datos.desde + " al " + root.datos.hasta
                color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 14
            }
            Flow {
                visible: root.datos.error === undefined
                width: parent.width
                spacing: 16
                StatCard { title: "Entradas"; value: root.datos.entradas === undefined ? "" : root.datos.entradas; tone: Theme.info }
                StatCard { title: "Salidas"; value: root.datos.salidas === undefined ? "" : root.datos.salidas }
                StatCard { title: "Ingresos"; value: root.datos.ingresosTexto || ""; tone: Theme.accent }
                StatCard { title: "Estadía promedio"; value: root.datos.promedioTexto || ""; tone: Theme.warn }
                StatCard { title: "Anuladas"; value: root.datos.anuladas === undefined ? "" : root.datos.anuladas; tone: Theme.bad }
            }
            Rectangle {
                visible: root.datos.error === undefined
                width: parent.width
                height: graf.implicitHeight + 70
                radius: 18
                color: Theme.surface
                border.width: 1
                border.color: Theme.border
                Text { x: 24; y: 18; text: "Ingresos por tipo de vehículo"; color: Theme.text
                       font.family: Theme.fontFamily; font.pixelSize: 17; font.weight: Font.Bold }
                BarChart { id: graf; x: 24; y: 54; width: parent.width - 48; items: root.datos.porTipo || [] }
            }
        }
    }
}
