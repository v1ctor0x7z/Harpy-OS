import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: root
    visible: true
    width: 1120
    height: 760
    minimumWidth: 760
    minimumHeight: 560
    color: "#080e0c"
    title: "HORÚS AI — HARPY OS"
    property var history: []
    property string draft: ""

    function send() {
        const text = composer.text.trim()
        if (!text || horusChat.busy) return
        history = history.concat([{role: "user", text: text}])
        composer.clear()
        const context = history.slice(-12).map(m =>
            (m.role === "user" ? "Usuário: " : "HORÚS: ") + m.text
        ).join("\n\n")
        horusChat.sendMessage(context)
        Qt.callLater(() => chatList.positionViewAtEnd())
    }

    Connections {
        target: horusChat
        function onResponseReady(text) {
            root.history = root.history.concat([{role: "assistant", text: text}])
            Qt.callLater(() => chatList.positionViewAtEnd())
        }
        function onRequestFailed(message) {
            root.history = root.history.concat([{role: "error", text: message}])
            Qt.callLater(() => chatList.positionViewAtEnd())
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0
        Rectangle {
            Layout.preferredWidth: 238
            Layout.fillHeight: true
            color: "#0d1712"
            border.color: "#263d2d"
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 18
                spacing: 18
                RowLayout {
                    Image { source: "file:///usr/share/harpy/hde/harpy-mark.svg"; Layout.preferredWidth: 42; Layout.preferredHeight: 42; fillMode: Image.PreserveAspectFit }
                    ColumnLayout {
                        spacing: 1
                        Label { text: "HORÚS AI"; color: "#f0f7f1"; font.bold: true; font.pixelSize: 18 }
                        Label { text: "HARPY INTELLIGENCE"; color: "#a8ff48"; font.pixelSize: 9; font.letterSpacing: 1.4 }
                    }
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: "#263d2d" }
                Label { text: "ESPAÇO DE TRABALHO"; color: "#829889"; font.pixelSize: 10; font.bold: true }
                Rectangle {
                    Layout.fillWidth: true; height: 42; radius: 8
                    color: "#1b3021"; border.color: "#638e3b"
                    RowLayout {
                        anchors.fill: parent; anchors.leftMargin: 12; spacing: 10
                        Label { text: "✧"; color: "#a8ff48"; font.pixelSize: 18 }
                        Label { text: "Nova conversa"; color: "#eff8ef"; font.bold: true }
                    }
                    MouseArea { anchors.fill: parent; onClicked: root.history = [] }
                }
                Label { text: "FERRAMENTAS"; color: "#829889"; font.pixelSize: 10; font.bold: true }
                Repeater {
                    model: [
                        {icon: "◈", name: "Chat geral"},
                        {icon: "⌘", name: "Análise SOC"},
                        {icon: "⬡", name: "Conselho de agentes"},
                        {icon: "▤", name: "Memória local"}
                    ]
                    delegate: RowLayout {
                        Layout.fillWidth: true
                        Label { text: modelData.icon; color: "#a8ff48"; font.pixelSize: 17 }
                        Label { text: modelData.name; color: "#c5d3c9"; font.pixelSize: 12 }
                    }
                }
                Item { Layout.fillHeight: true }
                Rectangle { Layout.fillWidth: true; height: 1; color: "#263d2d" }
                Label { text: "MODO LOCAL-FIRST"; color: "#a8ff48"; font.pixelSize: 10; font.bold: true }
                Label { text: "A nuvem depende de consentimento explícito."; color: "#829889"; font.pixelSize: 10; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0
            Rectangle {
                Layout.fillWidth: true
                height: 62
                color: "#0c1410"
                border.color: "#263d2d"
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 24; anchors.rightMargin: 24
                    ColumnLayout {
                        spacing: 2
                        Label { text: "Conversa com HORÚS"; color: "#eff8ef"; font.pixelSize: 16; font.bold: true }
                        Label { text: horusChat.status; color: "#a8ff48"; font.pixelSize: 10 }
                    }
                    Item { Layout.fillWidth: true }
                    Label { text: "●"; color: "#a8ff48" }
                    Label { text: "Assistente"; color: "#b6c7bb"; font.pixelSize: 11 }
                }
            }
            ListView {
                id: chatList
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                model: root.history
                spacing: 16
                topMargin: 24
                bottomMargin: 24
                leftMargin: 30
                rightMargin: 30
                delegate: RowLayout {
                    width: chatList.width - 60
                    spacing: 10
                    Item { Layout.fillWidth: modelData.role === "assistant" }
                    Rectangle {
                        Layout.maximumWidth: Math.min(chatList.width * 0.78, 760)
                        Layout.preferredWidth: Math.min(messageText.implicitWidth + 34, Math.min(chatList.width * 0.78, 760))
                        Layout.preferredHeight: messageText.implicitHeight + 26
                        radius: 12
                        color: modelData.role === "user" ? "#1b3021" : modelData.role === "error" ? "#3a211b" : "#121e17"
                        border.color: modelData.role === "user" ? "#638e3b" : "#2a4933"
                        Label {
                            id: messageText
                            anchors.fill: parent
                            anchors.margins: 14
                            text: modelData.text
                            color: modelData.role === "error" ? "#ffb19b" : "#e4eee6"
                            wrapMode: Text.Wrap
                            font.pixelSize: 14
                        }
                    }
                    Item { Layout.fillWidth: modelData.role !== "assistant" }
                }
                footer: Item {
                    width: chatList.width
                    height: horusChat.busy ? 42 : 0
                    visible: horusChat.busy
                    Label { anchors.left: parent.left; anchors.leftMargin: 36; anchors.verticalCenter: parent.verticalCenter; text: "HORÚS está pensando…"; color: "#a8ff48"; font.pixelSize: 12 }
                }
                ScrollBar.vertical: ScrollBar { }
                Column {
                    anchors.centerIn: parent
                    visible: root.history.length === 0
                    spacing: 12
                    Label { anchors.horizontalCenter: parent.horizontalCenter; text: "𓅃"; color: "#a8ff48"; font.pixelSize: 48 }
                    Label { anchors.horizontalCenter: parent.horizontalCenter; text: "Como posso ajudar?"; color: "#eff8ef"; font.pixelSize: 25; font.bold: true }
                    Label { anchors.horizontalCenter: parent.horizontalCenter; text: "Converse, investigue, aprenda e analise com o HORÚS."; color: "#9caf9f"; font.pixelSize: 13 }
                }
            }
            Rectangle {
                Layout.fillWidth: true
                color: "#0c1410"
                border.color: "#263d2d"
                Layout.preferredHeight: 126
                ColumnLayout {
                    anchors.fill: parent; anchors.margins: 18; spacing: 8
                    Rectangle {
                        Layout.fillWidth: true; Layout.fillHeight: true
                        radius: 12; color: "#121e17"; border.color: "#36523c"
                        RowLayout {
                            anchors.fill: parent; anchors.margins: 10; spacing: 10
                            TextArea {
                                id: composer
                                Layout.fillWidth: true; Layout.fillHeight: true
                                placeholderText: "Pergunte qualquer coisa ao HORÚS…"
                                color: "#e4eee6"; placeholderTextColor: "#829889"
                                wrapMode: TextEdit.Wrap
                                background: Item {}
                                enabled: !horusChat.busy
                                Keys.onReturnPressed: event => {
                                    if (!(event.modifiers & Qt.ShiftModifier)) {
                                        event.accepted = true
                                        root.send()
                                    }
                                }
                            }
                            Button {
                                Layout.preferredWidth: 96; Layout.preferredHeight: 42
                                text: horusChat.busy ? "…" : "Enviar"
                                enabled: !horusChat.busy && composer.text.trim().length > 0
                                onClicked: root.send()
                                background: Rectangle { radius: 8; color: parent.enabled ? "#a8ff48" : "#40513d" }
                                contentItem: Label { text: parent.text; color: "#10170e"; font.bold: true; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                            }
                        }
                    }
                    Label { text: "HORÚS pode errar. Revise respostas e evidências antes de tomar decisões."; color: "#829889"; font.pixelSize: 9 }
                }
            }
        }
    }
}
