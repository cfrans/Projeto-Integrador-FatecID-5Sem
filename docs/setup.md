# Instalação e execução

Guia completo, incluindo Windows, MySQL sem Docker, celular e solução de problemas. Para o caminho curto, veja o [README](../README.md#como-executar).

## 1. Pré-requisitos e clone

- Git, Node.js **24.15+ na linha 24**, npm e Expo Go compatível com **SDK 57** no celular.
- **Com Docker:** Docker Desktop no Windows/macOS ou Engine com Compose v2 no Linux.
- **Sem Docker:** MySQL **8.4** local ou servidor de desenvolvimento acessível.

Confira `git --version`, `node --version` e `npm --version`. Para Docker, também `docker --version` e `docker compose version`; para cliente MySQL local, `mysql --version`.

```bash
git clone https://github.com/cfrans/Projeto-Integrador-FatecID-5Sem.git
cd Projeto-Integrador-FatecID-5Sem
```

### Node por projeto

Com [nvm-windows](https://github.com/coreybutler/nvm-windows) no Windows ou [nvm](https://github.com/nvm-sh/nvm#installing-and-updating) no Linux/macOS instalado, execute na raiz:

```bash
nvm install 24.22.0
nvm use 24.22.0
```

O arquivo `.nvmrc` fixa Node **24.22.0** para backend e mobile. Os comandos explícitos também funcionam no nvm-windows. Ative essa versão nos terminais usados para o projeto e confirme com `node --version`. Instale as dependências com `npm ci` em `backend/` e `mobile/` depois de ativar essa versão.

## 2. Configuração inicial

Na raiz, crie `.env` **somente se ainda não existir**. No PowerShell:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Em Bash: `test -f .env || cp .env.example .env`. Preserve as credenciais do ambiente já configurado.

Edite `.env`:

- Preencha `MYSQL_PASSWORD`, `JWT_SECRET` e, com Docker, `MYSQL_ROOT_PASSWORD` com uma senha diferente. Para gerar o JWT_SECRET: `node -e "console.log(require('node:crypto').randomBytes(32).toString('hex'))"`.
- Mantenha `NODE_ENV=development`. Defina `DEV_GUARDIAN_EMAIL`, `DEV_GUARDIAN_NAME` e `DEV_GUARDIAN_PASSWORD` (12–128 caracteres) para criar sua conta de teste.
- Os valores padrão usam banco `piplup`, usuário `piplup_app`, MySQL `127.0.0.1:3306` e API `3000`. Ajuste os dados MySQL se usar outro servidor; para conexão remota, consulte [configuração de transporte](backend/api.md#desenvolvimento-no-host).

As credenciais são individuais e privadas: nunca versione `.env`. NestJS e Prisma carregam esse arquivo mesmo executados em `backend/`; não crie outra cópia nem uma `DATABASE_URL`. O mobile recebe somente a configuração pública da API, explicada no passo 5.

## 3A. Recomendado no Windows: MySQL no Docker e backend pelo npm

Abra o Docker Desktop e espere o Engine iniciar. No terminal **na raiz do projeto**, com `.env` preenchida:

```powershell
docker compose config --quiet
docker compose stop backend
docker compose up -d --wait --wait-timeout 120 mysql
docker compose ps
Test-NetConnection 127.0.0.1 -Port 3306
```

O MySQL precisa aparecer como **healthy** e `TcpTestSucceeded` deve ser `True` (ajuste a porta se mudou `MYSQL_PORT`). `stop backend` evita duas APIs disputando a porta 3000 quando você já usou o backend no Docker; não para o MySQL nem apaga dados.

**No mesmo terminal**, depois de confirmar o banco:

```powershell
cd backend
npm ci
npm run prisma:migrate:deploy
npm run prisma:generate
```

Somente se a conta ainda não existir, execute `npm run prisma:seed`, usando `DEV_GUARDIAN_*` da `.env`. O cadastro de PCs da demonstração será feito pelo client; não precisa rodar o seed de dispositivos. Depois:

```powershell
npm run start:dev
```

Deixe esse terminal aberto. Em outro terminal, teste `Invoke-RestMethod http://127.0.0.1:3000/health`: deve retornar `status: ok` e `database: ok`. Swagger: `http://127.0.0.1:3000/docs` (desligado com `NODE_ENV=production`).

**Erro P1001 em `prisma:migrate:deploy`:** a CLI não alcançou o MySQL. Volte aos comandos do Docker e ao teste da porta antes de repetir a migration. Se o banco está saudável mas o login é recusado, confira as credenciais existentes; alterar a `.env` não altera a senha de um volume já inicializado. Não remova o volume.

Continue nos passos 4 e 5. O backend e o client rodam no computador; o celular acessa somente a API e o Metro.

## 3B. Alternativa: MySQL e backend no Docker

Abra Docker Desktop e aguarde o Engine iniciar, se usar Desktop. Na raiz:

```bash
docker compose up -d
docker compose ps
```

A primeira execução constrói a imagem. O backend espera MySQL, gera Prisma Client, aplica migrations e inicia NestJS com hot reload. Aguarde os serviços saudáveis e teste `http://localhost:3000/health`. Swagger: `http://localhost:3000/docs` (ajuste se mudou `PORT`).

Para um banco novo, crie a conta de login:

```bash
docker compose run --rm backend npm run prisma:seed
```

Opcionalmente, crie dispositivos demonstrativos com `docker compose run --rm backend npm run prisma:seed:devices`. Não repita o seed de conta se ela já existir. Seeds ficam em containers separados para preservar o servidor em watch.

Logs: `docker compose logs -f backend`; reiniciar API: `docker compose restart backend`; desligar: `docker compose down`, que preserva os dados. Mudanças TypeScript têm hot reload; mudanças no `package.json` ou Dockerfile exigem `docker compose up -d --build`. [Detalhes do Docker](backend/api.md#executar-com-docker).

## 3C. Alternativa: sem Docker

Instale/inicie MySQL 8.4 ou use um servidor provisionado. Para criar banco e conta locais, entre com `mysql -u root -p` e execute uma vez, substituindo a senha:

```sql
CREATE DATABASE piplup CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'piplup_app'@'localhost' IDENTIFIED BY '<senha_local>';
GRANT ALL PRIVILEGES ON piplup.* TO 'piplup_app'@'localhost';
```

Use esses dados na `.env`: `MYSQL_HOST=127.0.0.1`, `MYSQL_PORT=3306`, `MYSQL_DATABASE=piplup`, `MYSQL_USER=piplup_app` e a senha escolhida. `MYSQL_ROOT_PASSWORD` pode ficar vazio; a API não usa root. Para banco existente/remoto e permissões de origem, veja [MySQL sem Docker](backend/database.md#sem-docker).

A partir da raiz:

```bash
cd backend
npm ci
npm run prisma:migrate:deploy
npm run prisma:generate
```

Em banco novo, antes do servidor, execute `npm run prisma:seed` para criar sua conta. Para dispositivos demonstrativos, use também `npm run prisma:seed:devices`. Se a conta já existir, não repita seu seed. Depois:

```bash
npm run start:dev
```

Confira `http://localhost:3000/health` e Swagger em `/docs`. Nenhum comando Docker é necessário nesta alternativa.

### Migrations

`npm run prisma:migrate:deploy` aplica migrations existentes; o Docker faz isso ao iniciar. Após receber novas migrations/schema, no host aplique as migrations e execute `npm run prisma:generate` antes do watch.

Para criar uma migration, prepare as [permissões shadow](backend/database.md#prisma-e-sql) num banco exclusivo de desenvolvimento e, em `backend/`, execute:

```bash
npm run prisma:migrate:dev -- --name <nome> --create-only
```

Revise o SQL, aplique com `npm run prisma:migrate:deploy` e gere o client. Não use `db push` ou reset para contornar erros. Mudar credenciais na `.env` não altera contas de um volume MySQL existente. [Banco e migrations](backend/database.md).

## 4. Client simulado (segundo terminal)

Com a API saudável, abra outro terminal **na raiz**, ative Node 24 e execute:

```powershell
cd simulated-client
npm ci
npm start
```

Mantenha aberto e acesse `http://127.0.0.1:4317` no PC. Cadastre o computador usando o login do responsável. Depois leia **esse QR dentro do app**, em **Adicionar computador**, e confirme. [Roteiro da demonstração](simulated/client.md).

## 5. Abrir o app no celular (terceiro terminal)

O projeto usa o **SDK 57**. Expo Go para SDK 58 não abre este projeto; não existe flag de compatibilidade. No Android, instale a [versão oficial para SDK 57](https://expo.dev/go?device=true&platform=android&sdkVersion=57). A atualização automática da loja pode substituí-la. Em iPhone físico não é possível instalar uma versão antiga do Expo Go; use uma development build compatível. [Orientação oficial](https://docs.expo.dev/workflow/upgrading-expo-sdk-walkthrough/).

Descubra o IPv4 da conexão ativa com `ipconfig` no Windows (`ip -4 addr` no Linux). **No navegador do celular**, teste `http://<IP-do-PC>:3000/health`. Só continue quando retornar `status: ok` e `database: ok`. PC por cabo e celular por Wi-Fi funcionam se a rede permitir comunicação; estar no mesmo roteador não garante acesso. `localhost` no celular aponta para o próprio aparelho.

Abra outro terminal **na raiz**, ative Node 24, substitua o IP abaixo pelo seu e execute no PowerShell:

```powershell
cd mobile
npm ci
$env:EXPO_PUBLIC_API_URL = 'http://192.168.0.140:3000'
npx expo start --go --lan
```

O IP é um exemplo; confira o seu a cada mudança de rede. Ajuste a porta se mudou `PORT`. Em Bash: `export EXPO_PUBLIC_API_URL='http://<IP-do-PC>:3000'`. Para persistir, crie `mobile/.env.local` a partir de `mobile/.env.example` somente se ainda não existir e defina `EXPO_PUBLIC_API_URL`. Não coloque senhas nem JWT nesse arquivo. A variável do terminal tem prioridade sobre o arquivo.

Leia **o QR do terminal Expo** no Expo Go para abrir o app. Faça login com a conta criada pelo seed. Esse QR é diferente do QR de pareamento exibido pelo client.

Se o app ficar branco e não aparecer bundle no terminal, teste no navegador do celular `http://<IP-do-PC>:8081/status` (ou a porta Metro exibida no terminal). Se o Metro não conectar, pare o Expo com Ctrl+C e tente, **no mesmo terminal com a URL da API definida**:

```powershell
npx expo start --go --tunnel --clear
```

O túnel resolve o acesso ao Metro, **não expõe a API**: o teste `/health` no celular continua necessário. Não use a URL do túnel como `EXPO_PUBLIC_API_URL`. [Conectividade, WSL e firewall](#wsl2-e-firewall).

## Computador Lux real

O Agent roda no Lux e precisa alcançar o backend por HTTPS ([HTTPS no desenvolvimento](lux/https-development.md)). Para o backend gerar comandos reais, defina `ENABLE_PARENTAL_COMMANDS=true` na `.env` e reinicie a API. No WSL, copie os arquivos permitidos para o Lux e, no Lux, instale e pareie:

```bash
rsync -rltiv --files-from=lux-agent/deploy-files.txt lux-agent/ lux:lux-agent-poc/
sudo ~/lux-agent-poc/install.sh --backend-url https://<endereço-do-backend> --managed-user <conta-da-criança> [--ca-file /caminho/ca.pem]
lux-agent pair
```

O último comando (ou o app **PIPLUP** no menu) pede a senha de administrador e mostra o QR; leia-o em **Adicionar computador** no app. Detalhes, desinstalação e códigos de saída: [Lux Agent](../lux-agent/README.md#instalar-como-serviço).

## Uso diário e atualizações

| Processo | Comando / diretório |
| --- | --- |
| Banco no Docker | Raiz: `docker compose up -d --wait mysql` |
| Backend no host | `backend/`: `npm run start:dev` |
| Client | `simulated-client/`: `npm start` |
| App | `mobile/`: defina a URL da API e use `npx expo start --go --lan` ou `--tunnel` |

Mantenha os três terminais npm/Expo abertos. Se optou pelo backend no Docker, substitua seu terminal por `docker compose up -d --build` na raiz.

Após mudanças apenas em telas, pressione **r** no terminal Expo. Se um asset continuar antigo, reinicie o Expo com `--clear`. Após atualizar schema/migrations, pare o backend com Ctrl+C, confirme o MySQL saudável, execute em `backend/` `npm run prisma:migrate:deploy` e `npm run prisma:generate`, e reinicie o backend. Reinicie também o client quando seu código mudar. Execute `npm ci` novamente somente quando as dependências/lockfile mudarem ou numa primeira instalação.

## WSL2 e firewall

Com **Docker Desktop no Windows**, abra o Desktop, aguarde o Engine iniciar e habilite a integração da distribuição em Settings → Resources → WSL Integration. Execute o Compose no WSL, teste `http://localhost:3000/health` no Windows e use o IPv4 do adaptador ativo (Ethernet ou Wi-Fi) mostrado por `ipconfig` para o celular. O Docker Desktop encaminha a porta publicada ao host Windows; não é necessário criar um portproxy por padrão. Se o Windows acessa a API, mas o celular não, confira o firewall e o isolamento de clientes do Wi-Fi. Veja [rede Docker Desktop](https://docs.docker.com/desktop/features/networking/).

Evite manter simultaneamente Docker Desktop e um Docker Engine instalado diretamente no Ubuntu WSL. Eles podem manter containers distintos na mesma porta; excluir o repositório não remove containers nem suas políticas de reinício. Se optar pelo Desktop, confirme o Engine local com `pgrep -a dockerd` e `systemctl is-active docker.service docker.socket`. Parar/desabilitar essas unidades interrompe os containers desse Engine sem apagar dados; avalie os serviços existentes antes de fazê-lo. A CLI deve usar a integração Desktop. Veja [Docker Desktop/WSL](https://docs.docker.com/desktop/features/wsl/).

Com **NestJS direto no WSL ou Docker Engine dentro da distribuição**, o NAT padrão do WSL2 precisa de encaminhamento para acesso LAN. Como alternativa, Windows 11 22H2 ou posterior oferece `networkingMode=mirrored`; siga a configuração e as regras Hyper-V na [documentação WSL](https://learn.microsoft.com/en-us/windows/wsl/networking). Não altere o modo de rede sem considerar os serviços que já utiliza.

Para encaminhar somente a API no modo NAT, primeiro confirme que a porta Windows está livre. No PowerShell, descubra o IP do Wi-Fi com `ipconfig` e o IP da distribuição com `wsl hostname -I`. Use o IP da distribuição que executa o servidor; não copie um endereço Docker/VPN. No PowerShell **como administrador**, substitua os valores abaixo pelos IPs encontrados (e `3000` por `PORT`, se mudou):

```powershell
netsh interface portproxy add v4tov4 listenaddress=<IP_LAN_WINDOWS> listenport=3000 connectaddress=<IP_WSL> connectport=3000
```

Esse comando encaminha a porta no IP LAN do Windows ao backend WSL. Não o use sobre a porta já publicada pelo Docker Desktop. O endereço WSL pode mudar após reiniciar a distribuição; atualize o encaminhamento nesse caso. Confira as regras com `netsh interface portproxy show all`.

Confira o perfil com `Get-NetConnectionProfile`. Regras explícitas `Block` para `com.docker.backend` no perfil ativo prevalecem sobre permissões de porta. Para consultar essas regras no PowerShell:

```powershell
Get-NetFirewallApplicationFilter -PolicyStore ActiveStore |
  Where-Object { $_.Program -like '*com.docker.backend*' } |
  Get-NetFirewallRule |
  Format-List Name, Enabled, Direction, Action, Profile
```

Somente numa rede doméstica confiável, classifique a interface correta como privada, no PowerShell como administrador, substituindo o nome abaixo pelo mostrado em `Get-NetConnectionProfile`:

```powershell
Set-NetConnectionProfile -InterfaceAlias "<INTERFACE>" -NetworkCategory Private
```

Isso mantém o firewall ligado e passa a usar todas as regras do perfil Private, incluindo eventuais permissões de descoberta/compartilhamento e do Docker; não se limita à API. Não classifique redes desconhecidas como privadas. Uma regra específica não restringe outra permissão mais ampla já existente. Consulte [precedência de regras](https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/windows-firewall/rules) e [perfil de conexão](https://learn.microsoft.com/en-us/powershell/module/netconnection/set-netconnectionprofile).

Se faltar uma permissão de entrada numa rede **privada e confiável**, uma regra limitada à porta da API e à sub-rede local pode ser criada no PowerShell como administrador:

```powershell
New-NetFirewallRule -Name PiplupApiDev -DisplayName "Piplup API dev" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 3000 -Profile Private -RemoteAddress LocalSubnet
```

A regra permite entrada na porta indicada; se já existe uma permissão aplicável ao Docker, ela pode ser desnecessária. Políticas corporativas, VPNs e firewall Hyper-V podem exigir ajustes pelo administrador. Não desative o firewall inteiro. Para remover somente essa configuração quando deixar de utilizá-la:

```powershell
netsh interface portproxy delete v4tov4 listenaddress=<IP_LAN_WINDOWS> listenport=3000
Remove-NetFirewallRule -Name PiplupApiDev
```

Remova apenas as regras criadas para essa configuração. Os comandos seguem as referências [portproxy](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/netsh-interface) e [New-NetFirewallRule](https://learn.microsoft.com/en-us/powershell/module/netsecurity/new-netfirewallrule). Esses ajustes dependem da máquina e não são executados pelos scripts do projeto.

Para o Metro, `npx expo start` usa LAN e normalmente a porta `8081`; essa porta também precisa ser alcançável ao usar LAN. Se o QR do Expo no WSL não conectar, `npx expo start --tunnel` é uma alternativa, com `EXPO_PUBLIC_API_URL` apontando explicitamente à API já acessível. Isso evita encaminhar Metro manualmente e não substitui o teste da porta da API.

## Problemas e referências

| Problema                                           | Onde conferir                                                                                                                                                                                  |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Porta ocupada / containers falhando                | Confira `PORT` e `.env`. Com Docker: `docker compose config --quiet`, `docker compose ps -a` e `docker compose logs --tail 100 backend mysql`. [Backend](backend/api.md#executar-com-docker). |
| MySQL indisponível / credenciais recusadas         | Confira serviço, host, porta e conta; `npx prisma migrate status` em `backend/`. Não remova volumes para corrigir credenciais. [Banco](backend/database.md).                                      |
| Prisma Client desatualizado / migrations pendentes | Pare o watch, aplique migrations e gere o client; no Docker, reinicie o backend. [Migrations](backend/database.md#prisma-e-sql).                                                                  |
| API funciona no PC, mas não no celular             | Teste a URL mostrada no erro do app; confira IP, firewall e isolamento. [WSL e firewall](#wsl2-e-firewall).                                                                      |
| Expo Go não abre / login falha                     | Confira SDK 57, conexão ao Metro, URL da API e conta criada. [Mobile](mobile/app.md#api-e-sessão).                                                                                      |
