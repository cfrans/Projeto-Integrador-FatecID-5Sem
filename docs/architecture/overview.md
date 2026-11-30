# Arquitetura

## Componentes e responsabilidades

```mermaid
flowchart TD
    M[Mobile<br/>Expo] -->|REST| B[Backend<br/>NestJS]
    B <-->|polling HTTPS| A[Lux Agent<br/>Python 3]
    B <-->|REST| S[Client simulado<br/>Node.js]
    B -->|Prisma| D[(MySQL 8.4)]
    A -->|libmalcontent| G[Controle parental<br/>do GNOME]
    A <-->|pkexec| U[Janela PIPLUP<br/>GTK4]
```

| Componente | Tecnologia | Papel |
| --- | --- | --- |
| [Mobile](../mobile/app.md) | Expo, React Native, TypeScript | Interface do responsável. Conversa somente com a API. |
| [Backend](../backend/api.md) | NestJS, REST, Prisma | Monólito modular: autentica, autoriza, persiste e intermedeia os comandos. |
| [Banco](../backend/database.md) | MySQL 8.4 | Responsáveis, computadores, vínculos, inventário, políticas e comandos. |
| [Lux Agent](../lux/integration.md) | Python 3, systemd | Consulta a API por polling, aplica o filtro de aplicativos e reporta o resultado. |
| [Janela PIPLUP](../lux/integration.md#interface-gráfica-local-de-pareamento) | Python, GTK4, libadwaita | Exibe o QR de pareamento. Independente do serviço. |
| [Client simulado](../simulated/client.md) | Node.js | Substitui o computador na demonstração. |

Quem aplica as restrições é o GNOME, pelo malcontent. A comunicação com o computador é sempre iniciada pelo Agent, por HTTPS; o servidor não abre conexão com o Lux. Os controles de proteção e as limitações estão em [Segurança](security.md).

## Fluxo das operações parentais

O responsável edita as configurações do computador; o backend as converte em comando, que só conta como aplicado depois da confirmação do Agent.

1. O mobile envia a alteração à API.
2. O backend autentica, autoriza e registra a nova revisão com o comando `parental.app_filter.set`, que substitui os pendentes anteriores.
3. O Agent recebe o comando no polling e o reserva.
4. O Agent grava o filtro pelo malcontent e relê o sistema para conferir.
5. O Agent informa sucesso ou falha; o backend registra e o mobile mostra pendente, aplicado ou falha.

A geração de comandos é ativada por `ENABLE_PARENTAL_COMMANDS`. Estados, repetição e recuperação estão no [protocolo do Agent](../lux/agent-protocol.md#comandos-parentais-contrato); a apresentação no app, em [Mobile](../mobile/app.md#computador-real).

## Fronteiras do pareamento

1. Um administrador local abre o PIPLUP ou roda `lux-agent pair` e autoriza com sua senha (`pkexec`).
2. No primeiro pareamento, o Agent gera sua credencial e envia somente o hash à API. O QR traz um token de cinco minutos e uso único.
3. O responsável lê o QR no app, confere nome e conta do computador e confirma.
4. O backend cria o vínculo e, no primeiro pareamento, o computador e a identidade do Agent, na mesma transação.

Cada computador tem no máximo um responsável ativo. A credencial do Agent nunca vai para o QR nem para o mobile. Revogar o vínculo retira o acesso do responsável e cancela os comandos pendentes; as políticas já aplicadas continuam no computador. Detalhes em [Integração Lux](../lux/integration.md#pareamento-pelo-agent) e [contratos de pareamento](../backend/api.md#contratos-de-pareamento).

## Simulação e contratos

O client simulado usa a mesma API, com pareamento, configurações, inventário e decisões de instalação, sem aplicar políticas no sistema operacional. Computadores simulados aparecem como demonstração em todo o app e nunca geram comandos parentais. Contrato em [Client simulado](../simulated/client.md#contrato-da-simulação).

## Etapas de implementação

| Etapa | Estado | Entrega |
| --- | --- | --- |
| 1. Fundação NestJS, Prisma, MySQL e Docker | Concluída | API modular, migrations, objetos SQL e Compose ([Backend](../backend/api.md), [Banco](../backend/database.md)). |
| 2. Autenticação, dispositivos e integração mobile | Concluída | Conta, sessão JWT revogável, recuperação de senha, listagem autorizada e presença ([Backend](../backend/api.md#autenticação)). |
| 3. Pareamento seguro | Concluída | Autorregistro do Agent, QR de uso único, confirmação e revogação ([Integração Lux](../lux/integration.md#pareamento-pelo-agent)). |
| 4. Prova de conceito Python/malcontent | Concluída | Leitura de políticas e escrita do filtro de aplicativos via polkit ([provas](../lux/integration.md#provas-que-sustentam-as-decisões)). |
| 5. Lux Agent | Concluída | Serviço systemd com relatórios, comandos e pareamento pelo terminal ([Lux Agent](../../lux-agent/README.md#instalar-como-serviço)). |
| 6. Interface GTK4/libadwaita | Concluída | App PIPLUP, que exibe o QR em janela ([interface](../lux/integration.md#interface-gráfica-local-de-pareamento)). |
| 7. Controle parental nativo | Concluída para apps, navegadores e instalação | Filtro aplicado pelo Agent e confirmado por releitura ([contrato](../lux/agent-protocol.md#comandos-parentais-contrato)). |
| 8. Validação ponta a ponta | Concluída | Fluxo completo e falhas ensaiadas no Lux ([Validação](../testing/validation.md)). |

## Limites técnicos do Lux

O ambiente de referência, as capacidades comprovadas do malcontent e seus limites (bloqueio só pelo GNOME, apps já abertos continuam, instalação sem efeito observado) estão em [Integração Lux](../lux/integration.md).
