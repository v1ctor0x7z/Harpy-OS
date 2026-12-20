# HORÚS AI — Fase 13: ATT&CK e Sigma restrito

## Escopo implementado
- Anotação determinística de findings com mapeamentos ATT&CK candidatos e revisados por regra.
- Regras desconhecidas permanecem explicitamente sem mapeamento.
- Matcher offline de um subconjunto declarativo Sigma-like, recebendo objetos já pré-processados.
- Comparação exata de campos, allowlist de fontes/campos, limites de tamanho e revisão humana.

## Limites importantes
Isto **não é compatibilidade completa com Sigma**: não há parser YAML, modificadores, wildcards, regex, pipes, agregações ou condições compostas. O matcher não executa consultas, comandos ou código. Uma correspondência não comprova ataque.

O mapeamento HORUS-AUTH-001 → T1110 (Brute Force) é apenas candidato: falhas de autenticação também podem resultar de NAT/VPN, automação legítima, erro operacional ou credenciais expiradas. O sistema não infere execução de técnica, autoria, comprometimento ou movimento lateral. Cada anotação exige revisão humana.

## Uso como biblioteca
```python
from horus.horus_attack_sigma import annotate_finding, match_sigma_events
annotated = annotate_finding(finding)
result = match_sigma_events(events, [preparsed_rule])
```

## Status
Código e testes-fonte adicionados; validação CI deve concluir antes de declarar a fase aprovada. Catálogo ATT&CK completo/versionado e ingestão de arquivos YAML Sigma são trabalho futuro.

## Integração com telemetria e incidentes

A coleta local aplica `annotate_correlations` aos resultados determinísticos antes de
chamar `build_incidents`. Assim, os findings e incidentes derivados carregam
`attack_mapping` com o estado `candidate` ou `unmapped`, sem elevar o nível
de severidade nem autorizar ações. A cópia instalada de telemetria e o módulo
empacotado são sincronizados com os fontes em `horus/`.

A anotação é metadado explicativo. Ela não altera os eventos originais, não
cria evidências adicionais e não deve ser tratada como confirmação de técnica.
