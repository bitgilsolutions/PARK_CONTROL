import QtQuick
import "."
import "components"

Item {
    id: root
    property string screenKey: "shell"
    property string seccion: "mapa"
    readonly property bool puedeOperar: session.can("operar")
    function permitida(clave) {
        return session.sections.some(function (x) { return x.key === clave })
    }
    function archivo(clave) {
        return clave === "caja" ? "CajaView.qml" : clave === "reportes" ? "ReportesView.qml"
             : clave === "auditoria" ? "AuditoriaView.qml" : "AdminView.qml"
    }

    Shortcut {
        sequence: "Ctrl+N"
        enabled: root.puedeOperar
        onActivated: entrada.abrir(0)
    }

    Rectangle { anchors.fill: parent; color: Theme.bg }

    // Posición del menú: izquierda (panel lateral), arriba o abajo (barra). Al moverlo se desliza a su nuevo lugar.
    property string dock: "izquierda"
    property string dockPendiente: "izquierda"
    property bool colapsado: false
    property bool moviendo: false
    readonly property bool lateral: dock === "izquierda"
    readonly property int tamMenu: lateral ? (colapsado ? 78 : 240) : 68

    function mover(destino) {
        if (destino === dock || moviendo) return
        dockPendiente = destino
        cambio.restart()
    }
    function siguienteDock() {
        return dock === "izquierda" ? "arriba" : (dock === "arriba" ? "abajo" : "izquierda")
    }
    Component.onCompleted: {
        const p = prefs.cargar()
        dock = p.menu
        dockPendiente = p.menu
    }

    SequentialAnimation {
        id: cambio
        ScriptAction { script: root.moviendo = true }
        NumberAnimation { target: menu; property: "contenidoOpacity"; to: 0; duration: 130 }
        ScriptAction { script: root.dock = root.dockPendiente }
        PauseAnimation { duration: 340 }
        NumberAnimation { target: menu; property: "contenidoOpacity"; to: 1; duration: 200 }
        ScriptAction { script: root.moviendo = false }
    }

    NavPanel {
        id: menu
        dock: root.dock
        seccion: root.seccion
        colapsado: root.colapsado
        puedeOperar: root.puedeOperar
        x: 0
        y: root.dock === "abajo" ? root.height - root.tamMenu : 0
        width: root.lateral ? root.tamMenu : root.width
        height: root.lateral ? root.height : root.tamMenu
        z: 2
        // solo anima al cambiar de posición o contraer; al redimensionar la ventana sigue sin retraso
        Behavior on y { enabled: root.moviendo; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Behavior on width { enabled: root.moviendo || root.colapsadoAnim; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Behavior on height { enabled: root.moviendo; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        onElegir: function (clave) { root.seccion = clave }
        onNuevaEntrada: entrada.abrir(0)
        onMoverMenu: root.mover(root.siguienteDock())
        onAbrirApariencia: apariencia.abrir()
        onAlternarColapso: { root.colapsadoAnim = true; root.colapsado = !root.colapsado; colapsoFin.restart() }
    }
    property bool colapsadoAnim: false
    Timer { id: colapsoFin; interval: 360; onTriggered: root.colapsadoAnim = false }

    Item {
        id: page
        x: root.lateral ? root.tamMenu : 0
        y: root.dock === "arriba" ? root.tamMenu : 0
        width: root.width - (root.lateral ? root.tamMenu : 0)
        height: root.height - (root.lateral ? 0 : root.tamMenu)
        Behavior on x { enabled: root.moviendo || root.colapsadoAnim; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Behavior on y { enabled: root.moviendo; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Behavior on width { enabled: root.moviendo || root.colapsadoAnim; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Behavior on height { enabled: root.moviendo; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }

        MapaView {
            anchors.fill: parent
            opacity: root.seccion === "mapa" ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            onEspacioActivado: function (numero, ocupado, estadiaId, placa) {
                if (!root.puedeOperar) return
                if (ocupado) salida.abrir(estadiaId)
                else entrada.abrir(numero)
            }
        }
        RegistroView {
            anchors.fill: parent
            opacity: root.seccion === "registros" ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            onCobrarSolicitado: function (id) { salida.abrir(id) }
        }
        Repeater {
            model: ["caja", "reportes", "auditoria", "admin"]
            delegate: Loader {
                required property string modelData
                anchors.fill: parent
                active: root.permitida(modelData)
                source: root.archivo(modelData)
                opacity: root.seccion === modelData ? 1 : 0
                visible: opacity > 0.01
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            }
        }
    }

    EntradaDialog { id: entrada }
    SalidaDialog {
        id: salida
        onCobrado: function (texto, total) { recibo.mostrar(texto, total) }
    }
    ReciboDialog { id: recibo }
    AparienciaDialog {
        id: apariencia
        dockActual: root.dockPendiente
        onMenuElegido: function (d) { root.mover(d) }
    }
}
