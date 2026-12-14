pragma Singleton
import QtQuick

// Tema "garaje nocturno": oscuro por defecto, con alternativa clara.
QtObject {
    property bool dark: true

    readonly property color bg: dark ? "#080d1a" : "#eef2f8"
    readonly property color bg2: dark ? "#0d1530" : "#e1e8f3"
    readonly property color surface: dark ? "#111a30" : "#ffffff"
    readonly property color surface2: dark ? "#17223f" : "#f1f5fb"
    readonly property color surface3: dark ? "#1e2b4d" : "#e4ebf6"
    readonly property color border: dark ? "#26345c" : "#d3ddec"
    readonly property color text: dark ? "#eaf0ff" : "#14213d"
    readonly property color muted: dark ? "#8fa2c9" : "#5b6b82"

    readonly property color accent: "#1fcf8f"      // libre / acción principal
    readonly property color accentDeep: "#0e9f6e"
    readonly property color accentText: "#04251a"
    readonly property color info: "#3b9cff"
    readonly property color warn: "#f5a623"       // estadía larga
    readonly property color bad: "#ff5c6c"         // excedido / error

    readonly property string fontFamily: "Segoe UI"
    readonly property int radius: 16
    readonly property int fast: 140
    readonly property int normal: 280
    readonly property int slow: 520
}
