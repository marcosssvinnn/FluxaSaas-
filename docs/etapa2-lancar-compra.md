# Etapa 2 — Lançar compra (cartão, parcelas, orçamento, quem pagou)

Atrás da flag `caixa_v2` (ligada só na Fluxa). Flag off = nada muda.

## Por que NÃO criei tabela nova
Uma compra é lançada na tabela **`despesas`** que já existe e que o **Caixa** e o
**DRE** já leem por `data`. Uma compra parcelada em N vezes vira **N linhas** de
despesa — uma por parcela — cada uma com a `data` no mês em que a fatura/boleto
cai (igual ao modelo de `recebimentos`). Assim o mês certo já aparece no Caixa
("já saiu" x "vai sair") sem código novo de soma.

## Campos novos em `despesas` (migração `delta71`, aditiva)

| Campo | Tipo | Pra que serve |
|---|---|---|
| `forma` | text | `cartao` · `pix` · `dinheiro` · `boleto` · `transferencia` |
| `cartao` | text | nome do cartão (quando `forma='cartao'`), ex.: "Nubank PJ" |
| `orcamento_id` | uuid | vínculo **opcional** com o serviço que gerou a compra |
| `compra_id` | text | agrupa as N parcelas de UMA compra (chave de dedup) |
| `parcela_n` | int | 1..`parcelas_total` |
| `parcelas_total` | int | nº de parcelas |
| `vencimento` | text | `YYYY-MM-DD` da parcela (= `data`, no cartão/boleto) |
| `pago_por` | text | `empresa` ou o nome de quem adiantou o dinheiro |
| `pago_por_user_id` | uuid | opcional — quando quem adiantou é um membro conhecido |

Os campos que já existiam e continuam valendo: `valor`, `data` (o mês que entra no
Caixa), `natureza` (`empresa` = custo da empresa; `campo` = material de serviço),
`tipo`, `descricao`, `loja_id`, `status`, `competencia`.

## Como o app lança (aba Caixa → **🧾 Lançar compra**)
Você informa: o quê, valor total, forma, cartão, parcelas, data da compra, 1º
vencimento, quem pagou e (opcional) de qual serviço é o material. O app:
- gera **um `compra_id`** pra compra inteira;
- cria **uma linha por parcela**, com `valor = total ÷ parcelas` (a última ajusta o
  centavo), `data`/`vencimento` = 1º vencimento + i meses (mesmo dia do mês, com
  ajuste pro último dia quando não existe, ex.: 31 → 28/fev);
- à vista (pix/dinheiro, 1x): uma linha só, `data` = data da compra.

## Exemplo de INSERT (R$ 900 no cartão em 3x, material do orçamento #24)
No app é `dbInsert` uma vez por parcela. SQL cru equivalente (só referência):
```sql
insert into despesas (id, empresa_id, loja_id, natureza, tipo, descricao,
   forma, cartao, orcamento_id, compra_id, parcela_n, parcelas_total,
   valor, data, vencimento, pago_por, status)
values
 ('desp_a1','<empresa>','fluxa','campo','Material','Motobomba 1cv (orç #24)',
    'cartao','Nubank PJ','<uuid-orc-24>','compra_abc', 1,3, 300,'2027-02-10','2027-02-10','empresa','pendente'),
 ('desp_a2','<empresa>','fluxa','campo','Material','Motobomba 1cv (orç #24)',
    'cartao','Nubank PJ','<uuid-orc-24>','compra_abc', 2,3, 300,'2027-03-10','2027-03-10','empresa','pendente'),
 ('desp_a3','<empresa>','fluxa','campo','Material','Motobomba 1cv (orç #24)',
    'cartao','Nubank PJ','<uuid-orc-24>','compra_abc', 3,3, 300,'2027-04-10','2027-04-10','empresa','pendente');
```

## Como evitar lançamento repetido
1. **Trava dura (banco):** índice único `(empresa_id, compra_id, parcela_n)`. O
   mesmo `compra_id` nunca cria a mesma parcela duas vezes — protege reenvio e
   sincronização concorrente (o mesmo problema que já derrubava OS/orçamento).
2. **Aviso (app):** como o `compra_id` é novo a cada vez que você abre o formulário,
   se você **lançar o mesmo formulário duas vezes** o índice não pega. Por isso, antes
   de salvar, o app compara com o que já foi lançado (mesma descrição + mesmo cartão +
   mesmo valor total) e, se parecer repetida, pergunta **"Parece repetida — lançar
   mesmo assim?"**.

## ⚠️ Não contar duas vezes (liga com a Correção 2 da Etapa 1)
Se a compra é **vinculada a um orçamento**, ela NÃO deve também estar no
`custos_servico` (estimativa) daquele orçamento — senão a view
`vw_analise_financeiro_mensal_v2` soma as duas. Regra: **a compra lançada aqui é o
gasto REAL; o custo_servico do orçamento é a ESTIMATIVA.** Hoje a view soma as duas
fontes (despesas + custos_servico). A reconciliação automática (excluir da view o
custo_servico que já tem uma compra real vinculada) é o próximo passo fino, ainda
**não** implementado — registrado como limitação conhecida.
