#!/usr/bin/env python3
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HDE = ROOT / "hde"
required = [
    HDE / "CMakeLists.txt", HDE / "src/main.cpp", HDE / "src/SystemInfo.h",
    HDE / "src/SystemInfo.cpp", HDE / "qml/Main.qml",
    HDE / "assets/harpy-mark.svg", HDE / "assets/harpy-wallpaper.svg",
    HDE / "data/harpy-hde.desktop", HDE / "data/harpy-hde-session",
    HDE / "data/labwc/autostart", HDE / "data/labwc/rc.xml",
]
for path in required:
    assert path.is_file(), f"Missing HDE source file: {path.relative_to(ROOT)}"

cmake = (HDE / "CMakeLists.txt").read_text(encoding="utf-8")
main_cpp = (HDE / "src/main.cpp").read_text(encoding="utf-8")
backend = (HDE / "src/SystemInfo.cpp").read_text(encoding="utf-8")
qml = (HDE / "qml/Main.qml").read_text(encoding="utf-8")
session = (HDE / "data/harpy-hde.desktop").read_text(encoding="utf-8")
session_script = (HDE / "data/harpy-hde-session").read_text(encoding="utf-8")
autostart = (HDE / "data/labwc/autostart").read_text(encoding="utf-8")
packages = (ROOT / "config/package-lists/harpy-hde.list.chroot").read_text(encoding="utf-8")
hook = (ROOT / "config/hooks/live/0300-harpy-hde-build.hook.chroot").read_text(encoding="utf-8")
configure = (ROOT / "scripts/configure-live-build.sh").read_text(encoding="utf-8")

assert "find_package(Qt6" in cmake and "Qt6::Quick" in cmake and "Qt6::QuickControls2" in cmake
assert "qt_add_qml_module" in cmake and "qml/Main.qml" in cmake
assert "setContextProperty" in main_cpp and "systemInfo" in main_cpp
assert "QProcess::startDetached" in backend
assert "is-active" in backend and "/proc/meminfo" in backend and "/proc/stat" in backend
assert "probeService" in backend and "process->start(systemctl" in backend
assert "QProcess::execute" not in backend, "Service telemetry must not block the HDE UI thread."
assert "import QtQuick.Controls" in qml and "import QtQuick.Layouts" in qml
assert all("letterSpacing:" not in line or "font.letterSpacing:" in line for line in qml.splitlines()), "Use font.letterSpacing, never a bare Text.letterSpacing property"
assert "harpy-wallpaper.svg" in qml and "harpy-mark.svg" in qml
assert 'model: ["CPU", "RAM", "RAIZ"]' in qml
assert "SERVIÇOS DE SEGURANÇA" in qml and "SERVIÇO ATIVO" in qml
assert "WIFI" not in qml
assert "Harpia harpyja" in (HDE / "assets/harpy-wallpaper.svg").read_text(encoding="utf-8")
assert ".section(" not in backend
assert "HARPY_HDE_SMOKE_TEST" in main_cpp
assert 'setContextProperty(QStringLiteral("harpySmokeTest"), smokeTest)' in main_cpp
assert "QTimer::singleShot" in main_cpp
assert "HARPY_HDE_SMOKE_OK: 4 SVG images loaded" in qml
assert "Image.Ready" in qml
for image_id in ("wallpaperImage", "topLogoImage", "centerLogoImage", "launcherLogoImage"):
    assert f"id: {image_id}" in qml
assert "if (!QFileInfo::exists(systemctl))" in backend
for svg in (HDE / "assets").glob("*.svg"):
    ET.parse(svg)

assert "Exec=/usr/bin/harpy-hde-session" in session
assert "setDesktopFileName" in main_cpp
assert "exec /usr/bin/labwc" in session_script
assert "exec /usr/bin/harpy-hde" in autostart
labwc_xml = ET.parse(HDE / "data/labwc/rc.xml").getroot()
assert labwc_xml.find("./windowRules/windowRule[@identifier='harpy-hde']/action[@name='ToggleAlwaysOnBottom']") is not None
assert "labwc" in packages and "qt6-wayland" in packages
assert "lxqt-policykit" in packages and "lxqt-policykit-agent" in autostart
assert "qt6-base-dev" in packages and "qt6-declarative-dev" in packages
assert "qt6-svg-plugins" in packages, "The installed HDE image must include Qt SVG image support."
assert "qt6-svg-plugins" in (ROOT / ".github/workflows/harpy-core-check.yml").read_text(encoding="utf-8"), "The CI QML smoke environment must include the Qt SVG plugin."
assert "cmake --build" in hook and "apt-get purge" in hook
assert 'cp -a "$ROOT/hde/." "$HDE_SOURCE/"' in configure
assert "xfce" in (ROOT / "config/includes.chroot/etc/lightdm/lightdm.conf.d/50-harpy-live.conf").read_text(encoding="utf-8").lower()

for allowed in ['"terminal"', '"files"', '"monitor"', '"network"', '"audio"', '"status"', '"security"', '"horus"', '"antspy"', '"packages"', '"arsenal"', '"winbridge"']:
    assert f"appId == QStringLiteral({allowed})" in backend
assert "system(" not in backend
assert 'name: "HORÚS AI"' in qml and 'action: "horus"' in qml
assert 'name: "ANTSPY"' in qml and 'name: "HPM"' in qml
assert 'app: "antspy"' in qml and 'app: "packages"' in qml and 'app: "arsenal"' in qml
assert "QProcess::startDetached(program, arguments)" in backend
assert "void SystemInfo::askHorus" in backend and 'process->setArguments({QStringLiteral("ask"), QStringLiteral("--mode"), mode})' in backend
assert "horusBusyChanged" in backend and "horusOutputLimitExceeded" in backend
assert 'appId == QStringLiteral("horus-auth")' in backend
assert 'id: horusPanel' in qml and 'systemInfo.askHorus(payload, root.horusMode)' in qml
assert 'property string horusMode: "general"' in qml
assert 'function setHorusMode(mode)' in qml and 'id: horusModeSelector' in qml
header = (HDE / "src/SystemInfo.h").read_text(encoding="utf-8")
assert "askHorus(const QString &prompt, const QString &mode)" in header
assert 'mode != QStringLiteral("general")' in backend and 'mode != QStringLiteral("soc")' in backend
assert 'Conectar ChatGPT' in qml and 'systemInfo.launchApplication("horus-auth")' in qml
assert 'name: "WINBRIDGE"' in qml and 'app: "winbridge"' in qml
assert "message.length > 8000" in qml and "slice(-60000)" in qml
print("HARPY HDE static checks passed.")
