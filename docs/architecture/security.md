# Segurança

O que o sistema protege e o que fica como limitação conhecida.

## Controles implementados

### API e contas

- **Senhas:** senhas e respostas de segurança com Argon2id. As respostas da API nunca trazem hashes.
- **Sessão:** JWT HS256 de 30 minutos, com emissor e audiência validados. `JWT_SECRET` é obrigatório, com pelo menos 32 bytes e sem valor padrão.
- **Revogação:** cada requisição confere se o responsável existe e se o token não foi revogado. Sair, trocar ou redefinir a senha invalida na hora todos os tokens já emitidos ([Backend](../backend/api.md#autenticação)).
- **Limite de tentativas:** por minuto e IP, 20 em login e cadastro, 5 em cada rota de recuperação e 5 no autorregistro do Agent.
- **Login:** mesma mensagem e mesmo custo de Argon2id para conta inexistente e senha errada.
- **Recuperação de senha:** não revela se o e-mail existe. E-mail sem conta ou sem pergunta recebe uma pergunta fictícia estável, e toda resposta errada recebe o mesmo `400`.
- **Entrada:** `ValidationPipe` com `whitelist` e `forbidNonWhitelisted`; corpo JSON limitado a 16 KiB.
- **Exposição:** o backend não registra corpos nem segredos em log. O Swagger fica desligado com `NODE_ENV=production`.
- **Rotas do responsável:** filtram pelo responsável autenticado e exigem vínculo ativo; recurso alheio responde `404`.
- **Rotas do Agent:** derivam o computador da credencial, nunca do corpo.
- **Comandos parentais:** o responsável não os cria diretamente; nascem das configurações, com parâmetros normalizados ([protocolo](../lux/agent-protocol.md#origem-dos-comandos)).

### Pareamento

- **Token:** aleatório, de cinco minutos e uso único, só com o hash no banco. O QR não leva credencial nem URL.
- **Autorização local:** pedir o QR exige senha de administrador (`pkexec` com `auth_admin`) ([Integração Lux](../lux/integration.md#pareamento-pelo-agent)).

### Agent no Lux

- **Processo:** usuário de sistema `lux-agent`, sem login nem sudo, em uma unit systemd restrita ([serviço](../../lux-agent/README.md#instalar-como-serviço)).
- **Conexão:** HTTPS com certificado verificado; HTTP só em loopback e com opção explícita ([conexão](../../lux-agent/README.md#conexão-com-o-backend)).
- **Comandos:** só a lista fechada do protocolo, sem shell.
- **Conta gerenciada:** configuração local que só root altera. Root e membros de `sudo`, `admin` ou `wheel` são recusados.
- **Credencial:** arquivo `0600` do usuário `lux-agent`, recusado se for link ou de outro dono.
- **Diário:** SQLite privado, preso à origem e à credencial e descartado quando o pareamento cria outra ([diário local](../lux/agent-protocol.md#agent-e-diário-local)).
- **Logs:** sem credencial, Bearer ou corpo HTTP.

### Repositório

- **Segredos:** `.env` e `mobile/.env.local` são ignorados pelo Git; só os `.example`, sem valores secretos, são versionados.

## Limitações

| Limitação | Efeito | Motivo ou mitigação |
| --- | --- | --- |
| Credencial do Agent sem expiração | A credencial vale até o vínculo ou a identidade serem revogados. Copiá-la exige root no Lux. | Rotação automática exigiria mudar o protocolo; a revogação cobre o caso de comprometimento. |
| malcontent bloqueia só no GNOME | O app some do menu e da busca, mas abre pelo terminal (`/usr/bin/...`); janelas já abertas continuam. | Comportamento do malcontent. Mitigação: bloquear também o app de terminal. |
| Regra polkit ampla | A regra deixa o usuário `lux-agent` alterar o filtro de apps de qualquer conta; quem restringe à conta gerenciada é o código do Agent. Só importa se o processo do Agent for comprometido; não dá root nem acesso a arquivos. | O polkit não informa à regra qual conta está sendo alterada. |
| Compose só para desenvolvimento | `docker-compose.yml` sobe o backend em `development`: rotas do client simulado e identidades de demonstração ficam ativas. | É o que a demonstração usa. Não expor essa API na internet. |
| Limite de tentativas em memória e por IP | O contador zera ao reiniciar e não vale entre instâncias; muitos IPs escapam do limite; atrás de proxy sem `trust proxy`, conta o IP do proxy. | Contador compartilhado (Redis ou banco) é desproporcional ao projeto. |
| Cadastro revela e-mail existente | `register` e troca de e-mail respondem `409` para e-mail já usado. | Escondê-lo exige confirmação por e-mail. Atenuado pelo limite de tentativas. |
| Mobile em `http` na rede local | No modo LAN do Expo o app fala com a API sem TLS; na mesma Wi-Fi é possível ler senha e token. | O Expo Go no Android não confia em CA instalada pelo usuário; HTTPS no mobile depende de certificado público (hospedagem ou túnel). |
| Sem `helmet` e senha só com tamanho mínimo | Sem cabeçalhos de segurança para navegador; senhas como `12345678` são aceitas. | A API só serve JSON ao app; o limite de tentativas freia adivinhação. |
| Phishing de QR | Alguém pode induzir o responsável a ler o QR de outro computador. | Mitigado pela tela de confirmação com nome e conta do computador. |
