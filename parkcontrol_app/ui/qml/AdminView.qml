import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import QtCore
import "."
import "components"

// Administración (solo administradores): cada área en un menú desplegable propio.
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
    property var emp: admin.empresa()
    property string avisoEmpresa: ""
    property bool malEmpresa: false
    property string avisoCapM: ""
    property bool malaCapM: false
    property string avisoFe: ""
    property bool malFe: false

    function recargar() { lista = admin.usuarios() }
    Component.onCompleted: {
        recargar()
        capacidad.text = admin.capacidad()
        capacidadM.text = admin.capacidadMotores()
    }
    Connections {
        target: admin
        function onDatosCambiados() { root.recargar() }
    }

    UsuarioDialog { id: dlgUsuario }
    FileDialog {
        id: logoDlg
        fileMode: FileDialog.OpenFile
        nameFilters: ["Imágenes (*.png *.jpg *.jpeg *.bmp *.gif *.webp)"]
        currentFolder: StandardPaths.writableLocation(StandardPaths.PicturesLocation)
        onAccepted: {
            const msg = admin.elegirLogo(selectedFile.toString())
            root.malEmpresa = msg !== ""
            root.avisoEmpresa = msg === "" ? "Logo actualizado." : msg
            root.emp = admin.empresa()
        }
    }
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
        Seccion {
            titulo: "Usuarios"; icono: "👤"; detalle: "Crear, modificar y ver qué áreas abre cada rol"
            id: sec_colUsuarios
        Row {
            spacing: 16
            AppButton { text: "+ Nuevo usuario"; implicitHeight: 38; onClicked: dlgUsuario.crear() }
        }
        Text { visible: root.avisoUsuarios !== ""; text: root.avisoUsuarios; color: Theme.bad; font.family: Theme.fontFamily; font.pixelSize: 13 }
        Repeater {
            model: root.lista
            delegate: Rectangle {
                id: u
                required property var modelData
                width: sec_colUsuarios.width - 48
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
        Text { text: "Áreas que abre cada rol"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium; topPadding: 8 }
        Repeater {
            model: admin.areasPorRol()
            delegate: Rectangle {
                id: rolFila
                required property var modelData
                width: sec_colUsuarios.width - 48
                height: Math.max(48, chips.implicitHeight + 20)
                radius: 12
                color: Theme.surface2
                Text { x: 16; anchors.verticalCenter: parent.verticalCenter; width: 110; text: rolFila.modelData.rolTexto; color: Theme.info
                       font.family: Theme.fontFamily; font.pixelSize: 14; font.weight: Font.DemiBold }
                Flow {
                    id: chips
                    x: 140
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width - 156
                    spacing: 6
                    Repeater {
                        model: rolFila.modelData.areas
                        delegate: Rectangle {
                            id: chipArea
                            required property string modelData
                            height: 26; radius: 13
                            width: tt.implicitWidth + 20
                            color: Theme.surface3
                            Text { id: tt; anchors.centerIn: parent; text: chipArea.modelData; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 12 }
                        }
                    }
                }
            }
        }
        Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12
               text: "Para limitar lo que ve una persona, asígnale el rol que corresponda con el botón Rol. Los permisos de cada rol son fijos." }
        }

        // ----- tarifas -----
        Seccion {
            titulo: "Tarifas"; icono: "💲"; detalle: "Precio por hora de cada tipo de vehículo"
            id: sec_colTarifas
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

        // ----- correo para recuperar claves -----
        Seccion {
            titulo: "Correo de validación de contraseña"; icono: "✉"; detalle: "Cuenta que envía los códigos para recuperar claves"
            id: sec_colCorreo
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

        // ----- capacidad -----
        Seccion {
            titulo: "Capacidad de parqueos"; icono: "🅿"; detalle: "Espacios para vehículos y para motores"
            id: sec_colCap
        Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13
               text: "Espacios para vehículos (los motores se configuran abajo). Si la reduces, se ocultan los últimos; el historial se conserva. No se puede reducir por debajo de un espacio ocupado." }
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
        Row {
            spacing: 14
            AppField { id: capacidadM; width: 160; label: "Espacios de motores"; onAccepted: guardarCapM.clicked() }
            AppButton {
                id: guardarCapM
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 4
                text: "Guardar motores"
                onClicked: {
                    const msg = admin.guardarCapacidadMotores(capacidadM.text)
                    root.malaCapM = msg !== ""
                    root.avisoCapM = msg === "" ? "Espacios de motores actualizados." : msg
                    if (msg === "") capacidadM.text = admin.capacidadMotores()
                }
            }
        }
        Text { visible: root.avisoCapM !== ""; width: parent.width; wrapMode: Text.WordWrap; text: root.avisoCapM
               color: root.malaCapM ? Theme.bad : Theme.accent; font.family: Theme.fontFamily; font.pixelSize: 14 }
        Text { visible: root.avisoCap !== ""; width: parent.width; wrapMode: Text.WordWrap; text: root.avisoCap
               color: root.malaCap ? Theme.bad : Theme.accent; font.family: Theme.fontFamily; font.pixelSize: 14 }
        }

        // ----- respaldo -----
        Seccion {
            titulo: "Copia de seguridad"; icono: "💾"; detalle: "Respaldo completo de la base de datos"
            id: sec_colResp
        Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13
               text: "Guarda una copia completa de la base de datos. Hazlo con regularidad y guárdala fuera de esta computadora." }
        Row {
            spacing: 14
            AppButton { text: "Crear copia de seguridad"; onClicked: respaldoDlg.open() }
            Text { anchors.verticalCenter: parent.verticalCenter; text: root.avisoRespaldo; color: root.malRespaldo ? Theme.bad : Theme.accent
                   font.family: Theme.fontFamily; font.pixelSize: 14 }
        }
        }

        // ----- facturación -----
        Seccion {
            titulo: "Factura, RNC y facturación electrónica"; icono: "🧾"; detalle: "Datos fiscales y espacio para la facturación futura"
            Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13
                   text: "Al cobrar, el cajero elige facturar a Consumidor Final o con RNC (pide el número y la razón social). Estos datos salen en el encabezado del recibo." }
            Flow {
                width: parent.width
                spacing: 14
                AppField { id: empRnc; width: 240; label: "RNC de la empresa"; text: root.emp.rnc || ""; placeholder: "9 dígitos" }
                AppField { id: empDir; width: 380; label: "Dirección"; text: root.emp.direccion || "" }
                AppField { id: empTel; width: 220; label: "Teléfono"; text: root.emp.telefono || "" }
            }
            Column {
                width: parent.width
                spacing: 6
                Text { text: "Modo de facturación (reservado para el futuro)"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
                TypeChips {
                    id: feModo
                    width: parent.width
                    tipos: ["Sin comprobante fiscal", "NCF", "e-CF (electrónica)"]
                    current: ({ "ninguno": "Sin comprobante fiscal", "ncf": "NCF", "ecf": "e-CF (electrónica)" })[root.emp.fe_modo || "ninguno"]
                }
                Text { width: parent.width; wrapMode: Text.WordWrap; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12
                       text: "Hoy el sistema emite recibos sin numeración fiscal. Dejar elegido NCF o e-CF solo prepara el espacio para conectarlo más adelante." }
            }
            Row {
                spacing: 14
                AppButton {
                    text: "Guardar datos fiscales"
                    onClicked: {
                        const modo = ({ "Sin comprobante fiscal": "ninguno", "NCF": "ncf", "e-CF (electrónica)": "ecf" })[feModo.current]
                        const msg = admin.guardarEmpresa({ rnc: empRnc.text, direccion: empDir.text, telefono: empTel.text, fe_modo: modo })
                        root.malFe = msg !== ""
                        root.avisoFe = msg === "" ? "Datos fiscales guardados." : msg
                        if (msg === "") root.emp = admin.empresa()
                    }
                }
                Text { anchors.verticalCenter: parent.verticalCenter; text: root.avisoFe; color: root.malFe ? Theme.bad : Theme.accent
                       font.family: Theme.fontFamily; font.pixelSize: 14 }
            }
        }

        // ----- logo y nombre del comprador -----
        Seccion {
            abierto: true
            titulo: "Logo y nombre del comprador"; icono: "🏢"; detalle: "Aparecen junto al nombre del sistema en el menú"
            Row {
                spacing: 24
                Rectangle {
                    width: 120; height: 120; radius: 24
                    color: Theme.surface2
                    border.width: 1; border.color: Theme.border
                    BrandMark { anchors.centerIn: parent; tam: 88; conTexto: false }
                }
                Column {
                    spacing: 10
                    anchors.verticalCenter: parent.verticalCenter
                    AppField { id: empNombre; width: 380; label: "Nombre del comprador / empresa"; text: root.emp.nombre || ""; placeholder: "Ej.: Parqueo Central"
                               onAccepted: guardarNombre.clicked() }
                    Row {
                        spacing: 10
                        AppButton { text: "Elegir logo…"; primary: false; implicitHeight: 38; onClicked: logoDlg.open() }
                        AppButton { text: "Quitar logo"; primary: false; danger: true; implicitHeight: 38; enabled: (root.emp.logo || "") !== ""
                                    onClicked: { const m = admin.quitarLogo(); root.malEmpresa = m !== ""; root.avisoEmpresa = m === "" ? "Logo quitado." : m; root.emp = admin.empresa() } }
                        AppButton {
                            id: guardarNombre
                            text: "Guardar nombre"
                            implicitHeight: 38
                            onClicked: {
                                const msg = admin.guardarEmpresa({ nombre: empNombre.text })
                                root.malEmpresa = msg !== ""
                                root.avisoEmpresa = msg === "" ? "Nombre guardado." : msg
                                root.emp = admin.empresa()
                            }
                        }
                    }
                }
            }
            Text { visible: root.avisoEmpresa !== ""; width: parent.width; wrapMode: Text.WordWrap; text: root.avisoEmpresa
                   color: root.malEmpresa ? Theme.bad : Theme.accent; font.family: Theme.fontFamily; font.pixelSize: 14 }
        }
    }
}
