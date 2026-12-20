# HORÚS AI — Fase 13: ATT&CK e Sigma restrito

## Escopo implementado
- Anotação determinística de findings com mapeamentos ATT&CK candidatos e revisados por regra.
- Regras desconhecidas permanecem explicitamente sem mapeamento.
- Parser YAML offline baseado em PyYAML SafeLoader, com limite de 256 KiB, 20 mil tokens, profundidade 32 e até 500 regras.
- Rejeição de aliases, âncoras, chaves duplicadas e campos fora da allowlist.
- Matcher offline de um subconjunto declarativo Sigma-like, com comparação exata.
- Comparação exata de campos, allowlist de fontes/campos, limites de tamanho e revisão humana.

## Limites importantes
Isto **não é compatibilidade completa com Sigma**: não há modificadores, wildcards, regex, pipes, agregações ou condições compostas. O parser aceita apenas um documento YAML contendo uma regra ou uma lista de até 500 regras. A allowlist atual exige `title`, `logsource.product` (auth, suricata ou journal) e `detection.selection` com `condition: selection`; somente `id` é opcional. Anchors, aliases e chaves duplicadas são rejeitados. O matcher não executa consultas, comandos ou código. Uma correspondência não comprova ataque.

O mapeamento HORUS-AUTH-001 → T1110 (Brute Force) é apenas candidato: falhas de autenticação também podem resultar de NAT/VPN, automação legítima, erro operacional ou credenciais expiradas. O sistema não infere execução de técnica, autoria, comprometimento ou movimento lateral. Cada anotação exige revisão humana.

## Uso como biblioteca
```python
from horus.horus_attack_sigma import annotate_finding, match_sigma_events, parse_sigma_yaml
annotated = annotate_finding(finding)
rules = parse_sigma_yaml(yaml_text)\nresult = match_sigma_events(events, rules)
```

## Status
Parser, engine restrita e testes-fonte adicionados; validação CI deve concluir antes de declarar a fase aprovada. Catálogo ATT&CK completo/versionado e compatibilidade Sigma integral continuam como trabalho futuro.

## Integração com telemetria e incidentes

A coleta local aplica `annotate_correlations` aos resultados determinísticos antes de
chamar `build_incidents`. Assim, os findings e incidentes derivados carregam
`attack_mapping` com o estado `candidate` ou `unmapped`, sem elevar o nível
de severidade nem autorizar ações. A cópia instalada de telemetria e o módulo
empacotado são sincronizados com os fontes em `horus/`.

A anotação é metadado explicativo. Ela não altera os eventos originais, não
cria evidências adicionais e não deve ser tratada como confirmação de técnica.

## Ingestão opcional na coleta local

A função `collect_local_telemetry(..., sigma_rules_file=...)` pode receber
um arquivo YAML local fornecido pelo operador. O arquivo é limitado a 256 KiB
e passa pelo parser restrito antes de qualquer correspondência. Os eventos
são normalizados para uma allowlist de campos; dados Suricata são extraídos
somente de JSON estruturado e mensagens auth são convertidas em estados
simples observados (falha/sucesso). Regras inválidas geram aviso de origem
`sigma` sem interromper a coleta. Os findings permanecem informativos,
exigem revisão humana e nunca autorizam execução. Não há download remoto,
ativação automática de feeds ou execução de conteúdo YAML.

## Proveniência do mapeamento ATT&CK

O candidato T1110 é referenciado ao catálogo Enterprise do MITRE ATT&CK,
catálogo Enterprise v20.1; o objeto da técnica T1110 está na versão 2.8 e foi modificado em 03/11/2026. Cada anotação
preserva a URL oficial e esses metadados para auditoria. A versão identifica
a referência do catálogo, não uma confirmação da técnica no ambiente:
os mapeamentos continuam com estado `candidate` e revisão humana obrigatória.
