#!/bin/bash
# Validate a clean source tree or, with explicit opt-in, build and boot its ISO.
set -Eeuo pipefail
cd "$(dirname -- "${BASH_SOURCE[0]}")/.."
case "${1:-}" in
    "") exec bash scripts/harpy-core-selftest.sh ;;
    --build-and-boot) ;;
    *) echo 'Uso: bash scripts/validate-core.sh [--build-and-boot]' >&2; exit 2 ;;
esac
if (( $# != 1 || EUID == 0 )); then
    echo "Use uma conta comum com sudo, em um ambiente Debian 13 descartável." >&2
    exit 2
fi
ok=1
if ! grep -qx 'VERSION_CODENAME=trixie' /etc/os-release || [[ "$(uname -m)" != x86_64 ]]; then
    echo "O fluxo completo foi preparado para Debian 13 amd64." >&2
    ok=0
fi
for cmd in sudo lb debootstrap xorriso mksquashfs unsquashfs python3 qemu-system-x86_64 systemd-analyze; do
    if ! command -v "$cmd" >/dev/null; then echo "Falta o comando $cmd" >&2; ok=0; fi
done
for fd in OVMF_CODE_4M.fd OVMF_VARS_4M.fd OVMF_CODE_4M.secboot.fd OVMF_VARS_4M.ms.fd; do
    if [[ ! -r "/usr/share/OVMF/$fd" ]]; then echo "Falta o firmware $fd" >&2; ok=0; fi
done
if ! python3 -c 'import sympy, yaml' 2>/dev/null; then echo "Instale python3-sympy e python3-yaml." >&2; ok=0; fi
if (( $(df -Pk . | awk 'NR==2 {print $4}') < 30 * 1024 * 1024 )); then
    echo "A compilação exige pelo menos 30 GiB livres." >&2
    ok=0
fi
if (( ok == 0 )); then echo "Consulte LEIA-ME.md. Nenhuma imagem foi gerada." >&2; exit 1; fi
bash scripts/harpy-core-selftest.sh
bash scripts/configure-live-build.sh trixie
bash scripts/build-iso.sh
images=(build/*.iso)
for mode in uefi secure; do
    python3 scripts/test-boot.py "${images[0]}" "$mode" || ok=0
done
(( ok == 1 )) || { echo "Falha no teste de boot. Consulte logs/." >&2; exit 1; }
echo "Testes do Core em UEFI e Secure Boot concluídos. Instalação em disco ainda requer teste separado."
