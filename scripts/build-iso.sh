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
    # live-build may create root-owned files; restore workspace ownership even
    # after a failed build so the normal user can inspect logs and retry.
    sudo chown -R --no-dereference "$(id -u):$(id -g)" "$BUILD_DIR" || true
    echo "Build failed. Review $LOG_FILE before retrying." >&2
    exit 1
fi

# Keep the generated workspace maintainable for the unprivileged build user.
sudo chown -R --no-dereference "$(id -u):$(id -g)" "$BUILD_DIR"

# Do not use mtime to identify the image. Reproducible builds may set
# SOURCE_DATE_EPOCH, making a freshly generated ISO appear older than this run.
mapfile -d '' ISO_CANDIDATES < <(
    find "$BUILD_DIR" -maxdepth 1 -type f -name '*.iso' -size +0c -print0 | sort -z
)

if (( ${#ISO_CANDIDATES[@]} != 1 )); then
    echo "Expected exactly one non-empty ISO after live-build; found ${#ISO_CANDIDATES[@]}." >&2
    printf 'Candidate: %s\n' "${ISO_CANDIDATES[@]}" >&2
    exit 1
fi
ISO="${ISO_CANDIDATES[0]}"

sha256sum "$(basename "$ISO")" | tee "$(basename "$ISO").sha256"
echo
echo "Build completed. ISO: $ISO"
echo "Checksum: $(basename "$ISO").sha256"
echo "Boot and Secure Boot validation are still required in a virtual machine."
