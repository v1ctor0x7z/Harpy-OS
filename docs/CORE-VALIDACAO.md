# HARPY CORE — Relatório de validação de origem

**Revisão:** Harpy-OS-Core-1.0.0-dev.zip  
**Base de comparação do GitHub:** \`b03b6e06c259962ad00404a2869f1ee46cf5cb3d\`  
**Versão:** 1.0.0-dev; nenhuma versão estável ou ISO de release foi criada nesta revisão.

## Alterações analisadas
- Hardening do hook inicial do Core, sem login automático permanente.
- Health-check separado com identidade dinâmica e sem capacidades.
- Comandos de diagnóstico/recuperação somente leitura.
- Detecção explícita do estado de Secure Boot, tratando ausência de evidência como desconhecido.
- Validação de nftables, AppArmor, auditd, sysctl, journal, serviços e rota IPv4.
- Teste de boot diskless para UEFI e Secure Boot.
- Inspeção de SquashFS, catálogo de boot, checksum e inventário CycloneDX dos pacotes instalados.
- Endurecimento do caminho de configuração/build e dos workflows de CI.

## Resultados observados na suíte de origem
| Verificação | Resultado |
|---|---:|
| Testes Python do Core e mídia | 14 aprovados |
| HORÚS | 12 aprovados |
| ANTSPY | 5 aprovados |
| HPM | 6 aprovados |
| **Total de testes Python** | **37 aprovados** |
| Sintaxe de scripts shell | 24 arquivos validados |
| Verificações estáticas Core/installer/HDE/Arsenal/build | Aprovadas |
| Unidades systemd | \`systemd-analyze verify\` sem erros |
| Compilação/boot da ISO | Não executados nesta sessão |

Os testes Python utilizam fixtures e mocks para verificar condições UEFI, políticas, relatórios serial, checksum, SBOM e configuração de build. Eles não inicializam uma máquina virtual real nem validam pacotes instalados em uma ISO real.

## Limites desta validação
A validação completa de build/boot não foi executada: o ambiente de revisão estava executando como root e não dispunha do conjunto completo de \`live-build\`, \`debootstrap\`, \`xorriso\`, ferramentas SquashFS, QEMU e OVMF exigido pelo fluxo. Por isso, nenhuma ISO, checksum de mídia, log de boot UEFI ou evidência de Secure Boot é apresentada como resultado obtido.

## Próximos gates
1. Construir a ISO em Debian 13 amd64 limpo e revisar logs.
2. Inspecionar a mídia produzida e conferir checksum/SBOM.
3. Inicializar a mesma imagem em UEFI e Secure Boot, guardar os logs seriais.
4. Testar LightDM, Calamares, instalação em disco virtual, primeiro boot, LUKS e recuperação.
5. Validar sessão Wayland HDE e compatibilidade de hardware.

**Conclusão:** a revisão elevou a cobertura estática e a preparação do processo de release, mas o marco "ISO inicializável e instalável" continua pendente.
