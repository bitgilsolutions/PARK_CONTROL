import QtQuick
import QtQuick.Controls.Basic
import "."
import "components"

// Elegir modo, paleta de colores, fuente y posición del menú. Los cambios se ven al instante y se guardan solos.
AppDialog {
    id: root
    title: "Apariencia"
    dialogWidth: 540
    property bool cargando: false
    property string dockActual: "izquierda"
    signal menuElegido(string dock)
    readonly property var nombresDock: ({ "Izquierda": "izquierda", "Arriba": "arriba", "Abajo": "abajo" })

    function abrir() {
        cargando = true
        modo.current = Theme.dark ? "Oscuro" : "Claro"
        fuente.current = Theme.fuente
        menu.current = dockActual === "arriba" ? "Arriba" : (dockActual === "abajo" ? "Abajo" : "Izquierda")
        cargando = false
        open()
    }
    function guardar(clave, valor) {
        const msg = prefs.guardar(clave, valor)
        if (msg !== "") error = msg
    }

    Column {
        width: parent.width
        spacing: 6
        Text { text: "Modo"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
        TypeChips { id: modo; width: parent.width; tipos: ["Oscuro", "Claro"]; current: "Oscuro" }
    }
    Column {
        width: parent.width
        spacing: 8
        Text { text: "Paleta de colores"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
        Flow {
            width: parent.width
            spacing: 10
            Repeater {
                model: Object.keys(Theme.paletas)
                delegate: Rectangle {
                    id: muestra
                    required property string modelData
                    readonly property var pal: Theme.paletas[modelData]
                    readonly property bool elegida: Theme.paleta === modelData
                    width: 78; height: 74
                    radius: 14
                    color: pal.s
                    border.width: elegida ? 3 : 1
                    border.color: elegida ? pal.accent : pal.b
                    scale: swArea.containsMouse ? 1.05 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.fast } }
                    Behavior on border.color { ColorAnimation { duration: Theme.fast } }
                    Row {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 10
                        spacing: 4
                        Rectangle { width: 22; height: 22; radius: 11; color: muestra.pal.accent }
                        Rectangle { width: 14; height: 22; radius: 7; color: muestra.pal.s3 }
                        Rectangle { width: 14; height: 22; radius: 7; color: muestra.pal.info }
                    }
                    Text {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 42
                        width: parent.width - 8
                        horizontalAlignment: Text.AlignHCenter
                        text: muestra.pal.nombre
                        color: muestra.pal.text
                        elide: Text.ElideRight
                        font.family: Theme.fontFamily
                        font.pixelSize: 11
                    }
                    MouseArea {
                        id: swArea
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: { Theme.paleta = muestra.modelData; root.guardar("paleta", muestra.modelData) }
                    }
                }
            }
        }
    }
    Column {
        width: parent.width
        spacing: 6
        Text { text: "Fuente"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
        TypeCombo { id: fuente; width: parent.width; tipos: Theme.fuentes; current: "Segoe UI" }
        Text {
            text: "Aa Bb 123 · Placa A123456 · RD$ 1,250"
            color: Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: 16
        }
    }
    Column {
        width: parent.width
        spacing: 6
        Text { text: "Posición del menú"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
        TypeChips { id: menu; width: parent.width; tipos: ["Izquierda", "Arriba", "Abajo"]; current: "Izquierda" }
    }

    Connections {
        target: modo
        function onCurrentChanged() {
            if (root.cargando) return
            Theme.dark = modo.current === "Oscuro"
            root.guardar("oscuro", Theme.dark)
        }
    }
    Connections {
        target: fuente
        function onCurrentChanged() {
            if (root.cargando) return
            Theme.fuente = fuente.current
            root.guardar("fuente", fuente.current)
        }
    }
    Connections {
        target: menu
        function onCurrentChanged() {
            if (root.cargando) return
            const d = root.nombresDock[menu.current]
            root.guardar("menu", d)
            root.menuElegido(d)
        }
    }

    buttons: [
        AppButton { text: "Listo"; onClicked: root.close() },
        AppButton {
            text: "Restablecer"
            primary: false
            onClicked: {
                prefs.restablecer()
                const p = prefs.cargar()
                Theme.aplicar(p)
                root.cargando = true
                modo.current = "Oscuro"; fuente.current = "Segoe UI"; menu.current = "Izquierda"
                root.cargando = false
                root.menuElegido("izquierda")
            }
        }
    ]
}
