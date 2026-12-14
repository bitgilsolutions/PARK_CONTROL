import QtQuick
import "."
import "components"

// Turno de caja del usuario: abrir con fondo inicial, ver lo cobrado y cerrar con resumen.
Item {
    id: root
    property var estado: ({ abierto: false })
    property string error: ""
    property var cierre: ({})

    function recargar() { estado = admin.estadoTurno() }
    Component.onCompleted: recargar()
    Connections {
        target: admin
        function onTurnoCambiado() { root.recargar() }
    }
    Connections {
        target: operacion
        function onOperacionHecha() { root.recargar() }
    }
    Timer { interval: 5000; running: root.visible; repeat: true; onTriggered: root.recargar() }

    ConfirmDialog {
        id: confirmar
        onConfirmado: {
            var r = admin.cerrarTurno()
            if (r.ok) { root.cierre = r; resumen.open() }
            else root.error = r.error
        }
    }
    AppDialog {
        id: resumen
        title: "Turno cerrado"
        Grid {
            columns: 2
            columnSpacing: 24
            rowSpacing: 6
            width: parent.width
            Text { text: "Abierto"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 14 }
            Text { text: root.cierre.abierto || ""; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 14 }
            Text { text: "Cerrado"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 14 }
            Text { text: root.cierre.cerrado || ""; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 14 }
            Text { text: "Fondo inicial"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 14 }
            Text { text: root.cierre.fondoTexto || ""; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 14 }
            Text { text: "Vehículos cobrados"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 14 }
            Text { text: root.cierre.salidas === undefined ? "" : root.cierre.salidas; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 14 }
        }
        BarChart { width: parent.width; items: (root.cierre.porTipo || []).map(function (x) { return { tipo: x.tipo, totalTexto: x.totalTexto, fraccion: 1 } }) }
        Text {
            text: "Total cobrado: " + (root.cierre.totalTexto || "")
            color: Theme.accent
            font.family: Theme.fontFamily
            font.pixelSize: 22
            font.weight: Font.Black
        }
        buttons: [ AppButton { text: "Cerrar"; onClicked: resumen.close() } ]
    }

    // ----- turno cerrado -----
    Rectangle {
        id: cerrada
        visible: !root.estado.abierto
        anchors.centerIn: parent
        width: 460
        height: colCerrada.implicitHeight + 64
        radius: 22
        color: Theme.surface
        border.width: 1
        border.color: Theme.border
        Column {
            id: colCerrada
            x: 32; y: 32
            width: parent.width - 64
            spacing: 14
            Text { text: "Caja cerrada"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 24; font.weight: Font.Bold }
            Text {
                width: parent.width
                text: "Abre tu turno para empezar a cobrar. El fondo inicial es el dinero con el que arrancas la caja."
                color: Theme.muted
                wrapMode: Text.WordWrap
                font.family: Theme.fontFamily
                font.pixelSize: 14
            }
            AppField { id: fondo; width: parent.width; label: "Fondo inicial (RD$)"; text: "0"; invalid: root.error !== ""; onAccepted: abrir.clicked() }
            Text { visible: root.error !== ""; width: parent.width; text: root.error; color: Theme.bad; wrapMode: Text.WordWrap; font.family: Theme.fontFamily; font.pixelSize: 14 }
            AppButton {
                id: abrir
                width: parent.width
                text: "Abrir turno"
                visible: session.can("operar")
                onClicked: {
                    root.error = admin.abrirTurno(fondo.text)
                    if (root.error === "") fondo.text = "0"
                }
            }
        }
    }

    // ----- turno abierto -----
    Column {
        visible: root.estado.abierto === true
        anchors.centerIn: parent
        spacing: 18
        Text { anchors.horizontalCenter: parent.horizontalCenter; text: "Turno abierto desde " + (root.estado.desde || "")
               color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 15 }
        Row {
            spacing: 16
            StatCard { title: "Fondo inicial"; value: root.estado.fondoTexto || "" }
            StatCard { title: "Vehículos cobrados"; value: root.estado.salidas === undefined ? "" : root.estado.salidas; tone: Theme.info }
            StatCard { title: "Cobrado en el turno"; value: root.estado.totalTexto || ""; tone: Theme.accent }
        }
        Text { visible: root.error !== ""; anchors.horizontalCenter: parent.horizontalCenter; text: root.error; color: Theme.bad
               font.family: Theme.fontFamily; font.pixelSize: 14 }
        AppButton {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Cerrar turno"
            danger: true
            primary: false
            onClicked: confirmar.preguntar("Cerrar turno", "Se cerrará tu turno y verás el resumen de lo cobrado. Para cobrar de nuevo tendrás que abrir otro turno.", "Cerrar turno")
        }
    }
}
