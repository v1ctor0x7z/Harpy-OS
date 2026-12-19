#!/usr/bin/env bash
# Configure a Debian Live build in the current repository.
# Usage: ./scripts/configure-live-build.sh <debian-codename>
# Example: ./scripts/configure-live-build.sh trixie
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
CODENAME="${1:-}"

if [[ -z "$CODENAME" ]]; then
  echo "Usage: $0 <debian-codename>" >&2
  echo "Example: $0 trixie" >&2
  exit 2
fi

if [[ ! "$CODENAME" =~ ^[a-z][a-z0-9-]*$ ]]; then
  echo "Invalid Debian codename: $CODENAME" >&2
  exit 2
fi

if ! command -v lb >/dev/null 2>&1; then
  echo "live-build (command: lb) is not installed." >&2
  exit 1
fi

cd "$ROOT"
mkdir -p build
cd build

echo "Configuring HARPY OS for Debian '$CODENAME' (amd64)."
echo "This creates build configuration; it does not build or install an OS."

lb config \
  --mode debian \
  --distribution "$CODENAME" \
  --architectures amd64 \
  --binary-images iso-hybrid \
  --bootloaders "grub-efi,grub-pc" \
  --archive-areas "main contrib non-free-firmware" \
  --debian-installer false \
  --iso-application "HARPY OS" \
  --iso-publisher "HARPY OS Project" \
  --iso-volume "HARPY_OS"

# live-build reads package lists from build/config/package-lists.
mkdir -p config/package-lists
cp "$ROOT/config/package-lists/harpy-core.list.chroot" config/package-lists/
echo "Configuration and project package lists generated in: $ROOT/build"
echo "Review build/config before running the build script."
