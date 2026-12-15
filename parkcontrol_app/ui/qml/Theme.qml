pragma Singleton
import QtQuick

// Tema del sistema: paletas de color, modo claro/oscuro y fuente. Se aplica con aplicar() desde Main.qml.
QtObject {
    id: theme
    property bool dark: true
    property string paleta: "esmeralda"
    property string fuente: "Segoe UI"

    // Cada paleta trae su acento y los tonos del modo oscuro; el modo claro comparte superficies claras.
    readonly property var paletas: ({
        "esmeralda": { nombre: "Garaje nocturno", accent: "#1fcf8f", deep: "#0e9f6e", on: "#04251a", info: "#3b9cff",
                       bg: "#080d1a", bg2: "#0d1530", s: "#111a30", s2: "#17223f", s3: "#1e2b4d", b: "#26345c", text: "#eaf0ff", muted: "#8fa2c9" },
        "oceano":    { nombre: "Océano", accent: "#3b9cff", deep: "#1f6fd1", on: "#041a33", info: "#1fcf8f",
                       bg: "#06121f", bg2: "#0a1d33", s: "#0e2236", s2: "#132c47", s3: "#1a3a5c", b: "#234a73", text: "#e6f2ff", muted: "#8fb2d1" },
        "atardecer": { nombre: "Atardecer", accent: "#ff8a3d", deep: "#e0651a", on: "#2a1203", info: "#3b9cff",
                       bg: "#140c08", bg2: "#1f130c", s: "#271a12", s2: "#33221a", s3: "#432d22", b: "#573a2b", text: "#fff1e6", muted: "#c9a58c" },
        "violeta":   { nombre: "Violeta", accent: "#9b6bf0", deep: "#7a48d6", on: "#12062b", info: "#3b9cff",
                       bg: "#0f0b1c", bg2: "#171128", s: "#1d1632", s2: "#271e42", s3: "#33285a", b: "#43366f", text: "#f0eaff", muted: "#a99bd0" },
        "carbon":    { nombre: "Carbón dorado", accent: "#f5c542", deep: "#d9a520", on: "#2a2000", info: "#3b9cff",
                       bg: "#0c0c0d", bg2: "#151517", s: "#1b1b1e", s2: "#242428", s3: "#2e2e33", b: "#3a3a40", text: "#f2f2f3", muted: "#9a9aa3" },
        "rosa":      { nombre: "Rosa", accent: "#ff5c93", deep: "#d93a73", on: "#33081a", info: "#3b9cff",
                       bg: "#150a10", bg2: "#1f0f18", s: "#271420", s2: "#331b2b", s3: "#432538", b: "#55304a", text: "#ffeaf2", muted: "#cfa0b6" }
    })
    readonly property var fuentes: ["Segoe UI", "Calibri", "Arial", "Verdana", "Trebuchet MS", "Tahoma", "Georgia", "Consolas"]
    readonly property var p: paletas[paleta] || paletas["esmeralda"]

    function aplicar(prefs) {
        if (prefs.paleta && paletas[prefs.paleta]) paleta = prefs.paleta
        if (prefs.oscuro !== undefined) dark = prefs.oscuro
        if (prefs.fuente) fuente = prefs.fuente
    }

    readonly property color bg: dark ? p.bg : "#eef2f8"
    readonly property color bg2: dark ? p.bg2 : "#e1e8f3"
    readonly property color surface: dark ? p.s : "#ffffff"
    readonly property color surface2: dark ? p.s2 : "#f1f5fb"
    readonly property color surface3: dark ? p.s3 : "#e4ebf6"
    readonly property color border: dark ? p.b : "#d3ddec"
    readonly property color text: dark ? p.text : "#14213d"
    readonly property color muted: dark ? p.muted : "#5b6b82"

    readonly property color accent: p.accent      // libre / acción principal
    readonly property color accentDeep: p.deep
    readonly property color accentText: p.on
    readonly property color info: p.info
    readonly property color warn: "#f5a623"       // estadía larga
    readonly property color bad: "#ff5c6c"         // excedido / error

    readonly property string fontFamily: fuente
    readonly property int radius: 16
    readonly property int fast: 140
    readonly property int normal: 280
    readonly property int slow: 520
}
