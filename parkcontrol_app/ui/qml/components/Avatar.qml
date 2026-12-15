import QtQuick
import ".."

// Foto de perfil recortada en círculo; sin foto, las iniciales sobre el color de la paleta.
Item {
    id: root
    property string source: ""
    property string iniciales: ""
    property int tam: 40
    width: tam
    height: tam

    Rectangle {
        anchors.fill: parent
        radius: width / 2
        gradient: Gradient {
            GradientStop { position: 0; color: Theme.accent }
            GradientStop { position: 1; color: Theme.accentDeep }
        }
        Text {
            anchors.centerIn: parent
            visible: !foto.visible
            text: root.iniciales
            color: Theme.accentText
            font.family: Theme.fontFamily
            font.pixelSize: root.tam * 0.4
            font.weight: Font.Bold
        }
    }
    Image {   // solo para conocer el tamaño de la imagen y centrar el recorte
        id: sonda
        visible: false
        asynchronous: true
        source: root.source
        onStatusChanged: if (status === Image.Ready) { foto.loaded = false; foto.loadImage(root.source) }
    }
    Canvas {
        id: foto
        anchors.fill: parent
        property bool loaded: false
        visible: root.source !== "" && loaded
        onImageLoaded: { loaded = true; requestPaint() }
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            if (!isImageLoaded(root.source) || sonda.sourceSize.width <= 0) return
            var w = sonda.sourceSize.width, h = sonda.sourceSize.height, lado = Math.min(w, h)
            ctx.beginPath()
            ctx.arc(width / 2, height / 2, width / 2, 0, 2 * Math.PI)
            ctx.clip()
            ctx.drawImage(root.source, (w - lado) / 2, (h - lado) / 2, lado, lado, 0, 0, width, height)
        }
    }
    Rectangle {
        anchors.fill: parent
        radius: width / 2
        color: "transparent"
        border.width: 2
        border.color: Qt.rgba(Theme.accent.r, Theme.accent.g, Theme.accent.b, 0.6)
    }
}
