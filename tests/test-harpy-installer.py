#!/usr/bin/env python3
"""Static parser and integration checks for HARPY INSTALLER source files."""
from __future__ import annotations

import pathlib
import sys
import xml.etree.ElementTree as ET

try:
    import yaml
except ImportError as exc:
    raise SystemExit("PyYAML is required: install python3-yaml") from exc

root = pathlib.Path(__file__).resolve().parents[1]
base = root / "config/includes.chroot/etc/calamares"
required = [
    base / "settings.conf",
    base / "modules/partition.conf",
    base / "modules/unpackfs.conf",
    base / "modules/packages-remove-live.conf",
    base / "modules/fstab.conf",
    base / "modules/grubcfg.conf",
    base / "branding/harpy/branding.desc",
]
for path in required:
    if not path.is_file():
        raise SystemExit(f"Missing required file: {path.relative_to(root)}")

def load_yaml(path: pathlib.Path):
    with path.open(encoding="utf-8") as stream:
        return yaml.safe_load(stream)

settings = load_yaml(base / "settings.conf")
assert settings["branding"] == "harpy"
assert settings["prompt-install"] is True
assert settings["disable-cancel-during-exec"] is True

shown = [
    module
    for section in settings["sequence"]
    if "show" in section
    for module in section["show"]
]
executed = [
    module
    for section in settings["sequence"]
    if "exec" in section
    for module in section["exec"]
]
for module in ("welcome", "locale", "keyboard", "partition", "users", "summary"):
    assert module in shown, f"Missing user-facing module: {module}"
for module in (
    "partition", "mount", "unpackfs", "packages@remove-live", "machineid",
    "localecfg", "luksbootkeyfile", "fstab", "initramfscfg", "initramfs",
    "grubcfg", "users", "displaymanager", "networkcfg", "bootloader", "umount",
):
    assert module in executed, f"Missing execution module: {module}"

# LUKS keyfile ordering is security- and boot-critical: Calamares must create
# the keyfile before fstab writes crypttab, then build initramfs and GRUB config.
assert executed.index("luksbootkeyfile") < executed.index("fstab")
assert executed.index("fstab") < executed.index("initramfs")
assert executed.index("initramfs") < executed.index("grubcfg")
assert executed.index("grubcfg") < executed.index("bootloader")

fstab_config = (base / "modules/fstab.conf").read_text(encoding="utf-8")
grub_config = (base / "modules/grubcfg.conf").read_text(encoding="utf-8")
assert "crypttabOptions: \"luks,keyscript=/bin/cat\"" in fstab_config
assert 'GRUB_ENABLE_CRYPTODISK: "y"' in grub_config

instances = settings.get("instances", [])
assert any(
    item.get("module") == "packages"
    and item.get("id") == "remove-live"
    and item.get("config") == "packages-remove-live.conf"
    for item in instances
), "Live package-removal instance is missing"

partition = load_yaml(base / "modules/partition.conf")
assert partition["defaultPartitionTableType"] == "gpt"
assert partition["defaultFileSystemType"] == "ext4"
assert partition["luksGeneration"] == "luks1"
assert partition["preCheckEncryption"] is False
assert partition["showNotEncryptedBootMessage"] is True
assert partition["enableLuksAutomatedPartitioning"] is True

unpack = load_yaml(base / "modules/unpackfs.conf")
assert unpack["unpack"][0]["sourcefs"] == "squashfs"
assert unpack["unpack"][0]["source"].endswith("/live/filesystem.squashfs")

packages = load_yaml(base / "modules/packages-remove-live.conf")
assert packages["backend"] == "apt"
assert any("^live-" in pattern for operation in packages["operations"] for pattern in operation.get("remove", []))

branding = load_yaml(base / "branding/harpy/branding.desc")
assert branding["componentName"] == "harpy"
assert branding["uploadServer"]["type"] == "none"
assert branding["strings"]["productName"] == "HARPY OS"

for name in (
    "harpy-mark.svg", "harpy-logo.svg", "harpy-banner.svg",
    "harpy-welcome.svg", "slide-welcome.svg", "slide-storage.svg", "slide-security.svg",
):
    image = base / "branding/harpy" / name
    assert image.is_file(), f"Missing branding asset: {name}"
    ET.parse(image)

icon = root / "config/includes.chroot/usr/share/icons/hicolor/scalable/apps/harpy-installer.svg"
ET.parse(icon)

launcher = root / "config/includes.chroot/usr/bin/harpy-installer"
assert launcher.is_file()
assert "pkexec" in launcher.read_text(encoding="utf-8")
assert "/run/live/medium/live/filesystem.squashfs" in launcher.read_text(encoding="utf-8")

hook = root / "config/hooks/live/0200-harpy-installer-setup.hook.chroot"
assert hook.is_file()
assert "graphical.target.wants/lightdm.service" in hook.read_text(encoding="utf-8")

print("[PASS] HARPY Calamares YAML configuration parses")
print("[PASS] Installer sequence, confirmation, LUKS default, package removal, branding and assets")
print("[PASS] Live launcher and graphical-session hook integration")
