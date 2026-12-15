import QtQuick
import QtQuick.Controls.Basic
import ".."

// Lista desplegable para elegir el tipo de vehículo (misma interfaz que TypeChips: tipos + current).
ComboBox {
    id: root
    property var tipos: []
    property string current: ""

    model: root.tipos
    currentIndex: Math.max(0, root.tipos.indexOf(root.current))
    onActivated: function (i) { root.current = root.tipos[i] }
    onCurrentChanged: {
        var i = root.tipos.indexOf(root.current)
        if (i >= 0 && i !== root.currentIndex) root.currentIndex = i
    }

    implicitHeight: 46
    font.family: Theme.fontFamily
    font.pixelSize: 16

    contentItem: Text {
        leftPadding: 14
        rightPadding: 36
        text: root.displayText
        color: Theme.text
        font: root.font
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    indicator: Text {
        x: root.width - width - 14
        y: (root.height - height) / 2
        text: root.popup.visible ? "▲" : "▼"
        color: Theme.muted
        font.pixelSize: 12
    }
    background: Rectangle {
        radius: 12
        color: Theme.surface2
        border.width: root.activeFocus || root.popup.visible ? 2 : 1
        border.color: root.activeFocus || root.popup.visible ? Theme.accent : Theme.border
    }
    delegate: ItemDelegate {
        id: item
        required property var modelData
        required property int index
        width: root.width
        height: 42
        highlighted: root.highlightedIndex === index
        contentItem: Text {
            text: item.modelData
            color: root.currentIndex === item.index ? Theme.accent : Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: 15
            font.weight: root.currentIndex === item.index ? Font.DemiBold : Font.Normal
            verticalAlignment: Text.AlignVCenter
            leftPadding: 6
        }
        background: Rectangle { radius: 8; color: item.highlighted ? Theme.surface3 : "transparent" }
    }
    popup: Popup {
        y: root.height + 4
        width: root.width
        height: Math.min(contentItem.implicitHeight + 12, 300)
        padding: 6
        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: root.popup.visible ? root.delegateModel : null
            currentIndex: root.highlightedIndex
            ScrollIndicator.vertical: ScrollIndicator {}
        }
        background: Rectangle {
            radius: 12
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
        }
    }
}
