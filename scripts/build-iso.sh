#!/usr/bin/env bash
# Build the experimental HARPY Live ISO from a reviewed configuration.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="$ROOT/build"
LOG_DIR="$ROOT/logs"
ISO=""

if [[ "$(id -u)" -eq 0 ]]; then
    echo "Run as a normal user. The build step will use sudo for live-build." >&2
    exit 1
fi
if ! command -v lb >/dev/null 2>&1; then
    echo "live-build (command: lb) is not installed." >&2
    exit 1
fi
if ! command -v sudo >/dev/null 2>&1; then
    echo "sudo is required to run the live-build build stage as root." >&2
    exit 1
fi
if [[ ! -s "$BUILD_DIR/config/binary" ]]; then
    echo "Live-build configuration is missing." >&2
    echo "Run: bash scripts/configure-live-build.sh trixie" >&2
    exit 1
fi
if [[ ! -s "$BUILD_DIR/config/package-lists/harpy-core.list.chroot" ]]; then
    echo "HARPY CORE package list was not staged in build/config/package-lists." >&2
    echo "Re-run scripts/configure-live-build.sh before building." >&2
    exit 1
fi
if ! command -v sha256sum >/dev/null 2>&1; then
    echo "sha256sum is required to verify the output image." >&2
    exit 1
fi

for tool in python3 unsquashfs xorriso dpkg-query; do
    command -v "$tool" >/dev/null || { echo "Missing: $tool" >&2; exit 1; }
done

# live-build creates .build/ as configuration metadata during "lb config".
# That marker is expected after configure-live-build.sh and is not a previous
# binary build. Reject actual stage/output directories and unsafe symlinks.
if [[ -L "$BUILD_DIR" || -L "$BUILD_DIR/.build" ||
      ( -e "$BUILD_DIR/.build" && ! -d "$BUILD_DIR/.build" ) ||
      -L "$BUILD_DIR/chroot" || -e "$BUILD_DIR/chroot" ||
      -L "$BUILD_DIR/binary" || -e "$BUILD_DIR/binary" ]] ||
    compgen -G "$BUILD_DIR/*.iso" >/dev/null; then
    echo "Existing live-build output found. Use a fresh workspace." >&2
    exit 1
fi
mkdir -p "$LOG_DIR"
AVAILABLE_KB="$(df -Pk "$ROOT" | awk 'NR==2 {print $4}')"
if [[ -n "$AVAILABLE_KB" ]] && (( AVAILABLE_KB < 30 * 1024 * 1024 )); then
    echo "Less than 30 GiB is free on the build filesystem." >&2
    echo "Free space before building; do not continue on a nearly full disk." >&2
    exit 1
fi

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG_FILE="$LOG_DIR/harpy-live-build-$STAMP.log"
echo "HARPY OS experimental ISO build"
echo "Build directory: $BUILD_DIR"
echo "Log file: $LOG_FILE"
echo "The build downloads packages and consumes substantial disk space."
echo "The script operates inside the build workspace; it does not partition disks."

cd "$BUILD_DIR"
echo "Validating saved live-build configuration..."
lb config --validate

echo "Starting live-build with elevated privileges..."
if ! sudo lb build 2>&1 | tee "$LOG_FILE"; then
    echo "Build failed. Review $LOG_FILE. Use a clean tree before retrying." >&2
    exit 1
fi

# Never recursively change ownership inside the chroot or its mounts.
shopt -s nullglob
images=("$BUILD_DIR"/*.iso)
if (( ${#images[@]} != 1 )); then
    echo "Expected exactly one new ISO, found ${#images[@]}" >&2
    exit 1
fi
ISO="${images[0]##*/}"
if [[ ! -f "$ISO" || -L "$ISO" || ! -s "$ISO" || ! "$ISO" =~ ^[A-Za-z0-9][A-Za-z0-9._+-]*\.iso$ ]]; then
    echo "Invalid ISO output" >&2
    exit 1
fi
sha256sum -- "$ISO" | tee "$ISO.sha256"
sha256sum --check "$ISO.sha256"
python3 "$ROOT/scripts/inspect-iso.py" "$ISO" 2>&1 | tee -a "$LOG_FILE"
echo "Build completed. ISO: $BUILD_DIR/$ISO"
echo "Boot and Secure Boot validation are still required in a virtual machine."
