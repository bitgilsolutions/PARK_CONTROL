import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import QtCore
import "."
import "components"

// Usuarios, tarifas, capacidad y respaldo. Solo administradores.
ScrollView {
    id: root
    contentWidth: availableWidth
    clip: true
    property var lista: []
    property string avisoTarifas: ""
    property bool malaTarifa: false
    property string avisoCap: ""
    property bool malaCap: false
    property string avisoRespaldo: ""
    property bool malRespaldo: false
    property string avisoUsuarios: ""
    property var cfg: admin.correoConfig()
    property string avisoCorreo: ""
    property bool malCorreo: false
    property var tarifasIni: admin.tarifas()
    property var tarifasVals: ({})

    function recargar() { lista = admin.usuarios() }
    Component.onCompleted: {
        recargar()
        capacidad.text = admin.capacidad()
    }
    Connections {
        target: admin
        function onDatosCambiados() { root.recargar() }
    }

    UsuarioDialog { id: dlgUsuario }
    FileDialog {
        id: respaldoDlg
        fileMode: FileDialog.SaveFile
        defaultSuffix: "db"
        nameFilters: ["Base de datos (*.db)"]
        currentFolder: StandardPaths.writableLocation(StandardPaths.DocumentsLocation)
        onAccepted: {
            const msg = admin.respaldar(selectedFile.toString())
            root.malRespaldo = msg !== ""
            root.avisoRespaldo = msg === "" ? "Copia de seguridad creada." : msg
        }
    }

    Column {
        x: 24
        width: root.availableWidth - 48
        topPadding: 20
        bottomPadding: 30
        spacing: 22

        // ----- usuarios -----
        Rectangle {
            width: parent.width
            height: colUsuarios.implicitHeight + 48
            radius: 18
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            Column {
                id: colUsuarios
                x: 24; y: 24
                width: parent.width - 48
                spacing: 10
                Row {
                    spacing: 16
                    Text { text: "Usuarios"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 19; font.weight: Font.Bold
                           anchors.verticalCenter: parent.verticalCenter }
                    AppButton { text: "+ Nuevo usuario"; implicitHeight: 38; onClicked: dlgUsuario.crear() }
                }
                Text { visible: root.avisoUsuarios !== ""; text: root.avisoUsuarios; color: Theme.bad; font.family: Theme.fontFamily; font.pixelSize: 13 }
                Repeater {
                    model: root.lista
                    delegate: Rectangle {
                        id: u
                        required property var modelData
                        width: colUsuarios.width
                        height: 56
                        radius: 12
                        color: Theme.surface2
                        opacity: modelData.activo ? 1 : 0.55
                        Row {
                            anchors.verticalCenter: parent.verticalCenter
                            x: 16
                            spacing: 18
                            Text { width: 140; text: u.modelData.usuario + (u.modelData.propio ? " (tú)" : ""); color: Theme.text
                                   font.family: Theme.fontFamily; font.pixelSize: 15; font.weight: Font.DemiBold }
                            Text { width: 170; text: u.modelData.nombre; color: Theme.muted; elide: Text.ElideRight; font.family: Theme.fontFamily; font.pixelSize: 14 }
                            Text { width: 120; text: u.modelData.rolTexto; color: Theme.info; font.family: Theme.fontFamily; font.pixelSize: 14 }
                            Text { text: u.modelData.activo ? "Activo" : "Desactivado"; color: u.modelData.activo ? Theme.accent : Theme.warn
                                   font.family: Theme.fontFamily; font.pixelSize: 13 }
                        }
                        Row {
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.right: parent.right
                            anchors.rightMargin: 12
                            spacing: 8
                            AppButton { text: "Rol"; primary: false; implicitHeight: 34; implicitWidth: 70; enabled: !u.modelData.propio; onClicked: dlgUsuario.cambiarRol(u.modelData) }
                            AppButton { text: "Correo"; primary: false; implicitHeight: 34; implicitWidth: 80; onClicked: dlgUsuario.correoPara(u.modelData) }
                            AppButton { text: "Clave"; primary: false; implicitHeight: 34; implicitWidth: 80; onClicked: dlgUsuario.clavePara(u.modelData) }
                            AppButton {
                                text: u.modelData.activo ? "Desactivar" : "Activar"
                                primary: false
                                danger: u.modelData.activo
                                implicitHeight: 34
                                implicitWidth: 110
                                enabled: !(u.modelData.propio && u.modelData.activo)
                                onClicked: root.avisoUsuarios = admin.activar(u.modelData.id, !u.modelData.activo)
                            }
                        }
                    }
                }
            }
        }

        // ----- tarifas -----
        Rectangle {
            width: parent.width
            height: colTarifas.implicitHeight + 48
            radius: 18
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            Column {
                id: colTarifas
                x: 24; y: 24
                width: parent.width - 48
                spacing: 10
                Text { text: "Tarifas por hora (RD$)"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 19; font.weight: Font.Bold }
                Flow {
                    width: parent.width
                    spacing: 14
                    Repeater {
                        model: admin.tipos()
                        delegate: AppField {
                            required property string modelData
                            width: 190
                            label: modelData
                            text: String(root.tarifasIni[modelData])
                            onTextChanged: root.tarifasVals[modelData] = text
                            Component.onCompleted: root.tarifasVals[modelData] = text
                        }
                    }
                }
                Row {
                    spacing: 14
                    AppButton {
                        text: "Guardar tarifas"
                        onClicked: {
                            const msg = admin.guardarTarifas(root.tarifasVals)
                            root.malaTarifa = msg !== ""
                            root.avisoTarifas = msg === "" ? "Tarifas guardadas." : msg
                        }
                    }
                    Text { anchors.verticalCenter: parent.verticalCenter; text: root.avisoTarifas; color: root.malaTarifa ? Theme.bad : Theme.accent
                           font.family: Theme.fontFamily; font.pixelSize: 14 }
                }
            }
        }

        // ----- correo para recuperar claves -----
        Rectangle {
            width: parent.width
            height: colCorreo.implicitHeight + 48
            radius: 18
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            Column {
                id: colCorreo
                x: 24; y: 24
                width: parent.width - 48
                spacing: 10
                Text { text: "Correo para recuperar claves"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 19; font.weight: Font.Bold }
                Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13
                       text: "Datos de la cuenta que envía los códigos (por ejemplo Gmail: smtp.gmail.com, puerto 587, STARTTLS, y una contraseña de aplicación). La clave del correo se guarda solo en este equipo." }
                Flow {
                    width: parent.width
                    spacing: 14
                    AppField { id: smtpHost; width: 260; label: "Servidor SMTP"; text: root.cfg.host || ""; placeholder: "smtp.gmail.com" }
                    AppField { id: smtpPuerto; width: 110; label: "Puerto"; text: root.cfg.puerto || "587" }
                    AppField { id: smtpUsuario; width: 260; label: "Usuario del correo"; text: root.cfg.usuario || ""; placeholder: "tucuenta@gmail.com" }
                    AppField { id: smtpClave; width: 260; label: root.cfg.tieneClave ? "Clave (vacío = conservar)" : "Clave del correo"; revealable: true }
                    AppField { id: smtpRemitente; width: 260; label: "Remitente"; text: root.cfg.remitente || ""; placeholder: "ParkControl <tucuenta@gmail.com>" }
                    Column {
                        width: 200
                        spacing: 6
                        Text { text: "Seguridad"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
                        TypeCombo { id: smtpSeg; width: parent.width; tipos: ["STARTTLS", "SSL", "Ninguna"]; current: ({ "starttls": "STARTTLS", "ssl": "SSL", "ninguna": "Ninguna" })[root.cfg.seguridad || "starttls"] }
                    }
                }
                Row {
                    spacing: 12
                    AppButton {
                        text: "Guardar correo"
                        onClicked: {
                            const seg = ({ "STARTTLS": "starttls", "SSL": "ssl", "Ninguna": "ninguna" })[smtpSeg.current]
                            const msg = admin.guardarCorreoConfig({ host: smtpHost.text, puerto: smtpPuerto.text, usuario: smtpUsuario.text,
                                                                     clave: smtpClave.text, seguridad: seg, remitente: smtpRemitente.text })
                            root.malCorreo = msg !== ""
                            root.avisoCorreo = msg === "" ? "Correo guardado." : msg
                            if (msg === "") { smtpClave.text = ""; root.cfg = admin.correoConfig() }
                        }
                    }
                    AppField { id: pruebaDestino; width: 240; label: "Enviar prueba a"; placeholder: "tu@correo.com" }
                    AppButton {
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 4
                        text: "Enviar prueba"
                        primary: false
                        onClicked: {
                            const msg = admin.probarCorreo(pruebaDestino.text)
                            root.malCorreo = msg !== ""
                            root.avisoCorreo = msg === "" ? "Correo de prueba enviado. Revisa la bandeja (y el spam)." : msg
                        }
                    }
                }
                Text { visible: root.avisoCorreo !== ""; width: parent.width; wrapMode: Text.WordWrap; text: root.avisoCorreo
                       color: root.malCorreo ? Theme.bad : Theme.accent; font.family: Theme.fontFamily; font.pixelSize: 14 }
            }
        }

        // ----- capacidad -----
        Rectangle {
            width: parent.width
            height: colCap.implicitHeight + 48
            radius: 18
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            Column {
                id: colCap
                x: 24; y: 24
                width: parent.width - 48
                spacing: 10
                Text { text: "Capacidad del parqueo"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 19; font.weight: Font.Bold }
                Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13
                       text: "Cantidad de espacios. Si la reduces, se ocultan los últimos; el historial se conserva. No se puede reducir por debajo de un espacio ocupado." }
                Row {
                    spacing: 14
                    AppField { id: capacidad; width: 160; label: "Espacios"; onAccepted: guardarCap.clicked() }
                    AppButton {
                        id: guardarCap
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 4
                        text: "Guardar capacidad"
                        onClicked: {
                            const msg = admin.guardarCapacidad(capacidad.text)
                            root.malaCap = msg !== ""
                            root.avisoCap = msg === "" ? "Capacidad actualizada." : msg
                            if (msg === "") capacidad.text = admin.capacidad()
                        }
                    }
                }
                Text { visible: root.avisoCap !== ""; width: parent.width; wrapMode: Text.WordWrap; text: root.avisoCap
                       color: root.malaCap ? Theme.bad : Theme.accent; font.family: Theme.fontFamily; font.pixelSize: 14 }
            }
        }

        // ----- respaldo -----
        Rectangle {
            width: parent.width
            height: colResp.implicitHeight + 48
            radius: 18
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            Column {
                id: colResp
                x: 24; y: 24
                width: parent.width - 48
                spacing: 10
                Text { text: "Copia de seguridad"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 19; font.weight: Font.Bold }
                Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13
                       text: "Guarda una copia completa de la base de datos. Hazlo con regularidad y guárdala fuera de esta computadora." }
                Row {
                    spacing: 14
                    AppButton { text: "Crear copia de seguridad"; onClicked: respaldoDlg.open() }
                    Text { anchors.verticalCenter: parent.verticalCenter; text: root.avisoRespaldo; color: root.malRespaldo ? Theme.bad : Theme.accent
                           font.family: Theme.fontFamily; font.pixelSize: 14 }
                }
            }
        }
    }
}
