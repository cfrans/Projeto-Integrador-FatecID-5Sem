<p align="center">
  <img src="simulated-client/public/piplup.svg" alt="Logo do PIPLUP" width="180">
</p>

<h1 align="center">PIPLUP</h1>

<p align="center">Parental Insight Platform for Lux User Protection</p>

<p align="center">
  <a href="https://expo.dev/"><img src="https://img.shields.io/badge/Expo-SDK%2057-000020?logo=expo&amp;logoColor=white" alt="Expo SDK 57"></a>
  <a href="https://reactnative.dev/"><img src="https://img.shields.io/badge/React_Native-0.86-20232A?logo=react&amp;logoColor=white" alt="React Native"></a>
  <a href="https://www.typescriptlang.org/"><img src="https://img.shields.io/badge/TypeScript-6-3178C6?logo=typescript&amp;logoColor=white" alt="TypeScript"></a>
  <a href="https://nodejs.org/"><img src="https://img.shields.io/badge/Node.js-24-5FA04E?logo=nodedotjs&amp;logoColor=white" alt="Node.js 24"></a>
  <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/deed.pt-br"><img src="https://img.shields.io/badge/Licen%C3%A7a-CC%20BY--NC--ND%204.0-blue?logo=creativecommons&amp;logoColor=white" alt="Licença: CC BY-NC-ND 4.0"></a>
  <br>
  <a href="https://nestjs.com/"><img src="https://img.shields.io/badge/NestJS-12-E0234E?logo=nestjs&amp;logoColor=white" alt="NestJS"></a>
  <a href="https://www.prisma.io/"><img src="https://img.shields.io/badge/Prisma-7-2D3748?logo=prisma&amp;logoColor=white" alt="Prisma"></a>
  <a href="https://www.mysql.com/"><img src="https://img.shields.io/badge/MySQL-8.4-4479A1?logo=mysql&amp;logoColor=white" alt="MySQL 8.4"></a>
  <a href="https://www.docker.com/"><img src="https://img.shields.io/badge/Docker-2496ED?logo=docker&amp;logoColor=white" alt="Docker"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3776AB?logo=python&amp;logoColor=white" alt="Python"></a>
</p>

Projeto Integrador da Fatec Indaiatuba (Dr. Archimedes Lammoglia), 2026. O PIPLUP permite que o responsável controle pelo celular o uso dos computadores Lenovo Lux da família: o app define as restrições, a API as registra e o agente instalado no computador as aplica usando o controle parental nativo do GNOME.

## Funcionalidades

- Cadastro, login e recuperação de senha do responsável.
- Pareamento do computador por QR Code temporário, com autorização do administrador local, e remoção do vínculo.
- Bloqueio de aplicativos, navegadores e instalação, com estado pendente, aplicado ou falha.
- Presença dos computadores, acompanhamento da sincronização e perfis de restrição reutilizáveis.
- Português, inglês e espanhol; temas claro, escuro e do sistema.
- Client simulado para demonstrar sem um Lux, incluindo faixa etária e pedidos de instalação, exclusivos da simulação.

## Arquitetura

```mermaid
flowchart TD
    M[App mobile] -->|REST| B[API NestJS]
    B <-->|polling HTTPS| A[Lux Agent]
    B <-->|REST| S[Client simulado]
    B --> D[(MySQL)]
    A --> G[Controle parental<br/>do GNOME]
```

| Pasta | Conteúdo |
| --- | --- |
| [`mobile/`](mobile/) | App do responsável: Expo, React Native e TypeScript |
| [`backend/`](backend/) | API REST: NestJS, Prisma e MySQL |
| [`lux-agent/`](lux-agent/) | Agente Python (serviço systemd) e janela GTK de pareamento |
| [`simulated-client/`](simulated-client/) | Computador simulado em Node.js |
| [`e2e/`](e2e/) | Testes Cypress |
| [`docs/`](docs/) | Documentação técnica |
| [`prototypes/`](prototypes/) | Protótipo visual |

## Como executar

Requisitos: Git, Node.js 24.15+ (linha 24), Docker com Compose v2 e, no celular, [Expo Go para SDK 57](https://expo.dev/go?device=true&platform=android&sdkVersion=57) (Android).

1. **Clone e configure.** Se ainda não houver `.env`, copie o exemplo (no PowerShell, use `Copy-Item`):

   ```bash
   git clone https://github.com/cfrans/Projeto-Integrador-FatecID-5Sem.git
   cd Projeto-Integrador-FatecID-5Sem
   cp .env.example .env
   ```

   Preencha `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`, `JWT_SECRET` (mínimo de 32 bytes) e `DEV_GUARDIAN_*` (conta de teste, com senha de 12 a 128 caracteres).

2. **API e banco.** Aguarde os serviços ficarem saudáveis; o seed cria a conta de teste e só roda uma vez:

   ```bash
   docker compose up -d --build --wait
   docker compose run --rm backend npm run prisma:seed
   ```

   Saúde: `http://localhost:3000/health`. Swagger: `http://localhost:3000/docs`.

3. **Client simulado**, em outro terminal. Abra `http://127.0.0.1:4317` e cadastre o computador com a conta de teste:

   ```bash
   cd simulated-client
   npm ci
   npm start
   ```

4. **App**, em outro terminal, com o IP do computador na rede local (no PowerShell, defina antes `$env:EXPO_PUBLIC_API_URL`):

   ```bash
   cd mobile
   npm ci
   EXPO_PUBLIC_API_URL=http://<IP-do-PC>:3000 npx expo start --go --lan
   ```

   Leia o QR do terminal no Expo Go, entre com a conta de teste e use **Adicionar computador** para ler o QR do client.

Windows, MySQL sem Docker, WSL/firewall e solução de problemas estão no [guia de instalação](docs/setup.md). Para um computador Lux real, veja [Lux Agent](lux-agent/README.md#instalar-como-serviço).

## Documentação

- [Índice completo](docs/README.md)
- [Produto](docs/product/overview.md) e [Engenharia de Software III](docs/product/engenharia-de-software-iii.md)
- [Arquitetura e estado das etapas](docs/architecture/overview.md) e [segurança](docs/architecture/security.md)
- [Backend](docs/backend/api.md), [banco](docs/backend/database.md), [mobile](docs/mobile/app.md) e [integração Lux](docs/lux/integration.md)
- [Testes](docs/testing/test-suite.md) e [validação](docs/testing/validation.md)

## Equipe

| Integrante | GitHub |
| --- | --- |
| Caio Franson da Silva | [@cfrans](https://github.com/cfrans) |
| Camila Barcaro Corrêa | [@camilabarcaro](https://github.com/camilabarcaro) |
| Gabriel Tamarossi | [@TamaGab](https://github.com/TamaGab) |
| Pedro de Oliveira Silva | [@pxdrui](https://github.com/pxdrui) |
| Vitória Caroline da Silva Farias Faturi | [@vitoriafaturi](https://github.com/vitoriafaturi) |

Disciplinas integradas: Engenharia de Software III, Laboratório de Banco de Dados, Segurança da Informação, Sistemas Operacionais II e Programação para Dispositivos Móveis.

## Licença

[CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/deed.pt-br). Materiais de terceiros mantêm suas respectivas licenças.
