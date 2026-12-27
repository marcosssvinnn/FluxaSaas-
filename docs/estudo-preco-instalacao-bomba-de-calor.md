# Estudo: o preço de R$ 1.490 da instalação de bomba de calor no site

27/12/2026 · Nada foi mudado no site. Este documento só levanta o que existe hoje e propõe o que estudar antes de mexer.

## 1. A pergunta

O Marcos acha que o "instalação a partir de R$ 1.490", do jeito que aparece no site, pode estar assustando quem visita. A vantagem de comprar a máquina pela internet e chamar a Fluxa só aparece pra quem tem um orçamento de loja com instalação e faz a conta, e isso quase nunca acontece.

Antes de mudar qualquer coisa, a ideia é responder três perguntas:

1. Como o preço aparece hoje?
2. O que os dados mostram sobre quem vê esse preço?
3. O que a gente ainda não sabe e precisa descobrir?

## 2. Como o preço aparece hoje

O número aparece em 20 páginas, umas 55 vezes ao todo.

| Onde | Como aparece |
|---|---|
| Faixa do topo de quase todas as páginas | "★ 5,0 no Google · 90 dias de garantia · Instalação de bomba de calor a partir de R$ 1.490" |
| Home (3 vezes) | faixa do topo; cartão "A partir de: Instalação R$ 1.490 / Manutenção R$ 495"; bloco "Preço na mesa" |
| Página da bomba de calor (6 vezes) | topo, resultado da calculadora (com o que está incluso), bloco "Quero trocar a minha" |
| Quanto custa (8 vezes) | tabela, "o que entra no valor" e o bloco "Quanto fica no total pra aquecer", que soma máquina e instalação por tamanho |
| Itajaí e calculadora | a mesma frase aparece duas vezes seguidas no topo (repetição sem querer) |

**O que se percebe:**
- Na maioria das páginas o número aparece sozinho, logo na primeira tela, antes de a pessoa saber o que está incluso.
- O que dá contexto (o que entra na instalação e o total máquina + instalação) existe, mas fica no fim do /quanto-custa/ ou depois de a pessoa usar a calculadora.
- O site fala igual com dois públicos diferentes:
  - **quem já comprou a máquina:** pra essa pessoa, R$ 1.490 é uma resposta clara e ajuda a decidir;
  - **quem ainda vai comprar:** essa pessoa vê R$ 1.490 como um gasto a mais e ainda não sabe quanto vai gastar no total.

## 3. O que os dados mostram

### 3.1 Orçamentos reais (sistema, ago a dez/2026)

16 orçamentos envolvem bomba de calor ou aquecedor. Só **3 são instalação de bomba de calor**:

| Nº | Origem | Valor | Resultado |
|---|---|---|---|
| 7 | Já é cliente | R$ 2.545 (R$ 1.970 de instalação com material + R$ 575 de suporte suspenso) | aprovado |
| 8 | **Site** | **R$ 1.490** (o cliente comprou uma Komeco 45 mil BTU/h, material por conta dele) | **aprovado** |
| 12 | Já é cliente | R$ 1.890 (troca de bomba de calor) | aprovado |

- **O único orçamento que veio do site até hoje foi justamente uma instalação a R$ 1.490, e foi aprovado no valor cheio.** Pra quem já tinha comprado a máquina, o preço não assustou.
- Os 3 orçamentos recusados de bomba de calor (nº 6, 15 e 17) foram por causa do preço da **peça** (placa de R$ 5.265, motor de R$ 2.630, aquecedor elétrico), não da mão de obra.
- A maior parte do trabalho com bomba de calor é **manutenção e conserto**, vindos de cliente antigo e de parceiro, não instalação vinda do site.

### 3.2 Busca no Google (Search Console, últimos 35 dias)

| Página | Vezes que apareceu | Cliques | Posição |
|---|---|---|---|
| /quanto-custa/ | 794 | 6 | 5,2 |
| /trocador-de-calor/ | 91 | 4 | 6,6 |
| /melhor-trocador-de-calor-para-piscina/ | 85 | 0 | 14,6 |
| /calculadora-bomba-de-calor/ | 31 | 0 | 6,8 |
| /instalador-de-equipamentos-de-piscina/ | 29 | 0 | 8,2 |
| Páginas de 20 a 60 mil litros | 102 somadas | 1 | 7 a 15 |

- Quase ninguém chega pelo Google procurando "instalação de bomba de calor". Apareceram 4 buscas de "instalador de trocador de calor piscina" e 1 de "quanto custa colocar aquecedor na piscina" em 35 dias.
- O /quanto-custa/ aparece bastante, mas só 0,8% clica. O título já mostra preço ("a partir de R$ 265"), então talvez a pessoa leia a resposta no próprio Google e não entre.
- Ou seja, quem vê o R$ 1.490 é principalmente quem chega pela **home**: pelo Perfil do Google, pelo Instagram ou digitando o endereço.

### 3.3 Comportamento no site

