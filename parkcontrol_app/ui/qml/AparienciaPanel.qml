import QtQuick
import "."
import "components"

// Modo, paleta, fuente y posición del menú. Los cambios se ven al instante y se guardan solos.
// Lo usan el diálogo de Apariencia y la pestaña Configuración.
Column {
    id: root
    spacing: 16
    property bool cargando: false
    property string error: ""
    readonly property var nombresDock: ({ "Izquierda": "izquierda", "Arriba": "arriba", "Abajo": "abajo" })
    readonly property var textoDock: ({ "izquierda": "Izquierda", "arriba": "Arriba", "abajo": "Abajo" })

    function cargar() {
        cargando = true
        error = ""
        modo.current = Theme.dark ? "Oscuro" : "Claro"
        fuente.current = Theme.fuente
        menu.current = textoDock[prefs.cargar().menu] || "Izquierda"
        cargando = false
    }
    function restablecer() {
        prefs.restablecer()
        Theme.aplicar(prefs.cargar())
        cargar()
    }
    function guardar(clave, valor) {
        const msg = prefs.guardar(clave, valor)
        error = msg
    }
    Component.onCompleted: cargar()
    Connections {
        target: prefs
        function onMenuCambiado(d) {
            root.cargando = true
            menu.current = root.textoDock[d] || "Izquierda"
            root.cargando = false
        }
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
        Text { text: "Aa Bb 123 · Placa A123456 · RD$ 1,250"; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 16 }
    }
    Column {
        width: parent.width
        spacing: 6
        Text { text: "Posición del menú"; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
        TypeChips { id: menu; width: parent.width; tipos: ["Izquierda", "Arriba", "Abajo"]; current: "Izquierda" }
    }
    Text { visible: root.error !== ""; width: parent.width; wrapMode: Text.WordWrap; text: root.error; color: Theme.bad
           font.family: Theme.fontFamily; font.pixelSize: 14 }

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
            root.guardar("menu", root.nombresDock[menu.current])
        }
    }
}
