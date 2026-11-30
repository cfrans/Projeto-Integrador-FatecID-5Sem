# Backend

API REST em NestJS 12.1.2, TypeScript e Node.js 24 LTS (24.15 ou superior na linha 24). Prisma 7.10.0 acessa MySQL 8.4 por `@prisma/adapter-mariadb`. As versões são fixadas no lockfile.

## Estrutura e convenções

```text
backend/
  src/main.ts            inicialização e Swagger
  src/app.controller.ts  saúde da API e do banco
  src/config/            ambiente e conexão MySQL
  src/prisma/            módulo e serviço Prisma
  src/auth/              conta, login, recuperação e proteção JWT
  src/devices/           dispositivos, aplicativos e pedidos por responsável
  src/pairing/           pareamento e autenticação do Agent
  src/commands/          comandos tipados, reserva e resultado
  src/agent/             relatórios e ferramenta administrativa
  src/simulation/        client simulado e configurações do computador real
  prisma/                schema, migrations e seeds
  test/                  testes HTTP e MySQL
```

O projeto usa ESM, Vitest e Oxlint. Controllers recebem HTTP, services concentram a lógica e DTOs validam entradas e documentam os contratos.

- **Saúde:** `GET /health` consulta o banco e retorna `{ "status": "ok", "database": "ok" }`, ou `503` se a consulta falhar. Sem conexão inicial com o banco, a aplicação não inicia.
- **Swagger:** `/docs`, com OpenAPI em `/docs-json`.
- **Validação da entrada e limites:** [Segurança](../architecture/security.md#controles-implementados).
- **Transporte:** HTTP no ambiente local; [HTTPS de desenvolvimento](../lux/https-development.md) para o Agent.

## Executar com Docker

Os comandos estão no [guia de instalação](../setup.md#3b-alternativa-mysql-e-backend-no-docker); volume e credenciais do MySQL, em [Banco](database.md#com-docker). Funcionamento do container:

- **Portas:** a API é publicada em todas as interfaces (`PORT`), para acesso do celular pela LAN, e o MySQL só em `127.0.0.1` (`MYSQL_PORT`). Use numa rede confiável, com firewall.
- **Inicialização:** após o healthcheck do MySQL, o estágio `development` gera o Prisma Client, aplica as migrations e executa `start:dev -- --no-shell`. A flag evita processos Node órfãos, porque a imagem slim não contém `ps`. O backend reinicia em caso de falha.
- **Arquivos:** `src`, `prisma` e as configurações de compilação são montados do host; `node_modules`, `generated` e `dist` pertencem ao container.
- **Rebuild:** qualquer mudança no `package.json`, inclusive scripts, e no Dockerfile exige `docker compose up -d --build`. Mudanças no schema e novas migrations exigem reiniciar o backend.
- **Scripts:** use `docker compose run --rm`. Seed ou build por `exec` pode apagar o `dist` do servidor em watch.

## Desenvolvimento no host

Siga o guia de instalação [com MySQL no Docker](../setup.md#3a-recomendado-no-windows-mysql-no-docker-e-backend-pelo-npm) ou [sem Docker](../setup.md#3c-alternativa-sem-docker).

- **Configuração:** a `.env` da raiz é carregada sem sobrescrever variáveis já injetadas; `backend/.env` é um fallback legado.
- **Conexão:** usuário, senha e nome do banco são codificados ao compor a URL Prisma. `MYSQL_HOST` e `MYSQL_PORT` valem no host; no Compose, o endereço é `mysql:3306`.
- **Autenticação MySQL:** `MYSQL_ALLOW_PUBLIC_KEY_RETRIEVAL=true` permite obter a chave RSA do `caching_sha2_password` em localhost e na rede Docker. Sem declaração, fica desabilitada. Para banco remoto, mantenha-a desabilitada e configure TLS com validação de certificado ou uma chave confiável ([opções do driver](https://mariadb.com/docs/connectors/mariadb-connector-nodejs/node-js-connection-options)).

### Seeds

Os comandos estão no guia de instalação. O seed de conta exige `NODE_ENV=development` e `DEV_GUARDIAN_*`, com senha de 12 a 128 caracteres; falha se o email já existir e não altera contas. O seed de dispositivos está em [Banco](database.md#prisma-e-sql).

### Verificações

Em `backend/`:

```bash
npm run prisma:validate
npm run lint
npm run typecheck
npm run build
npm test
npm run test:e2e
```

`npm test` e `npm run test:e2e` usam Prisma mockado; o segundo abre uma porta local. `npx prisma migrate status` confere as migrations. A cobertura de cada camada e a execução completa em Docker estão em [Testes](../testing/test-suite.md).

Para os testes com MySQL real fora do Docker, crie um arquivo privado, fora do Git, com as variáveis MySQL, `JWT_SECRET` e `NODE_ENV=test`. O banco deve ser dedicado, com nome terminado em `_test`:

```bash
node --env-file=/caminho/privado.env node_modules/prisma/build/index.js migrate deploy
npm run prisma:generate
npm run build
node --env-file=/caminho/privado.env --test test/*.mysql-test.mjs
node --env-file=/caminho/privado.env --test test/*.mysql-serial-test.mjs
```

As variáveis do arquivo têm precedência sobre a `.env`. Com elas já no ambiente, `npm run test:mysql` executa os dois grupos de testes. Os `*.mysql-serial-test.mjs` rodam sozinhos: o teste de rollback cria e remove um trigger em `Device`, e esse DDL em paralelo causa deadlocks de metadata lock (1213).

## Autenticação

| Endpoint | Acesso | Finalidade e sucesso |
| --- | --- | --- |
| `POST /auth/register` | Público | `{ name, email, password }` → `201` com `{ id, name, email }` |
| `POST /auth/login` | Público | `{ email, password }` → `{ accessToken, expiresIn: 1800, guardian: { id, name, email } }` |
| `GET /auth/me` | JWT | Restaura o perfil público |
| `POST /auth/logout` | JWT | Encerra todas as sessões; `204` |
| `PATCH /auth/me/email` | JWT | Troca o email e retorna o perfil |
| `PATCH /auth/me/password` | JWT | `{ currentPassword, newPassword }`; encerra todas as sessões; `204` |
| `GET /auth/me/security-question` | JWT | `{ question }`, ou `null` sem pergunta |
| `PUT /auth/me/security-question` | JWT | `{ question, answer }`; salva a pergunta e o hash da resposta |
| `POST /auth/recovery/question` | Público | `{ email }` → `{ question }` |
| `POST /auth/recovery/verify` | Público | `{ email, answer }` → `{ valid: true }` |
| `POST /auth/recovery/reset` | Público | `{ email, answer, newPassword }`; encerra todas as sessões; `204` |

Erros: `400` corpo inválido, senha atual ou resposta de segurança incorreta; `401` credenciais ou token inválidos; `409` email já usado; `429` excesso de tentativas; `503` falha operacional.

- **Dados:** nome e email são normalizados; senhas e respostas usam Argon2id. Senhas novas têm de 8 a 128 caracteres; o login aceita de 1 a 128. A resposta de segurança tem no mínimo 4 caracteres ao ser definida; respostas antigas mais curtas continuam válidas.
- **Token:** JWT HS256 de 30 minutos, emissor `piplup-api`, audiência `piplup-mobile`, com `sub` (responsável) e `ver` (`Guardian.tokenVersion`). Cada requisição compara `ver` com o banco; logout, troca e redefinição de senha incrementam a versão e revogam todos os tokens emitidos.
- **Segredo:** `JWT_SECRET` é obrigatório, com pelo menos 32 bytes UTF-8, sem valor padrão.
- **Recuperação:** sem conta ou sem pergunta, `question` responde `200` com uma pergunta fictícia estável, escolhida por HMAC do email com `JWT_SECRET`. `verify` e `reset` usam o mesmo `400` para email inexistente, conta sem pergunta e resposta errada.
- **Limite de tentativas:** por minuto, IP e rota: 20 em `login` e `register`; 5 em cada `recovery/*` e em `POST /agent/registrations`. O contador é em memória ([limitações](../architecture/security.md#limitações)).

## Listagem de dispositivos

`GET /devices` (JWT) consulta a view [`vw_device_overview`](database.md#objetos-sql-programáveis) filtrada pelo responsável autenticado, em ordem de nome e UUID. Retorna uma lista de `{ id, name, managedUser, status, lastSeen, isDemo, paired, associationId? }`; falha operacional retorna `503`.

- `paired` é verdadeiro quando há uma associação ativa.
- `status` é `unverified` (sem contato, `lastSeen` nulo), `online` ou `offline`. Computadores demonstrativos seguem a [presença da simulação](../simulated/client.md#contrato-da-simulação), com limite de 15 segundos.

## Presença do Agent real

- `AgentAuthGuard` registra `AgentIdentity.lastSeenAt` em toda requisição autenticada de dispositivo não demonstrativo, sem endpoint de heartbeat. Só grava se o valor estiver vazio ou com mais de 10 s; falha nessa escrita não bloqueia a requisição.
- O dispositivo fica `online` até 60 s após o último contato. O polling padrão é de 15 s com jitter de 20%; com `--interval` acima de ~45 s, o computador aparece offline entre ciclos.
- O mesmo cálculo aparece em `GET /devices` e em `connection` de `GET /simulation/devices/:id`. Presença é independente da aplicação de políticas.

## Contratos de pareamento

Cada computador tem no máximo um responsável ativo. A identidade do Agent é uma credencial aleatória própria, independente do JWT e armazenada só como hash; o `deviceId` não autentica. O fluxo local e a autorização administrativa estão em [Integração Lux](../lux/integration.md#pareamento-pelo-agent); a persistência e as transações, em [Banco](database.md#contrato-de-persistência-do-pareamento).

| Endpoint | Acesso | Corpo e sucesso |
| --- | --- | --- |
| `POST /agent/registrations` | Público | `{ credentialHash, name, managedUser }` → `{ token, expiresAt, qrPayload }` |
| `POST /agent/pairing-sessions` | Agent | Corpo vazio → `{ token, expiresAt, qrPayload }` |
| `GET /agent/associations` | Agent | Histórico do próprio computador: `{ id, createdAt, revokedAt, guardian: { id, name } }` |
| `DELETE /agent/associations/:associationId` | Agent | Revoga o vínculo do próprio computador; `204` |
| `POST /pairing/validate` | JWT | `{ token }` → `{ valid: true, expiresAt, device: { id, name, managedUser, isDemo } }`, sem consumir |
| `POST /pairing/complete` | JWT | `{ token }` → dispositivo com `paired: true` e `associationId`; consome o token |
| `DELETE /devices/:deviceId/association` | JWT | Revoga o vínculo sem excluir o computador; `204` |

- **Token e QR:** 32 bytes aleatórios em base64url, cinco minutos, uso único. O QR usa `piplup://pair?token=<token>`, sem URL da API nem credencial.
- **Autorregistro:** `credentialHash` tem 64 caracteres hexadecimais minúsculos; `name` e `managedUser`, de 1 a 100 caracteres. Repetir o registro com o mesmo hash revoga as sessões pendentes; hash já usado por uma identidade, ativa ou revogada, é recusado. O `complete` cria `Device`, `AgentIdentity` e vínculo; até lá a credencial recebe `401`.
- **Validação:** não reserva o computador nem prolonga o prazo.
- **Revogação:** retira o acesso imediatamente e invalida sessões pendentes; novo pareamento exige nova sessão. As políticas já aplicadas no computador não mudam.
- **Segredos:** tokens não vão em URLs HTTP e credenciais não vão em logs nem no mobile. HTTPS é obrigatório fora do desenvolvimento local.
- **Identidades demonstrativas:** aceitas só com `NODE_ENV` `development` ou `test`.

| Erro | Situação |
| --- | --- |
| `400` | Corpo inválido |
| `401` | Autenticação ausente ou inválida |
| `404` | Recurso de terceiros |
| `409` | Vínculo existente ou credencial já registrada |
| `410` | Token inválido, expirado, consumido ou revogado |
| `429` | Excesso de registros |
| `503` | Banco indisponível |

### Provisionamento e invalidação administrativa

Computadores reais usam o autorregistro. Esta ferramenta serve a desenvolvimento e operação, executada por quem administra o backend, após migrations e build:

```bash
npm run agent:provision -- --name "Lux sala" --output /caminho/seguro/agent-credential
npm run agent:revoke -- --device-id <uuid>
```

- **Provisionar** cria o computador sem responsável e grava a credencial em arquivo novo, com permissão `0600`, sem imprimir o segredo. O administrador a transfere por canal seguro e a instala em `/etc/lux-agent/credential` (dono `lux-agent`, `0600`).
- **Revogar** invalida a identidade, as sessões e o vínculo ativo. Credencial perdida ou comprometida exige novo registro; o histórico anterior é preservado, sem transferir vínculos.
- `--managed-user <conta>` (até 100 caracteres) é só exibição; a conta gerenciada de fato é configurada no Agent.
- `--demo`, com `NODE_ENV=development`, cria uma fixture `isDemo: true`. Não provisione fixtures como computadores reais.

## Consultas de aplicativos e pedidos de instalação

| Endpoint | Resposta |
| --- | --- |
| `GET /devices/:deviceId/applications` | `{ id, name, category, allowed, blockable, executable }`, por nome e UUID |
| `GET /devices/:deviceId/installation-requests` | Só `PENDING`: `{ id, applicationName, requesterName, requestedAt, ageRating }`, por data e UUID |
| `GET /devices/:deviceId/installation-requests/history` | Os mesmos campos, mais `status: APPROVED \| DENIED`; só pedidos a partir da criação do vínculo atual |

- **Acesso:** JWT e associação ativa. Dispositivo inexistente, alheio ou sem vínculo retorna o mesmo `404`; UUID inválido, `400`; falha operacional, `503`.
- **Relatório:** as consultas devolvem o último relatório persistido. Sem relatório recebido, retornam `503` com mensagem própria; relatório vazio retorna `[]` ([persistência](database.md#inventário-e-pedidos-persistidos)).
- **`allowed`:** no computador real, reflete a política desejada, aplicada pelo comando parental. O bloqueio por grupo de `executable` segue as [regras do protocolo](../lux/agent-protocol.md#origem-dos-comandos).
- **Origem:** o Agent real publica só aplicativos, por `PUT /agent/reports` ([contrato](../lux/agent-protocol.md#contrato-de-relatórios-do-agent)); pedidos de instalação existem só na simulação.

## Comandos do Agent

Criação, reserva, resultado e reconciliação estão no [protocolo do Agent](../lux/agent-protocol.md). Quando o contrato do relatório muda, o backend é atualizado antes do Agent, porque a validação recusa campos desconhecidos com `400`.

## Simulação para demonstração

`src/simulation` atende o client simulado em `development`/`test` e as configurações do computador real ([contrato](../simulated/client.md#contrato-da-simulação)).

## Dependências

O override de MariaDB 3.5.4, restrito ao adapter Prisma, corrige vulnerabilidades do driver ([changelog](https://github.com/mariadb-corporation/mariadb-connector-nodejs/releases/tag/3.5.4)). A CLI Prisma entra na árvore de produção por peer dependency do client. Confira com `npm audit`; atualizações precisam preservar a compatibilidade entre Prisma, Node e NestJS.
