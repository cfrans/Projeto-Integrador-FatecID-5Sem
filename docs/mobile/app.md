# Mobile

App do responsável em Expo, React Native, TypeScript estrito e Expo Router. Conversa somente com a API; quem aplica as restrições é o GNOME, pelo Agent. Para instalar e abrir no celular, veja o [guia de instalação](../setup.md); para o visual, [Design](../product/design.md).

## Organização

| Pasta em `mobile/src` | Conteúdo |
| --- | --- |
| `app` | Rotas e layouts; compõem telas, sem regras ou HTTP |
| `features` | Uma pasta por área, com telas, providers e serviços |
| `components` | Componentes de interface compartilhados |
| `lib` | Cliente HTTP, preferências e catálogo de imagens |
| `theme` | Paletas e tokens de layout |

Use npm, instale dependências com `npx expo install <pacote>` e confira a [documentação do Expo](https://docs.expo.dev/versions/v57.0.0/) na versão do projeto. Não edite `ios/` e `android/` à mão: a configuração nativa fica no app config. Textos de interface usam `useLanguage` e as chaves de `features/i18n/translations.ts`.

## Telas

| Rota | Tela |
| --- | --- |
| `/`, `/register`, `/forgot-password` | Login, cadastro e recuperação de senha |
| `/home` | Início: computadores, pedidos e avisos |
| `/computers`, `/qr-scan` | Lista de computadores e pareamento |
| `/restrictions/*` | Abas Navegadores, Aplicativos, Instalação e Faixa etária |
| `/access-requests`, `/access-request` | Lista e detalhe dos pedidos |
| `/sync-failure`, `/restriction-profiles` | Sincronização e perfis de restrição |
| `/settings`, `/about` | Configurações e Sobre o projeto |

As rotas internas exigem sessão. As abas de restrição compartilham o computador selecionado; só computadores com vínculo ativo podem ser escolhidos, e a seleção não é salva entre sessões.

## API e sessão

- **Endereço:** `EXPO_PUBLIC_API_URL` tem prioridade. Sem ela, em desenvolvimento, o app usa o IPv4 privado informado pelo Expo e a porta `3000`. Túnel, emulador, WSL com NAT ou outra porta exigem a variável.
- **Segredos:** o valor da variável é incorporado ao app e não pode conter segredos. Use HTTPS fora do desenvolvimento local.
- **Sessão:** JWT de 30 minutos, sem refresh token, restaurado por `GET /auth/me`. No Android/iOS fica em `expo-secure-store`; no navegador, só em memória.
- **Saída:** remove o token local e chama `POST /auth/logout` sem esperar a resposta. Sem a API, o token antigo vale até expirar.
- **Falhas:** `401` encerra somente a sessão a que pertence. Erro de rede preserva a sessão e mostra a URL usada, sem credenciais; a API nunca é substituída por dados fictícios.

Contratos em [Backend](../backend/api.md#autenticação).

## Pareamento

A câmera lê `piplup://pair?token=<token>`; outro formato é recusado antes de qualquer solicitação. O QR não define o servidor. O responsável confere nome e conta do computador e confirma. O token não é persistido nem registrado em logs. Remover o vínculo pede confirmação e tira o computador da lista. Contratos em [Backend](../backend/api.md#contratos-de-pareamento).

## Restrições

As abas leem e gravam as configurações do computador (`GET`/`PATCH /simulation/devices/:id`), com controle de revisão. Salvar não significa aplicar: o app espera a confirmação do Agent ou do [client simulado](../simulated/client.md).

### Computador real

Apps, navegadores e instalação têm efeito. Faixa etária e pedidos de instalação existem só na simulação.

| Estado | Quando aparece |
| --- | --- |
| Aplicado | A revisão atual foi confirmada por releitura no Agent |
| Desativado | `ENABLE_PARENTAL_COMMANDS` está desligado no backend |
| Falha | O Agent ou o backend informou um erro, com texto por código |
| Nenhuma alteração enviada | O vínculo é novo e nada foi alterado |
| Pendente | A alteração aguarda o computador; offline, a Sincronização mostra "Computador offline" |

A alteração fica na fila do backend, então o app pode ser fechado. Depois de um período sem backend, o Agent pode levar até 5 minutos para buscá-la.

Um app não bloqueável aparece "indisponível". Apps com o mesmo executável são bloqueados juntos, e a lista indica o grupo. O bloqueio vale para novas aberturas e não impede rodar o binário pelo terminal ([limites](../lux/integration.md)).

## Pedidos e avisos

- **Pedidos:** vêm de `GET /devices/:id/installation-requests`; permitir ou recusar atua só em computadores simulados. O histórico reflete o último relatório recebido.
- **Prazos:** são informativos e locais ao aparelho. Chegar a zero não bloqueia nada.
- **Banner:** verifica novos pedidos a cada cinco segundos com o app aberto, sem notificações do sistema.
- **Aviso na Home:** informa, uma vez por revisão, quando uma alteração foi aplicada ou falhou.

## Sincronização e perfis

**Sincronização** mostra, por computador, conexão, último contato, revisão enviada e revisão confirmada. Ela só consulta; não reenvia alterações.

**Perfis** guardam bloqueio de navegadores e exceções, bloqueio de instalação e classificação etária. São até 20 por responsável, salvos no aparelho. No computador real, a classificação etária do perfil não é aplicada. Regras por app, pedidos e prazos não entram no perfil.

## Configurações e preferências

| Configuração | Onde fica |
| --- | --- |
| E-mail, senha e pergunta de segurança | Backend; trocar a senha encerra a sessão |
| Horário de dormir | Aparelho (padrão 21:30); define só a opção "Até dormir" |
| Idioma | Aparelho: português, inglês e espanhol; detectado na primeira abertura |
| Tema | Aparelho: sistema, claro ou escuro |
| Ícone do computador | Aparelho, por conta |

## Catálogo e imagens

A ficha de um pedido ou app consulta o Flathub (`api/v2/appstream`) no idioma da interface, com traduções locais em português. Sem resposta, o pedido ainda pode ser decidido.

As imagens ficam em `src/lib/image-assets.ts` e são pré-carregadas na abertura, com limite de oito segundos.

O `postinstall` executa `scripts/patch-router.cjs`, que ajusta o `expo-router` 57.0.24 e valida versão e estrutura. Ao atualizar o Router, revise o script e reinicie o Expo com `--clear`.

## Verificações e builds

Em `mobile/`, com o Node do `.nvmrc`:

```bash
npm run lint
npm run typecheck
npm run test:api
npx expo export --platform android --platform ios --output-dir /tmp/lux-mobile-export
```

Câmera, permissões e acessibilidade são conferidas pelo [roteiro no celular](../testing/mobile-manual.md).

- ESLint fica na série 9, pela compatibilidade com os plugins.
- `.npmrc` usa `legacy-peer-deps=true`.

| Perfil EAS | Resultado |
| --- | --- |
| `development`, `preview` | APK interno para Android |
| `production` | AAB para a Play Store |

O perfil `development` não inclui `expo-dev-client`; o desenvolvimento usa Expo Go. Build iOS exige credenciais Apple.

```bash
npx eas-cli@latest login
npx eas-cli@latest build --platform android --profile preview
```
