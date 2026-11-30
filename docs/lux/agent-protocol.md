# Protocolo de comandos do Lux Agent — versão 1

Contrato entre backend e Lux Agent por HTTPS: `agent.ping`, [comandos parentais](#comandos-parentais-contrato) e [relatórios](#contrato-de-relatórios-do-agent). O mobile não cria comandos: edita as configurações do computador e mostra o estado da política. O que foi validado no Lux está em [Validação](../testing/validation.md).

## Escopo e decisões

REST/HTTPS iniciado pelo Agent e persistência no MySQL, sem broker ou WebSocket. Os comandos usam a mesma autenticação e o mesmo bloqueio da linha de `Device` do pareamento.

| Tema | Contrato |
| --- | --- |
| `requestId` | Único por `(associationId, requestId)`, normalizado em minúsculas. Repetição equivalente retorna o mesmo comando; outro vínculo pode usar o mesmo UUID. Nos comandos criados pela API é UUID v4; no `set` gerado pelo backend é derivado, no formato v5, e o Agent aceita qualquer UUID canônico. `id`, `associationId` e `claimId` são v4. |
| Vínculo | `DeviceAssociation` original com `revokedAt: null`, `activeDeviceId` igual ao dispositivo e responsável igual a `Device.guardianId`. |
| Revogação | Criação, claim, resultado e revogação bloqueiam a mesma linha de `Device`, em `READ COMMITTED`. A identidade é conferida no guard e de novo após o bloqueio. |
| `claimId` | Único por `(deviceId, claimId)`, vinculado à identidade autenticada e a uma única reserva. Não é renovável. |
| Prazos | Definidos pelo servidor: 5 minutos para reservar e 30 segundos a partir do claim. |
| Incerteza | Passado o prazo após a reserva, o estado efetivo é `unknown`, sem reentrega. Resultado tardio da mesma reserva é aceito com identidade e vínculo original ativos. |
| Resultado | Definitivo e tipado. PUT equivalente retorna o mesmo recibo; diferente, `409`. |
| Limites | Corpo JSON até 16 KiB no servidor; o Agent recusa respostas de comandos e relatórios acima de 16 KiB. A fila entrega no máximo um comando por consulta. |

**Revogação durante a execução.** Antes do claim, impede a reserva. Depois, uma execução local já iniciada pode terminar: o comando fica `unknown` e novos claims e resultados daquele vínculo são recusados. Nenhum resultado passa para um novo vínculo, mesmo com o mesmo responsável.

## Endpoints

Respostas de sucesso com `Cache-Control: no-store` e datas UTC ISO 8601. Os endpoints do Agent derivam o computador da credencial.

| Endpoint | Autorização e resposta |
| --- | --- |
| `POST /devices/:deviceId/commands` | JWT; corpo `{ requestId, type, version, parameters }`; vínculo e identidade ativos. `201` na criação, `200` na repetição equivalente, com a representação do comando. |
| `GET /devices/:deviceId/commands/:id` | JWT do responsável com o vínculo original ativo. Retorna a representação do comando. |
| `GET /devices/:deviceId/parental-policy` | JWT; vínculo ativo. Retorna a [política e seu estado](#reconciliação). |
| `GET /agent/commands` | Bearer; `{ protocolVersion: 1, serverTime, commands: [] }`, com no máximo o pendente válido mais antigo por `createdAt, id`. Sem vínculo, lista vazia. Não reserva. |
| `POST /agent/commands/:id/claim` | Bearer; corpo `{ claimId }`. `200` com `{ protocolVersion: 1, serverTime, command }`. O mesmo claim e identidade retornam o estado atual e o prazo original; outra reserva, ou outro comando `running` no prazo, `409`. |
| `PUT /agent/commands/:id/result` | Bearer; corpo abaixo. `200` com `{ id, status, completedAt }`, estável na repetição equivalente. Exige o claim correspondente. |
| `PUT /agent/reports` | Bearer; [relatório](#relatório-enviado). |

A representação do comando contém `id`, `associationId`, `requestId`, `type`, `version`, `parameters`, `status`, `createdAt`, `expiresAt`, `executionTimeoutSeconds: 30`, `claimId`, `executionDeadlineAt`, `result`, `error` e `completedAt`. Campos não definidos são `null`.

Criação:

```json
{
  "requestId": "26ed5ff2-cd21-4f75-a51d-fd5ba9a8a10b",
  "type": "agent.ping",
  "version": 1,
  "parameters": {}
}
```

Resultado:

```json
{
  "claimId": "da32dc6b-333b-40da-93db-2e743d789c26",
  "status": "succeeded",
  "result": { "reachable": true },
  "error": null
}
```

- **Ping:** `{ "reachable": true }` confirma processamento e retorno, sem consultar contas ou políticas.
- **Sucesso:** exige `error: null` e o resultado do tipo do comando.
- **Falha:** `status: "failed"`, `result: null` e `error: { "code": "EXECUTION_TIMEOUT" }`. Códigos de qualquer comando: `UNSUPPORTED_OPERATION`, `INVALID_PARAMETERS`, `EXECUTION_TIMEOUT` e `LOCAL_UNAVAILABLE`.
- **Envelope inválido** (UUID, data, prazo, `type` não texto, `version` não inteiro, `parameters` não objeto): o Agent não reserva e encerra o polling.
- **Operação ou versão desconhecida:** reservada e respondida com `UNSUPPORTED_OPERATION`; parâmetros fora do contrato, com `INVALID_PARAMETERS`. Nada é executado e o polling continua.

| Status | Situação |
| --- | --- |
| `400` | Contrato inválido, ou resultado incompatível com o comando |
| `401` | Credencial inválida ou identidade revogada |
| `404` | Recurso inexistente, alheio ou sem vínculo ativo |
| `409` | `requestId` com outra intenção, reserva incompatível ou resultado definitivo diferente |
| `410` | Vínculo original revogado, identidade indisponível na criação, ou comando expirado ou cancelado |
| `413` | Corpo acima do limite |
| `501` | Comando parental com `ENABLE_PARENTAL_COMMANDS` desligado |
| `503` | Indisponibilidade operacional |

Os erros usam o formato padrão do NestJS (`statusCode`, `message`, `error`). O Agent não registra o corpo.

## Comandos parentais (contrato)

Usam o mesmo ciclo do ping. Com `ENABLE_PARENTAL_COMMANDS` diferente de `true` (padrão), o backend não gera `set` e responde `501` a `read`. A conta gerenciada é definida localmente pelo Agent, nunca pelo backend ou pelo mobile.

| `type` (versão 1) | `parameters` | Resultado de sucesso |
| --- | --- | --- |
| `parental.app_filter.set` | `{ "blockedApplications": ["desktop:firefox-esr.desktop"], "blockInstallation": false }` | O filtro **confirmado por releitura**: `{ blockedApplications, blockInstallation }` |
| `parental.app_filter.read` | `{}` | O filtro observado, no mesmo formato. O Agent responde `UNSUPPORTED_OPERATION` |

- **`blockedApplications`:** até 200 identificadores únicos de 1 a 191 caracteres (`[A-Za-z0-9][A-Za-z0-9._+:-]*`, o `sourceId` dos relatórios). O backend ordena a lista.
- **`blockInstallation: true`:** `AllowUserInstallation` e `AllowSystemInstallation` falsos no malcontent.
- **Falhas próprias:** além dos quatro códigos comuns, `PERMISSION_DENIED`, `ACCOUNT_NOT_MANAGED`, `VERIFICATION_FAILED` e `POLICY_UNAVAILABLE`.
- **Confirmação:** o backend só aceita `succeeded` em `set` se o filtro devolvido for idêntico ao pedido (`400` caso contrário). Recebimento, claim ou configuração salva não significam aplicação.

### Origem dos comandos

`POST /devices/:id/commands` aceita só `agent.ping` e `parental.app_filter.read`; `set` retorna `400`. O `set` nasce quando o responsável altera as configurações de um **computador real** (`PATCH /simulation/devices/:id`, com `{ revision, settings }`), na mesma transação da nova revision:

- **Revision:** `ParentalPolicy.revision` recebe a revision das configurações e o comando a guarda em `policyRevision`. O `requestId` deriva de vínculo, revision e tentativa. Toda revision gera um comando, mesmo com o mesmo filtro.
- **Aplicativos:** entram em `blockedApplications` os apps do último relatório com `applicationRules[id] === false`.
- **Navegadores:** com `blockBrowsers`, entram os não permitidos em `allowedBrowsers` que constem do relatório: `firefox` → `firefox-esr` ou `firefox`, `chromium` → `chromium`, `brave` → `brave-browser`, `gnome-web` → `org.gnome.Epiphany` (`backend/src/simulation/real-app-filter.ts`).
- **Não bloqueáveis:** apps com `blockable=false` ficam fora do filtro, mesmo com regra antiga. Bloqueá-los retorna `400`; liberá-los é aceito.
- **Grupos:** apps com o mesmo `executable` são bloqueados juntos. A regra enviada para um vale para todos, e a resposta traz as regras a mais. Regras diferentes no mesmo grupo e no mesmo `PATCH` retornam `400`. Apps sem `blockable` e `executable` no relatório valem como bloqueáveis e sem grupo.
- **Recusa inteira:** nos `400` acima, e quando um app bloqueado tem `sourceId` fora do formato, nada é salvo.
- **Fora do filtro:** `ageRating` e `installationDecisions`, exceto quando revogar uma instalação aprovada bloqueia o app de mesmo id.
- **Flag desligada:** a revision é salva sem comando; o próximo `PATCH` com a flag ligada envia o filtro completo. Computador simulado nunca gera comando.

**Reemissão.** Com a flag ligada e vínculo ativo, cada `GET /agent/commands` confere se a revision atual está sem aplicação e sem erro. Se nenhum `set` do vínculo estiver vivo (`pending` ou `running` no prazo) e um da revision atual tiver expirado ou ficado sem resultado, o backend cria outro com o mesmo filtro e revision e novo `requestId`, entregue na mesma consulta. São no máximo 3 por revision; depois, a política fica `failed` com `EXECUTION_TIMEOUT`. Revision que nunca gerou `set` não é reemitida.

### Reconciliação

Cada vínculo tem no máximo uma política desejada (`ParentalPolicy`). Um novo `set` atualiza a política e cancela os `set` ainda `pending` do vínculo; um já reservado não é interrompido.

| Estado (`GET /devices/:deviceId/parental-policy`) | Significado |
| --- | --- |
| `pending` | A revision atual ainda não foi confirmada: comando aguardando, em execução ou `unknown` |
| `applied` | O Agent confirmou, com releitura, a revision atual |
| `failed` | A revision atual recebeu uma falha tipada; nova alteração volta a `pending` |
| `drifted` | A revision atual foi aplicada, mas o filtro observado depois é outro |

- **Resposta:** `state`, `revision`, `appliedRevision`, `appFilter`, `observedAppFilter`, `appliedAt`, `observedAt` e `error` (`{ code, at }` ou `null`). Sem política ou vínculo ativo, `404`.
- **Sucesso de revision antiga:** avança `appliedRevision` até ela; o estado continua `pending` até a atual ser confirmada.
- **Todo sucesso** cancela os `set` `pending` com revision até a confirmada, o que evita reexecução após um resultado atrasado.
- **`read`:** atualiza só o filtro observado.
- **Revogação do vínculo:** cancela os pendentes e marca os reservados como `unknown`. Um novo vínculo não herda a política.
- **`GET`/`PATCH /simulation/devices/:id` no computador real:** `appliedRevision` e `appliedAt` vêm da política. Há dois campos a mais: `error`, da revision atual, e `enforcement` (`enabled` ou `disabled`, conforme a flag). `drifted` só aparece em `/parental-policy`.

### Execução no Agent

`lux_agent.parental.apply_app_filter` executa o `set`:

1. **Conta.** Vem de `poll --managed-user`, nunca do comando. Ausente, inexistente, root ou membro de `sudo`, `admin` ou `wheel` → `ACCOUNT_NOT_MANAGED`, sem tocar no malcontent.
2. **Aplicativos.** Cada `sourceId` vira o caminho do executável ([resolução](integration.md#escrita-privilegiada-do-filtro-de-aplicativos)). App ausente, sem executável ou aberto por lançador genérico (`env`, `bash`, `xdg-open`, `flatpak`, `python3` e outros de `parental.GENERIC_LAUNCHERS`) → `POLICY_UNAVAILABLE`, sem gravar, porque bloquear o lançador atingiria outros apps. O relatório já marca esses casos como não bloqueáveis.
3. **Gravação.** Substitui o filtro anterior inteiro, inclusive o OARS, que fica vazio, e relê.
4. **Verificação.** Caminhos e flags idênticos aos desejados devolvem `succeeded` com os `sourceId` pedidos. Releitura diferente ou em lista de permissão → `VERIFICATION_FAILED`.
5. **Erros do malcontent.** `PERMISSION_DENIED` → `PERMISSION_DENIED`; `INVALID_USER` → `ACCOUNT_NOT_MANAGED`; bindings ausentes, D-Bus ou outro erro → `LOCAL_UNAVAILABLE`.

Regravar o mesmo filtro é inofensivo, e por isso a reemissão é reaplicada. Com o vínculo revogado, o filtro aplicado permanece ([contrato do Agent](integration.md#contrato-do-agent)).

## Contrato de relatórios do Agent

`PUT /agent/reports` leva ao responsável um retrato do computador com horário de coleta. É separado do [client simulado](../simulated/client.md), que tem endpoints próprios.

### Autenticação

Bearer com a credencial criada no [pareamento](integration.md#pareamento-pelo-agent); o backend guarda só o SHA-256. Na transação de gravação, a identidade precisa estar ativa e o computador, com vínculo ativo; senão, `401`.

### Relatório enviado

Corpo JSON de até 16 KiB:

```json
{
  "protocolVersion": 1,
  "reportId": "3c8d8a4c-9a07-4c64-98c8-8ea70f1b1b8c",
  "collectedAt": "2026-11-04T20:00:00.000Z",
  "applications": [
    {
      "sourceId": "desktop:firefox-esr.desktop",
      "name": "Firefox ESR",
      "category": "network",
      "allowed": true,
      "blockable": true,
      "executable": "/usr/lib/firefox-esr/firefox-esr"
    }
  ],
  "installationRequests": [
    {
      "sourceId": "a8e47b1a-8fcf-46da-85ad-69ff6a604d22",
      "applicationName": "Firefox",
      "requesterName": "Conta gerenciada",
      "requestedAt": "2026-11-04T19:58:00.000Z",
      "ageRating": "L"
    }
  ]
}
```

- **`reportId`:** UUID v4 criado pelo Agent, identifica uma coleta.
- **`collectedAt`:** horário UTC do computador; `receivedAt` é do servidor.
- **`sourceId`:** estável para o mesmo app ou pedido; na coleta, `desktop:` mais o nome do arquivo `.desktop`.
- **`applications`:** retrato completo que substitui o anterior. São coletados os `.desktop` do tipo `Application` sem `NoDisplay` ou `Hidden`, com `allowed: true`.
- **`installationRequests`:** insere ou atualiza; ausentes não são removidos e a decisão do responsável é preservada. O Agent envia lista vazia.
- **`blockable` e `executable`:** vêm juntos ou não vêm. `executable` é o caminho absoluto resolvido de `Exec`, ou `null` com `blockable=false` (sem executável, lançador genérico ou caminho longo demais). Combinação inconsistente → `422`; caminho relativo → `400`.
- **Tamanhos, em code points:** `sourceId` e `executable` 1–191, `name` e `applicationName` 1–200, `category` e `requesterName` 1–100, `ageRating` 0–20; até 200 itens por lista.
- **Corte:** acima de 200 apps ou 16 KiB, o Agent ordena por `sourceId`, envia o maior prefixo que cabe e avisa no stderr. Nomes longos são truncados e `sourceId` longo é ignorado.

### Resposta e erros

Gravação nova retorna `201`; repetição equivalente do mesmo `reportId`, `200` com o mesmo recibo, sem reaplicar:

```json
{
  "reportId": "3c8d8a4c-9a07-4c64-98c8-8ea70f1b1b8c",
  "accepted": true,
  "receivedAt": "2026-11-04T20:00:02.000Z",
  "applicationsReportedAt": "2026-11-04T20:00:02.000Z",
  "installationRequestsReportedAt": "2026-11-04T20:00:02.000Z"
}
```

| Status | Significado |
| --- | --- |
| `400` | JSON, UUID, data, tamanho ou campo inválido ou desconhecido |
| `401` | Bearer ausente, credencial inválida, identidade revogada ou computador sem vínculo ativo |
| `409` | `reportId` já aceito com conteúdo diferente; nada é gravado |
| `413` | Corpo acima do limite |
| `422` | `sourceId` repetido na mesma lista, ou `blockable` e `executable` inconsistentes |
| `503` | Falha de banco; o Agent conserva o relatório |

### Estados e confirmação

No diário, o relatório passa de `pending` para `acknowledged`, com o recibo, ou `rejected`, com `400`, `409`, `413` ou `422`.

- **Rejeitado:** não é reenviado, nem após reinício; o polling continua com aviso no stderr.
- **Sem vínculo ativo:** o Agent não envia, registra que aguarda um responsável e mantém o relatório para depois.
- **`429`, conexão e `5xx`:** fica `pending` para o próximo ciclo. `401`, TLS, `501` e `505` encerram o polling.

### Repetição e atomicidade

- **Agent:** grava `reportId` e conteúdo no diário antes do envio e, após timeout ou reinício, repete exatamente o mesmo relatório. Cada início do serviço faz uma nova coleta.
- **Backend:** inventário, pedidos, marcadores e recibo são gravados em uma transação; uma falha desfaz tudo ([banco](../backend/database.md#inventário-e-pedidos-persistidos)).

## Persistência e estados

| Estado | Significado |
| --- | --- |
| `pending` | Persistido e não reservado |
| `running` | Reservado pelo Agent, no prazo de execução |
| `succeeded` | Resultado validado e persistido |
| `failed` | Falha tipada e persistida |
| `expired` | Prazo de reserva terminou antes do claim |
| `cancelled` | Cancelado enquanto pendente: vínculo revogado, `set` mais novo ou sucesso de revision igual ou maior |
| `unknown` | Reservado sem resultado: prazo de execução encerrado ou vínculo revogado |

`expired` e o `unknown` por prazo são calculados na leitura, pelo relógio do servidor; a revogação grava `cancelled` e `unknown`. Comandos reservados não voltam à fila, e `succeeded` e `failed` são imutáveis. Há no máximo um comando em execução no prazo por computador. Histórico e transações: [banco](../backend/database.md#persistência-de-comandos).

## Agent e diário local

`poll --state-dir` ativa o processamento ([opções](../../lux-agent/README.md#poll)). A cada ciclo, o Agent consulta vínculos, envia relatórios, retoma comandos pendentes do diário e consulta no máximo um comando novo.

O diário é um SQLite privado (diretório `0700`, arquivos `0600`, sem symlinks ou hardlinks), com commit durável antes de cada efeito externo e `flock` contra duas instâncias. É vinculado por hash à origem e à credencial e recusa outro backend ou identidade. Ao gerar uma nova credencial, o pareamento descarta o diário da anterior.

1. Salva `claim_pending` com o `claimId` antes do POST. Resposta perdida ou reinício repete o mesmo UUID.
2. Confirma `running`, confere o prazo com `serverTime` e o tempo de ida e volta, e salva `started` antes de executar.
3. Salva `result` antes do PUT e `acknowledged` após o recibo.
4. No reinício, `result` é reenviado sem executar; `started` sem resultado não é repetido, e o backend mostra `unknown` ao vencer o prazo.
5. Claim com estado diferente de `running` vira `abandoned`; sem prazo, `uncertain`. Falha no diário impede a execução.

MySQL, disco local e execução não compartilham transação: não há garantia de execução exatamente uma vez, e a janela entre `started` e `result` é incerta.

## Rede e recuperação

Regras de conexão, espera entre consultas e códigos de saída estão em [Lux Agent](../../lux-agent/README.md#conexão-com-o-backend). Nos comandos:

- **`429`, conexão, timeout e `5xx`:** preservam o diário e repetem no próximo ciclo.
- **`501` e `505`, `401` e TLS:** encerram o polling.
- **`404` e `410` em claim ou resultado:** marcam a entrada como `abandoned` e o polling continua.
- **`409`:** encerra com diagnóstico e preserva o mesmo `claimId`.
- **Prazo de rede:** vale por requisição e é independente do prazo de execução. SIGINT e SIGTERM não apagam pendências.

Testes: [comandos no MySQL](../../backend/test/commands.mysql-test.mjs), [comandos parentais no MySQL](../../backend/test/parental-commands.mysql-test.mjs) e [Agent](../../lux-agent/tests/test_commands.py).
