# Banco de dados

MySQL 8.4, em Docker, local ou em servidor acessível, com o mesmo schema e as mesmas migrations Prisma. Só o backend acessa o banco: mobile e Lux Agent não recebem credenciais MySQL.

## Modelos

Definidos em `backend/prisma/schema.prisma`; os identificadores são UUID.

| Modelo | O que guarda | Regra principal |
| --- | --- | --- |
| `Guardian` | Conta do responsável, hashes da senha e da resposta de segurança, `tokenVersion` | Email único |
| `Device` | Computador, usuário gerenciado, responsável atual, `isDemo` e marcadores de relatório | `guardianId` opcional; o nome não é único |
| `AgentIdentity` | Hash da credencial, revogação e último contato do Agent | Uma por computador; hash único |
| `PairingSession` | Hash do token, prazo, consumo, revogação e alvo | Hash único; exatamente um alvo |
| `DeviceAssociation` | Histórico de vínculos entre responsável e computador | Um vínculo ativo por computador |
| `InstalledApplication` | Inventário de aplicativos do computador | Único por computador e `sourceId` |
| `InstallationRequest` | Pedidos de instalação e sua decisão | Único por computador e `sourceId` |
| `AgentReport` | Recibo de cada relatório: hash, horários e contagens | Único por computador e `reportId` |
| `AgentCommand` | Intenção, prazos, reserva e resultado do comando | Único por vínculo e `requestId`, e por computador e `claimId` |
| `ParentalPolicy` | Política desejada, aplicada e observada | Uma por vínculo |
| `SimulationState` | Configurações e revisão do computador simulado ou real; confirmação e presença do simulado | Um por vínculo |

## Com Docker

