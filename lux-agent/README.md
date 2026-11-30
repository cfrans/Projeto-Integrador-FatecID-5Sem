# Lux Agent

Programa em Python 3 que liga um computador Lux ao PIPLUP. Roda como serviço systemd, consulta o backend por HTTPS, envia o inventário de aplicativos e aplica o filtro de aplicativos na conta da criança. O responsável é vinculado por QR, pelo terminal ou pela janela **PIPLUP**.

| Subcomando         | O que faz                                                                |
| ------------------ | ------------------------------------------------------------------------ |
| `pair`             | Pareia o computador com um responsável por QR no terminal                |
| `poll`             | Ciclo do serviço: consulta vínculos, envia relatórios e executa comandos |
| `check-backend`    | Testa uma vez a conexão e a credencial                                   |
| `read-policies`    | Lê as políticas locais de uma conta, sem alterá-las                      |
| `prove-app-filter` | Grava, relê e restaura o filtro de aplicativos                           |

- **Comandos e relatórios:** [protocolo v1](../docs/lux/agent-protocol.md).
- **Decisões, janela PIPLUP, polkit e limites:** [integração Lux](../docs/lux/integration.md).
- **Segurança:** [controles e limitações](../docs/architecture/security.md).
- **O que foi validado no Lux:** [validação](../docs/testing/validation.md).
- **Client simulado:** [programa separado](../docs/simulated/client.md), para demonstração sem um Lux.

## Instalar como serviço

