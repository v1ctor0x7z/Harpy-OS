# HORÚS AI — Telemetria, correlação e ciclo de vida de incidentes

O conector local fornece coleta limitada e somente leitura de journald, logs de autenticação (`/var/log/auth.log` ou `/var/log/secure`) e Suricata EVE (`/var/log/suricata/eve.json`). Execute `horus telemetry`, `horus telemetry --source journal --limit 100` ou `horus telemetry --source suricata`.

A coleta não aceita comandos, executáveis, hosts ou caminhos arbitrários fornecidos pelo usuário. Não invoca shell, não varre redes, não altera políticas e não executa respostas. Fontes ausentes e erros de permissão são reportados; saída é limitada e padrões comuns de segredos são redigidos de forma best-effort.

## Correlação determinística

Cinco ou mais falhas de autenticação do mesmo IP validado em dez minutos geram um finding de severidade média; dez ou mais, alta; vinte ou mais, crítica. Uma segunda regra correlaciona pelo menos três falhas observadas com um alerta Suricata do mesmo IP em quinze minutos. São pistas investigativas, não prova de brute force, causalidade ou comprometimento.

Somente timestamps ISO com fuso explícito e efetivamente observados participam da correlação temporal. Horários fallback são excluídos. Linhas syslog tradicionais sem ano/fuso permanecem como evidência, mas não entram na correlação temporal.

## Agregação e persistência

O agregador combina findings com IP de origem e pelo menos uma referência de evidência em comum, cria um ID determinístico e exige revisão humana. A persistência SQLite mantém status, severidade, snapshot do finding, primeira/última observação e histórico append-only de transições.

Estados suportados: `new`, `acknowledged`, `investigating`, `resolved` e `closed`. Transições inválidas são recusadas. Novas coletas atualizam o snapshot, mas preservam o status definido pelo analista. Cada transição registra ator, nota e horário UTC. O caminho padrão é `/var/lib/harpy/horus-ai/incidents.db`; o processo precisa de permissões adequadas nesse diretório.

A persistência deduplica por `incident_id` idêntico. Findings com `window_start` ISO e fuso explícito usam identidade por IP, regras e bucket UTC de 15 minutos, reduzindo a criação de duplicatas quando os índices de evidência mudam entre coletas. Findings sem horário confiável continuam usando referências de evidência; o sistema não inventa timestamps. O ciclo de vida é local; não há sincronização remota nem execução de contenção. Todas as respostas continuam sem autorização automática.

## Contexto de host, usuário e processo

Eventos journald podem carregar contexto estruturado limitado de host, UID, processo e PID. Linhas de autenticação também podem fornecer host (quando presente no formato syslog), usuário alvo e processo/PID. Esses campos passam por validação estrita de caracteres e tamanho, são opcionais e não são tratados como identidade confirmada: UID pode não corresponder a nome de conta, e usuário citado em falha de login é apenas a conta tentada. Horários syslog sem fuso continuam sem participação em correlação temporal. Nenhum contexto é usado isoladamente para atribuir comprometimento ou autorizar resposta.
