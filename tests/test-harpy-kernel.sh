#!/usr/bin/env bash
# Fixture-based tests for the read-only HARPY kernel doctor.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
DOCTOR="$ROOT/config/includes.chroot/usr/bin/harpy-kernel-doctor"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$TMP/sys/firmware/efi/efivars" "$TMP/sys/kernel/security" "$TMP/sys/module/module/parameters" "$TMP/boot" "$TMP/dev" "$TMP/proc/sys/kernel"
printf '\001\000\000\000\001' > "$TMP/sys/firmware/efi/efivars/SecureBoot-test"
printf '[integrity] confidentiality none\n' > "$TMP/sys/kernel/security/lockdown"
printf 'Y\n' > "$TMP/sys/module/module/parameters/sig_enforce"
printf '0\n' > "$TMP/proc/sys/kernel/modules_disabled"
cat > "$TMP/boot/config-fixture-kernel" <<'EOF'
CONFIG_MODULE_SIG=y
CONFIG_MODULE_SIG_FORCE=y
# CONFIG_SECURITY_LOCKDOWN_LSM is not set
CONFIG_IMA=y
CONFIG_IMA_APPRAISE=y
CONFIG_BPF_UNPRIV_DEFAULT_OFF=y
CONFIG_STACKPROTECTOR_STRONG=y
CONFIG_FORTIFY_SOURCE=y
EOF
touch "$TMP/dev/tpmrm0"

out="$(HARPY_KERNEL_ROOT="$TMP" HARPY_KERNEL_RELEASE=fixture-kernel "$DOCTOR")"
grep -q 'Kernel release: fixture-kernel' <<<"$out"
grep -q 'UEFI Secure Boot: enabled' <<<"$out"
grep -q 'Kernel lockdown: \[integrity\] confidentiality none' <<<"$out"
grep -q 'Module signature enforcement: Y' <<<"$out"
grep -q 'CONFIG_MODULE_SIG_FORCE: y' <<<"$out"
grep -q 'TPM: device node present' <<<"$out"
grep -q 'PQC boot-chain verification: NOT VERIFIED' <<<"$out"

if grep -q 'PQC boot-chain verification: enabled' <<<"$out"; then
  echo "Doctor must not claim PQC boot verification." >&2
  exit 1
fi

# Protect the Phase 3 output contract: kernel image and its exact module tree.
QEMU_WORKFLOW="$ROOT/.github/workflows/harpy-native-kernel-qemu-smoke.yml"
SOURCE_VERIFY_WORKFLOW="$ROOT/.github/workflows/harpy-kernel-source-verification.yml"
grep -Fq 'existing_content="$(printf' "$SOURCE_VERIFY_WORKFLOW"
grep -Fq 'already pinned; no commit needed' "$SOURCE_VERIFY_WORKFLOW"
test -s "$QEMU_WORKFLOW"
grep -Fq 'qemu-system-x86_64' "$QEMU_WORKFLOW"
grep -Fq -- '-machine pc,accel=tcg' "$QEMU_WORKFLOW"
grep -Fq 'HARPY_KERNEL_QEMU_BOOT_OK' "$QEMU_WORKFLOW"
grep -Fq 'HARPY_KERNEL_QEMU_RELEASE=6.18.69-harpy-exp1' "$QEMU_WORKFLOW"
grep -Fq 'build-output.tar.zst' "$QEMU_WORKFLOW"
grep -Fq 'zstd -t kernel-artifact/build-output.tar.zst' "$QEMU_WORKFLOW"
grep -Fq 'tar --use-compress-program=unzstd -xf kernel-artifact/build-output.tar.zst' "$QEMU_WORKFLOW"
grep -Fq 'sha256sum --check artifacts.sha256' "$QEMU_WORKFLOW"
grep -Fq 'sha256sum --check ../../../modules.sha256' "$QEMU_WORKFLOW"
grep -Fq 'manifest_count="$(wc -l < "$artifact_dir/modules-manifest.txt")"' "$QEMU_WORKFLOW"
grep -Fq 'test "$manifest_count" -eq "$checksum_count"' "$QEMU_WORKFLOW"
grep -Fq 'inputs.artifact_run_id' "$QEMU_WORKFLOW"
grep -Fq 'test -s "$module_root/modules.dep"' "$QEMU_WORKFLOW"
grep -Fq 'HARPY_KERNEL_QEMU_MODULE_SIG_FORCE=Y' "$QEMU_WORKFLOW"
grep -Fq 'HARPY_KERNEL_QEMU_SIGNED_MODULE_LOAD_OK' "$QEMU_WORKFLOW"
grep -Fq 'HARPY_KERNEL_QEMU_UNSIGNED_MODULE_REJECTED_OK' "$QEMU_WORKFLOW"

