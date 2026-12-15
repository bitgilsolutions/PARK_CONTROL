import QtQuick
import "."
import "components"

// Entrada rápida (placa + tipo; la hora se pone sola) con opción de agregar los datos del dueño.
AppDialog {
    id: root
    property int espacio: 0
    property bool completo: false
    readonly property bool esMotor: espacio > 1000
    title: espacio > 0 ? "Nueva entrada · espacio " + (esMotor ? "M" + (espacio - 1000) : espacio) : "Nueva entrada"

    function abrir(numero) {
        espacio = numero || 0
        placa.text = ""
        nombre.text = ""
        cedula.text = ""
        telefono.text = ""
        tipo.current = (numero || 0) > 1000 ? "Motocicleta" : "Carro"
        completo = false
        open()
    }
    function guardar() {
        var msg
        if (completo) {
            msg = operacion.entradaCompleta({ placa: placa.text, tipo: tipo.current, nombre: nombre.text,
                                              cedula: cedula.text, telefono: telefono.text, espacio: root.espacio })
        } else {
            msg = operacion.entradaRapida(placa.text, tipo.current, root.espacio)
        }
        if (msg === "") close()
        else error = msg
    }
    onOpened: placa.forceFocus()

    AppField { id: placa; width: parent.width; label: "Placa"; placeholder: "A123456"; onAccepted: root.guardar() }
    Column {
        width: parent.width
        spacing: 6
        Text { text: "Tipo de vehículo"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
        TypeCombo { id: tipo; width: parent.width; tipos: operacion.tipos; current: "Carro" }
    }
    Text {
        readonly property real t: operacion.tarifaDe(tipo.current)
        text: "Tarifa: RD$" + (t % 1 === 0 ? t.toFixed(0) : t.toFixed(2)) + " por hora · la hora de entrada se registra sola"
        color: Theme.muted
        width: parent.width
        wrapMode: Text.WordWrap
        font.family: Theme.fontFamily
        font.pixelSize: 13
    }
    AppButton {
        width: parent.width
        implicitHeight: 40
        primary: false
        text: root.completo ? "Quitar datos del dueño" : "+ Agregar datos del dueño (opcional)"
        onClicked: root.completo = !root.completo
    }
    Column {
        width: parent.width
        spacing: 4
        visible: root.completo
        AppField { id: nombre; width: parent.width; label: "Nombre del dueño"; onAccepted: cedula.forceFocus() }
        AppField { id: cedula; width: parent.width; label: "Cédula"; placeholder: "001-1234567-8"; onAccepted: telefono.forceFocus() }
        AppField { id: telefono; width: parent.width; label: "Teléfono"; placeholder: "809-555-1234"; onAccepted: root.guardar() }
    }

    buttons: [
        AppButton { text: "Registrar entrada"; onClicked: root.guardar() },
        AppButton { text: "Cancelar"; primary: false; onClicked: root.close() }
    ]
}
