# HORÚS AI — Threat Hunting baseado em evidências

O módulo `horus_threat_hunt.py` executa uma hipótese determinística e offline sobre eventos locais de autenticação: identifica três ou mais falhas de autenticação seguidas por um sucesso, quando todos os eventos expõem o mesmo IP de origem validado e timestamps ISO-8601 com fuso explicitamente observado.

A regra `HORUS-HUNT-AUTH-001` é uma pista de investigação, não uma conclusão de incidente. O finding preserva referências `E####`, contagem, janela temporal, IP observado, racional e verificações de falso positivo. Severidade média é usada no limiar padrão; cinco ou mais falhas elevam a severidade para alta. O finding exige revisão humana e nunca autoriza execução.

## Limites

- A análise considera no máximo 500 eventos recebidos.
- Eventos sem horário observado, sem fuso explícito, sem IP válido ou sem marcador textual reconhecido são ignorados.
- A regra não estabelece causalidade entre falhas e sucesso, não identifica a pessoa por trás do IP e não prova brute force bem-sucedido ou comprometimento.
- NAT, VPN, proxy, jump hosts e autenticação legítima podem produzir sequências semelhantes.
- O módulo não bloqueia IPs, não altera contas, não executa comandos e não faz consultas de rede.

A integração na coleta local é automática e somente analítica: os findings são adicionados a `correlations.threat_hunt`, passam pela anotação ATT&CK/Sigma já existente e podem ser encaminhados ao ciclo de incidentes com revisão humana obrigatória.
