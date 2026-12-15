import QtQuick
import "."
import "components"

// Anula una entrada registrada por error. El motivo es obligatorio y queda en el historial.
AppDialog {
    id: root
    property int estadiaId: 0
    property string placa: ""
    title: "Anular entrada" + (placa !== "" ? " · " + placa : "")
    dialogWidth: 460

    function abrir(id, placaTexto) {
        estadiaId = id
        placa = placaTexto || ""
        motivo.text = ""
        open()
    }
    function guardar() {
        var msg = operacion.anular(estadiaId, motivo.text)
        if (msg === "") close()
        else error = msg
    }
    onOpened: motivo.forceFocus()

    Text {
        width: parent.width
        wrapMode: Text.WordWrap
        text: "Úsalo cuando la entrada se registró por error. El espacio queda libre, no se cobra nada y el motivo queda guardado en el registro."
        color: Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 14
    }
    AppField { id: motivo; width: parent.width; label: "Motivo de la anulación"; placeholder: "Ej.: placa mal digitada"; onAccepted: root.guardar() }

    buttons: [
        AppButton { text: "Anular entrada"; danger: true; onClicked: root.guardar() },
        AppButton { text: "Volver"; primary: false; onClicked: root.close() }
    ]
}
