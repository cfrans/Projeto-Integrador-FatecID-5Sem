# Engenharia de Software III

## Cenário e escopo

O responsável acompanha computadores, altera restrições e decide pedidos de instalação pelo celular, com API e MySQL. No Lux real, o Agent aplica apps, navegadores e instalação e confirma por releitura, e o pareamento usa uma janela GTK. O client simulado cobre o mesmo fluxo sem um Lux, além de classificação etária e pedidos de instalação, e confirma somente sua simulação. O [Produto](overview.md) define atores e escopo; a [Arquitetura](../architecture/overview.md), os componentes.

## Rastreabilidade dos requisitos da disciplina

| Requisito | Artefato e evidência |
| --- | --- |
| Modelagem orientada a objetos | Diagramas de domínio e classes da aplicação abaixo, derivados do schema Prisma e das classes NestJS |
| Backlog | Histórias priorizadas, critérios de aceite e estado nesta página |
| Casos de uso | Diagrama UML e especificações resumidas abaixo |
| Arquitetura | [Componentes, contratos e fronteiras](../architecture/overview.md#componentes-e-responsabilidades) |
| Aplicação de testes | Unitários, HTTP, integração MySQL e cenários Cypress em `e2e/`; instruções em [Testes](../testing/test-suite.md) |
| Padrões de projeto | Adapter e Strategy identificados no código, além de injeção de dependências |
| Protótipo funcional | Rotas Expo em `mobile/src/app`, features integradas à API e [client demonstrativo](../simulated/client.md); o [protótipo visual](design.md) é uma referência separada |
| Metodologia ágil | Backlog e fluxo incremental abaixo |

## Diagramas UML

### Casos de uso

![Casos de uso do MVP](../diagrams/use-cases.svg)

[Fonte PlantUML](../diagrams/use-cases.puml). UC02 cobre validação e consumo do pareamento. O cadastro de PC demonstrativo pertence ao ambiente de desenvolvimento/teste.

| Caso | Pré-condição e resultado esperado | Alternativas relevantes |
| --- | --- | --- |
| UC01 — Conta e autenticação | Criar responsável e autenticar com JWT; sessão permite abrir a Home | Dados inválidos, e-mail duplicado, senha incorreta, sessão expirada e API indisponível |
| UC02 — Pareamento | Responsável autenticado e computador com autorização local (Lux real) ou identidade demonstrativa; validar token, confirmar e criar um vínculo ativo | Token inválido/expirado/reutilizado, PC já vinculado e consumo concorrente; nenhuma falha cria vínculo parcial |
| UC03 — Dispositivos e revogação | Consultar somente PCs autorizados; remover vínculo após confirmação | Outro responsável não pode consultar/remover; revogação retira acesso e invalida sessões e comandos não concluídos |
| UC04 — Restrições | Selecionar PC pareado, consultar inventário e enviar configuração versionada; no Lux real, o Agent aplica apps, navegadores e instalação | Relatório ausente, app não bloqueável, conflito de revisão e vínculo revogado; classificação etária somente na simulação |
| UC05 — Sincronização | Distinguir configuração pendente, aplicada (confirmada pelo Agent ou pelo client), falha e indisponibilidade | Rede, Agent ou client interrompidos não produzem confirmação falsa; a reconexão permite nova consulta |
| UC06 — Pedido de instalação | Client publica pedido; responsável permite/recusa; client publica resultado | Decisão ainda pendente, pedido já decidido, falha de comunicação e consulta de outro vínculo |
| UC07 — Conta e preferências | Alterar e-mail/senha, configurar recuperação, idioma, tema e horário local | Falhas de autenticação/armazenamento; horário local não representa bloqueio automático |
| UC08 — Perfis | Responsável salva configuração portátil no aparelho e confirma PC de destino antes de aplicar | Perfil duplicado, armazenamento inválido, vínculo/revisão alterados; regras individuais e prazos não são copiados |

### Classes de domínio

![Classes do domínio persistido](../diagrams/domain-classes.svg)

[Fonte PlantUML](../diagrams/domain-classes.puml). É uma modelagem do domínio persistido em `backend/prisma/schema.prisma`. `Guardian` é a conta do responsável na API; a conta gerenciada do sistema operacional é outra identidade.

### Classes da aplicação

![Classes e dependências da aplicação](../diagrams/application-classes.svg)

[Fonte PlantUML](../diagrams/application-classes.puml). Recorte das classes existentes, sem listar todos os módulos. Controllers recebem HTTP, services coordenam regras e transações, Prisma acessa o banco. O mobile usa componentes e hooks funcionais React.

Para regenerar os SVGs com um PlantUML já disponível, execute na raiz:

```bash
java -jar /caminho/plantuml.jar -tsvg docs/diagrams/*.puml
```

## Padrões presentes no código

| Padrão | Onde aparece | Benefício e limite |
| --- | --- | --- |
| Adapter | `PrismaMariaDb`, configurado por `backend/src/prisma/prisma.service.ts` | Adapta o driver MariaDB/MySQL ao contrato de persistência Prisma; implementação fornecida pela biblioteca |
| Strategy | `backend/src/auth/jwt.strategy.ts`, sobre `PassportStrategy(Strategy)` do Passport JWT | Encapsula validação JWT e resolução do responsável; não há mecanismo próprio de troca de estratégias implementado |
| Injeção de dependências | Construtores dos services/controllers e providers dos módulos NestJS | Permite substituir Prisma nos testes unitários/HTTP e mantém dependências explícitas; é um mecanismo arquitetural, distinto dos padrões GoF acima |

A [arquitetura existente](../architecture/overview.md) e o diagrama de classes mostram as responsabilidades efetivas.

## Backlog do MVP

IDs US/UC abaixo são desta modelagem e não reinterpretam automaticamente os RF do protótipo.

| ID | História e prioridade | Critério de aceite | Estado / evidência |
| --- | --- | --- | --- |
| US01 | Como responsável, quero criar conta e entrar — alta | Login válido abre Home; credencial inválida é recusada e permite nova tentativa | Implementado; UC01, testes Auth e Cypress |
| US02 | Como responsável, quero parear um PC — alta | Token de 5 minutos é consumido uma vez; concorrência não cria dois vínculos | Implementado; UC02, `pairing.mysql-test.mjs`, QR lido pela câmera do celular ([Validação](../testing/validation.md)) |
| US03 | Como responsável, quero ver e remover meus PCs — alta | Listagem isolada por conta; revogação retira acesso e não apaga histórico | Implementado; UC03, testes Devices/Pairing/SQL e Cypress |
| US04 | Como responsável, quero configurar restrições — alta | Navegadores, aplicativos, instalação e idade persistem por PC; a aplicação depende da confirmação do Agent ou do client | Implementado; UC04/UC05, testes Simulation e integração do client; Cypress cobre navegadores, instalação e idade |
| US05 | Como responsável, quero decidir pedidos de instalação — alta | Pedido aparece no PC correto; aprovação/recusa é persistida e refletida pelo client | Implementado; UC06, integração do client e Cypress de recusa |
| US06 | Como responsável, quero entender falhas de sincronização — alta | Erro de rede não confirma envio nem encerra sessão por si só | Implementado; UC05, testes mobile e Cypress com falha de rede induzida |
| US07 | Como equipe, queremos demonstrar recursos SQL — alta | Função/view/procedure/trigger instalados por migration, usados pela API ou invariantes e testados em MySQL 8.4 | Implementado; `sql-objects.mysql-test.mjs`; [Banco](../backend/database.md#objetos-sql-programáveis) |
| US08 | Como responsável, quero administrar conta e preferências — média | Alterações seguem autenticação e persistência documentadas | Implementado; UC07, testes Auth/mobile |
| US09 | Como responsável, quero reutilizar perfis locais — média | Perfil isolado por responsável, destino confirmado e revisão respeitada | Implementado; UC08, testes mobile de perfis |
| US10 | Como equipe, queremos executar testes reproduzíveis — alta | Ambiente exclusivo `_test`, fixtures próprias e relatório de testes, sem banco de uso diário | Implementado e validado em Docker; [resultados](../testing/validation.md) |
| US11 | Como equipe, queremos apresentar modelagem coerente — alta | Diagramas, backlog, padrões e arquitetura cobrem o cenário da disciplina | Artefatos preparados |
| US12 | Como equipe, queremos uma demonstração confiável — alta | Fluxo ensaiado em aparelho e rede reais, incluindo falhas e recuperação | Em andamento; fluxo e falhas ensaiados no Lux ([Validação](../testing/validation.md)) |
| US13 | Como responsável, quero que as restrições valham no Lux real — alta | O Agent aplica apps, navegadores e instalação e confirma por releitura | Implementado; UC04/UC05, `parental-commands.mysql-test.mjs`, testes do Agent e [Validação](../testing/validation.md) |

## Metodologia ágil

O trabalho é incremental: backlog priorizado, com critério de aceite e evidência por história, e entregas pequenas versionadas no Git.

Uma história está pronta quando o fluxo e as falhas relevantes funcionam, lint, typecheck e testes aplicáveis passam, a documentação corresponde ao código e a evidência está registrada. Câmera, permissões e acessibilidade nativas são aceitas em aparelho físico.
