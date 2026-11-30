# Produto

## Propósito

O PIPLUP (Parental Insight Platform for Lux User Protection, `piplup` no código) é um sistema acadêmico para que o responsável consulte e altere remotamente, pelo celular, o controle parental disponível nos computadores Lenovo Lux usados pela criança. O celular é um cliente remoto; quem aplica restrições é o GNOME/Lux.

## Estado atual

O aplicativo Expo usa autenticação real de responsáveis e consulta e configura computadores pela API NestJS, com persistência em MySQL via Prisma. Um computador Lux real é pareado por QR com autorização do administrador local; o Lux Agent, instalado como serviço, aplica o bloqueio de aplicativos, navegadores e instalação definido no app e confirma por releitura. O [client simulado](../simulated/client.md) permite cadastrar e parear PCs demonstrativos; a confirmação dele vale somente para a simulação. Estado detalhado em [Arquitetura](../architecture/overview.md#etapas-de-implementação).

## Usuários

- Responsável: usa o mobile para autenticar-se, consultar computadores autorizados, parear/revogar vínculos, alterar restrições e acompanhar se foram aplicadas.
- Administrador local do Lux: autoriza o pareamento (app PIPLUP ou `lux-agent pair`, senha de administrador) e operações locais que exigirem permissão.
- Criança/conta gerenciada: utiliza o computador sujeito às políticas nativas; essa conta não equivale à conta do responsável na API.
- Administrador do backend: invalida a identidade do computador quando necessário; o provisionamento manual fica para desenvolvimento, pois o Agent se registra no pareamento.

## Funcionalidades

- Cadastro, login e recuperação de senha do responsável.
- Listagem de computadores, presença, pareamento por QR Code e revogação de vínculos.
- Bloqueio de aplicativos, navegadores e instalação no computador Lux real, com confirmação por releitura do filtro (o efeito do bloqueio de instalação não foi observado no Lux).
- Classificação etária e pedidos de instalação, somente no client simulado.
- Acompanhamento da sincronização, perfis de restrição, idiomas e temas.

A aplicação local das restrições ocorre no computador, por meio do GNOME e do Agent; o celular é um cliente remoto. Enquanto o computador está offline, a alteração fica pendente até o Agent voltar.

## Fora de escopo

Criar um mecanismo próprio de bloqueio parental ou modificar o código-fonte do GNOME/Controle Parental. Também ficam fora: pedidos de instalação reais vindos do computador, pacote `.deb`, atualização automática do Agent e detecção de mudanças feitas localmente no Controle Parental do GNOME. Horário de dormir e classificação etária reais são opcionais; no computador real, perfis aplicam só apps, navegadores e instalação.
