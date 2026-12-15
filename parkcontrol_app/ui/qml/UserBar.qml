import QtQuick
import QtQuick.Controls.Basic
import "."
import "components"

// Franja superior: a la izquierda el título de la sección y, siempre en la esquina superior derecha,
// el usuario conectado (con su menú desplegable) y el botón pequeño para mover el menú.
Item {
    id: root
    property string titulo: ""
    property string subtitulo: ""
    signal moverMenu()
    signal cambiarClave()
    signal abrirApariencia()
    implicitHeight: 60

    readonly property bool angosto: width < 640

    Column {
        x: 28
        anchors.verticalCenter: parent.verticalCenter
        Text {
            id: tituloTxt
            text: root.titulo
            color: Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: 22
            font.weight: Font.Bold
            onTextChanged: cambioTitulo.restart()
            SequentialAnimation {
                id: cambioTitulo
                ParallelAnimation {
                    NumberAnimation { target: tituloTxt; property: "opacity"; from: 0; to: 1; duration: Theme.normal }
                    NumberAnimation { target: tituloTxt; property: "x"; from: -10; to: 0; duration: Theme.normal; easing.type: Easing.OutCubic }
                }
            }
        }
        Text {
            visible: root.subtitulo !== "" && !root.angosto
            text: root.subtitulo
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 12
        }
    }

    Row {
        id: derecha
        anchors.right: parent.right
        anchors.rightMargin: 18
        anchors.verticalCenter: parent.verticalCenter
        spacing: 10

        Rectangle {
            id: chip
            height: 46
            width: fila.implicitWidth + 24
            radius: 23
            color: chipArea.containsMouse || menu.opened ? Theme.surface3 : Theme.surface2
            border.width: 1
            border.color: menu.opened ? Theme.accent : Theme.border
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            Behavior on border.color { ColorAnimation { duration: Theme.fast } }
            Row {
                id: fila
                x: 8
                anchors.verticalCenter: parent.verticalCenter
                spacing: 10
                Avatar { anchors.verticalCenter: parent.verticalCenter; tam: 32; source: session.userPhoto; iniciales: session.userInitials }
                Column {
                    visible: !root.angosto
                    anchors.verticalCenter: parent.verticalCenter
                    Text { text: session.userName; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 14; font.weight: Font.DemiBold
                           elide: Text.ElideRight; width: Math.min(implicitWidth, 150) }
                    Text { text: session.roleText; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 11 }
                }
                Text { anchors.verticalCenter: parent.verticalCenter; text: "▾"; color: Theme.muted; font.pixelSize: 14
                       rotation: menu.opened ? 180 : 0
                       Behavior on rotation { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
            }
            MouseArea {
                id: chipArea
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: menu.opened ? menu.close() : menu.open()
            }

            Popup {
                id: menu
                y: chip.height + 8
                x: chip.width - width
                width: 300
                padding: 14
                closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
                enter: Transition {
                    ParallelAnimation {
                        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 160 }
                        NumberAnimation { property: "scale"; from: 0.94; to: 1; duration: 200; easing.type: Easing.OutBack }
                    }
                }
                exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: 110 } }
                background: Rectangle { radius: 18; color: Theme.surface; border.width: 1; border.color: Theme.border }
                contentItem: Column {
                    spacing: 12
                    Row {
                        spacing: 12
                        Avatar { tam: 46; source: session.userPhoto; iniciales: session.userInitials }
                        Column {
                            anchors.verticalCenter: parent.verticalCenter
                            Text { text: session.userName; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 16; font.weight: Font.Bold
                                   elide: Text.ElideRight; width: Math.min(implicitWidth, 200) }
                            Text { text: session.roleText; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
                        }
                    }
                    Rectangle { width: parent.width; height: 1; color: Theme.border }
                    AppButton { width: parent.width; implicitHeight: 40; primary: false; text: "🔑  Cambiar contraseña"
                                onClicked: { menu.close(); root.cambiarClave() } }
                    Column {
                        width: parent.width
                        spacing: 8
                        Text { text: "Apariencia"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12; font.weight: Font.Medium }
                        Row {
                            spacing: 8
                            Repeater {
                                model: ["Oscuro", "Claro"]
                                delegate: Rectangle {
                                    id: opcionModo
                                    required property string modelData
                                    readonly property bool activo: (modelData === "Oscuro") === Theme.dark
                                    width: 130; height: 34; radius: 17
                                    color: activo ? Theme.accent : Theme.surface2
                                    border.width: 1
                                    border.color: activo ? Theme.accent : Theme.border
                                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                                    Text { anchors.centerIn: parent; text: (opcionModo.modelData === "Oscuro" ? "🌙  " : "☀  ") + opcionModo.modelData
                                           color: opcionModo.activo ? Theme.accentText : Theme.text; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.DemiBold }
                                    MouseArea {
                                        anchors.fill: parent
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: { Theme.dark = opcionModo.modelData === "Oscuro"; prefs.guardar("oscuro", Theme.dark) }
                                    }
                                }
                            }
                        }
                        Flow {
                            width: parent.width
                            spacing: 8
                            Repeater {
                                model: Object.keys(Theme.paletas)
                                delegate: Rectangle {
                                    id: punto
                                    required property string modelData
                                    readonly property bool elegida: Theme.paleta === modelData
                                    width: 28; height: 28; radius: 14
                                    color: Theme.paletas[modelData].accent
                                    border.width: elegida ? 3 : 1
                                    border.color: elegida ? Theme.text : Theme.border
                                    scale: puntoArea.containsMouse ? 1.15 : 1
                                    Behavior on scale { NumberAnimation { duration: Theme.fast } }
                                    ToolTip.visible: puntoArea.containsMouse
                                    ToolTip.text: Theme.paletas[modelData].nombre
                                    MouseArea {
                                        id: puntoArea
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: { Theme.paleta = punto.modelData; prefs.guardar("paleta", punto.modelData) }
                                    }
                                }
                            }
                        }
                        AppButton { width: parent.width; implicitHeight: 38; primary: false; text: "🎨  Más opciones de apariencia…"
                                    onClicked: { menu.close(); root.abrirApariencia() } }
                    }
                    Rectangle { width: parent.width; height: 1; color: Theme.border }
                    AppButton { width: parent.width; implicitHeight: 40; primary: false; danger: true; text: "⏻  Cerrar sesión"
                                onClicked: { menu.close(); session.logout() } }
                }
            }
        }

        AppButton {
            anchors.verticalCenter: parent.verticalCenter
            width: 36; implicitHeight: 36; implicitWidth: 36
            primary: false
            text: "⇄"
            ToolTip.visible: hovered
            ToolTip.text: "Mover el menú (izquierda, arriba o abajo)"
            onClicked: root.moverMenu()
        }
    }
}
