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

if [[ ! "$CODENAME" =~ ^[a-z][a-z0-9-]*$ ]]; then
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

mkdir -p "$BUILD_DIR"
cd "$BUILD_DIR"

# Remove only generated option files. Do not purge downloaded caches or chroot.
rm -f config/binary config/bootstrap config/chroot config/common config/source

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
    --bootappend-live "boot=live components apparmor=1 audit=1" \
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

# Set the CLI executable bit in build/. GitHub contents files are normally 0644.
HARPYCTL="$TARGET_CONFIG/includes.chroot/usr/bin/harpyctl"
if [[ -f "$HARPYCTL" ]]; then
    chmod 0755 "$HARPYCTL"
fi
for launcher in antspy hpm harpy-arsenal harpy-winbridge; do
    path="$TARGET_CONFIG/includes.chroot/usr/bin/$launcher"
    if [[ -f "$path" ]]; then
        chmod 0755 "$path"
    else
        echo "Required HARPY launcher is missing: $launcher" >&2
        exit 1
    fi
done
HARPY_INSTALLER="$TARGET_CONFIG/includes.chroot/usr/bin/harpy-installer"
if [[ -f "$HARPY_INSTALLER" ]]; then
    chmod 0755 "$HARPY_INSTALLER"
fi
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
if [[ ! -s "$ROOT/horus/chatgpt_plan.py" ]]; then
    echo "HORÚS ChatGPT plan bridge source is missing." >&2
    exit 1
fi
install -m 0644 "$ROOT/horus/chatgpt_plan.py" "$HORUS_TARGET/chatgpt_plan.py"
test -s "$HORUS_TARGET/chatgpt_plan.py"

WINBRIDGE_TARGET="$TARGET_CONFIG/includes.chroot/usr/lib/harpy/winbridge"
mkdir -p "$WINBRIDGE_TARGET"
install -m 0644 "$ROOT/winbridge/winbridge.py" "$WINBRIDGE_TARGET/winbridge.py"
test -s "$WINBRIDGE_TARGET/winbridge.py"
HORUS_LAUNCHER="$TARGET_CONFIG/includes.chroot/usr/bin/horus"
if [[ -f "$HORUS_LAUNCHER" ]]; then chmod 0755 "$HORUS_LAUNCHER"; else
    echo "HORÚS launcher is missing from chroot overlay." >&2
    exit 1
fi

# Enable baseline services in the staged root filesystem. Their package unit
# files will exist once live-build installs the packages, before first boot.
WANTS="$TARGET_CONFIG/includes.chroot/etc/systemd/system/multi-user.target.wants"
TIMERS="$TARGET_CONFIG/includes.chroot/etc/systemd/system/timers.target.wants"
mkdir -p "$WANTS" "$TIMERS"
for unit in NetworkManager.service nftables.service apparmor.service auditd.service systemd-timesyncd.service; do
    ln -sfn "/usr/lib/systemd/system/$unit" "$WANTS/$unit"
done
ln -sfn /usr/lib/systemd/system/harpy-core-health.timer "$TIMERS/harpy-core-health.timer"

echo
echo "HARPY CORE configuration staged at: $TARGET_CONFIG"
echo "Review package availability and generated settings before building."
echo "This step does not generate an ISO or modify host disks."
