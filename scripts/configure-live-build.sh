#!/usr/bin/env bash
# Generate the Debian Live build workspace from version-controlled HARPY CORE.
# Usage: bash scripts/configure-live-build.sh [trixie]
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
CODENAME="${1:-trixie}"
BUILD_DIR="$ROOT/build"
SOURCE_CONFIG="$ROOT/config"
TARGET_CONFIG="$BUILD_DIR/config"
SOURCE_HOOKS="$SOURCE_CONFIG/hooks/live"
TARGET_HOOKS="$TARGET_CONFIG/hooks/live"

if [[ "$CODENAME" != trixie || $# -gt 1 ]]; then
    echo "Invalid Debian codename: $CODENAME" >&2
    exit 2
fi
if ! command -v lb >/dev/null 2>&1; then
    echo "live-build (command: lb) is not installed." >&2
    exit 1
fi
if [[ ! -s "$SOURCE_CONFIG/package-lists/harpy-core.list.chroot" ]]; then
    echo "HARPY CORE package list is missing." >&2
    exit 1
fi
if [[ ! -d "$SOURCE_CONFIG/includes.chroot" ]]; then
    echo "HARPY CORE chroot overlay is missing." >&2
    exit 1
fi
if [[ ! -d "$SOURCE_HOOKS" ]]; then
    echo "HARPY CORE live-build hooks are missing." >&2
    exit 1
fi

if [[ -L "$BUILD_DIR" || -e "$BUILD_DIR/config" || -L "$BUILD_DIR/config" ||
      -d "$BUILD_DIR/chroot" || -d "$BUILD_DIR/.build" ]]; then
    echo "Use a fresh workspace. Existing build state will not be overwritten." >&2
    exit 1
fi
if [[ -d "$BUILD_DIR" && -n "$(find "$BUILD_DIR" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
    echo "build/ must be empty for a clean build." >&2
    exit 1
fi
mkdir -p "$BUILD_DIR"
cd "$BUILD_DIR"

echo "Configuring HARPY OS for Debian ${CODENAME} (amd64)."
echo "Requested boot targets: BIOS + UEFI; signed UEFI chain requested."
lb config \
    --mode debian \
    --distribution "$CODENAME" \
    --architecture amd64 \
    --binary-image iso-hybrid \
    --bootloaders "grub-efi grub-pc" \
    --uefi-secure-boot enable \
    --archive-areas "main contrib non-free non-free-firmware" \
    --firmware-binary true \
    --firmware-chroot true \
    --initsystem systemd \
    --debian-installer none \
    --system live \
    --updates true \
    --bootappend-live "boot=live components locales=pt_BR.UTF-8 keyboard-layouts=br timezone=America/Sao_Paulo apparmor=1 audit=1" \
    --iso-application "HARPY OS" \
    --iso-publisher "HARPY OS Project" \
    --iso-volume "HARPY_OS"

# Merge the tracked project configuration into the generated live-build tree.
mkdir -p "$TARGET_CONFIG/package-lists" "$TARGET_CONFIG/includes.chroot" "$TARGET_HOOKS"
cp -a "$SOURCE_CONFIG/package-lists/." "$TARGET_CONFIG/package-lists/"
cp -a "$SOURCE_CONFIG/includes.chroot/." "$TARGET_CONFIG/includes.chroot/"
cp -a "$SOURCE_HOOKS/." "$TARGET_HOOKS/"

# Stage the native HDE source for its in-chroot build hook.
if [[ ! -f "$ROOT/hde/CMakeLists.txt" ]]; then
    echo "HARPY HDE source tree is missing." >&2
    exit 1
fi
HDE_SOURCE="$TARGET_CONFIG/includes.chroot/usr/src/harpy-hde"
mkdir -p "$HDE_SOURCE"
cp -a "$ROOT/hde/." "$HDE_SOURCE/"

# Avoid shipping stale generated Python bytecode.
find "$TARGET_CONFIG/includes.chroot" -type f -name '*.py[co]' -delete
for component in antspy hpm; do
    install -m 0644 "$ROOT/$component/$component.py" \
        "$TARGET_CONFIG/includes.chroot/usr/lib/harpy/$component/$component.py"
done

# Set the CLI executable bit in build/. GitHub contents files are normally 0644.
HARPYCTL="$TARGET_CONFIG/includes.chroot/usr/bin/harpyctl"
chmod 0755 "$HARPYCTL" "$TARGET_CONFIG/includes.chroot/usr/lib/harpy/harpy-core-health.sh"
for launcher in antspy hpm harpy-arsenal; do
    path="$TARGET_CONFIG/includes.chroot/usr/bin/$launcher"
    if [[ -f "$path" ]]; then
        chmod 0755 "$path"
    else
        echo "Required HARPY launcher is missing: $launcher" >&2
        exit 1
    fi
done
HARPY_INSTALLER="$TARGET_CONFIG/includes.chroot/usr/bin/harpy-installer"
chmod 0755 "$HARPY_INSTALLER"
for hook in "$TARGET_HOOKS"/*.hook.chroot; do
    # live-build also creates symlinks to its own system hooks; never chmod
    # those package-owned targets as the unprivileged builder.
    [[ -f "$hook" && ! -L "$hook" ]] && chmod 0755 "$hook"
done


# Stage the HORÚS orchestrator and SOC knowledge pack into the target image.
if [[ ! -s "$ROOT/horus/horus_core.py" || ! -s "$ROOT/horus/SOC_PLAYBOOKS.md" ]]; then
    echo "HORÚS AI source or SOC knowledge pack is missing." >&2
    exit 1
fi
HORUS_TARGET="$TARGET_CONFIG/includes.chroot/usr/lib/harpy/horus-ai"
mkdir -p "$HORUS_TARGET"
install -m 0644 "$ROOT/horus/horus_core.py" "$HORUS_TARGET/horus_core.py"
install -m 0644 "$ROOT/horus/SOC_PLAYBOOKS.md" "$HORUS_TARGET/SOC_PLAYBOOKS.md"
HORUS_LAUNCHER="$TARGET_CONFIG/includes.chroot/usr/bin/horus"
if [[ -f "$HORUS_LAUNCHER" ]]; then chmod 0755 "$HORUS_LAUNCHER"; else
    echo "HORÚS launcher is missing from chroot overlay." >&2
    exit 1
fi

# The chroot hook uses systemctl --root=/ enable after package installation.
lb config --validate
echo
echo "HARPY CORE configuration staged at: $TARGET_CONFIG"
echo "Review package availability and generated settings before building."
echo "This step does not generate an ISO or modify host disks."
