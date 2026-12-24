import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Window

ApplicationWindow {
    id: root
    visible: true
    visibility: Window.FullScreen
    flags: Qt.FramelessWindowHint
    color: "#080d0b"
    title: "HARPY Desktop Environment"

    property bool menuOpen: true
    property bool systemPanelOpen: true
    property bool horusPanelOpen: false
    property string horusMode: "general"
    property string horusTranscript: "HORÚS AI pronto no modo Geral. Configure um provedor em horus configure; o envio online exige consentimento explícito.\n"
    property var horusHistory: []
    property string statusMessage: "Plataforma de ciberdefesa pronta"
    property string clockText: ""

    function toggleHorusPanel() {
        root.horusPanelOpen = !root.horusPanelOpen
        if (root.horusPanelOpen) {
            root.menuOpen = false
            root.systemPanelOpen = false
        } else {
            root.systemPanelOpen = true
        }
    }

    function setHorusMode(mode) {
        if ((mode !== "general" && mode !== "soc") || systemInfo.horusBusy || root.horusMode === mode)
            return
        root.horusMode = mode
        root.horusHistory = []
        const label = mode === "soc" ? "SOC" : "Geral"
        root.horusTranscript = (root.horusTranscript + "\n[SISTEMA] Modo " + label + " ativado; histórico anterior limpo.\n").slice(-60000)
    }

    function sendHorusMessage() {
        const message = horusInput.text.trim()
        if (!message || systemInfo.horusBusy)
            return
        if (message.length > 8000) {
            root.horusTranscript = (root.horusTranscript + "\n[ERRO] Limite de 8.000 caracteres por mensagem.\n").slice(-60000)
            return
        }
        let context = root.horusHistory.slice(-10)
        const speaker = root.horusMode === "soc" ? "Analista" : "Você"
        context.push(speaker + ": " + message)
        const payload = context.join("\n").slice(-20000)
        root.horusHistory = context
        root.horusTranscript = (root.horusTranscript + "\n" + speaker + " > " + message + "\n").slice(-60000)
        horusInput.text = ""
        systemInfo.askHorus(payload, root.horusMode)
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: root.clockText = Qt.formatDateTime(new Date(), "ddd, dd/MM/yyyy  hh:mm:ss")
    }

    Connections {
        target: systemInfo
        function onLaunchFailed(reason) {
            root.statusMessage = reason
        }
        function onHorusReply(answer) {
            root.horusTranscript = (root.horusTranscript + "\nHORÚS > " + answer + "\n").slice(-60000)
            let history = root.horusHistory.slice(-11)
            history.push("HORÚS: " + answer.slice(0, 12000))
            root.horusHistory = history
        }
        function onHorusError(reason) {
            root.horusTranscript = (root.horusTranscript + "\n[ERRO] " + reason + "\n").slice(-60000)
        }
    }

    // CI asserts that all four SVG images are actually decoded by Qt.
    Timer {
        id: svgSmokeCheck
        interval: 1700
        running: harpySmokeTest
        repeat: false
        onTriggered: {
            const requiredImages = [
                {name: "wallpaper", status: wallpaperImage.status},
                {name: "top-logo", status: topLogoImage.status},
                {name: "center-logo", status: centerLogoImage.status},
                {name: "launcher-logo", status: launcherLogoImage.status}
            ]
            const failures = requiredImages.filter(item => item.status !== Image.Ready)
            if (failures.length > 0) {
                console.error("HARPY_HDE_SMOKE_FAIL: " +
                              failures.map(item => item.name + "=" + item.status).join(", "))
                Qt.exit(1)
                return
            }
            console.log("HARPY_HDE_SMOKE_OK: 4 SVG images loaded")
            Qt.exit(0)
        }
    }

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#080e0c" }
            GradientStop { position: 0.55; color: "#0b1510" }
            GradientStop { position: 1.0; color: "#030706" }
        }
    }

    Image {
        id: wallpaperImage
        anchors.fill: parent
        source: "file:///usr/share/harpy/hde/harpy-wallpaper.svg"
        fillMode: Image.PreserveAspectCrop
        opacity: 0.34
        asynchronous: true
    }

    Rectangle {
        anchors.fill: parent
        color: "#99050b08"
    }

    // Top system bar
    Rectangle {
        id: topBar
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        height: 44
        color: "#ed060b09"
        border.color: "#4a8bd328"
        border.width: 1
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 18
            anchors.rightMargin: 18
            spacing: 18
            Image {
                id: topLogoImage
                source: "file:///usr/share/harpy/hde/harpy-mark.svg"
                Layout.preferredWidth: 34
                Layout.preferredHeight: 34
                fillMode: Image.PreserveAspectFit
            }
            Text {
                text: "HARPY OS"
                color: "#f2f5f3"
                font.pixelSize: 17
                font.bold: true
                font.letterSpacing: 2
            }
            Rectangle { width: 1; height: 22; color: "#45634f" }
            Text {
                text: "HDE"
                color: "#a8ff48"
                font.bold: true
                font.pixelSize: 15
            }
            Text {
                text: "ARQUIVO     EDITAR     EXIBIR     FERRAMENTAS     SISTEMA     SEGURANÇA     AJUDA"
                color: "#c5d2c9"
                font.pixelSize: 12
                Layout.fillWidth: true
                elide: Text.ElideRight
            }
            Text { text: "◉"; color: "#a8ff48"; font.pixelSize: 18 }
            Text { text: "◈"; color: "#dbe5dc"; font.pixelSize: 17 }
            Text {
                text: "PT-BR  |  " + root.clockText
                color: "#e1e9e3"
                font.pixelSize: 11
            }
        }
    }

    // Left quick-launch rail
    Rectangle {
        id: rail
        anchors.left: parent.left
        anchors.top: topBar.bottom
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 18
        width: 68
        color: "#e908100c"
        border.color: "#548bd328"
        Column {
            anchors.fill: parent
            anchors.topMargin: 20
            spacing: 12
            Repeater {
                model: [
                    {glyph: "H", label: "Início", action: "menu"},
                    {glyph: "⌂", label: "Arquivos", action: "files"},
                    {glyph: ">_", label: "Terminal", action: "terminal"},
                    {glyph: "◎", label: "Rede", action: "network"},
                    {glyph: "⬡", label: "Segurança", action: "security"},
                    {glyph: "▦", label: "Monitor", action: "monitor"},
                    {glyph: "✦", label: "HORÚS AI", action: "horus"},
                    {glyph: "⊞", label: "WINBRIDGE", action: "winbridge"}
                ]
                delegate: Rectangle {
                    width: 46
                    height: 46
                    anchors.horizontalCenter: parent.horizontalCenter
                    radius: 9
                    color: "#1b2b20"
                    border.color: "#548bd328"
                    Text {
                        anchors.centerIn: parent
                        text: modelData.glyph
                        color: "#a8ff48"
                        font.pixelSize: 20
                        font.bold: true
                    }
                    ToolTip.visible: ma.containsMouse
                    ToolTip.text: modelData.label
                    MouseArea {
                        id: ma
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: {
                            if (modelData.action === "menu")
                                root.menuOpen = !root.menuOpen
                            else if (modelData.action === "horus")
                                root.toggleHorusPanel()
                            else
                                systemInfo.launchApplication(modelData.action)
                        }
                    }
                }
            }
        }
    }

    // Central identity area
    Column {
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -8
        spacing: 8
        Image {
            id: centerLogoImage
            anchors.horizontalCenter: parent.horizontalCenter
            source: "file:///usr/share/harpy/hde/harpy-mark.svg"
            width: 126
            height: 106
            fillMode: Image.PreserveAspectFit
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "HARPY"
            color: "#eef5ef"
            font.pixelSize: Math.max(42, Math.min(76, root.width / 17))
            font.bold: true
            font.letterSpacing: 9
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "DESKTOP ENVIRONMENT"
            color: "#a8ff48"
            font.pixelSize: 22
            font.bold: true
            font.letterSpacing: 8
        }
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            width: 330
            height: 2
            color: "#70a8ff48"
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "CIBERDEFESA  •  INTELIGÊNCIA  •  ANÁLISE  •  LIBERDADE"
            color: "#d5e1d8"
            font.pixelSize: 11
            font.letterSpacing: 2
        }
        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "BRASIL"
            color: "#81a78b"
            font.pixelSize: 10
            font.letterSpacing: 5
        }
    }

    // Launcher panel
    Rectangle {
        id: launcher
        visible: root.menuOpen
        anchors.left: rail.right
        anchors.leftMargin: 14
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 86
        width: Math.min(390, root.width * 0.31)
        height: Math.min(610, root.height - 125)
        radius: 16
        color: "#f00a100d"
        border.color: "#8097df36"
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 18
            spacing: 12
            RowLayout {
                Image {
                    id: launcherLogoImage
                    source: "file:///usr/share/harpy/hde/harpy-mark.svg"
                    Layout.preferredWidth: 46
                    Layout.preferredHeight: 46
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    Text { text: "HARPY"; color: "#f0f5f0"; font.pixelSize: 17; font.bold: true }
                    Text { text: "Estação de ciberdefesa"; color: "#a8b6aa"; font.pixelSize: 11 }
                }
                Text { text: "⚙"; color: "#a8ff48"; font.pixelSize: 22 }
            }
            TextField {
                id: searchField
                Layout.fillWidth: true
                placeholderText: "Buscar ferramentas e aplicativos..."
                color: "#e9f1eb"
                placeholderTextColor: "#85958a"
                background: Rectangle {
                    color: "#a9111913"
                    radius: 8
                    border.color: "#5574a13d"
                }
            }
            Text { text: "FERRAMENTAS PRINCIPAIS"; color: "#a8ff48"; font.pixelSize: 10; font.bold: true; font.letterSpacing: 2 }
            GridLayout {
                Layout.fillWidth: true
                columns: 2
                rowSpacing: 8
                columnSpacing: 8
                Repeater {
                    model: [
                        {name: "HARPY Terminal", detail: "Terminal seguro", glyph: ">_", app: "terminal"},
                        {name: "Arquivos", detail: "Gerenciador de arquivos", glyph: "▣", app: "files"},
                        {name: "Monitor do Sistema", detail: "Processos e recursos", glyph: "▥", app: "monitor"},
                        {name: "Conexões de Rede", detail: "NetworkManager", glyph: "◎", app: "network"},
                        {name: "Segurança HARPY", detail: "Estado do sistema", glyph: "⬡", app: "security"},
                        {name: "Status HARPY CORE", detail: "Diagnóstico local", glyph: "◈", app: "status"},
                        {name: "HORÚS AI", detail: "Assistente SOC e matemática", glyph: "✦", app: "horus"},
                        {name: "ANTSPY", detail: "Visibilidade local e evidências", glyph: "◉", app: "antspy"},
                        {name: "HPM", detail: "Pacotes Debian e atualizações", glyph: "▤", app: "packages"},
                        {name: "Security Arsenal", detail: "Ferramentas defensivas", glyph: "⬡", app: "arsenal"},
                        {name: "WINBRIDGE", detail: "Compatibilidade Windows opcional", glyph: "⊞", app: "winbridge"}
                    ]
                    delegate: Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 68
                        radius: 9
                        color: "#68131e16"
                        border.color: "#456c9b36"
                        visible: searchField.text.length === 0
                                 || (modelData.name + " " + modelData.detail).toLowerCase().indexOf(searchField.text.toLowerCase()) >= 0
                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 10
                            Text { text: modelData.glyph; color: "#a8ff48"; font.pixelSize: 22 }
                            ColumnLayout {
                                Layout.fillWidth: true
                                Text { text: modelData.name; color: "#edf4ee"; font.pixelSize: 11; font.bold: true; elide: Text.ElideRight }
                                Text { text: modelData.detail; color: "#9eb0a2"; font.pixelSize: 9; elide: Text.ElideRight }
                            }
                        }
                        MouseArea {
                            anchors.fill: parent
                            onClicked: {
                                if (modelData.app === "horus")
                                    root.toggleHorusPanel()
                                else
                                    systemInfo.launchApplication(modelData.app)
                            }
                        }
                    }
                }
            }
            Item { Layout.fillHeight: true }
            Rectangle { Layout.fillWidth: true; height: 1; color: "#456c9b36" }
            Text {
                text: root.statusMessage
                color: "#9eb0a2"
                font.pixelSize: 10
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }
    }


    // Embedded HORÚS chat. Model requests are handled by a fixed, bounded CLI bridge.
    Rectangle {
        id: horusPanel
        visible: root.horusPanelOpen
        z: 40
        anchors.right: parent.right
        anchors.rightMargin: 18
        anchors.top: topBar.bottom
        anchors.topMargin: 12
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 88
        width: Math.min(470, root.width * 0.42)
        radius: 16
        color: "#f00a100d"
        border.color: "#8097df36"

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 10

            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    Layout.fillWidth: true
                    Text { text: "HORÚS AI"; color: "#a8ff48"; font.pixelSize: 17; font.bold: true }
                    Text {
                        text: root.horusMode === "general"
                              ? "Assistente geral • Engenharia • Matemática • Pesquisa"
                              : "Analista SOC • Evidências • Resposta defensiva"
                        color: "#a8b6aa"
                        font.pixelSize: 10
                    }
                }
                ComboBox {
                    id: horusModeSelector
                    Layout.preferredWidth: 96
                    model: ["Geral", "SOC"]
                    currentIndex: root.horusMode === "soc" ? 1 : 0
                    enabled: !systemInfo.horusBusy
                    onActivated: function(index) {
                        root.setHorusMode(index === 1 ? "soc" : "general")
                    }
                }
                Button {
                    text: "×"
                    onClicked: {
                        root.horusPanelOpen = false
                        root.systemPanelOpen = true
                    }
                }
            }

            ScrollView {
                id: horusScroll
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                TextArea {
                    width: horusScroll.width
                    readOnly: true
                    selectByMouse: true
                    wrapMode: TextEdit.Wrap
                    text: root.horusTranscript
                    color: "#e5eee7"
                    font.pixelSize: 12
                    background: Rectangle { color: "#a8070d09"; radius: 8 }
                }
            }

            TextArea {
                id: horusInput
                Layout.fillWidth: true
                Layout.preferredHeight: 76
                placeholderText: root.horusMode === "soc" ? "Descreva um alerta ou evidência para análise..." : "Converse com HORÚS sobre qualquer assunto..."
                color: "#e9f1eb"
                placeholderTextColor: "#85958a"
                wrapMode: TextEdit.Wrap
                background: Rectangle {
                    color: "#a9111913"
                    radius: 8
                    border.color: "#5574a13d"
                }
                Keys.onReturnPressed: function(event) {
                    if (!(event.modifiers & Qt.ShiftModifier)) {
                        root.sendHorusMessage()
                        event.accepted = true
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                Button {
                    text: systemInfo.horusBusy ? "Analisando..." : "Enviar"
                    enabled: !systemInfo.horusBusy && horusInput.text.trim().length > 0
                    onClicked: root.sendHorusMessage()
                }
                Button {
                    text: "Conectar ChatGPT"
                    enabled: !systemInfo.horusBusy
                    onClicked: systemInfo.launchApplication("horus-auth")
                }
                Item { Layout.fillWidth: true }
                Text {
                    text: systemInfo.horusBusy ? "Processando localmente/online conforme configuração" : "Ações no sistema desativadas"
                    color: "#8fa193"
                    font.pixelSize: 9
                }
            }
        }
    }

    // Live system and security telemetry panel
    Rectangle {
        id: systemPanel
        visible: root.systemPanelOpen
        anchors.right: parent.right
        anchors.rightMargin: 18
        anchors.top: topBar.bottom
        anchors.topMargin: 18
        width: Math.min(310, root.width * 0.24)
        height: Math.min(470, root.height - 130)
        radius: 15
        color: "#f009100c"
        border.color: "#8097df36"
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 17
            spacing: 13
            Text { text: "PAINEL DO SISTEMA"; color: "#eef5ef"; font.pixelSize: 13; font.bold: true; font.letterSpacing: 1 }
            RowLayout {
                Layout.fillWidth: true
                Repeater {
                    model: ["CPU", "RAM", "RAIZ"]
                    delegate: ColumnLayout {
                        property int metricValue: index === 0 ? systemInfo.cpuUsage
                                                 : index === 1 ? systemInfo.memoryUsage
                                                 : systemInfo.diskUsage
                        Layout.fillWidth: true
                        spacing: 5
                        Rectangle {
                            Layout.alignment: Qt.AlignHCenter
                            width: 68
                            height: 68
                            radius: 34
                            color: "#18241c"
                            border.width: 5
                            border.color: "#a8ff48"
                            Text {
                                anchors.centerIn: parent
                                text: metricValue + "%"
                                color: "#f3f7f3"
                                font.pixelSize: 14
                                font.bold: true
                            }
                        }
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: modelData
                            color: "#a8b6aa"
                            font.pixelSize: 9
                        }
                    }
                }
            }
            Rectangle { Layout.fillWidth: true; height: 1; color: "#456c9b36" }
            Text { text: "MEMÓRIA"; color: "#a8ff48"; font.pixelSize: 10; font.bold: true }
            Text { text: systemInfo.memoryLabel; color: "#dce7de"; font.pixelSize: 12 }
            Text { text: "ARMAZENAMENTO /"; color: "#a8ff48"; font.pixelSize: 10; font.bold: true }
            Text { text: systemInfo.diskLabel; color: "#dce7de"; font.pixelSize: 12 }
            Text { text: "TEMPO DE ATIVIDADE"; color: "#a8ff48"; font.pixelSize: 10; font.bold: true }
            Text { text: systemInfo.uptimeLabel; color: "#dce7de"; font.pixelSize: 12 }
            Rectangle { Layout.fillWidth: true; height: 1; color: "#456c9b36" }
            Text { text: "SERVIÇOS DE SEGURANÇA"; color: "#eef5ef"; font.pixelSize: 12; font.bold: true }
            RowLayout {
                Text { text: "Firewall nftables"; color: "#c5d2c9"; font.pixelSize: 11; Layout.fillWidth: true }
                Text { text: systemInfo.firewallActive ? "SERVIÇO ATIVO" : "INATIVO"; color: systemInfo.firewallActive ? "#a8ff48" : "#ffbd57"; font.pixelSize: 10; font.bold: true }
            }
            RowLayout {
                Text { text: "AppArmor"; color: "#c5d2c9"; font.pixelSize: 11; Layout.fillWidth: true }
                Text { text: systemInfo.appArmorActive ? "SERVIÇO ATIVO" : "INATIVO"; color: systemInfo.appArmorActive ? "#a8ff48" : "#ffbd57"; font.pixelSize: 10; font.bold: true }
            }
            Item { Layout.fillHeight: true }
            Text { text: "Estado dos serviços • não é auditoria completa"; color: "#829487"; font.pixelSize: 9 }
        }
    }

    // Bottom dock
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 16
        width: 500
        height: 58
        radius: 16
        color: "#ed090f0c"
        border.color: "#8397df36"
        Row {
            anchors.centerIn: parent
            spacing: 12
            Repeater {
                model: [
                    {glyph: "H", app: "menu"},
                    {glyph: ">_", app: "terminal"},
                    {glyph: "▣", app: "files"},
                    {glyph: "◎", app: "network"},
                    {glyph: "⬡", app: "security"},
                    {glyph: "▥", app: "monitor"},
                    {glyph: "⚙", app: "status"}
                ]
                delegate: Rectangle {
                    width: 43
                    height: 43
                    radius: 9
                    color: "#1b2b20"
                    Text { anchors.centerIn: parent; text: modelData.glyph; color: "#a8ff48"; font.pixelSize: 19; font.bold: true }
                    MouseArea {
                        anchors.fill: parent
                        onClicked: {
                            if (modelData.app === "menu")
                                root.menuOpen = !root.menuOpen
                            else
                                systemInfo.launchApplication(modelData.app)
                        }
                    }
                }
            }
        }
    }

    // Small panel visibility control
    Rectangle {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.rightMargin: 18
        anchors.bottomMargin: 18
        width: 42
        height: 42
        radius: 10
        color: "#d10d1710"
        border.color: "#6d97df36"
        Text { anchors.centerIn: parent; text: "▤"; color: "#a8ff48"; font.pixelSize: 19 }
        MouseArea {
            anchors.fill: parent
            onClicked: root.systemPanelOpen = !root.systemPanelOpen
        }
    }
}
