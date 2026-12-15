import QtQuick
import ".."

// Ciudad al anochecer con una carretera y un carrito que cruza (la portada de ParkControl 2.0).
Item {
    id: root
    clip: true
    readonly property real horizonte: Math.round(height * 0.80)   // dónde empieza la carretera
    readonly property var colores: ["#e24a4a", "#1fcf8f", "#2fb883", "#5a8dee", "#eef3f8", "#9b6bf0"]
    property int colorIdx: 0
    readonly property real escala: Math.max(0.7, Math.min(1.0, (height - horizonte) / 150))

    // cielo
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#06283c" }
            GradientStop { position: 1.0; color: "#123c58" }
        }
    }

    // estrellas y edificios (se dibujan una vez por tamaño, con números fijos para que no cambien)
    Canvas {
        id: ciudad
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var c = getContext("2d")
            c.reset()
            var w = width, R = root.horizonte
            if (w < 50 || R < 50) return
            var seed = 11
            function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647 }
            c.fillStyle = "#cfe6f3"
            for (var i = 0; i < 70; i++) c.fillRect(rnd() * w, rnd() * R * 0.55, 2, 2)
            var x = 0
            while (x < w) {
                var bw = 50 + Math.floor(rnd() * 60)
                var bh = R * 0.07 + rnd() * R * 0.12
                c.fillStyle = "#0a1a28"
                c.fillRect(x, R - bh, bw, bh)
                c.fillStyle = "#b9a15a"
                for (var wy = R - bh + 10; wy < R - 14; wy += 18)
                    for (var wx = x + 8; wx < x + bw - 10; wx += 16)
                        if (rnd() < 0.3) c.fillRect(wx, wy, 6, 8)
                x += bw + 2 + Math.floor(rnd() * 8)
            }
        }
    }

    // carretera
    Rectangle { x: 0; y: root.horizonte; width: parent.width; height: parent.height - root.horizonte; color: "#1b2430" }
    Rectangle { x: 0; y: root.horizonte; width: parent.width; height: 8; color: "#33445a" }

    // letrero de estacionamiento
    Item {
        x: root.width * 0.9
        y: root.horizonte - 118
        Rectangle { x: -3; y: 52; width: 6; height: 78; color: "#9aa9b8" }
        Rectangle {
            x: -26; width: 52; height: 52; radius: 8
            color: "#1b6fd1"; border.width: 2; border.color: "white"
            Text { anchors.centerIn: parent; text: "P"; color: "white"; font.pixelSize: 26; font.weight: Font.Bold; font.family: Theme.fontFamily }
        }
    }

    // línea discontinua en movimiento
    Item {
        id: lineas
        x: 0
        y: root.horizonte + (root.height - root.horizonte) * 0.78
        width: root.width + 200
        height: 5
        Repeater {
            model: Math.ceil(root.width / 100) + 3
            delegate: Rectangle { required property int index; x: index * 100; width: 56; height: 5; color: "#e9eef5" }
        }
        NumberAnimation on x { from: 0; to: -100; duration: 800; loops: Animation.Infinite; running: root.visible }
    }

    // el carrito
    Canvas {
        id: carro
        readonly property real s: root.escala
        width: 190 * s
        height: 90 * s
        y: root.horizonte + (root.height - root.horizonte) * 0.58 - 82 * s
        x: -260
        onSChanged: requestPaint()
        Connections { target: root; function onColorIdxChanged() { carro.requestPaint() } }
        onPaint: {
            var c = getContext("2d")
            c.reset()
            var k = s, oy = 78 * k
            function P(dx, dy) { return [dx * k, oy + dy * k] }
            function rr(x1, y1, x2, y2, r, col) {
                c.fillStyle = col
                c.beginPath()
                c.moveTo(x1 + r, y1); c.lineTo(x2 - r, y1); c.quadraticCurveTo(x2, y1, x2, y1 + r)
                c.lineTo(x2, y2 - r); c.quadraticCurveTo(x2, y2, x2 - r, y2)
                c.lineTo(x1 + r, y2); c.quadraticCurveTo(x1, y2, x1, y2 - r)
                c.lineTo(x1, y1 + r); c.quadraticCurveTo(x1, y1, x1 + r, y1)
                c.fill()
            }
            function poly(pts, col) {
                c.fillStyle = col; c.beginPath()
                c.moveTo(pts[0][0], pts[0][1])
                for (var i = 1; i < pts.length; i++) c.lineTo(pts[i][0], pts[i][1])
                c.closePath(); c.fill()
            }
            function oval(x1, y1, x2, y2, col) {
                c.fillStyle = col; c.beginPath()
                c.ellipse(x1, y1, x2 - x1, y2 - y1); c.fill()
            }
            var col = root.colores[root.colorIdx % root.colores.length]
            var a = P(0, -44), b = P(180, -12)
            rr(a[0], a[1], b[0], b[1], 12 * k, col)
            poly([P(28, -44), P(54, -78), P(126, -78), P(152, -44)], col)
            poly([P(38, -46), P(58, -72), P(88, -72), P(88, -46)], "#bfe3f5")
            poly([P(94, -72), P(122, -72), P(142, -46), P(94, -46)], "#bfe3f5")
            var f1 = P(170, -36), f2 = P(181, -26); oval(f1[0], f1[1], f2[0], f2[1], "#ffe9a8")
            var t1 = P(-1, -36), t2 = P(7, -26); oval(t1[0], t1[1], t2[0], t2[1], "#ff5a5a")
            var ruedas = [40, 140]
            for (var i = 0; i < 2; i++) {
                var u = P(ruedas[i] - 17, -29), v = P(ruedas[i] + 17, 5); oval(u[0], u[1], v[0], v[1], "#0d0d0d")
                var m = P(ruedas[i] - 7, -19), n = P(ruedas[i] + 7, -5); oval(m[0], m[1], n[0], n[1], "#c9d3de")
            }
        }
        SequentialAnimation on x {
            loops: Animation.Infinite
            running: root.visible && root.width > 0
            NumberAnimation { from: -260; to: root.width + 40; duration: Math.max(6000, root.width * 7); easing.type: Easing.Linear }
            ScriptAction { script: root.colorIdx = root.colorIdx + 1 }
        }
    }
}
