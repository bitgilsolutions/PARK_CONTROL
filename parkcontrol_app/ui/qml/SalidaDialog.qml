import QtQuick
import "."
import "components"

// Muestra el tiempo y el total en vivo antes de confirmar el cobro.
AppDialog {
    id: root
    property int estadiaId: 0
    property var datos: ({})
    readonly property bool listo: datos.error === undefined && datos.placa !== undefined
    signal cobrado(string texto, string totalTexto)
    signal anularSolicitado(int estadiaId, string placa)
    readonly property bool conRnc: factura.current === "Con RNC"
    readonly property bool puedeAnular: session.can("anular")
    title: listo ? "Salida · " + datos.placa : "Salida"

    function abrir(id) {
        estadiaId = id
        datos = ({})
        factura.current = "Consumidor Final"
        rnc.text = ""
        razon.text = ""
        refrescar()
        open()
    }
    function refrescar() {
        var d = operacion.calcularSalida(estadiaId)
        if (d.error !== undefined) { error = d.error; datos = ({}) }
        else { error = ""; datos = d }
    }
    function cobrar() {
        var c = conRnc ? { tipo: "rnc", rnc: rnc.text, razon: razon.text } : { tipo: "consumidor_final" }
        var r = operacion.confirmarSalida(estadiaId, c)
        if (r.ok) { close(); cobrado(r.texto, r.totalTexto) }
        else error = r.error
    }

    Timer { interval: 1000; repeat: true; running: root.visible && root.estadiaId > 0; onTriggered: root.refrescar() }

    Rectangle {
        width: parent.width
        height: 118
        radius: 16
        color: Theme.surface2
        visible: root.listo
        Column {
            anchors.centerIn: parent
            spacing: 2
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.datos.tiempoTexto || ""; color: Theme.info
                   font.family: "Consolas"; font.pixelSize: 26; font.weight: Font.Black }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.datos.totalTexto || ""; color: Theme.accent
                   font.family: Theme.fontFamily; font.pixelSize: 40; font.weight: Font.Black }
            Text { anchors.horizontalCenter: parent.horizontalCenter; text: "total a cobrar"; color: Theme.muted
                   font.family: Theme.fontFamily; font.pixelSize: 12 }
        }
    }
    Grid {
        visible: root.listo
        columns: 2
        columnSpacing: 24
        rowSpacing: 6
        width: parent.width
        Text { text: "Vehículo"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 14 }
        Text { text: (root.datos.tipo || "") + " · espacio " + (root.datos.espacio || ""); color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 14 }
        Text { text: "Entrada"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 14 }
        Text { text: root.datos.entradaTexto || ""; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 14 }
        Text { text: "Cobro"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 14 }
        Text { text: (root.datos.horas || 0) + " h × " + (root.datos.tarifaTexto || ""); color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 14 }
    }

    Column {
        visible: root.listo
        width: parent.width
        spacing: 8
        Text { text: "Factura a nombre de"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
        TypeChips { id: factura; width: parent.width; tipos: ["Consumidor Final", "Con RNC"]; current: "Consumidor Final" }
        Column {
            width: parent.width
            spacing: 2
            visible: root.conRnc
            opacity: root.conRnc ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            AppField { id: rnc; width: parent.width; label: "RNC (9 dígitos) o cédula (11)"; placeholder: "Solo números"; onAccepted: razon.forceFocus() }
            AppField { id: razon; width: parent.width; label: "Nombre o razón social"; onAccepted: root.cobrar() }
        }
    }

    buttons: [
        AppButton { text: "Cobrar y generar recibo"; enabled: root.listo; onClicked: root.cobrar() },
        AppButton { visible: root.puedeAnular && root.listo; text: "Anular entrada"; primary: false; danger: true
                    onClicked: { root.close(); root.anularSolicitado(root.estadiaId, root.datos.placa || "") } },
        AppButton { text: "Cancelar"; primary: false; onClicked: root.close() }
    ]
}
