#!/usr/bin/env bash
# Boot an experimental HARPY kernel and verify enforced signed-module loading.
set -Eeuo pipefail

if (( $# != 4 )); then
  echo "Usage: $0 KERNEL_IMAGE SIGNED_MODULE UNSIGNED_MODULE LOG_FILE" >&2
  exit 2
fi

kernel_image="$1"
signed_module="$2"
unsigned_module="$3"
log_file="$4"
expected_release="6.18.69-harpy-exp1"

for input in "$kernel_image" "$signed_module" "$unsigned_module"; do
  test -s "$input"
done
for command in qemu-system-x86_64 busybox cpio gzip timeout; do
  command -v "$command" >/dev/null
done

tmp_root="$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/harpy-qemu-smoke.XXXXXX")"
trap 'rm -rf "$tmp_root"' EXIT
rootfs="$tmp_root/rootfs"
initrd="$tmp_root/initramfs.cpio.gz"
mkdir -p "$rootfs/bin" "$rootfs/dev" "$rootfs/proc" "$rootfs/sys"
install -m 0755 "$(command -v busybox)" "$rootfs/bin/busybox"
install -m 0644 "$signed_module" "$rootfs/harpy_sig_probe.signed.ko"
install -m 0644 "$unsigned_module" "$rootfs/harpy_sig_probe.unsigned.ko"
for applet in sh mount uname cat poweroff insmod rmmod; do
  ln -s busybox "$rootfs/bin/$applet"
done
busybox --list | grep -Fxq poweroff
busybox --list | grep -Fxq mount
busybox --list | grep -Fxq insmod
busybox --list | grep -Fxq rmmod
mknod -m 0600 "$rootfs/dev/console" c 5 1
mknod -m 0666 "$rootfs/dev/null" c 1 3
cat > "$rootfs/init" <<'INIT'
#!/bin/sh
PATH=/bin:/sbin
export PATH
exec </dev/console >/dev/console 2>&1
mount -t proc proc /proc
mount -t sysfs sysfs /sys
release="$(uname -r)"
echo "HARPY_KERNEL_QEMU_RELEASE=$release"
if [ "$release" != "6.18.69-harpy-exp1" ]; then
  echo "HARPY_KERNEL_QEMU_FAIL: unexpected kernel release"
  poweroff -f
  exit 19
fi
sig_enforce="$(cat /sys/module/module/parameters/sig_enforce)"
echo "HARPY_KERNEL_QEMU_MODULE_SIG_FORCE=$sig_enforce"
if [ "$sig_enforce" != "Y" ] && [ "$sig_enforce" != "1" ]; then
  echo "HARPY_KERNEL_QEMU_FAIL: module signature enforcement is not active"
  poweroff -f
  exit 20
fi
insmod /harpy_sig_probe.signed.ko
if [ ! -d /sys/module/harpy_sig_probe ]; then
  echo "HARPY_KERNEL_QEMU_FAIL: signed probe module did not load"
  poweroff -f
  exit 21
fi
echo "HARPY_KERNEL_QEMU_SIGNED_MODULE_LOAD_OK"
rmmod harpy_sig_probe
if insmod /harpy_sig_probe.unsigned.ko >/dev/null 2>&1; then
  echo "HARPY_KERNEL_QEMU_FAIL: unsigned probe module was accepted"
  poweroff -f
  exit 22
fi
echo "HARPY_KERNEL_QEMU_UNSIGNED_MODULE_REJECTED_OK"
echo "HARPY_KERNEL_QEMU_BOOT_OK"
poweroff -f
INIT
chmod 0755 "$rootfs/init"
(
  cd "$rootfs"
  find . -print0 | cpio --null --create --format=newc --quiet
) | gzip -n -9 > "$initrd"

mkdir -p "$(dirname "$log_file")"
set +e
timeout 120s qemu-system-x86_64 \
  -machine pc,accel=tcg \
  -cpu qemu64 \
  -m 1024 \
  -smp 2 \
  -kernel "$kernel_image" \
  -initrd "$initrd" \
  -append "console=ttyS0,115200n8 rdinit=/init panic=1" \
  -display none \
  -serial stdio \
  -monitor none \
  -no-reboot \
  > "$log_file" 2>&1
qemu_status=$?
set -e
cat "$log_file"
if (( qemu_status != 0 )); then
  echo "QEMU exited with status $qemu_status." >&2
  exit "$qemu_status"
fi
grep -Fq "HARPY_KERNEL_QEMU_RELEASE=$expected_release" "$log_file"
grep -Fq 'HARPY_KERNEL_QEMU_MODULE_SIG_FORCE=Y' "$log_file"
grep -Fq 'HARPY_KERNEL_QEMU_SIGNED_MODULE_LOAD_OK' "$log_file"
grep -Fq 'HARPY_KERNEL_QEMU_UNSIGNED_MODULE_REJECTED_OK' "$log_file"
grep -Fq 'HARPY_KERNEL_QEMU_BOOT_OK' "$log_file"
echo "HARPY_KERNEL_QEMU_SMOKE=PASS"
