import QtQuick
import ".."

// Marca de la aplicación: logo de la empresa (o la P de ParkControl), nombre del sistema y, debajo, el comprador.
// Si el usuario puede ver estadísticas, tocar la marca abre el dashboard.
Item {
    id: root
    property bool conTexto: true
    property int tam: 40
    property bool clicable: false
    property var empresa: admin.empresa()
    signal clicked()
    implicitHeight: tam
    implicitWidth: conTexto ? tam + 12 + Math.max(nombre.implicitWidth, comprador.implicitWidth) : tam

    Connections {
        target: admin
        function onEmpresaCambiada() { root.empresa = admin.empresa() }
    }

    Rectangle {
        id: logo
        width: root.tam; height: root.tam; radius: root.tam * 0.3
        clip: true
        scale: area.pressed ? 0.94 : (area.containsMouse && root.clicable ? 1.06 : 1)
        Behavior on scale { NumberAnimation { duration: Theme.fast } }
        gradient: Gradient {
            GradientStop { position: 0; color: Theme.accent }
            GradientStop { position: 1; color: Theme.accentDeep }
        }
        Text {
            anchors.centerIn: parent
            visible: img.status !== Image.Ready
            text: "P"
            color: Theme.accentText
            font.pixelSize: root.tam * 0.55
            font.weight: Font.Black
            font.family: Theme.fontFamily
        }
        Image {
            id: img
            anchors.fill: parent
            anchors.margins: 2
            source: root.empresa.logoUrl || ""
            fillMode: Image.PreserveAspectFit
            asynchronous: true
            smooth: true
        }
    }
    Column {
        visible: root.conTexto
        x: root.tam + 12
        anchors.verticalCenter: logo.verticalCenter
        spacing: 0
        Text {
            id: nombre
            text: "ParkControl"
            color: area.containsMouse && root.clicable ? Theme.accent : Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: 20
            font.weight: Font.Bold
            Behavior on color { ColorAnimation { duration: Theme.fast } }
        }
        Text {
            id: comprador
            visible: text !== ""
            text: root.empresa.nombre || ""
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 12
            elide: Text.ElideRight
            width: Math.min(implicitWidth, 150)
        }
    }
    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: root.clicable ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: if (root.clicable) root.clicked()
    }
}
