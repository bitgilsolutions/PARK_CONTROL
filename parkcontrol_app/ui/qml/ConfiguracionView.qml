import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import QtCore
import "."
import "components"

// Configuración personal: la ve todo el mundo. Foto de perfil, apariencia y contraseña.
ScrollView {
    id: root
    contentWidth: availableWidth
    clip: true
    property string avisoFoto: ""
    property bool malaFoto: false

    CambiarClaveDialog { id: clave }
    FileDialog {
        id: fotoDlg
        fileMode: FileDialog.OpenFile
        nameFilters: ["Imágenes (*.png *.jpg *.jpeg *.bmp *.gif *.webp)"]
        currentFolder: StandardPaths.writableLocation(StandardPaths.PicturesLocation)
        onAccepted: {
            const msg = session.elegirFoto(selectedFile.toString())
            root.malaFoto = msg !== ""
            root.avisoFoto = msg === "" ? "Foto actualizada." : msg
        }
    }

    Column {
        x: 24
        width: root.availableWidth - 48
        topPadding: 20
        bottomPadding: 30
        spacing: 22

        Seccion {
            abierto: true
            titulo: "Foto de perfil"; icono: "🖼"; detalle: "Se ve en la barra superior"
            Row {
                spacing: 24
                Avatar { tam: 96; source: session.userPhoto; iniciales: session.userInitials }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 8
                    Text { text: session.userName + " · " + session.roleText; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 16; font.weight: Font.DemiBold }
                    Row {
                        spacing: 10
                        AppButton { text: "Subir foto…"; implicitHeight: 38; onClicked: fotoDlg.open() }
                        AppButton { text: "Quitar foto"; primary: false; danger: true; implicitHeight: 38; enabled: session.userPhoto !== ""
                                    onClicked: { const m = session.quitarFoto(); root.malaFoto = m !== ""; root.avisoFoto = m === "" ? "Foto quitada." : m } }
                    }
                    Text { text: "PNG, JPG, BMP, GIF o WEBP de hasta 3 MB."; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
                }
            }
            Text { visible: root.avisoFoto !== ""; width: parent.width; wrapMode: Text.WordWrap; text: root.avisoFoto
                   color: root.malaFoto ? Theme.bad : Theme.accent; font.family: Theme.fontFamily; font.pixelSize: 14 }
        }

        Seccion {
            abierto: true
            titulo: "Apariencia"; icono: "🎨"; detalle: "Modo, paleta, fuente y posición del menú"
            AparienciaPanel { id: ap; width: parent.width }
            Row {
                spacing: 10
                AppButton { text: "Restablecer apariencia"; primary: false; implicitHeight: 38; onClicked: ap.restablecer() }
            }
        }

        Seccion {
            titulo: "Seguridad"; icono: "🔑"; detalle: "Cambia tu contraseña"
            Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13
                   text: "Te pedimos la contraseña actual y aplicamos las mismas reglas de seguridad que al crear la cuenta." }
            AppButton { text: "Cambiar contraseña"; implicitHeight: 40; onClicked: clave.abrir() }
        }
    }
}
