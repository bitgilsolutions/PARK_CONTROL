import QtQuick
import QtQuick.Dialogs
import "."
import "components"

// Reporte por día con navegación, tarjetas de resumen, barras por tipo y exportación a CSV.
Item {
    id: root
    property string fecha: admin.hoy()
    property var datos: ({})
    property string aviso: ""
    property bool avisoMalo: false

    function recargar() {
        datos = admin.reporte(fecha)
        contenido.opacity = 0.35
        entrada.restart()
    }
    onFechaChanged: recargar()
    Component.onCompleted: recargar()
    Connections {
        target: operacion
        function onOperacionHecha() { root.datos = admin.reporte(root.fecha) }
    }
    NumberAnimation { id: entrada; target: contenido; property: "opacity"; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }

    FileDialog {
        id: guardarDlg
        fileMode: FileDialog.SaveFile
        defaultSuffix: "csv"
        nameFilters: ["CSV (*.csv)"]
        currentFile: "file:///reporte-" + root.fecha + ".csv"
        onAccepted: {
            var msg = admin.exportarCsv(root.fecha, selectedFile.toString())
            root.avisoMalo = msg !== ""
            root.aviso = msg === "" ? "Reporte exportado." : msg
        }
    }

    Row {
        id: barra
        x: 24; y: 20
        spacing: 10
        AppButton { text: "‹ Día anterior"; primary: false; implicitHeight: 44; onClicked: root.fecha = admin.moverDia(root.fecha, -1) }
        Rectangle {
            width: 190; height: 44; radius: 13
            color: Theme.surface; border.width: 1; border.color: Theme.border
            Text { anchors.centerIn: parent; text: root.fecha + (root.datos.esHoy ? "  (hoy)" : ""); color: Theme.text
                   font.family: Theme.fontFamily; font.pixelSize: 16; font.weight: Font.DemiBold }
        }
        AppButton { text: "Día siguiente ›"; primary: false; implicitHeight: 44; enabled: root.fecha < admin.hoy(); onClicked: root.fecha = admin.moverDia(root.fecha, 1) }
        AppButton { text: "Hoy"; primary: false; implicitHeight: 44; enabled: root.fecha !== admin.hoy(); onClicked: root.fecha = admin.hoy() }
        AppButton { text: "Exportar CSV"; implicitHeight: 44; enabled: root.datos.error === undefined; onClicked: guardarDlg.open() }
    }
    Text {
        anchors.top: barra.bottom
        anchors.topMargin: 6
        x: 28
        text: root.aviso
        visible: root.aviso !== ""
        color: root.avisoMalo ? Theme.bad : Theme.accent
        font.family: Theme.fontFamily
        font.pixelSize: 13
    }

    Column {
        id: contenido
        x: 24
        y: 96
        width: parent.width - 48
        spacing: 20
        Text { visible: root.datos.error !== undefined; text: root.datos.error || ""; color: Theme.bad
               font.family: Theme.fontFamily; font.pixelSize: 16 }
        Row {
            visible: root.datos.error === undefined
            spacing: 16
            StatCard { title: "Entradas"; value: root.datos.entradas === undefined ? "" : root.datos.entradas; tone: Theme.info }
            StatCard { title: "Salidas"; value: root.datos.salidas === undefined ? "" : root.datos.salidas }
            StatCard { title: "Ingresos"; value: root.datos.ingresosTexto || ""; tone: Theme.accent }
            StatCard { title: "Estadía promedio"; value: root.datos.promedioTexto || ""; tone: Theme.warn }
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
