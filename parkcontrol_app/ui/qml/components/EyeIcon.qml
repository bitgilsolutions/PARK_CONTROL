import QtQuick
import ".."

// Ojo para mostrar/ocultar la clave: con una raya encima cuando la clave está visible.
Canvas {
    id: root
    property bool slashed: false
    property color tone: Theme.muted
    width: 24
    height: 24
    onSlashedChanged: requestPaint()
    onToneChanged: requestPaint()
    onPaint: {
        var c = getContext("2d")
        c.reset()
        c.strokeStyle = root.tone
        c.fillStyle = root.tone
        c.lineWidth = 2
        c.lineCap = "round"
        c.beginPath()
        c.moveTo(2, 12)
        c.quadraticCurveTo(12, 2, 22, 12)
        c.quadraticCurveTo(12, 22, 2, 12)
        c.stroke()
        c.beginPath()
        c.arc(12, 12, 3.2, 0, Math.PI * 2)
        c.fill()
        if (root.slashed) {
            c.beginPath()
            c.moveTo(4, 20)
            c.lineTo(20, 4)
            c.stroke()
        }
    }
}
