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
                       bg: "#150a10", bg2: "#1f0f18", s: "#271420", s2: "#331b2b", s3: "#432538", b: "#55304a", text: "#ffeaf2", muted: "#cfa0b6" },
        "turquesa":  { nombre: "Laguna", accent: "#22d3c5", deep: "#0fa89c", on: "#032a27", info: "#7c9cff",
                       bg: "#071416", bg2: "#0b1f22", s: "#0f2a2d", s2: "#143538", s3: "#1b4448", b: "#255a5f", text: "#e6fffd", muted: "#8ec7c3" },
        "lima":      { nombre: "Lima neón", accent: "#b6f23a", deep: "#8cc916", on: "#1a2600", info: "#3bd1ff",
                       bg: "#0b1007", bg2: "#131b0c", s: "#192311", s2: "#222f17", s3: "#2d3d1e", b: "#3d5128", text: "#f3ffe0", muted: "#a8c283" },
        "rubi":      { nombre: "Rubí", accent: "#ff4d5e", deep: "#d92a3c", on: "#330509", info: "#ffb84d",
                       bg: "#140809", bg2: "#1e0d0f", s: "#281214", s2: "#351a1d", s3: "#472429", b: "#5c3036", text: "#ffecee", muted: "#cf9ea3" },
        "indigo":    { nombre: "Índigo", accent: "#6f7bff", deep: "#4c58e0", on: "#090c33", info: "#2fd4a7",
                       bg: "#080a1a", bg2: "#0e1230", s: "#131840", s2: "#1a2150", s3: "#232c66", b: "#2f3a80", text: "#eceeff", muted: "#9aa3d9" },
        "cobre":     { nombre: "Cobre", accent: "#d98c5f", deep: "#b86c40", on: "#2b1507", info: "#5fb3d9",
                       bg: "#120d0a", bg2: "#1a130e", s: "#221a14", s2: "#2c2219", s3: "#392d22", b: "#4b3b2d", text: "#f6ece4", muted: "#b8a08c" },
        "grafito":   { nombre: "Grafito", accent: "#8ab4ff", deep: "#5f8fe6", on: "#071a3a", info: "#9be3b0",
                       bg: "#0d0f12", bg2: "#13161b", s: "#181c22", s2: "#20252d", s3: "#2a303a", b: "#363d49", text: "#eceff4", muted: "#94a0b3" }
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
