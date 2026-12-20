# HORÚS — Priorização de incidentes

A agregação de incidentes inclui uma pontuação de triagem explicável, separada da severidade analítica.

Componentes (máximo 100):
- Severidade já atribuída: até 40 pontos.
- Maior confiança declarada: até 30 pontos (não é somada).
- Referências de evidência únicas: até 20 pontos, limitado a cinco.
- Timestamp explícito com fuso em janela/evento: 10 pontos.

Faixas: urgent (80–100), high (60–79), normal (35–59), low (0–34).

A pontuação não altera a severidade, não soma pontos pelo número de regras coincidentes, não estima probabilidade de comprometimento e não autoriza resposta automática. O volume de evidências não equivale à independência das fontes. O componente temporal verifica apenas a presença de timestamp explícito com fuso; não mede recência. Toda decisão permanece sujeita à revisão humana.
