import QtQuick
import QtQuick.Controls.Basic
import "."
import "components"

// Estadísticas del parqueo: corto plazo (hoy y últimos 7 días) y largo plazo (últimos 12 meses).
ScrollView {
    id: root
    contentWidth: availableWidth
    clip: true
    property var d: ({})
    property string aviso: ""

    function recargar() {
        const r = admin.dashboard()
        if (r.error !== undefined) { aviso = r.error; d = ({}) }
        else { aviso = ""; d = r }
    }
    Component.onCompleted: recargar()
    onVisibleChanged: if (visible) recargar()
    Connections {
        target: operacion
        function onOperacionHecha() { root.recargar() }
    }

    Column {
        x: 28
        width: root.availableWidth - 56
        topPadding: 8
        bottomPadding: 32
        spacing: 20

        Text { visible: root.aviso !== ""; text: root.aviso; color: Theme.bad; font.family: Theme.fontFamily; font.pixelSize: 16 }

        // ----- corto plazo -----
        Text { text: "Hoy"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 19; font.weight: Font.Bold; visible: root.aviso === "" }
        Flow {
            visible: root.aviso === ""
            width: parent.width
            spacing: 16
            StatCard { title: "Ingresos de hoy"; value: root.d.hoyIngresosTexto || ""; tone: Theme.accent }
            StatCard { title: "Salidas de hoy"; value: root.d.hoySalidas === undefined ? "" : root.d.hoySalidas }
            StatCard { title: "Entradas de hoy"; value: root.d.hoyEntradas === undefined ? "" : root.d.hoyEntradas; tone: Theme.info }
            StatCard { title: "Vehículos ahora"; value: root.d.capacidad === undefined ? "" : root.d.ocupados + " / " + root.d.capacidad; tone: Theme.warn }
            StatCard { title: "Motores ahora"; value: root.d.motorCapacidad === undefined ? "" : root.d.motorOcupados + " / " + root.d.motorCapacidad; tone: Theme.warn }
        }
        Rectangle {
            visible: root.aviso === ""
            width: parent.width
            height: 270
            radius: 18
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            Text { x: 24; y: 18; text: "Ingresos de los últimos 7 días"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 17; font.weight: Font.Bold }
            Text { anchors.right: parent.right; anchors.rightMargin: 24; y: 20; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13
                   text: (root.d.semanaIngresosTexto || "") + " · " + (root.d.semanaSalidas || 0) + " salidas" }
            ColumnChart { x: 24; y: 62; width: parent.width - 48; height: parent.height - 80; items: root.d.dias || [] }
        }

        // ----- largo plazo -----
        Text { text: "Largo plazo"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 19; font.weight: Font.Bold; visible: root.aviso === "" }
        Flow {
            visible: root.aviso === ""
            width: parent.width
            spacing: 16
            StatCard { title: "Este mes"; value: root.d.mesIngresosTexto || ""; tone: Theme.accent }
            StatCard { title: "Salidas del mes"; value: root.d.mesSalidas === undefined ? "" : root.d.mesSalidas }
            StatCard { title: "Últimos 12 meses"; value: root.d.anioIngresosTexto || ""; tone: Theme.info }
            StatCard { title: "Promedio mensual"; value: root.d.promedioMensualTexto || ""; tone: Theme.warn }
        }
        Rectangle {
            visible: root.aviso === ""
            width: parent.width
            height: 290
            radius: 18
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            Text { x: 24; y: 18; text: "Ingresos por mes (últimos 12 meses)"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 17; font.weight: Font.Bold }
            Text { anchors.right: parent.right; anchors.rightMargin: 24; y: 20; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13
                   text: (root.d.anioSalidas || 0) + " salidas en el año" }
            ColumnChart { x: 24; y: 62; width: parent.width - 48; height: parent.height - 80; alto: 190; items: root.d.meses || [] }
        }
        Rectangle {
            visible: root.aviso === ""
            width: parent.width
            height: tiposGraf.implicitHeight + 74
            radius: 18
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            Text { x: 24; y: 18; text: "Ingresos por tipo de vehículo (últimos 30 días)"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 17; font.weight: Font.Bold }
            BarChart { id: tiposGraf; x: 24; y: 54; width: parent.width - 48; items: root.d.tipos || [] }
        }
    }
}
