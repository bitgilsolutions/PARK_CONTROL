import QtQuick
import "."
import "components"

// Solo administradores. Corrige los datos de un registro (la hora de entrada no se toca).
AppDialog {
    id: root
    property int estadiaId: 0
    title: "Editar registro"

    function abrir(fila) {
        estadiaId = fila.id
        placa.text = fila.placa
        tipo.current = fila.tipo
        nombre.text = fila.nombre
        cedula.text = fila.cedula
        telefono.text = fila.telefono
        open()
    }
    function guardar() {
        var msg = operacion.editar(estadiaId, { placa: placa.text, tipo: tipo.current, nombre: nombre.text,
                                                cedula: cedula.text, telefono: telefono.text })
        if (msg === "") close()
        else error = msg
    }
    onOpened: placa.forceFocus()

    AppField { id: placa; width: parent.width; label: "Placa"; onAccepted: nombre.forceFocus() }
    TypeChips { id: tipo; width: parent.width; tipos: operacion.tipos }
    AppField { id: nombre; width: parent.width; label: "Nombre del dueño"; onAccepted: cedula.forceFocus() }
    AppField { id: cedula; width: parent.width; label: "Cédula"; onAccepted: telefono.forceFocus() }
    AppField { id: telefono; width: parent.width; label: "Teléfono"; onAccepted: root.guardar() }

    buttons: [
        AppButton { text: "Guardar cambios"; onClicked: root.guardar() },
        AppButton { text: "Cancelar"; primary: false; onClicked: root.close() }
    ]
}