- **Registro próprio (20 a 27/12, 8 dias):**
  - 179 páginas vistas;
  - 6 cliques no WhatsApp, 4 deles na home;
  - nenhum cálculo completo na calculadora (o evento existe e está ligado);
  - 3 usos dos seletores (areia, cloro etc.).
- **Página da bomba de calor:** 15 visitas em 14 dias, nenhum clique no WhatsApp.
- **Clarity (últimos 3 dias):** na página da bomba de calor, a pessoa rola em média 19% no computador e 29% no celular. Quase ninguém chega até a calculadora nem até o total.

O GA4 teria um histórico mais longo, mas hoje o Windsor está sem a conta do GA4 selecionada (o plano grátis permite uma conta só). Pra usar o GA4 no estudo, é preciso selecionar de novo a propriedade "Fluxa Site" no Windsor.

**Leitura honesta:** com esse volume, não dá pra provar que o preço espanta, nem que não espanta. A única evidência direta (o orçamento nº 8) diz que, pra quem já comprou, o preço funciona. O que os dados mostram com mais segurança:

1. O tráfego da bomba de calor é pequeno.
2. Quem entra não chega até a parte que explica o valor.
3. A calculadora, que é a melhor ferramenta pra mostrar o total, não está sendo usada até o fim.

## 4. Hipóteses

| # | Hipótese | Como saber se é verdade |
|---|---|---|
| H1 | O R$ 1.490 sozinho, no topo, espanta quem ainda não comprou a máquina | Perguntar no WhatsApp aos contatos novos se viram o preço e o que acharam; anotar no sistema quem desistiu por preço |
| H2 | O problema não é o preço, é que pouca gente chega à página (pouco tráfego) | Search Console e Perfil do Google: ver se as visitas crescem nas próximas semanas |
| H3 | Quem ainda vai comprar não sabe quanto gasta no total e desiste antes de perguntar | Ver se quem usa a calculadora até o fim clica mais no WhatsApp |
| H4 | Comprar a máquina na internet e instalar com a Fluxa sai mais barato que a máquina "instalada" na loja | **Não dá pra afirmar hoje.** Precisa de 2 ou 3 orçamentos reais de loja, já com instalação, pros tamanhos mais comuns |

A H4 é a base do argumento que o Marcos quer usar. Sem ela, o site não pode dizer que sai mais barato, e só pode mostrar o total com clareza.

## 5. O que a gente precisa descobrir (antes de mudar)

1. **Orçamentos de loja:** 2 ou 3 orçamentos reais de bomba de calor já instalada (por exemplo pra 30 e 50 mil litros), de lojas diferentes. Servem pra saber se a vantagem existe e de quanto é. Não vão pro site com nome de loja.
2. **Motivo de perda:** nas próximas conversas de instalação que não fecharem, anotar o motivo no sistema (o campo de motivo de perda já existe no Funil).
3. **Pergunta no WhatsApp:** pros contatos novos de bomba de calor, perguntar "você viu o preço no site? ajudou ou atrapalhou?". Com 5 a 10 respostas já dá uma ideia.
4. **De onde vêm os contatos de bomba de calor:** marcar no orçamento se veio do site, do Perfil do Google, do Instagram ou de parceiro (o campo "Como conheceu a Fluxa?" já existe).
5. **Esperar 3 a 4 semanas de registro próprio** pra ter números que não sejam de uma semana só.

## 6. Caminhos possíveis (pra decidir depois do estudo)

Nada aqui foi feito. São as opções que fazem sentido conforme o resultado:

- **Se H1 se confirmar** (o preço espanta quem ainda vai comprar):
  - separar os dois públicos;
  - pra quem já comprou, o R$ 1.490 continua claro e no topo;
  - pra quem ainda vai comprar, a primeira coisa é "a gente indica a máquina certa e você vê o total antes de decidir", levando pra calculadora;
  - o número sai da faixa do topo das páginas que não são de instalação.
- **Se H3 se confirmar** (falta o total):
  - trazer o total por tamanho de piscina (máquina + instalação) pra perto do preço da instalação, e não só no fim do /quanto-custa/.
- **Se H4 se confirmar** (sai mais barato):
  - mostrar a conta de forma genérica, sem citar loja: "máquina comprada por você + instalação = total", ao lado de uma faixa de preço de mercado da máquina instalada, com a fonte guardada;
  - se não se confirmar, não usar esse argumento.
- **Se H2 for o principal** (pouco tráfego):
  - o esforço vai pro Perfil do Google, pro Instagram e pros parceiros, não pro texto do preço.

## 7. Coisas pequenas que não dependem do estudo

Ficam anotadas pra quando o Marcos quiser:

- Em Itajaí e na calculadora, a frase do preço aparece duas vezes seguidas no topo.
- O evento "calculadora usada" não entra no registro próprio, só no GA4, então hoje só dá pra ver quem terminou o cálculo, não quem começou.

## 8. Próximo passo sugerido

Juntar os itens 1 a 4 da seção 5 por 3 a 4 semanas e voltar a este documento com os números. Lá pelo fim de janeiro a decisão sai com base em dado, não em impressão.
