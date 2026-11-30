# Integração Lenovo Lux / GNOME

Como o Lux Agent usa o controle parental nativo do Lux: ambiente, pareamento local, escrita do filtro e os limites observados. Instalação e comandos estão em [Lux Agent](../../lux-agent/README.md); comandos e relatórios, no [protocolo](agent-protocol.md).

## Ambiente

- **Computador de referência:** VM VirtualBox com Lenovo Lux 3 (Canopus), baseado no Debian Trixie, GNOME Shell 50.4 e malcontent 0.13.1-5, com AccountsService e bindings Malcontent para Python.
- **Código:** editado no WSL2; a VM recebe uma [cópia sincronizada](../../lux-agent/README.md#sincronizar-e-executar-no-lux) por `ssh lux`.
- **Agent:** serviço systemd em Python 3, com o usuário de sistema `lux-agent` ([instalação](../../lux-agent/README.md#instalar-como-serviço)). Ele inicia toda a comunicação por polling HTTPS, e o celular não precisa alcançar a rede do Lux.
- **Janela PIPLUP:** app GTK4/libadwaita separado do serviço, usado só no pareamento.
- **Aplicação das regras:** feita pelo malcontent e pelo GNOME, sem mecanismo próprio de bloqueio nem alteração do código do GNOME.

## Capacidades e limites

- **Aplicativos e navegadores:** o Agent grava o filtro e confirma por releitura ([escrita](#escrita-privilegiada-do-filtro-de-aplicativos)).
- **Instalação:** as flags são gravadas e relidas; o efeito não foi observado no Lux ([provas](#provas-que-sustentam-as-decisões)).
- **Horários:** o Agent só os lê, em `read-policies`, com os valores nativos. O malcontent avalia a faixa diária em UTC ([SessionLimits 0.13.1-5](https://sources.debian.org/src/malcontent/0.13.1-5/libmalcontent/session-limits.c/)), e o bloqueio de login depende do `libpam-malcontent`, instalado à parte.
- **Classificação etária:** disponível só no client simulado; gravar o filtro de aplicativos deixa o filtro OARS vazio ([execução no Agent](agent-protocol.md#execução-no-agent)).
- **Escopo:** horários e classificação etária reais, pedidos de instalação reais, atualização automática do Agent e detecção de mudanças locais no Controle Parental ficam fora desta entrega ([produto](../product/overview.md#fora-de-escopo)).

## Segurança e confiança

- **Identidade:** o pareamento gera no Lux uma credencial de 256 bits aleatórios e envia só o SHA-256 ao backend, suficiente por essa entropia. O identificador do computador sozinho não autoriza nada.
- **Registro:** não concede acesso. Sem a confirmação de um responsável autenticado em 5 minutos, expira sem criar computador nem identidade.
- **QR:** leva só um token temporário de uso único, separado da credencial.
- **Autorização local:** cada pareamento exige senha de administrador no Lux. O backend não tem prova própria dessa autorização e confia no Agent.
- **Alcance da credencial:** autentica uma instalação autorizada, não o modelo físico do computador.
- **Provisionamento manual:** `agent:provision` e `agent:revoke` servem a desenvolvimento e operação ([Backend](../backend/api.md#provisionamento-e-invalidação-administrativa)).

Controles implementados e limitações: [Segurança](../architecture/security.md).

## Contrato do Agent

Endpoints e formatos HTTP estão em [Backend](../backend/api.md#contratos-de-pareamento). O Agent não acessa o MySQL nem usa o JWT do responsável.

- **Vínculo confirmado:** indica que o responsável foi associado, não que alguma política foi aplicada.
- **Revogação do vínculo:** feita pelo responsável no app. O backend cancela os comandos pendentes; o Agent mantém as políticas aplicadas e continua consultando, sem receber trabalho. Limpá-las exige ação local (`uninstall.sh --reset-policies`). A API aceita a revogação pelo Agent, que não tem comando para isso.
- **Identidade recusada (`401`):** o serviço para com código 3. Um novo `lux-agent pair` cria outra credencial e outro computador, sem transferir vínculos.
- **Rede ou `503`:** o serviço repete com espera crescente ([rede e recuperação](agent-protocol.md#rede-e-recuperação)).
- **QR expirado:** um novo código exige nova autorização local.
- **Computador já vinculado:** o pareamento é recusado até o vínculo atual ser revogado.

## Interface gráfica local de pareamento

O app **PIPLUP** (`org.piplup.Pairing`, pacote [`lux_agent_gui`](../../lux-agent/lux_agent_gui/)) abre pelo menu de aplicativos. Não importa `lux_agent`, não lê a credencial nem fala com o backend: executa o mesmo auxiliar do `lux-agent pair` ([Pareamento pelo Agent](#pareamento-pelo-agent)) e lê os eventos JSON do stdout com `Gio.Subprocess`.

| Estado na janela | Origem |
| --- | --- |
| Parear este computador | Início, com o auxiliar instalado |
| Aguardando autorização | `pkexec` iniciado, antes do primeiro evento |
| Escaneie com o app Piplup | `session`; QR e contagem regressiva até `expiresAt` |
| Computador pareado / Computador já pareado | `paired` / `already-paired` |
| O código expirou | `expired`; **Gerar novo código** pede a senha de novo |
| Não foi possível parear | `error`, fim do auxiliar sem evento final ou `pkexec` ausente |
| Autorização necessária | `pkexec` termina com 126 ou 127 sem eventos (cancelado ou senha errada) |
| Piplup não instalado | Auxiliar ou `python3-qrcode` ausente |

- **Fechar com o QR na tela:** cancela o pareamento e não afeta o serviço.
- **Aparência:** acento vermelho do projeto (`#E5483D`) sobre o tema claro ou escuro do GNOME.
- **Inventário:** o Agent omite `org.piplup.Pairing.desktop`, para que o responsável não veja nem bloqueie o próprio PIPLUP. O atalho aparece no menu de todas as contas.

## Pareamento pelo Agent

`lux-agent pair` e a janela, sem privilégio, executam `pkexec /opt/lux-agent/lux-agent-pair-helper`. A ação [`org.piplup.luxagent.pair`](../../lux-agent/polkit/org.piplup.luxagent.pair.policy) exige `auth_admin` em qualquer sessão e fixa o caminho do auxiliar. Ele roda como root, não aceita argumentos e lê só `/etc/lux-agent` (URL, conta gerenciada, credencial e `ca.pem`, se existir).

1. **Testa a credencial atual** com `GET /agent/associations`. Vínculo ativo, ou `409` ao abrir a sessão, encerra como "já pareado". Falha de rede, TLS ou `5xx` encerra sem tocar na credencial.
2. **Abre a sessão.** Com credencial válida, usa `POST /agent/pairing-sessions`. Sem credencial ou com `401`, gera outra, grava `/etc/lux-agent/credential` de forma atômica (`0600`, dono `lux-agent`), descarta o diário da credencial anterior e envia `{ credentialHash, name, managedUser }` a `POST /agent/registrations`, sem Bearer; `name` é o hostname.
3. **Emite eventos JSON** no stdout, um por linha: `session` (`uri`, `expiresAt`), depois `paired`, `expired`, `already-paired` ou `error` (`message`). A credencial nunca aparece em saída ou log.
4. **Aguarda o vínculo**, consultando `GET /agent/associations` a cada 3 s até a expiração. Durante o registro, o `401` da credencial nova é tratado como espera.
5. **Conclui.** Com vínculo ativo, reinicia o serviço. Na expiração, ou se quem chamou o `pkexec` terminar (janela ou terminal fechado), sai sem mexer nele.

O terminal desenha o QR com `python3-qrcode`, em cores fixas legíveis nos temas claro e escuro, e mostra a hora de expiração. Phishing de QR é mitigado pela confirmação no app, que mostra nome e conta do computador ([limitações](../architecture/security.md#limitações)).

## Escrita privilegiada do filtro de aplicativos

O serviço grava o filtro com `Malcontent.Manager.set_app_filter()` no D-Bus de sistema, sem root nem senha interativa.

- **Polkit.** A policy do malcontent exige `auth_admin_keep` para `AppFilter.ReadAny` e `AppFilter.ChangeAny`. A regra [`50-lux-agent.rules`](../../lux-agent/polkit/50-lux-agent.rules) libera só essas duas ações para o usuário `lux-agent`; SessionLimits, AccountInfo e ações `*Own` ficam de fora. A conta alvo é limitada pelo código do Agent, porque o polkit não a informa à regra ([limitações](../architecture/security.md#limitações)).
- **Identificador de aplicativo.** O malcontent bloqueia por caminho do executável, flatpak ref ou content type. O relatório usa `desktop:<id>.desktop`; ao aplicar, o Agent resolve o primeiro argumento de `Exec` em `/usr/local/bin:/usr/bin:/bin:/usr/games`. Ex.: `desktop:firefox-esr.desktop` → `/usr/lib/firefox-esr/firefox-esr`. Aplicativos com o mesmo executável são bloqueados juntos. O filtro é sempre lista de bloqueio.
- **Navegadores.** O bloqueio é por executável, navegador a navegador; a VM tem só o Firefox ESR. A opção "Restringir navegadores web" do Controle Parental usa outro meio, o content type `x-scheme-handler/http`, que atinge qualquer navegador.
- **Momento do efeito.** Vale na sessão aberta: o app some da busca e do dock sem novo login. Janelas já abertas continuam.
- **Execução direta.** O bloqueio vale para o lançamento pelo GNOME; pelo terminal, o executável abre normalmente, assim como no próprio Controle Parental. Bloquear também o app de terminal reduz o alcance.
- **Conta administrativa.** Root e membros de `sudo`, `admin` ou `wheel` (grupo primário ou suplementar) são recusados antes de acessar o D-Bus.

## Provas que sustentam as decisões

Resumo do que foi observado no Lux real e embasa as decisões acima. Data e ambiente de cada validação estão em [Validação](../testing/validation.md).

- **Leitura.** A própria conta é lida sem sudo. Ler outra conta é negado (`Not allowed to query parental controls data`) mesmo para membro de `sudo` por SSH: a policy instalada exige `auth_admin_keep` para `ReadAny`. Negação é falha, nunca "sem restrições".
- **Escrita via polkit.** Sem a regra `50-lux-agent.rules`, o usuário `lux-agent` recebe a mesma negação e nada é gravado. Com a regra, grava, relê igual e restaura. O app some da busca e do dock na hora; janela já aberta continua; pelo terminal o executável abre normalmente.
- **Instalação.** As flags são gravadas e relidas, mas o efeito não foi observado: o repositório Lux não publica catálogo AppStream (a Central de Programas abre vazia), o flatpak não existe nos repositórios do Lux e conta sem privilégio já depende de administrador para apt/PackageKit.
- **Limite de horário.** Com `LimitType=1`, o login gráfico da conta gerenciada falha nesta VM (`pam_systemd`: `Failed to create session: Device or resource busy`) desde a atualização para systemd 261. O limite da conta de teste fica desligado.
- **Fronteiras UTC.** `SessionLimits.check_time_remaining()` em memória trata início como inclusivo e fim como exclusivo, em UTC.
