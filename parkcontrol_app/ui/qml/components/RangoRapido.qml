import QtQuick
import ".."

// Atajos de rango de fechas: Hoy, 7 días, Este mes, Todo. Emite rango(desde, hasta) con AAAA-MM-DD ("" = sin límite).
Row {
    id: root
    property bool conTodo: true
    signal rango(string desde, string hasta)
    spacing: 8

    function f(d) {
        const m = d.getMonth() + 1, dia = d.getDate()
        return d.getFullYear() + "-" + (m < 10 ? "0" : "") + m + "-" + (dia < 10 ? "0" : "") + dia
    }
    function aplicar(clave) {
        const hoy = new Date()
        if (clave === "hoy") root.rango(f(hoy), f(hoy))
        else if (clave === "7") { const d = new Date(); d.setDate(d.getDate() - 6); root.rango(f(d), f(hoy)) }
        else if (clave === "mes") root.rango(f(new Date(hoy.getFullYear(), hoy.getMonth(), 1)), f(hoy))
        else root.rango("", "")
    }
    Repeater {
        model: root.conTodo ? [["hoy", "Hoy"], ["7", "7 días"], ["mes", "Este mes"], ["todo", "Todo"]]
                            : [["hoy", "Hoy"], ["7", "7 días"], ["mes", "Este mes"]]
        delegate: Rectangle {
            id: chip
            required property var modelData
            width: txt.implicitWidth + 24; height: 34; radius: 17
            color: ar.containsMouse ? Theme.surface3 : Theme.surface2
            border.width: 1; border.color: Theme.border
            scale: ar.pressed ? 0.95 : 1
            Behavior on color { ColorAnimation { duration: Theme.fast } }
            Behavior on scale { NumberAnimation { duration: 90 } }
            Text { id: txt; anchors.centerIn: parent; text: chip.modelData[1]; color: Theme.text
                   font.family: Theme.fontFamily; font.pixelSize: 13; font.weight: Font.Medium }
            MouseArea { id: ar; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: root.aplicar(chip.modelData[0]) }
        }
    }
}
