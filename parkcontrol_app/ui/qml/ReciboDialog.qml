import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import "."
import "components"

AppDialog {
    id: root
    property string texto: ""
    property string totalTexto: ""
    property string aviso: ""
    title: "Cobro realizado · " + totalTexto
    dialogWidth: 520

    function mostrar(t, total) {
        texto = t
        totalTexto = total
        aviso = ""
        open()
    }
    function copiar() {
        portapapeles.text = root.texto
        portapapeles.selectAll()
        portapapeles.copy()
        aviso = "Recibo copiado."
    }
    TextEdit { id: portapapeles; visible: false }

    FileDialog {
        id: guardarDlg
        fileMode: FileDialog.SaveFile
        defaultSuffix: "txt"
        nameFilters: ["Texto (*.txt)"]
        onAccepted: {
            if (operacion.guardarRecibo(root.texto, selectedFile.toString())) root.aviso = "Recibo guardado."
            else root.error = "No se pudo guardar el archivo. Elige otra carpeta."
        }
    }

    Rectangle {
        width: parent.width
        height: 260
        radius: 14
        color: Theme.surface2
        clip: true
        Flickable {
            anchors.fill: parent
            anchors.margins: 14
            contentWidth: width
            contentHeight: recibo.implicitHeight
            clip: true
            Text {
                id: recibo
                width: parent.width
                text: root.texto
                color: Theme.text
                font.family: "Consolas"
                font.pixelSize: 13
                wrapMode: Text.WrapAnywhere
            }
            ScrollBar.vertical: ScrollBar {}
        }
    }
    Text {
        visible: root.aviso !== ""
        text: root.aviso
        color: Theme.accent
        font.family: Theme.fontFamily
        font.pixelSize: 14
    }

    buttons: [
        AppButton { text: "Cerrar"; onClicked: root.close() },
        AppButton { text: "Guardar .txt"; primary: false; onClicked: guardarDlg.open() },
        AppButton { text: "Copiar"; primary: false; onClicked: root.copiar() }
    ]
}
