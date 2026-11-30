# Design

## Fonte

Referências visuais: [Controle Parental Lux.pdf](../../prototypes/Controle%20Parental%20Lux.pdf) (11 páginas) e o protótipo [HTML](../../prototypes/Controle%20Parental%20Lux.html). São referência de produto e hierarquia; as medidas e os tokens do app estão no código.

## Variantes

O app tem os temas **Sistema**, **Claro** e **Escuro**, com acento vermelho nas duas paletas. A câmera e seus overlays permanecem escuros. As variantes roxas do protótipo não são usadas.

## Padrões

- Fundo neutro, superfícies de contraste discreto e bordas finas.
- Acento em ícones, texto, contorno e seleção; botões contornados, sem grandes áreas vermelhas.
- Título, texto de apoio e rótulos de seção pequenos em maiúsculas.
- Cards e listas compactos: ícone à esquerda, nome e descrição empilhados, ação ou status à direita.
- Cantos arredondados e badges de status em cápsula.
- Formulários com rótulo acima do campo, ação principal e ação secundária textual; erro próximo ao formulário.
- Confirmação de remoção em diálogo; switches para bloqueio e lista de seleção para idade.
- Cabeçalho contextual com retorno e quatro abas de restrições.

## Tokens

A fonte é `mobile/src/theme/colors.ts` e `spacing.ts`. A tabela registra os valores da paleta escura; `lightColors` contém os da variante clara.

| Semântica | Token escuro | Valor |
| --- | --- | --- |
| Fundo | `colors.background` | `#0F1118` |
| Superfície | `colors.surface` | `#1A1C25` |
| Superfície elevada | `colors.surfaceRaised` | `#232631` |
| Borda | `colors.border` | `#2E313D` |
| Texto principal | `colors.textPrimary` | `#ECEDF2` |
| Texto secundário | `colors.textSecondary` | `#9A9DAB` |
| Texto discreto | `colors.textMuted` | `#6B6E7C` |
| Acento | `colors.accent` | `#E5483D` |
| Fundo de acento | `colors.accentSoft` | `#3A1814` |
| Texto de acento | `colors.accentText` | `#FF8A80` |
| Sucesso | `colors.success` | `#4CAF7A` |
| Perigo | `colors.danger` | `#E5483D` |

Escala existente de espaçamento: `xs=4`, `sm=8`, `md=12`, `lg=16`, `xl=24`, `xxl=32`. Radius: `sm=8`, `md=12`, `lg=16`, `pill=999`.

Escala tipográfica local usada no login, em unidades React Native:

| Chave | Valor | Uso |
| --- | --- | --- |
| `brand` | 20 | Nome PIPLUP |
| `title` | 29 | Título da tela |
| `body` | 14 | Texto de apoio |
| `label` | 12 | Rótulos e mensagens auxiliares |
| `input` | 16 | Campos de entrada |
| `button` | 15 | Ação principal |

Fontes (`fonts` em `mobile/src/theme/typography.ts`), carregadas com `expo-font` em `src/app/_layout.tsx` antes da navegação:

| Chave | Família | Uso |
| --- | --- | --- |
| `title` | Inter ExtraBold (`@expo-google-fonts/inter`) | Títulos das telas e nome PIPLUP |
| `groteskRegular`, `groteskMedium`, `groteskSemiBold`, `groteskBold` | Space Grotesk (`@expo-google-fonts/space-grotesk`) | Tela Sobre o projeto, inclusive título, integrantes, botão do GitHub e disciplinas |

Os demais textos usam a fonte do sistema. Para uma nova família ou peso, instale com `npx expo install`, carregue em `_layout.tsx` e use `fontFamily` em vez de `fontWeight`, porque cada peso é uma família separada.

## Login PIPLUP

O login usa a hierarquia observada no HTML: marca no topo, “Bem-vindo de volta”, texto de apoio, campos de e-mail e senha, ação principal e ação secundária. A ação principal “Entrar” usa a variante `solid` do Button: fundo vermelho preenchido (`colors.accent`), texto `colors.textPrimary`, centralizada e com largura mínima de 220, em vez de ocupar toda a linha. É uma exceção intencional à convenção de botões contornados, restrita ao login; os demais botões seguem a variante `outline`. A marca é `PIPLUP`; fundo e textos usam a paleta ativa, mantendo o acento vermelho. A tipografia permanece nativa.

No login, cadastro e recuperação de senha mantêm a ordem original, com alvos de toque de pelo menos 44 e margens verticais de 16 e 12, respectivamente. No cadastro, a confirmação informa se as senhas coincidem enquanto o usuário digita em qualquer um dos dois campos; confirmação vazia permanece neutra antes do envio. Texto e borda distinguem divergência de coincidência, com verde para a coincidência. Isso não substitui a validação de tamanho mínimo da senha.

## Home, computadores e pareamento

Na Home, o cartão **Adicionar computador** aparece após carregar a lista somente quando não há PC pareado. Com pelo menos um vínculo ativo, um botão **+** no cabeçalho de **Computadores**, ao lado de **Ver todos**, abre a leitura do QR. O botão mantém rótulo acessível e área de toque mínima de 44.

