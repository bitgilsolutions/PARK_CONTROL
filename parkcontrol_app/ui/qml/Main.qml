import QtQuick
import QtQuick.Controls.Basic
import "."

ApplicationWindow {
    id: win
    visible: true
    width: 1280
    height: 820
    minimumWidth: 820
    minimumHeight: 600
    title: "ParkControl"
    color: Theme.bg

    Component.onCompleted: Theme.aplicar(prefs.cargar())

    Component { id: loginC; LoginView { onOlvido: { win.recuperando = true; win.ir() } } }
    Component { id: setupC; SetupAdminView {} }
    Component { id: shellC; AppShell {} }
    Component { id: recuperarC; RecuperarView { onVolver: { win.recuperando = false; win.ir() } } }
    property bool recuperando: false

    function pantalla() {
        return session.loggedIn ? "shell" : (session.needsSetup ? "setup" : (win.recuperando ? "recuperar" : "login"))
    }
    function ir() {
        var k = pantalla()
        if (stack.currentItem && stack.currentItem.screenKey === k)
            return
        stack.replace(k === "shell" ? shellC : (k === "setup" ? setupC : (k === "recuperar" ? recuperarC : loginC)))
    }

    StackView {
        id: stack
        anchors.fill: parent
        initialItem: session.loggedIn ? shellC : (session.needsSetup ? setupC : loginC)
        replaceEnter: Transition {
            ParallelAnimation {
                NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 320; easing.type: Easing.OutCubic }
                NumberAnimation { property: "scale"; from: 0.985; to: 1; duration: 320; easing.type: Easing.OutCubic }
            }
        }
        replaceExit: Transition {
            NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 200 }
        }
    }

    Connections {
        target: session
        function onStateChanged() { win.ir() }
    }
}