WORKFLOW="$ROOT/.github/workflows/harpy-native-kernel-phase3.yml"
QEMU_HELPER="$ROOT/scripts/harpy-kernel-qemu-smoke.sh"
grep -Fq 'LOCALVERSION=-harpy-exp1 -j"${build_jobs}" bzImage modules' "$WORKFLOW"
grep -Fq 'source/scripts/config --file source/.config --enable MODULE_SIG_FORCE' "$WORKFLOW"
grep -Fq 'HARPY_KERNEL_QEMU_MODULE_SIG_FORCE=Y' "$QEMU_HELPER"
grep -Fq 'tar --sort=name --mtime="@${SOURCE_DATE_EPOCH}"' "$WORKFLOW"
grep -Fq 'build-output.tar.zst' "$WORKFLOW"
grep -Fq 'compression-level: 0' "$WORKFLOW"
grep -Fq 'install -D -m 0644 "$probe_module" build-output/test-probes/harpy_sig_probe.signed.ko' "$WORKFLOW"
grep -Fq 'install -m 0644 "$RUNNER_TEMP/harpy_sig_probe_unsigned.ko" build-output/test-probes/harpy_sig_probe.unsigned.ko' "$WORKFLOW"
grep -Fq 'HARPY_KERNEL_QEMU_SIGNED_MODULE_LOAD_OK' "$QEMU_HELPER"
grep -Fq 'HARPY_KERNEL_QEMU_UNSIGNED_MODULE_REJECTED_OK' "$QEMU_HELPER"
grep -Fq 'kernel_release="$(cat build-output/kernel-release.txt)"' "$WORKFLOW"
grep -Fq 'sample_signer="$(modinfo -F signer "$sample_module")"' "$WORKFLOW"
grep -Fq 'source/scripts/sign-file sha256 source/certs/signing_key.pem source/certs/signing_key.x509' "$WORKFLOW"
grep -Fq 'insmod /harpy_sig_probe.signed.ko' "$QEMU_HELPER"
grep -Fq 'insmod /harpy_sig_probe.unsigned.ko' "$QEMU_HELPER"
test -s "$ROOT/tests/kernel-module-signature-probe/harpy_sig_probe.c"
test -s "$ROOT/tests/kernel-module-signature-probe/Makefile"
grep -Fq 'QEMU_BOOT_SMOKE=PASS' "$WORKFLOW"
grep -Fq "grep -qx 'CONFIG_MODULE_SIG_FORCE=y' source/.config" "$WORKFLOW"
grep -Fq 'MODULE_SIGNATURE_ENFORCEMENT=forced' "$WORKFLOW"
grep -Fq 'HARPY_KERNEL_QEMU_MODULE_SIG_FORCE=Y' "$QEMU_WORKFLOW"
grep -Fq 'LOCALVERSION=-harpy-exp1 INSTALL_MOD_PATH="$PWD/build-output" modules_install' "$WORKFLOW"
grep -Fq 'for dev_link in "$module_root/build" "$module_root/source"; do' "$WORKFLOW"
grep -Fq 'rm "$dev_link"' "$WORKFLOW"
grep -Fq 'test ! -e "$module_root/build"' "$WORKFLOW"
grep -Fq 'test ! -e "$module_root/source"' "$WORKFLOW"
grep -Fq 'remaining_symlink="$(find "$module_root" -type l -print -quit)"' "$WORKFLOW"
grep -Fq 'Finalize checksums for the complete build evidence' "$WORKFLOW"
grep -Fq 'find . -type f ! -name artifacts.sha256 -print0' "$WORKFLOW"
grep -Fq 'sha256sum --check artifacts.sha256' "$WORKFLOW"
grep -Fq 'depmod -b "$PWD/build-output" "$kernel_release"' "$WORKFLOW"
grep -Fq 'test -s "$module_root/modules.dep"' "$WORKFLOW"
grep -Fq 'modinfo -F vermagic "$sample_module"' "$WORKFLOW"
grep -Fq 'modules-manifest.txt' "$WORKFLOW"
grep -Fq 'modules-summary.txt' "$WORKFLOW"
grep -Fq 'source/certs/signing_key.x509' "$WORKFLOW"
grep -Fq 'modinfo -F signer "$sample_module"' "$WORKFLOW"
grep -Fq 'module-signing-cert.x509' "$WORKFLOW"
grep -Fq 'gnupg openssl xz-utils git' "$WORKFLOW"
grep -Fq 'modules.sha256' "$WORKFLOW"
grep -Fq 'test ! -e build-output/signing_key.pem' "$WORKFLOW"

test -s "$QEMU_HELPER"
grep -Fq 'scripts/harpy-kernel-qemu-smoke.sh' "$WORKFLOW"
grep -Fq 'qemu-archived-build-boot.log' "$WORKFLOW"
grep -Fq 'QEMU_BOOT_FROM_ARCHIVE=PASS' "$WORKFLOW"
grep -Fq 'bash scripts/harpy-kernel-qemu-smoke.sh' "$WORKFLOW"
grep -Fq 'HARPY_KERNEL_QEMU_SIGNED_MODULE_LOAD_OK' "$QEMU_HELPER"
grep -Fq 'HARPY_KERNEL_QEMU_UNSIGNED_MODULE_REJECTED_OK' "$QEMU_HELPER"

sh -n "$DOCTOR"
echo '[PASS] HARPY kernel doctor fixture tests'
