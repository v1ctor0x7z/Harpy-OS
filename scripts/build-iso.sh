#!/usr/bin/env bash
# Build the HARPY Live ISO from an already reviewed build/ configuration.
# Run from Debian/WSL2 or a supported Debian build host.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="$ROOT/build"

if [[ ! -d "$BUILD_DIR" || ! -f "$BUILD_DIR/auto/config" && ! -f "$BUILD_DIR/config" ]]; then
  echo "No recognizable live-build configuration found in $BUILD_DIR." >&2
  echo "Run scripts/configure-live-build.sh <debian-codename> first." >&2
  exit 1
fi

if ! command -v lb >/dev/null 2>&1; then
  echo "live-build (command: lb) is not installed." >&2
  exit 1
fi

if [[ "$(id -u)" -eq 0 ]]; then
  echo "For safety, run this script as a normal user; live-build will request privileges when needed." >&2
  exit 1
fi

echo "HARPY OS ISO build"
echo "Build directory: $BUILD_DIR"
echo "This can download many packages and consume substantial disk space."
echo "No disks or partitions outside the build workspace are intentionally modified."

cd "$BUILD_DIR"
lb build

echo
echo "Build command completed. Inspect the generated ISO and logs before testing."
find "$BUILD_DIR" -maxdepth 1 -type f \( -name '*.iso' -o -name '*.log' \) -printf '%f\n' 2>/dev/null || true
