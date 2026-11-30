# Validação manual no celular

Roteiro para conferir em aparelho o que os testes automatizados não cobrem.

1. Inicie o backend pelo modo escolhido; prepare a conta/fixtures conforme o [guia de instalação](../setup.md).
2. Com celular e computador na mesma rede, abra `http://<IP_LAN>:<PORT>/health` no navegador do aparelho. Espere `{ "status": "ok", "database": "ok" }`. No WSL, use o IP LAN do Windows e confira a [exposição da porta](../setup.md#wsl2-e-firewall).
3. Inicie Expo em `mobile/`, abra o QR no Expo Go e faça login com a conta criada. Confira a lista de dispositivos demonstrativos (ou a lista vazia se não criou fixtures).
4. Reabra o aplicativo e confira a restauração da sessão; a sessão expira após 30 minutos.
5. Pare apenas o backend e tente atualizar a listagem: deve aparecer erro de conexão, sem substituir os dados por mock ou invalidar a sessão por falha de rede. Inicie a API novamente e tente atualizar.
6. Confira se os erros de conexão mostram a URL da API sem expor senha, JWT ou outras credenciais.
7. Em Configurações, alterne português, inglês e espanhol nos temas claro/escuro e Sistema. Confira títulos, erros, textos longos e retorno às telas; reinicie e confira preferências. Abra o seletor nativo de horário, confirme um horário de dormir, feche/reabra o formulário e reinicie o app para conferir o mesmo horário. Cancele o seletor e confira que o valor não mudou.
8. Com dois PCs demonstrativos, confira seleção, pedidos por PC e uma consulta indisponível: exibir os pedidos disponíveis com aviso de lista incompleta. Com relatórios vazios válidos em todos os PCs, não deve aparecer pedido fictício. Reative o serviço e use nova tentativa para remover o aviso.
9. Aprove um pedido com prazo, saia e reabra o detalhe: o prazo local deve permanecer e a data de término deve estar clara. Confira “Esta semana” e “Até dormir”, sem anúncio de bloqueio automático. Saia da conta e entre com outro responsável: nenhum prazo deve ser compartilhado. Revogue e refaça o vínculo: o prazo anterior não deve ser reutilizado.
10. Com fonte ampliada e TalkBack/VoiceOver, percorra botões, opções de prazo e formulários pelo foco. Confira leitura de rótulos/erros, opção selecionada, alvos de toque, contraste e ausência de corte em telas estreitas. Câmera/permissão, teclado nativo e leitores de tela precisam ser testados em aparelho.
