# Próximos passos — Caixa, Painel, Parceiros e Responsável (pedido do Marcos, 04/12/2026 22:28)

Escrito pelo Claude pra que outra IA consiga continuar se esta sessão parar. Branch: `dev`
(repo `marcosssvinnn/FluxaSaas-`). Publicação: PR `dev` → `main` (o Marcos faz o merge ou
autoriza). Sempre subir `CACHE` em `sw.js` (hoje `fluxa-v123`). Banco: Supabase
`auoklaiffalbdgazrbdu`, empresa Fluxa `1b2b5a31-6af9-4a9e-b888-e41091f958f7`.

## O que o Marcos pediu (com as palavras dele resumidas)
1. **Fluxo de caixa começa em dezembro/2026.** "O que ficou para trás não importa. O que
   começou a entrar esse mês, que eu coloquei como aprovado, tem que estar correto."
   Ele quer saber, pro mês atual e o próximo: **quanto entrou, quanto vai entrar, quanto
   saiu e quanto vai sair**.
2. **Separar entradas × saídas.** Saída = custo de equipamento/peças que ele lança no
   orçamento aprovado (menu ⋯ → "Custos e mão de obra", campo `orcamentos.custos_servico`,
   cada item `{id,tipo,desc,valor,data}`; `tipo` = peca/material/…) + repasses a
   terceiros (`orcamentos.repasses`) + despesas (`despesas`).
3. **Painel** deve ter também: fluxo de caixa (entra/sai deste mês e do próximo) e
   **Parceiros** (indicações e bonificação a pagar). Hoje isso só está na Gestão.
4. **Orçamento:** ao fazer o orçamento dá pra escolher o parceiro que indicou (já existe:
   origem "Parceiro/Indicação" → `orc-parceiro`). Ele quer também escolher/informar o
   **síndico/responsável do condomínio** no próprio formulário de orçamento (hoje só
   existe no cadastro do cliente: `clientes.responsavel_nome/cargo/tel`).

## Estado real dos dados (consultado em 04/12 22:30)
Aprovados a partir de dezembro: #7 Ed. San Diego (2.545, custos 654,06), #10 Izabel
(2.000; **parcelas somam 2.140** — as parcelas foram criadas antes do desconto de 140;
avisar o Marcos), #11 Beach house (970, custo 321,65), #12 Junior (1.890, pago 04/12,
custos 615,55), #13 Cond. Beach House (300). Aprovados antes de dezembro (#1–#5) ficam
fora do caixa.

## Como fazer
- [ ] `CFG.caixa_inicio` (texto `AAAA-MM`, padrão `'2026-12'`), editável na aba Fluxo de
      caixa ("Contando a partir de: [mês]"), salvo com `_persistirConfigEmpresa`.
- [ ] Helper `_cxConta(o)` = orçamento aprovado com `data_aprovacao >= caixa_inicio`.
      Recebimentos (`todosReceb`) e repasses/custos só entram se o orçamento passa nele;
      despesas só pela data >= início. Aplicar em `_cxResumo`, `_cxSemCobranca`,
      `renderPainelCaixa`, alerta de atrasado, `resumo_manha` (SQL, opcional).
- [ ] Em `_cxResumo(ym)` somar **saídas**: custos (`custos_servico[].data` no mês),
      repasses (pagos no mês / a pagar com vencimento no mês), despesas do mês.
      Devolver `tSaiu`, `tVaiSair`, `saldo = entrou+vai − saiu − vaiSair`.
- [ ] Aba Fluxo de caixa: blocos "Entradas" e "Saídas" lado a lado + "Sobra prevista",
      lista de saídas do mês (custo por orçamento), e o mês seguinte com as mesmas contas.
- [ ] Custos: no modal de custos deixar escolher a **data** do gasto (hoje grava sempre
      a data de hoje) — se comprou no boleto pra pagar mês que vem, cai no mês certo.
- [ ] Painel: cartão "Caixa" com Este mês / Próximo mês (entra · sai · sobra) e
      cartão "Parceiros" (indicações aprovadas no mês, bonificação a pagar, botão pra
      Gestão → Parceiros). Funções da Gestão de parceiros: `grep -n "_gestaoRenderParceiros\|_parcResumo" app.js`.
- [ ] Formulário de orçamento: bloco "Responsável no condomínio (opcional)" com nome,
      cargo (datalist Síndico/Zelador/Administradora) e telefone; preenche do cadastro do
      cliente ao escolher o cliente; ao salvar o orçamento grava no cliente pelo caminho
      seguro de edição de cliente (`_cliEnviarEdicao`/fila `fluxa_cli_edit_pend`).
      Mostrar só quando o cliente for condomínio OU sempre recolhido ("+ responsável").
- [ ] Testar com Playwright (`/tmp/pwt/tour.py`, sem banco) em 390 e 1366 px, `node --check app.js`,
      atualizar CLAUDE.md, subir sw, PR.

## Situação desta lista (04/12 23h, commit desta data, sw v124)
FEITO: caixa a partir de `CFG.caixa_inicio` (padrão 2026-12, campo "Contando a partir de" na aba Fluxo de caixa,
`_cxInicio/_cxOrcConta/_cxRecConta/cxSetInicio`); `_cxResumo` com saídas (custos pela data de cada item,
repasses, despesas) → `tSaiu/tVaiSair/sobra`; aba Fluxo de caixa com Entradas × Saídas, sobra prevista,
mês seguinte e lista "Saídas do mês"; Painel com cartão "Caixa" (este mês e próximo: entra/sai/sobra) +
próximos recebimentos, e cartão "Parceiros" (`renderPainelParceiros`); formulário de orçamento com
"Responsável no condomínio" (`_orcRespSync/_orcRespSalvarNoCliente`, grava no cadastro do cliente).
FALTA: (3) #10 Izabel: parcelas somam R$ 2.140 e o total é R$ 2.000 — perguntar ao Marcos se ajusta a 2ª parcela pra R$ 930.

## Situação (05/12, sw v125) — itens (1) e (2) FEITOS
FEITO (1) — modal de custos deixa escolher a DATA do gasto: campo de data na linha de
adicionar (padrão = hoje, lido em `custoAdd`) + data editável inline por item lançado
(`custoSetData`). Assim boleto comprado pra pagar mês que vem cai no mês certo das saídas
do caixa (`_cxCustos`/`_cxResumo` já bucketizam por `custos_servico[].data`). CSS: grid da
`.custos-add` ganhou a coluna de data (desktop) e empilha no mobile; `.custo-data-edit`
pros itens. Verificado no navegador em 375 e 1366 px.
FEITO (2) — `resumo_manha` (SQL) respeita `config.caixa_inicio` (padrão 2026-12):
`setup-v2-delta60.sql` (APLICADO no banco via Management API). "A receber hoje",
"atrasado" e "aprovados sem data de pagamento" agora só contam a partir do início do
caixa, com a mesma regra do app (`_cxRecConta`/`_cxOrcConta`). Verificado ao vivo na
Fluxa: atrasado caiu de R$ 5.744 (somava dívida pré-dez) → R$ 970 (só dez+).
PENDENTE ainda: (3) decisão do Marcos sobre a 2ª parcela da Izabel (abaixo).
Dados conferidos 05/12: #10 Izabel total R$ 2.000; 2 parcelas de R$ 1.070 (venc 07/12 e
06/01), ambas em aberto. Ajustar a 2ª pra R$ 930 fecha os R$ 2.000. **Não alterado — é
dinheiro de cliente real, espera o ok do Marcos.**
