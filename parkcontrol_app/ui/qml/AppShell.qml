import QtQuick
import "."
import "components"

Item {
    id: root
    property string screenKey: "shell"
    property string seccion: "mapa"          // al abrir la app siempre se empieza en el Mapa
    readonly property bool puedeOperar: session.can("operar")
    function permitida(clave) {
        return session.sections.some(function (x) { return x.key === clave })
    }
    function archivo(clave) {
        return clave === "caja" ? "CajaView.qml" : clave === "reportes" ? "ReportesView.qml"
             : clave === "auditoria" ? "AuditoriaView.qml" : "AjustesView.qml"
    }
    function tituloSeccion(clave) {
        if (clave === "dashboard") return "Dashboard"
        const s = session.sections.filter(function (x) { return x.key === clave })
        return s.length ? s[0].title : ""
    }
    function subtituloSeccion(clave) {
        return ({ "mapa": "Estado de los espacios en tiempo real", "dashboard": "Estadísticas a corto y largo plazo",
                  "registros": "Historial de entradas y salidas", "caja": "Cobros y turno", "reportes": "Ingresos por rango de fechas",
                  "auditoria": "Quién hizo qué y cuándo", "admin": "Ajustes del sistema" })[clave] || ""
    }
    function abrirDashboard() { if (session.canDashboard) seccion = "dashboard" }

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
    readonly property int tamMenu: lateral ? (colapsado ? 78 : 250) : 68
    readonly property int altoBarra: 60

    function mover(destino) {
        if (destino === dock || moviendo) return
        dockPendiente = destino
        cambio.restart()
        prefs.guardar("menu", destino)   // se recuerda la posición
    }
    function siguienteDock() {
        return dock === "izquierda" ? "arriba" : (dock === "arriba" ? "abajo" : "izquierda")
    }
    Component.onCompleted: {
        const p = prefs.cargar()
        dock = p.menu
        dockPendiente = p.menu
    }
    // La posición también puede cambiar desde Apariencia o Configuración
    Connections {
        target: prefs
        function onMenuCambiado(d) { root.mover(d) }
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
        puedeDashboard: session.canDashboard
        reservaDerecha: root.width < 640 ? 170 : 370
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
        onAbrirDashboard: root.abrirDashboard()
        onAlternarColapso: { root.colapsadoAnim = true; root.colapsado = !root.colapsado; colapsoFin.restart() }
    }
    property bool colapsadoAnim: false
    Timer { id: colapsoFin; interval: 360; onTriggered: root.colapsadoAnim = false }

    // Barra superior: el usuario siempre queda en la esquina superior derecha.
    // Con el menú arriba se dibuja encima de la barra del menú; si no, es una franja propia sobre el contenido.
    UserBar {
        id: barra
        x: root.dock === "arriba" ? 0 : (root.lateral ? root.tamMenu : 0)
        y: 0
        width: root.dock === "arriba" ? root.width : root.width - x
        height: root.dock === "arriba" ? root.tamMenu : root.altoBarra
        z: 3
        titulo: root.dock === "arriba" ? "" : root.tituloSeccion(root.seccion)
        subtitulo: root.dock === "arriba" ? "" : root.subtituloSeccion(root.seccion)
        Behavior on x { enabled: root.moviendo || root.colapsadoAnim; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Behavior on height { enabled: root.moviendo; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        onMoverMenu: root.mover(root.siguienteDock())
        onCambiarClave: clave.abrir()
        onAbrirApariencia: apariencia.abrir()
    }

    Item {
        id: page
        readonly property int arriba: root.dock === "arriba" ? root.tamMenu : root.altoBarra
        x: root.lateral ? root.tamMenu : 0
        y: arriba
        width: root.width - (root.lateral ? root.tamMenu : 0)
        height: root.height - arriba - (root.dock === "abajo" ? root.tamMenu : 0)
        Behavior on x { enabled: root.moviendo || root.colapsadoAnim; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Behavior on y { enabled: root.moviendo; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Behavior on width { enabled: root.moviendo || root.colapsadoAnim; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Behavior on height { enabled: root.moviendo; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }

        // cada vista entra con un fundido y un pequeño deslizamiento
        MapaView {
            anchors.fill: parent
            puedeAnular: session.can("anular")
            opacity: root.seccion === "mapa" ? 1 : 0
            visible: opacity > 0.01
            transform: Translate { y: root.seccion === "mapa" ? 0 : 14; Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            onEspacioActivado: function (numero, ocupado, estadiaId, placa) {
                if (!root.puedeOperar) return
                if (ocupado) salida.abrir(estadiaId)
                else entrada.abrir(numero)
            }
            onAnularSolicitado: function (estadiaId, placa) { anular.abrir(estadiaId, placa) }
        }
        Loader {
            anchors.fill: parent
            active: root.permitida("registros") || root.seccion === "registros"
            source: "RegistroView.qml"
            opacity: root.seccion === "registros" ? 1 : 0
            visible: opacity > 0.01
            transform: Translate { y: root.seccion === "registros" ? 0 : 14; Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            onLoaded: item.cobrarSolicitado.connect(function (id) { salida.abrir(id) })
        }
        Loader {
            anchors.fill: parent
            active: session.canDashboard
            source: "DashboardView.qml"
            opacity: root.seccion === "dashboard" ? 1 : 0
            visible: opacity > 0.01
            transform: Translate { y: root.seccion === "dashboard" ? 0 : 14; Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
            Behavior on opacity { NumberAnimation { duration: Theme.normal } }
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
                transform: Translate { y: root.seccion === modelData ? 0 : 14; Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } } }
                Behavior on opacity { NumberAnimation { duration: Theme.normal } }
            }
        }
    }

    EntradaDialog { id: entrada }
    SalidaDialog {
        id: salida
        onCobrado: function (texto, total) { recibo.mostrar(texto, total) }
        onAnularSolicitado: function (estadiaId, placa) { anular.abrir(estadiaId, placa) }
    }
    ReciboDialog { id: recibo }
    AnularDialog { id: anular }
    CambiarClaveDialog { id: clave }
    AparienciaDialog { id: apariencia }
}
