import QtQuick
import "."
import "components"

Item {
    id: root
    property string screenKey: "shell"

    Rectangle { anchors.fill: parent; color: Theme.bg }

    Rectangle {
        id: bar
        width: parent.width
        height: 68
        color: Theme.surface
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.border }

        Row {
            anchors.verticalCenter: parent.verticalCenter
            anchors.left: parent.left
            anchors.leftMargin: 24
            spacing: 12
            Rectangle {
                width: 38; height: 38; radius: 11
                gradient: Gradient {
                    GradientStop { position: 0; color: Theme.accent }
                    GradientStop { position: 1; color: Theme.accentDeep }
                }
                Text { anchors.centerIn: parent; text: "P"; color: Theme.accentText; font.pixelSize: 21; font.weight: Font.Black; font.family: Theme.fontFamily }
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: "ParkControl"
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: 21
                font.weight: Font.Bold
            }
        }

        Row {
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            anchors.rightMargin: 24
            spacing: 14
            Column {
                anchors.verticalCenter: parent.verticalCenter
                Text { anchors.right: parent.right; text: session.userName; color: Theme.text; font.family: Theme.fontFamily; font.pixelSize: 15; font.weight: Font.DemiBold }
                Text { anchors.right: parent.right; text: session.roleText; color: Theme.muted; font.family: Theme.fontFamily; font.pixelSize: 12 }
            }
            AppButton {
                primary: false
                implicitHeight: 40
                text: Theme.dark ? "Tema claro" : "Tema oscuro"
                onClicked: Theme.dark = !Theme.dark
            }
            AppButton {
                primary: false
                danger: true
                implicitHeight: 40
                text: "Salir"
                onClicked: session.logout()
            }
        }
    }

    Item {
        id: page
        anchors.top: bar.bottom
        anchors.bottom: parent.bottom
        width: parent.width
        Text {
            anchors.centerIn: parent
            text: "Bienvenido, " + session.userName
            color: Theme.muted
            font.family: Theme.fontFamily
            font.pixelSize: 22
        }
    }
}
