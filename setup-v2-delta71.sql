-- setup-v2-delta71.sql — Etapa 2: lançar COMPRA (cartão, parcelas, orçamento, quem pagou)
-- Registrado em supabase_migrations como "delta71_compra_lancamento". ADITIVO.
--
-- Decisão de modelo: NÃO criar tabela nova. Uma COMPRA é lançada como linhas na
-- tabela `despesas` que já existe e que o Caixa/DRE já leem por `data`. Uma compra
-- parcelada em N vezes = N linhas de despesa, uma por parcela, cada uma com a `data`
-- no mês em que a fatura/boleto cai (igual ao modelo de `recebimentos`). Assim o
-- Caixa ("saiu" x "vai sair") e o DRE já contam cada parcela no mês certo, sem código
-- novo de agregação.
--
-- Campos novos em despesas:
--   forma            text   -- cartao | pix | dinheiro | boleto | transferencia
--   cartao           text   -- nome do cartão (quando forma='cartao'), ex: "Nubank PJ"
--   orcamento_id     uuid   -- vínculo OPCIONAL com o serviço que gerou a compra
--   compra_id        text   -- agrupa as N parcelas de UMA compra (chave de dedup)
--   parcela_n        int    -- 1..parcelas_total
--   parcelas_total   int
--   vencimento       text   -- 'YYYY-MM-DD' da parcela (= data, p/ cartão/boleto)
--   pago_por         text   -- 'empresa' ou o nome de quem adiantou o dinheiro
--   pago_por_user_id uuid   -- opcional, quando quem adiantou é um membro conhecido
--
-- Anti-duplicata:
--   1) HARD: índice único (empresa_id, compra_id, parcela_n) — o mesmo compra_id
--      nunca gera duas vezes a mesma parcela (protege reenvio/sync concorrente).
--   2) SOFT (no app): antes de salvar, avisa se já existe uma compra com mesmo
--      valor+data+cartão+descrição lançada há pouco (compra_id é novo a cada save,
--      então o índice não pega re-submit do formulário — quem pega é o aviso).
--
-- ⚠️ Evitar contar DUAS VEZES (Correção 2 da Etapa 1): se a compra é vinculada a um
--    orçamento, ela NÃO deve também estar no `custos_servico` (estimativa) daquele
--    orçamento — senão a view soma as duas. Regra: a compra lançada aqui é o gasto
--    REAL; o custo_servico do orçamento é a ESTIMATIVA. O app orienta isso ao vincular.

alter table despesas add column if not exists forma text;
alter table despesas add column if not exists cartao text;
alter table despesas add column if not exists orcamento_id uuid;
alter table despesas add column if not exists compra_id text;
alter table despesas add column if not exists parcela_n int;
alter table despesas add column if not exists parcelas_total int;
alter table despesas add column if not exists vencimento text;
alter table despesas add column if not exists pago_por text;
alter table despesas add column if not exists pago_por_user_id uuid;

create unique index if not exists idx_despesas_compra_parcela
  on despesas(empresa_id, compra_id, parcela_n)
  where compra_id is not null;

-- índice p/ buscar parcelas de um orçamento (vínculo opcional)
create index if not exists idx_despesas_orcamento on despesas(orcamento_id) where orcamento_id is not null;

-- ───────────────────────────────────────────────────────────────────────────
-- EXEMPLO DE INSERT (compra de R$ 900 no cartão Nubank PJ em 3x, material do
-- orçamento #24, adiantado pela empresa; 1ª parcela vence 10/02/2027):
-- (no app isso é feito por dbInsert, uma chamada por parcela; abaixo o SQL cru
--  equivalente, só como referência — NÃO rode duas vezes: o índice único barra.)
--
--   insert into despesas (id, empresa_id, loja_id, natureza, tipo, descricao,
--      forma, cartao, orcamento_id, compra_id, parcela_n, parcelas_total,
--      valor, data, vencimento, pago_por, status)
--   values
--    ('desp_x1','1b2b5a31-6af9-4a9e-b888-e41091f958f7','fluxa','campo','Material',
--       'Motobomba 1cv (orç #24)','cartao','Nubank PJ','<uuid-orc-24>','compra_x',
--       1,3, 300,'2027-02-10','2027-02-10','empresa','pendente'),
--    ('desp_x2',... ,'compra_x',2,3, 300,'2027-03-10','2027-03-10',...),
--    ('desp_x3',... ,'compra_x',3,3, 300,'2027-04-10','2027-04-10',...);
-- ───────────────────────────────────────────────────────────────────────────
