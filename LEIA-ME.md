# HARPY OS • Harpy Core 1.0.0-dev

Este pacote contém o código-fonte experimental do HARPY OS para Debian 13 amd64. Os testes de código e configuração passaram nesta revisão, mas **a ISO ainda não foi construída nem inicializada em máquina virtual**. Não grave este pacote ZIP em um pendrive.

## 1. Verificar o código-fonte
Na raiz do repositório:

\`\`\`bash
bash scripts/validate-core.sh
\`\`\`

O comando executa verificações estáticas e testes com dados de teste. Não instala pacotes no host, não altera discos e não gera uma ISO.

## 2. Preparar uma compilação isolada
Use Debian 13 Trixie amd64 em uma VM descartável. Entre com um usuário comum e configure \`sudo\`. Reserve pelo menos 30 GiB livres, além de espaço para a extração temporária do SquashFS.

Dependências principais:

\`\`\`bash
sudo apt update
sudo apt install sudo live-build debootstrap xorriso squashfs-tools \
  grub-pc-bin grub-efi-amd64-bin grub-efi-amd64-signed shim-signed \
  dosfstools mtools python3 python3-sympy python3-yaml \
  qemu-system-x86 ovmf
\`\`\`

Configure e gere a imagem:

\`\`\`bash
bash scripts/configure-live-build.sh trixie
bash scripts/build-iso.sh
\`\`\`

Revise os logs em \`logs/\`. A imagem, quando criada, deve vir acompanhada de \`.sha256\`, \`.cdx.json\` e \`.build.json\`.

## 3. Testar o boot
Depois de criar e conferir o checksum da ISO:

\`\`\`bash
python3 scripts/test-boot.py build/NOME-DA-ISO.iso uefi
python3 scripts/test-boot.py build/NOME-DA-ISO.iso secure
\`\`\`

O teste usa QEMU sem disco de destino e exige evidência serial do convidado. Secure Boot é testado separadamente e só passa quando a variável de firmware indica que está realmente habilitado.

## 4. Antes de instalar em hardware
Primeiro teste Calamares, instalação, primeiro boot, rede, vídeo, áudio, LUKS e recuperação em discos virtuais descartáveis. Não use dados pessoais ou discos físicos durante a validação inicial.

Consulte [a auditoria do Core](docs/CORE-VALIDACAO.md), [os resultados de teste](docs/CORE-TESTES.txt), [a compilação](docs/BUILD.md) e [o status geral](docs/STATUS.md).
