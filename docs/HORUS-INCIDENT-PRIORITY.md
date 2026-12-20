# HORÚS — Priorização de incidentes

A agregação de incidentes inclui uma pontuação de triagem explicável, separada da severidade analítica.

Componentes (máximo 100):
- Severidade já atribuída: até 40 pontos.
- Maior confiança declarada: até 30 pontos (não é somada).
- Referências de evidência únicas: até 20 pontos, limitado a cinco.
- Timestamp explícito com fuso em janela/evento: 10 pontos.

Faixas: urgent (80–100), high (60–79), normal (35–59), low (0–34).

A pontuação não altera a severidade, não soma pontos pelo número de regras coincidentes, não estima probabilidade de comprometimento e não autoriza resposta automática. O volume de evidências não equivale à independência das fontes. O componente temporal verifica apenas a presença de timestamp explícito com fuso; não mede recência. Toda decisão permanece sujeita à revisão humana.


## Contexto explícito dos ativos — Fase 16

Cada incidente também pode expor `affected_assets`, com nomes de host/ativo encontrados diretamente em `host`, `hostname`, `host_name`, `asset` ou na lista `affected_hosts`. Para cada ativo são apresentados o número de achados que o mencionam e, quando fornecidos, usuários e processos observados. A saída é limitada a 50 ativos, 20 usuários e 20 processos por ativo; a indicação de truncamento é explícita.

O HORÚS não deduz o ativo a partir do IP de origem, não converte observações repetidas em recorrência temporal e não afirma comprometimento ou causalidade. Esta etapa resume contexto presente nos próprios achados; análise de recorrência entre coletas históricas permanece trabalho separado.


## Recorrência temporal entre coletas — Fase 17

O armazenamento mantém uma tabela append-only de observações distintas, vinculadas ao incidente e deduplicadas por hash do conteúdo observado. Somente achados com regra, IP de origem e timestamp explícito com fuso são elegíveis; o host é incluído na assinatura apenas quando observado diretamente. A API `IncidentStore.recurrence()` agrupa assinaturas idênticas (regra + IP + host observado), conta timestamps distintos dentro da janela configurada e limita a leitura a 2.000 observações e a saída a 200 grupos.

A recorrência descreve repetição de um padrão de detecção, não prova que seja o mesmo ataque, comprometimento, causalidade ou autoria. Horários de ingestão, `first_seen` e `last_seen` não são usados como horários de evento. Achados sem timestamp timezone-aware são excluídos. Resultados exigem revisão humana e nunca autorizam execução.


**Retenção e limites operacionais:** o banco mantém no máximo 10.000 observações, descartando as mais antigas por horário de registro quando o limite é excedido. Cada consulta examina no máximo 2.000 observações recentes e informa truncamento quando há mais dados. Essa retenção é limitada e rotativa; portanto, não deve ser descrita como arquivo imutável ou histórico completo. A auditoria de transições de status permanece separada.


## Relatório SOC — recorrência

A coleta local inclui `incident_persistence.recurrence` no resultado de persistência, usando `IncidentStore.recurrence()` após a ingestão. Falhas nessa consulta são reportadas separadamente e não interrompem a coleta de telemetria. A seção permanece informativa, exige revisão humana e não autoriza execução.
