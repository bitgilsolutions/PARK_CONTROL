import QtQuick
import "."
import "components"

// Apariencia al alcance desde la barra superior: el mismo panel que hay en Configuración.
AppDialog {
    id: root
    title: "Apariencia"
    dialogWidth: 540

    function abrir() { panel.cargar(); open() }

    AparienciaPanel { id: panel; width: parent.width }

    buttons: [
        AppButton { text: "Listo"; onClicked: root.close() },
        AppButton { text: "Restablecer"; primary: false; onClicked: panel.restablecer() }
    ]
}