O Lux precisa ter AccountsService, `malcontent`, `gir1.2-malcontent-0` e Python 3.12 ou superior. Os scripts rodam no Lux com sudo, a partir da [cópia sincronizada](#sincronizar-e-executar-no-lux) em `~/lux-agent-poc`.

```bash
sudo ~/lux-agent-poc/install.sh --backend-url https://api.exemplo --managed-user CONTA_INFANTIL [--ca-file /caminho/ca.pem]
lux-agent pair
sudo ~/lux-agent-poc/uninstall.sh [--reset-policies] [--yes]
```

| Caminho                                                                                                               | Dono e modo              | Conteúdo                                                                                  |
| --------------------------------------------------------------------------------------------------------------------- | ------------------------ | ----------------------------------------------------------------------------------------- |
| `/opt/lux-agent/lux_agent/`, `/opt/lux-agent/lux_agent_gui/`                                                          | root, `0755`/`0644`      | Código do Agent e da janela                                                               |
| `/opt/lux-agent/lux-agent-pair-helper`                                                                                | root, `0755`             | Auxiliar de pareamento, executado por `pkexec`                                            |
| `/usr/local/bin/lux-agent`, `/usr/local/bin/piplup`                                                                   | root, `0755`             | Comando do terminal e lançador da janela                                                  |
| `/usr/share/applications/org.piplup.Pairing.desktop`, `/usr/share/icons/hicolor/scalable/apps/org.piplup.Pairing.svg` | root, `0644`             | Atalho e ícone PIPLUP no menu                                                             |
| `/etc/lux-agent/`                                                                                                     | `root:lux-agent`, `0750` | Configuração                                                                              |
| `/etc/lux-agent/agent.env`                                                                                            | root, `0600`             | URL do backend, conta gerenciada e opções extras do `poll` ([formato](agent.env.example)) |
| `/etc/lux-agent/credential`                                                                                           | `lux-agent`, `0600`      | Credencial gerada pelo pareamento                                                         |
| `/etc/lux-agent/ca.pem`                                                                                               | root, `0644`             | CA informada em `--ca-file`                                                               |
| `/var/lib/lux-agent/`                                                                                                 | `lux-agent`, `0700`      | Diário (`state/`) e último relatório (`report.json`)                                      |
| `/etc/systemd/system/lux-agent.service`                                                                               | root, `0644`             | Unit do serviço                                                                           |
| `/etc/polkit-1/rules.d/50-lux-agent.rules`                                                                            | root, `0644`             | Regra que permite ao serviço ler e gravar o filtro                                        |
| `/usr/share/polkit-1/actions/org.piplup.luxagent.pair.policy`                                                         | root, `0644`             | Ação do pareamento, com senha de administrador                                            |

- **Usuário:** `lux-agent`, de sistema, sem shell nem home.
- **Conta gerenciada:** escolhida só neste computador; o backend nunca a define. São recusadas conta inexistente, root, UID fora de 1000–59999 e membros de `sudo`, `admin` ou `wheel`.
- **Credencial:** criada por `lux-agent pair` e mantida nas reinstalações. Sem ela, o serviço fica habilitado e não inicia.
- **Dependências:** `python3-qrcode`, `pkexec`, `python3-gi`, `gir1.2-gtk-4.0` e `gir1.2-adw-1` são instalados por `apt-get` quando faltam.
- **Reinstalação:** executar `install.sh` de novo atualiza código, unit e regras e, havendo credencial, reinicia o serviço. URL e opções gravadas são reaproveitadas. Sem `--managed-user`, o script pergunta a conta e sugere a atual; sem terminal interativo, a opção é obrigatória.
- **Reinício:** falhas reiniciam o serviço após 10 s, exceto os códigos 2 (configuração), 3 (credencial recusada) e 6 (incompatibilidade), que o param.
- **Isolamento:** a [unit](lux-agent.service) tira todas as capabilities, protege o sistema de arquivos e só permite escrita em `/var/lib/lux-agent`.
- **Inventário:** o serviço não lê `/home`; lista os aplicativos de `/usr/local/share` e `/usr/share`.
- **Logs:** `journalctl -u lux-agent`, sem credencial, Bearer ou corpo HTTP.
- **Desinstalação:** remove tudo da tabela e o usuário `lux-agent`. O filtro da criança permanece; `--reset-policies` também o limpa. A identidade continua válida no backend até ser [revogada](../docs/backend/api.md#provisionamento-e-invalidação-administrativa).

## Parear com um responsável

1. Um administrador abre **PIPLUP** no menu (ou roda `piplup`) e clica em **Parear**, ou executa `lux-agent pair` no terminal.
2. Digita a senha de administrador e recebe um QR válido por 5 minutos.
3. O responsável lê o QR em **Adicionar computador** no app e confirma.
4. O serviço reinicia sozinho e começa a sincronizar.

Códigos de saída de `lux-agent pair`:

| Código | Situação                                                            |
| ------ | ------------------------------------------------------------------- |
| 0      | Pareado, ou já pareado com um responsável                           |
| 1      | QR expirado, falha ao gravar a credencial ou descartar o diário, ou serviço não reiniciado |
| 2      | Configuração, dependência ou arquivo de credencial inválido         |
| 4      | Senha de administrador negada, falha de conexão ou TLS              |
| 5      | Backend indisponível ou limite de registros (429)                   |
| 6      | Resposta incompatível                                               |
| 130    | Interrompido com Ctrl+C                                             |

- **Vínculo revogado pelo app:** o serviço continua consultando, sem receber trabalho. Um novo pareamento reaproveita a credencial.
- **Identidade revogada pelo administrador:** o serviço para com código 3. Um novo pareamento cria outra credencial e outro computador e descarta o diário da anterior.

Estados da janela: [interface gráfica](../docs/lux/integration.md#interface-gráfica-local-de-pareamento). Passo a passo interno: [pareamento pelo Agent](../docs/lux/integration.md#pareamento-pelo-agent).

## Subcomandos

Os exemplos rodam dentro de `lux-agent/` (ou de `~/lux-agent-poc` no Lux), sem instalação por pip. No Lux com o serviço instalado, `python3 -B -m lux_agent` equivale a `lux-agent`. Todas as opções aparecem com `--help`.

### Conexão com o backend

Valem para `poll` e `check-backend`:

- **URL:** só a origem, em HTTPS com certificado verificado. `--ca-file` indica uma CA própria para o processo ([HTTPS no desenvolvimento](../docs/lux/https-development.md)). HTTP exige `--allow-local-http` e endereço de loopback.
- **Proxies e redirecionamentos:** proxies do ambiente são ignorados e redirecionamentos são recusados.
- **Credencial:** arquivo regular da própria conta, modo `0400` ou `0600`, sem symlink ou hardlink. Fora do serviço, é criada pela [ferramenta administrativa](../docs/backend/api.md#provisionamento-e-invalidação-administrativa).

| Código | Situação                                                                                 |
| ------ | ---------------------------------------------------------------------------------------- |
| 0      | Sucesso; no `poll`, também interrupção por Ctrl+C ou SIGTERM                             |
| 2      | Argumento, URL, CA, credencial ou diário inválido; relatório ilegível ou excessivo       |
| 3      | HTTP 401: identidade inválida ou revogada                                                |
| 4      | Falha de conexão, timeout ou TLS                                                         |
| 5      | HTTP 429 ou 5xx                                                                          |
| 6      | Outro status HTTP, redirecionamento, resposta incompatível ou relatório fora do contrato |

### `check-backend`

Faz uma consulta a `GET /agent/associations`, sem repetição, e mostra quantos vínculos há no histórico. `--timeout` limita cada operação de rede (padrão 10 s, máximo 120 s).

```bash
python3 -B -m lux_agent check-backend --backend-url https://api.exemplo --credential-file /caminho/privado/credential
```

### `poll`

Mantém o ciclo executado pelo serviço. Cada consulta também atualiza a [presença do computador](../docs/backend/api.md#presença-do-agent-real) no app.

```bash
python3 -B -m lux_agent poll --backend-url https://api.exemplo \
    --credential-file /caminho/privado/credential \
    --state-dir /caminho/privado/state \
    --managed-user CONTA_INFANTIL \
    --collect-report-file /caminho/privado/report.json
```

| Opção                   | Comportamento                                                                                      |
| ----------------------- | -------------------------------------------------------------------------------------------------- |
| `--state-dir`           | Ativa a execução de comandos e guarda o diário; sem ela, o ciclo só consulta vínculos              |
| `--managed-user`        | Conta que recebe o filtro; sem ela, `parental.app_filter.set` falha com `ACCOUNT_NOT_MANAGED`      |
| `--collect-report-file` | Coleta os aplicativos uma vez, ao iniciar, grava o arquivo (`0600`) e o envia; exige `--state-dir` |
| `--report-file`         | Envia um relatório já pronto; alternativa à opção anterior; exige `--state-dir`                    |
| `--interval`            | Espera entre consultas; padrão 15 s, máximo 86400 s                                                |
| `--max-backoff`         | Teto da espera após falhas; padrão 300 s, entre o intervalo e 86400 s                              |
| `--jitter`              | Variação da espera; padrão 0.2 (±20%), de 0 a menos de 1                                           |
| `--timeout`             | Prazo total de cada requisição; padrão 10 s, máximo 120 s                                          |
| `--max-queries`         | Número de consultas antes de encerrar; sem ela, o ciclo não termina                                |

- **Comandos:** responde `agent.ping` e aplica `parental.app_filter.set` com releitura; os demais recebem `UNSUPPORTED_OPERATION` ([execução no Agent](../docs/lux/agent-protocol.md#execução-no-agent)).
- **Relatório:** lista os `.desktop` visíveis e só é enviado com vínculo ativo. Formato, limites e reenvio: [relatório enviado](../docs/lux/agent-protocol.md#relatório-enviado) e [estados](../docs/lux/agent-protocol.md#estados-e-confirmação).
- **Diário:** diretório `0700` da própria conta, em armazenamento persistente; o Agent o cria se o diretório pai existir. Fica preso à origem e à credencial e aceita um processo por vez ([diário local](../docs/lux/agent-protocol.md#agent-e-diário-local)).
- **Falhas temporárias:** conexão, timeout, 429 e 5xx (exceto 501 e 505) dobram a espera até o teto; um sucesso volta ao intervalo. `Retry-After` em 429 ou 503 é o mínimo da espera, mesmo acima do teto.
- **Falhas permanentes:** as demais encerram com o código da tabela acima, salvo comandos vencidos ou abandonados e relatórios rejeitados, que não param o ciclo ([rede e recuperação](../docs/lux/agent-protocol.md#rede-e-recuperação)). Com `--max-queries`, a saída é a da última consulta.

### `read-policies`

Mostra em JSON o filtro de aplicativos e os limites de sessão de uma conta, com os valores nativos do malcontent. Exige o Python do sistema do Lux.

```bash
python3 -B -m lux_agent read-policies --user CONTA
```

A própria conta é lida sem sudo; outra conta depende de [autorização do polkit](../docs/lux/integration.md#provas-que-sustentam-as-decisões). Sai com 0 na leitura completa, 1 em usuário inexistente, permissão negada ou dependência ausente e 2 em argumento inválido.

### `prove-app-filter`

Bloqueia os aplicativos indicados e a instalação na conta gerenciada, relê, compara e restaura o filtro anterior, também em erro ou Ctrl+C. Com o serviço instalado:

```bash
cd /opt/lux-agent && sudo -u lux-agent python3 -B -m lux_agent prove-app-filter --user CONTA_GERENCIADA --block desktop:firefox-esr.desktop
```

`--block` pode ser repetido. `--hold N` mantém o bloqueio por até 600 s antes de restaurar.

| Código | Situação                                                                            |
| ------ | ----------------------------------------------------------------------------------- |
| 0      | Gravado, relido igual e restaurado                                                  |
| 1      | Usuário inexistente, releitura diferente, restauração não confirmada ou outra falha |
| 2      | Argumento ou aplicativo inválido                                                    |
| 3      | Conta administrativa (root, `sudo`, `admin` ou `wheel`)                             |
| 4      | Permissão negada pelo polkit                                                        |

## Organização

| Módulo                      | Responsabilidade                                                                                |
| --------------------------- | ----------------------------------------------------------------------------------------------- |
| `lux_agent/cli`, `__main__` | Subcomandos, argumentos, sinais e códigos de saída                                              |
| `lux_agent/config`          | Validação da URL, das opções e leitura segura da credencial                                     |
| `lux_agent/errors`          | Erro compartilhado, com código, categoria e possibilidade de repetição                          |
| `lux_agent/backend`         | HTTPS, Bearer, CA, prazo das requisições e validação das respostas                              |
| `lux_agent/polling`         | Ciclo de consultas, backoff, jitter e `Retry-After`                                             |
| `lux_agent/commands`        | Reserva, execução por tipo e envio do resultado                                                 |
| `lux_agent/collector`       | Coleta dos `.desktop` e montagem do relatório                                                   |
| `lux_agent/reports`         | Validação e envio dos relatórios                                                                |
| `lux_agent/journal`         | Diário SQLite privado de comandos e relatórios                                                  |
| `lux_agent/parental`        | Leitura e escrita do filtro pelo malcontent                                                     |
| `lux_agent/pairing`         | Auxiliar privilegiado e `lux-agent pair`                                                        |
| `lux_agent_gui`             | Janela GTK4/libadwaita, sem importar `lux_agent`: `session` trata os eventos e `window` desenha |

`check_backend.py`, `poll_associations.py`, `read_policies.py` e `prove_app_filter.py` são atalhos para os subcomandos correspondentes. `scripts/`, `desktop/` e `polkit/` guardam os arquivos que o `install.sh` copia.

## Desenvolver e testar no WSL2

Os testes usam `unittest`, sem dependências pip. A suíte HTTPS exige o executável OpenSSL 3 para gerar certificados temporários.

```bash
cd lux-agent
python3 -B -m unittest discover -s tests -v
python3 -B -m compileall -q lux_agent lux_agent_gui tests
```

Os testes do malcontent usam substitutos, e os da janela cobrem `session.py`, sem GTK. Cobertura geral: [testes](../docs/testing/test-suite.md).

## Sincronizar e executar no Lux

O código é editado no WSL2 e copiado por SSH (alias `lux`) para `~/lux-agent-poc`. Na raiz do repositório, confira o ambiente, simule a cópia, copie e rode os testes:

```bash
ssh lux 'cat /etc/os-release; python3 --version; command -v rsync; systemctl is-active accounts-daemon; dpkg-query -W malcontent gir1.2-malcontent-0 python3-gi'
rsync -rltivn --files-from=lux-agent/deploy-files.txt lux-agent/ lux:lux-agent-poc/
rsync -rltiv --files-from=lux-agent/deploy-files.txt lux-agent/ lux:lux-agent-poc/
ssh lux 'cd ~/lux-agent-poc && python3 -B -m unittest discover -s tests -v'
```

`deploy-files.txt` lista cada arquivo permitido, sem `.env`, chaves, certificados, credenciais ou diários. Transfira credencial e CA separadamente, para fora de `~/lux-agent-poc`, e não use `--delete`. Para atualizar o serviço, execute o [`install.sh`](#instalar-como-serviço) de novo após a cópia.
