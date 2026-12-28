#!/usr/bin/env bash
# HARPY Doctor — read-only development environment diagnostic.
# This script does not install packages, change settings, or modify disks.

set -u

section() { printf '\n== %s ==\n' "$1"; }
has() { command -v "$1" >/dev/null 2>&1; }

section "HARPY Doctor"
printf 'Date: '; date -Is 2>/dev/null || date
printf 'User: %s\n' "${USER:-unknown}"

section "Operating system"
if [ -r /etc/os-release ]; then
  . /etc/os-release
  printf 'OS: %s\n' "${PRETTY_NAME:-unknown}"
  printf 'ID: %s\n' "${ID:-unknown}"
  printf 'Version: %s\n' "${VERSION_ID:-unknown}"
else
  echo "/etc/os-release not found"
fi
printf 'Kernel: '; uname -srmo 2>/dev/null || uname -a
printf 'Architecture: '; uname -m

section "Memory"
if has free; then free -h; else echo "free: not installed"; fi

section "Disk space"
df -h "$(dirname -- "${BASH_SOURCE[0]}")/.." 2>/dev/null || df -h .

section "Development commands"
for cmd in git gcc g++ make cmake ninja python3 pip3 qemu-system-x86_64 lb debootstrap xorriso mksquashfs; do
  if has "$cmd"; then
    printf '[OK]      %-22s %s\n' "$cmd" "$(command -v "$cmd")"
  else
    printf '[MISSING] %s\n' "$cmd"
  fi
done

section "Virtualization"
if [ -r /dev/kvm ]; then
  echo "[OK] /dev/kvm exists"
else
  echo "[INFO] /dev/kvm is not available in this environment"
fi
if has systemd-detect-virt; then
  printf 'Environment: '
  systemd-detect-virt 2>/dev/null || echo "bare metal or unknown"
fi

section "Result"
echo "Diagnostic complete. No system changes were made."