Comandos no [guia de instalação](../setup.md#3b-alternativa-mysql-e-backend-no-docker); portas e inicialização em [Backend](api.md#executar-com-docker).

- **Dados:** ficam no volume `mysql_data`. `docker compose down` não o remove.
- **Credenciais:** a imagem aplica as variáveis `MYSQL_*` só quando o diretório de dados está vazio. Mudar a `.env` depois não altera contas nem banco; não remova o volume para resolver isso.
- **Endereço:** `mysql:3306` no container; `MYSQL_HOST` e `MYSQL_PORT` no host.

## Sem Docker

- **Banco e conta:** criados pelo [guia de instalação](../setup.md#3c-alternativa-sem-docker). A aplicação não usa root.
- **Acesso remoto:** o administrador libera a origem da conexão, porque `'localhost'` não autoriza outros computadores. Vale também para MySQL no Windows acessado pelo WSL com NAT ([contas MySQL](https://dev.mysql.com/doc/refman/8.4/en/creating-accounts.html)).
- **Transporte:** conexão remota exige TLS ou chave confiável ([Backend](api.md#desenvolvimento-no-host)).

## Prisma e SQL

- **Acesso padrão:** Prisma. SQL direto fica para locks, verificação da conexão e [objetos SQL](#objetos-sql-programáveis), com consultas parametrizadas.
- **Versionamento:** o que o schema Prisma não expressa fica no SQL das migrations; evite alterações manuais.
- **Aplicar:** `npm run prisma:migrate:deploy` em `backend/`, ou a inicialização do Compose. Não exige shadow database.
- **Client:** `npm run prisma:generate` gera código ignorado pelo Git, sem alterar o banco.

### Criar migration

Use um banco exclusivo de desenvolvimento. O Prisma cria e remove bancos temporários de comparação ([shadow databases](https://www.prisma.io/docs/orm/v7/prisma-migrate/understanding-prisma-migrate/shadow-database)), e a conta da aplicação precisa de permissão para isso.

1. Como administrador, conceda as permissões:

   ```sql
   GRANT CREATE, ALTER, DROP, INDEX, REFERENCES ON `prisma_migrate_shadow_db%`.* TO 'piplup_app'@'localhost';
   ```

   No Compose, entre com `docker compose exec mysql mysql -u root -p` e use `'piplup_app'@'%'`. Ajuste o nome se mudou `MYSQL_USER`.
2. Confira `SHOW VARIABLES LIKE 'partial_revokes';`: o grant por padrão de nome requer `OFF`. Com `ON`, peça ao administrador uma shadow database específica.
3. Altere o schema e gere o SQL sem aplicar:

   ```bash
   npm run prisma:migrate:dev -- --name <nome> --create-only
   ```

   No Docker, prefixe com `docker compose run --rm backend`; o SQL fica no host.
4. Revise `prisma/migrations/<data_nome>/migration.sql` e versione-o com o schema.
5. Aplique com `npm run prisma:migrate:deploy` e gere o client. No Docker, `docker compose restart backend` faz os dois.

Se o Prisma detectar drift e pedir reset do banco da aplicação, interrompa e investigue. Nunca use o banco principal como shadow.

### Seed de dispositivos

Comandos no [guia de instalação](../setup.md#3b-alternativa-mysql-e-backend-no-docker).

- **Requisitos:** `NODE_ENV=development`, migrations aplicadas e `DEV_GUARDIAN_EMAIL` de uma conta existente.
- **Resultado:** dois computadores fictícios com `isDemo: true` e `guardianId` do responsável, sem `AgentIdentity` nem `DeviceAssociation`.
- **Repetição:** não duplica nem atualiza os computadores existentes, e não cria responsáveis.

## Contrato de persistência do pareamento

- **Segredos:** token e credencial são guardados só como hash SHA-256. O token vale cinco minutos e a validação não estende o prazo.
- **Alvo da sessão:** um computador existente (`deviceId`) ou um autorregistro (os quatro campos `registration*`). A CHECK `PairingSession_target_check` exige exatamente um.
- **Um vínculo ativo por computador:** índice único em `activeDeviceId`, que fica `NULL` na revogação.
- **Consistência do vínculo:** a CHECK `DeviceAssociation_active_state_check` liga `activeDeviceId` a `revokedAt`.
- **CHECKs:** as duas existem só no SQL versionado; não as remova em novas migrations.
- **Exclusão:** sessões, vínculos e comandos usam `RESTRICT` na referência a `Device`. Excluir um computador exige removê-los antes.
- **Concorrência:** criar sessão, consumir e revogar bloqueiam a linha de `Device`. No autorregistro, o consumo bloqueia a linha da sessão, porque o computador só nasce ali.
- **Consumo:** revalida token e identidade após o bloqueio e grava consumo e vínculo na mesma transação; no autorregistro, também `Device` e `AgentIdentity`. Uma falha desfaz tudo.
- **Revogação:** retira o responsável atual e revoga as sessões pendentes.

## Objetos SQL programáveis

Criados na migration `20261109190000_academic_sql_objects`. A view é recriada em `20261118180000_agent_presence`.

| Objeto | Uso |
| --- | --- |
| `fn_pairing_session_status` | Estado do token, nesta precedência: revogado, consumido, expirado, pendente. Recebe o instante como argumento, o que a torna determinística. |
| `vw_device_overview` | Listagem de computadores com vínculo atual e último contato, sem hashes nem credenciais. |
| `sp_revoke_device_association` | Revogação pelo responsável ou pelo Agent: encerra vínculo e sessões, cancela comandos pendentes e marca os em execução como `unknown`. |
| `trg_pairing_session_keep_consumed` | Recusa mudar a data ou o responsável de um token já consumido. |

- **Último contato na view:** `SimulationState.lastSeenAt` no computador demonstrativo e `AgentIdentity.lastSeenAt` no real com vínculo ativo. Sem identidade válida, é nulo.
- **Autorização:** o service autoriza antes de chamar a procedure, que bloqueia `Device` e recusa vínculo inválido com `SIGNAL SQLSTATE '45000'`.
- **Transação:** a procedure participa da transação de `PairingService` e não abre outra. Um erro desfaz tudo; a API responde `404` para vínculo não autorizado e `503` para falha operacional.
- **Permissões:** função, view e procedure usam `SQL SECURITY INVOKER`. A conta da API precisa de `SELECT`, `EXECUTE` e das permissões usadas pela procedure; a de migrations, das de criação.
- **Binlog:** o Compose habilita `log_bin_trust_function_creators=ON`, que permite criar função e trigger sem `SUPER`. Em outro servidor, o administrador prepara isso antes do `migrate deploy`; sem a preparação, ocorre o erro 1419.

Os testes desses objetos rodam em banco exclusivo ([Testes](../testing/test-suite.md)). Referências: [stored programs](https://dev.mysql.com/doc/refman/8.4/en/stored-programs-defining.html) e [SQL parametrizado no Prisma 7](https://www.prisma.io/docs/orm/v7/prisma-client/using-raw-sql/raw-queries).

## Inventário e pedidos persistidos

- **Ingestão:** `PUT /agent/reports` grava inventário, pedidos, `AgentReport` e marcadores na mesma transação.
- **Inventário:** cada relatório substitui o anterior. O UUID é preservado para o mesmo `sourceId`, porque `applicationRules` o referencia.
- **Bloqueio:** `blockable` (padrão `true`) e `executable` (caminho ou `NULL`) agrupam apps bloqueados juntos ([protocolo](../lux/agent-protocol.md#relatório-enviado)).
- **Pedidos:** estado `PENDING`, `APPROVED` ou `DENIED`; um novo relatório do Agent não altera a decisão.
- **Marcadores:** `applicationsReportedAt` e `installationRequestsReportedAt`, em `Device`, distinguem relatório ausente de relatório vazio.
- **Exclusão:** inventário, pedidos e recibos são removidos em cascata com o computador; revogar o vínculo não os apaga.

As consultas estão em [Backend](api.md#consultas-de-aplicativos-e-pedidos-de-instalação).

## Persistência de comandos

- **Histórico:** `AgentCommand` referencia computador, vínculo e identidade com `RESTRICT`.
- **Concorrência:** criação, reserva, resultado e revogação bloqueiam a mesma linha de `Device`. Comandos, pareamento e relatórios usam `READ COMMITTED`, o que evita deadlocks de gap locks entre computadores.
- **Expiração e timeout:** calculados na leitura, sem cron. A revogação grava o cancelamento ou a incerteza.

Os estados estão no [protocolo](../lux/agent-protocol.md#persistência-e-estados).

## Estado demonstrativo e presença

- **Simulação:** `SimulationState` pertence ao vínculo, então um novo vínculo começa sem configurações nem presença do anterior ([contrato](../simulated/client.md#contrato-da-simulação)).
- **Presença simulada:** heartbeat ou relatório do client renova `SimulationState.lastSeenAt`.
- **Presença do Agent real:** o guard renova `AgentIdentity.lastSeenAt`, no máximo a cada 10 s ([Backend](api.md#presença-do-agent-real)). Uma nova identidade começa sem presença.