A barra superior tem a engrenagem de Configurações e o menu, onde fica **Sair**. A Home e a lista mantêm cards compactos com nome, conta gerenciada e status acompanhado de texto. As ações contornadas abrem a lista ou o pareamento. Carregamento, erro com nova tentativa e lista vazia usam a mesma paleta. A lista utiliza `FlatList`; o conteúdo da Home pode rolar.

O pareamento preserva a moldura de leitura e a confirmação do HTML numa única rota. A leitura usa `expo-camera`; confirmação do computador e remoção de vínculo reutilizam os componentes existentes. Dados demonstrativos continuam identificados como demonstração. O Button mantém estado desativado visual e acessível durante solicitações pendentes.

## React Native Reusables

O login usa wrappers locais `Button` e `Input`, adaptados dos componentes [Button](https://github.com/founded-labs/react-native-reusables/blob/main/packages/registry/src/nativewind/components/ui/button.tsx) e [Input](https://github.com/founded-labs/react-native-reusables/blob/main/packages/registry/src/nativewind/components/ui/input.tsx) do React Native Reusables. O Button tem a variante `outline` (padrão, contornada) e a `solid` (preenchida), e recebe um `label`; o Input preserva as props, callbacks, estilo e ref de `TextInput`, com estado inválido baseado nos tokens do app. As adaptações usam `Pressable`, `TextInput` e `StyleSheet`, sem NativeWind/Uniwind.

A Home usa `Card`, adaptado do [Card do React Native Reusables](https://github.com/founded-labs/react-native-reusables/blob/main/packages/registry/src/nativewind/components/ui/card.tsx) com `View`, `StyleSheet` e os tokens existentes. O `DeviceCard` pertence à feature de dispositivos e apresenta nome, conta gerenciada, status textual e última conexão. A confirmação de revogação usa `Alert` nativo no Android/iOS.

## Estados e acessibilidade

As telas usam rótulos acessíveis, alvos de toque de pelo menos 44, estado desativado e foco no primeiro campo inválido do login. O status combina texto e cor. Ações normais e destrutivas compartilham o vermelho e se diferenciam por texto, contexto e confirmação.

## Restrições: contexto compartilhado

O retorno fica somente no cabeçalho nativo. O computador e a conta aparecem uma vez, em um cartão compacto; com múltiplos vínculos, **Trocar** abre uma lista modal e preserva a aba atual. O status de aplicação simulada fica abaixo do seletor, com texto e indicador discreto. Cada aba exibe seu título, sem repetir nome/conta ou badge de simulação. A barra inferior respeita o inset do sistema.

Navegadores usam [logos locais das fontes oficiais](../../mobile/assets/browsers/README.md), preservando proporção e cores, sem downloads em tempo de execução ou dependência gráfica adicional.

## Identidade de aplicativos e computadores

`ApplicationIcon` compartilha logos locais entre navegadores, inventário e pedidos de instalação; nomes conhecidos e IDs Linux têm aliases explícitos, e desconhecidos mantêm a inicial. [Fontes dos aplicativos](../../mobile/assets/applications/README.md).

Computadores usam monitor por padrão, com opções Notebook, PC gamer e Servidor. Toque no ícone com o indicador de edição no cartão da Home ou da lista para personalizar; o seletor das restrições usa a mesma escolha. A preferência é local, separada por responsável e UUID do computador; não altera hardware, presença ou dados no backend. [Assets e licença](../../mobile/assets/computers/README.md).

O ícone do app deriva de [`org.piplup.Pairing.svg`](../../lux-agent/desktop/org.piplup.Pairing.svg), o ícone de pareamento no Lux: QR vermelho `#E5483D` sobre `#1A1C25`. No Android adaptativo, o QR vai no foreground dentro da zona segura de 66dp e o fundo é a cor sólida `adaptiveIcon.backgroundColor`; `favicon.png` usa o SVG original. Sem `expo-splash-screen`, a splash do Android 12+ mostra o ícone adaptativo.

## Usabilidade

Aplicativos oferece limpeza de busca, nova tentativa de carregamento e confirmação de restrição em lote em modal local com paleta ativa, fundo escurecido e ações de cancelar/confirmar, explicitando computador e alcance sobre toda a lista, inclusive fora do filtro. A busca cresce com a fonte do sistema; ações têm área mínima de 44 e a chave visual não duplica o anúncio da linha pelo leitor de tela.

Computadores permite puxar para atualizar. Falhas transitórias preservam a última lista com aviso de dados possivelmente desatualizados; erros de autorização ou resposta inválida retiram a lista. Nova consulta bem-sucedida remove o aviso. Os cartões acomodam status em outra linha em telas estreitas ou com fonte ampliada e usam texto secundário para demonstração/último contato. Rótulos dos botões compartilhados podem quebrar linha com alinhamento central.

O botão de login exibe indicador circular junto de “Entrando…” durante a autenticação. O carregamento mantém o botão bloqueado e sinaliza estado ocupado para tecnologias assistivas, sem atraso artificial.
