import QtQuick
import QtQuick.Controls
import QtQuick.Window

ApplicationWindow {
    id: root
    visible: true
    visibility: Window.FullScreen
    flags: Qt.FramelessWindowHint
    color: "#050907"
    title: "HARPY OS — HDE"

    // The reference screenshot is the visual contract for this shell.
    // Install the user's original HARPY desktop image at this path.
    property url referenceWallpaper: "file:///usr/share/harpy/hde/harpy-desktop-reference.webp"
    property bool referenceReady: referenceImage.status === Image.Ready
    property string statusMessage: ""

    function showStatus(message) {
        statusMessage = message
        statusTimer.restart()
    }

    Image {
        id: referenceImage
        anchors.fill: parent
        source: root.referenceWallpaper
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        visible: false
    }

    Image {
        id: referenceFallback
        anchors.fill: parent
        source: "file:///usr/share/harpy/hde/harpy-wallpaper.svg"
        fillMode: Image.PreserveAspectCrop
        visible: !root.referenceReady
    }

    Image {
        anchors.fill: parent
        source: root.referenceWallpaper
        fillMode: Image.PreserveAspectFit
        visible: root.referenceReady
        asynchronous: true
    }

    // The artwork has a 1672:941 canvas. The hit map follows that canvas,
    // preserving the original placement and proportions on 16:9 displays.
    Item {
        id: hitMap
        width: Math.min(root.width, root.height * 1672 / 941)
        height: width * 941 / 1672
        anchors.centerIn: parent
        property real sx: width / 1672
        property real sy: height / 941

        function launch(id) {
            if (id === "menu") {
                root.showStatus("Menu HARPY")
                return
            }
            if (!systemInfo.launchApplication(id))
                root.showStatus("Não foi possível abrir: " + id)
            else
                root.showStatus("Abrindo " + id)
        }

        // Left rail — positions match the supplied reference image.
        Repeater {
            model: [
                {x: 7, y: 104, w: 62, h: 58, app: "menu", tip: "HARPY"},
                {x: 7, y: 164, w: 62, h: 58, app: "menu", tip: "Início"},
                {x: 7, y: 224, w: 62, h: 58, app: "terminal", tip: "Terminal"},
                {x: 7, y: 284, w: 62, h: 58, app: "files", tip: "Arquivos"},
                {x: 7, y: 344, w: 62, h: 58, app: "network", tip: "Rede"},
                {x: 7, y: 404, w: 62, h: 58, app: "security", tip: "Segurança"},
                {x: 7, y: 464, w: 62, h: 58, app: "monitor", tip: "Monitor"},
                {x: 7, y: 524, w: 62, h: 58, app: "arsenal", tip: "Arsenal"},
                {x: 7, y: 584, w: 62, h: 58, app: "status", tip: "Sistema"},
                {x: 7, y: 644, w: 62, h: 58, app: "horus", tip: "HORÚS AI"},
                {x: 7, y: 752, w: 62, h: 64, app: "files", tip: "Lixeira"}
            ]
            delegate: MouseArea {
                x: modelData.x * hitMap.sx
                y: modelData.y * hitMap.sy
                width: modelData.w * hitMap.sx
                height: modelData.h * hitMap.sy
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: hitMap.launch(modelData.app)
                ToolTip.visible: containsMouse
                ToolTip.text: modelData.tip
            }
        }

        // Launcher: first column categories and second column featured apps.
        Repeater {
            model: [
                {x: 88, y: 380, w: 208, h: 35, app: "arsenal"},
                {x: 88, y: 415, w: 208, h: 34, app: "arsenal"},
                {x: 88, y: 449, w: 208, h: 34, app: "horus"},
                {x: 88, y: 483, w: 208, h: 34, app: "security"},
                {x: 88, y: 517, w: 208, h: 34, app: "arsenal"},
                {x: 88, y: 551, w: 208, h: 34, app: "terminal"},
                {x: 88, y: 585, w: 208, h: 34, app: "files"},
                {x: 88, y: 619, w: 208, h: 34, app: "files"},
                {x: 88, y: 653, w: 208, h: 34, app: "files"},
                {x: 88, y: 687, w: 208, h: 34, app: "status"},
                {x: 88, y: 721, w: 208, h: 34, app: "status"},
                {x: 88, y: 755, w: 208, h: 30, app: "status"},
                {x: 304, y: 382, w: 246, h: 48, app: "arsenal"},
                {x: 304, y: 430, w: 246, h: 48, app: "horus"},
                {x: 304, y: 478, w: 246, h: 48, app: "security"},
                {x: 304, y: 526, w: 246, h: 48, app: "terminal"},
                {x: 304, y: 574, w: 246, h: 48, app: "arsenal"},
                {x: 304, y: 622, w: 246, h: 48, app: "terminal"},
                {x: 304, y: 670, w: 246, h: 48, app: "monitor"},
                {x: 304, y: 718, w: 246, h: 48, app: "security"},
                {x: 304, y: 766, w: 246, h: 40, app: "status"}
            ]
            delegate: MouseArea {
                x: modelData.x * hitMap.sx
                y: modelData.y * hitMap.sy
                width: modelData.w * hitMap.sx
                height: modelData.h * hitMap.sy
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: hitMap.launch(modelData.app)
            }
        }

        // Search field: clicking it opens the native application finder/terminal.
        MouseArea {
            x: 96 * hitMap.sx; y: 335 * hitMap.sy
            width: 440 * hitMap.sx; height: 38 * hitMap.sy
            cursorShape: Qt.PointingHandCursor
            onClicked: hitMap.launch("arsenal")
        }

        // Right system panel opens the native system monitor or security status.
        MouseArea {
            x: 1313 * hitMap.sx; y: 55 * hitMap.sy
            width: 326 * hitMap.sx; height: 220 * hitMap.sy
            cursorShape: Qt.PointingHandCursor
            onClicked: hitMap.launch("monitor")
        }
        MouseArea {
            x: 1313 * hitMap.sx; y: 278 * hitMap.sy
            width: 326 * hitMap.sx; height: 130 * hitMap.sy
            cursorShape: Qt.PointingHandCursor
            onClicked: hitMap.launch("security")
        }
        MouseArea {
            x: 1313 * hitMap.sx; y: 410 * hitMap.sy
            width: 326 * hitMap.sx; height: 45 * hitMap.sy
            cursorShape: Qt.PointingHandCursor
            onClicked: hitMap.launch("horus")
        }

        // File manager window.
        MouseArea {
            x: 1108 * hitMap.sx; y: 475 * hitMap.sy
            width: 532 * hitMap.sx; height: 340 * hitMap.sy
            cursorShape: Qt.PointingHandCursor
            onClicked: hitMap.launch("files")
        }

        // Bottom dock.
        Repeater {
            model: [
                {x: 490, app: "menu"}, {x: 588, app: "terminal"},
                {x: 655, app: "files"}, {x: 720, app: "network"},
                {x: 785, app: "security"}, {x: 850, app: "monitor"},
                {x: 915, app: "arsenal"}, {x: 980, app: "status"},
                {x: 1045, app: "status"}, {x: 1110, app: "status"}
            ]
            delegate: MouseArea {
                x: modelData.x * hitMap.sx
                y: 838 * hitMap.sy
                width: 62 * hitMap.sx
                height: 68 * hitMap.sy
                cursorShape: Qt.PointingHandCursor
                onClicked: hitMap.launch(modelData.app)
            }
        }
    }

    // Keyboard shortcuts remain available even when the reference art is shown.
    Shortcut { sequence: "Meta"; onActivated: hitMap.launch("menu") }
    Shortcut { sequence: "Meta+Return"; onActivated: hitMap.launch("terminal") }
    Shortcut { sequence: "Meta+E"; onActivated: hitMap.launch("files") }

    Rectangle {
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.leftMargin: 12
        anchors.bottomMargin: 10
        radius: 5
        color: "#d9000906"
        visible: root.statusMessage.length > 0
        width: statusText.implicitWidth + 18
        height: 25
        Text {
            id: statusText
            anchors.centerIn: parent
            text: root.statusMessage
            color: "#a8ff48"
            font.pixelSize: 10
        }
        Timer {
            id: statusTimer
            interval: 2200
            repeat: false
            onTriggered: root.statusMessage = ""
        }
    }
}
