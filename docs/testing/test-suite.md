# Testes

## Cobertura e limites

| Camada | Ferramenta / localização | O que verifica |
| --- | --- | --- |
| Backend unitário | Vitest, `backend/src/**/*.spec.ts` | Regras de autenticação, consultas, contratos e tratamento de falhas com persistência substituída |
| API HTTP | Vitest/Supertest, `backend/test/app.e2e-spec.ts` | Guards, DTOs, rotas e status HTTP com Prisma substituído |
| Banco e API reais | Node test runner, `backend/test/*.mysql-test.mjs` e `*.mysql-serial-test.mjs` (à parte) | Migrations, autenticação, isolamento, concorrência, relatórios, comandos e objetos SQL em MySQL 8.4 |
| Mobile | `mobile/scripts/api.test.mjs` | Contratos, seleção, traduções, temas, armazenamento, prazos locais, perfis e falhas |
| Client | `simulated-client/test/` | Cadastro, identidade, sincronização, pedidos e integração com serviços mobile/API/MySQL |
| Lux Agent | `unittest`, `lux-agent/tests/` | Conexão HTTPS, consulta, comandos, diário, relatórios, pareamento, janela e filtro de aplicativos |
| Interface web | Cypress 16.2.1, `e2e/cypress/e2e/mvp.cy.js` | Os cinco cenários abaixo |

O Cypress testa a **versão web do mesmo aplicativo Expo**, exportada para produção, com NestJS, MySQL e client simulado reais:

| Caso de uso | Cenário |
| --- | --- |
| UC01 | Credenciais incorretas são rejeitadas e uma nova tentativa é permitida |
| UC04/UC05 | Restrições confirmadas somente depois da resposta do simulador |
| UC06 | Pedido de instalação do client simulado recebido e recusado |
| UC05 | Falha de rede não confirma a alteração nem encerra a sessão |
| UC03 | Revogação retira o PC da lista do responsável |

- **Preparação:** o pareamento é feito por chamadas reais à API. Só o cenário de falha de rede intercepta uma requisição.
- **Isolamento:** cada teste usa conta e PC próprios e remove apenas os seus dados.
- **Proteção:** a suíte exige `NODE_ENV=test`, banco terminado em `_test` e execução no container de testes. Não execute testes MySQL contra o banco de uso diário.
- **Fora do Cypress:** câmera, permissões, armazenamento nativo, acessibilidade e navegação Android/iOS estão no [roteiro em aparelho](mobile-manual.md). As políticas no Lux estão em [Validação](validation.md).

## Execução completa em Docker

Com o Docker em execução, crie um arquivo privado **fora do repositório**, com credenciais exclusivas de teste:

```dotenv
MYSQL_DATABASE=piplup_academic_test
MYSQL_USER=piplup_test
MYSQL_PASSWORD=<senha-aleatoria-de-teste>
JWT_SECRET=<segredo-aleatorio-de-pelo-menos-32-bytes>
```

Na raiz, substitua o caminho do arquivo:

```bash
docker compose -p piplup-tests --env-file /caminho/privado/test.env -f docker-compose.test.yml run --build --rm tests
```

A imagem contém Node, Cypress e navegador. O MySQL 8.4 roda em `tmpfs`, sem publicar portas e separado do volume de desenvolvimento. A suíte executa, em sequência:

1. Gera o Prisma, aplica as migrations e compila a API.
2. Roda os `*.mysql-test.mjs` do backend e a integração do client.
3. Exporta o mobile web e executa o Cypress em modo headless.

`PIPLUP_TEST_BROWSER`, no arquivo privado, seleciona o navegador; o padrão é Electron.

Depois de conferir os resultados, remova os containers do projeto de testes, o que descarta o banco em memória:

```bash
docker compose -p piplup-tests --env-file /caminho/privado/test.env -f docker-compose.test.yml down
```

## Execução fora do Docker

A suíte em Docker não inclui:

- **Backend:** unitários, HTTP e o teste de rollback (`*.mysql-serial-test.mjs`), em [Backend](../backend/api.md#verificações).
- **Mobile:** testes de contrato, em [Mobile](../mobile/app.md#verificações-e-builds).
- **Client:** unitários, em [Client](../simulated/client.md#verificações).
- **Lux Agent:** `python3 -B -m unittest discover -s tests`, em `lux-agent/`.

Lint e typecheck ficam nos mesmos documentos. Não execute suítes de integração em paralelo com processos que recompilam `backend/dist`.

## Evidências

- **Cypress:** relatório JUnit em `e2e/results/` e captura de tela das falhas em `e2e/cypress/screenshots/`, ignorados pelo Git. A digitação das credenciais não aparece no Command Log.
- **Testes Node:** casos aprovados e falhos no terminal.
- **Última execução:** registrada em [Validação](validation.md).
