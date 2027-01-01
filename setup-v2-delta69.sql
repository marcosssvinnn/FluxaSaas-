-- setup-v2-delta69.sql — Financeiro "Caixa v2" (fundação) — ADITIVO
--
-- (Renumerado de delta66 → delta69: delta66/67/68 já existiam no banco
--  — gsc_oauth_cliente_vault / evento_calculadora / eventos_caminhos.)
-- Registrado em supabase_migrations como "delta69_caixa_v2_fundacao".
--
-- Tudo atrás da flag caixa_v2 (ligada só na Fluxa); com a flag off nada muda.
--
-- 1) Liga a flag caixa_v2 só na Fluxa piscinas (1b2b5a31-…).
-- 2) vw_analise_financeiro_mensal_v2: receita = recebimentos pagos no mês
--    (dinheiro que ENTROU), e o RESULTADO desconta despesas + custos_servico
--    (pela data de cada item) + repasses (por pago_em/vencimento). Sem chave de
--    ligação entre as 3 fontes hoje (despesas, orcamentos.custos_servico,
--    orcamentos.repasses são lançamentos separados); a Etapa 2 traz o vínculo
--    lançamento↔custo e a regra de não contar em dobro.
-- 3) vw_analise_orcamentos_v2: "inadimplencia" = parcelas VENCIDAS e não pagas;
--    "a_receber" = em aberto ainda não vencidas. (Antes era faturado−recebido.)
--
-- As views antigas (sem _v2) ficam INTACTAS — o app só lê as _v2 com a flag on.
-- security_invoker=true: a RLS de recebimentos (gestor/master) vale pra quem lê.
--
-- Conferir depois:
--   select * from vw_analise_financeiro_mensal_v2 where empresa_id='1b2b5a31-6af9-4a9e-b888-e41091f958f7' order by mes desc;
--   select inadimplencia, a_receber, total_recebido from vw_analise_orcamentos_v2 where empresa_id='1b2b5a31-6af9-4a9e-b888-e41091f958f7';

-- 1) flag ----------------------------------------------------------------------
update empresas
   set config = jsonb_set(coalesce(config,'{}'::jsonb), '{flags,caixa_v2}', 'true'::jsonb, true)
 where id = '1b2b5a31-6af9-4a9e-b888-e41091f958f7';

-- 2) financeiro mensal ---------------------------------------------------------
create or replace view vw_analise_financeiro_mensal_v2
with (security_invoker = true) as
with rec as (
  select empresa_id, to_char(data_pagamento, 'YYYY-MM') as mes, sum(coalesce(valor, 0)) as receita
    from recebimentos where data_pagamento is not null
   group by empresa_id, to_char(data_pagamento, 'YYYY-MM')
), fat as (
  select empresa_id, to_char(coalesce(data_aprovacao, data_criacao), 'YYYY-MM') as mes, sum(coalesce(total, 0)) as faturado
    from orcamentos where status = any (array['aprovado','pago','concluido'])
   group by empresa_id, to_char(coalesce(data_aprovacao, data_criacao), 'YYYY-MM')
), desp as (
  select empresa_id, to_char(coalesce(data::timestamptz, data_criacao), 'YYYY-MM') as mes, sum(coalesce(valor, 0)) as despesas
    from despesas group by empresa_id, to_char(coalesce(data::timestamptz, data_criacao), 'YYYY-MM')
), cs as (
  select o.empresa_id,
         to_char(coalesce(nullif(c->>'data','')::date, o.data_aprovacao::date, o.data_criacao::date), 'YYYY-MM') as mes,
         sum(coalesce((c->>'valor')::numeric, 0)) as custos
    from orcamentos o, lateral jsonb_array_elements(coalesce(o.custos_servico, '[]'::jsonb)) c
   where o.status = any (array['aprovado','pago','concluido'])
   group by o.empresa_id, to_char(coalesce(nullif(c->>'data','')::date, o.data_aprovacao::date, o.data_criacao::date), 'YYYY-MM')
), rp as (
  select o.empresa_id,
         to_char(coalesce(nullif(r->>'pago_em','')::date, nullif(r->>'vencimento','')::date, o.data_aprovacao::date, o.data_criacao::date), 'YYYY-MM') as mes,
         sum(coalesce((r->>'valor')::numeric, 0)) as repasses
    from orcamentos o, lateral jsonb_array_elements(coalesce(o.repasses, '[]'::jsonb)) r
   where o.status = any (array['aprovado','pago','concluido'])
   group by o.empresa_id, to_char(coalesce(nullif(r->>'pago_em','')::date, nullif(r->>'vencimento','')::date, o.data_aprovacao::date, o.data_criacao::date), 'YYYY-MM')
), chaves as (
  select empresa_id, mes from rec union
  select empresa_id, mes from fat union
  select empresa_id, mes from desp union
  select empresa_id, mes from cs union
  select empresa_id, mes from rp
)
select k.empresa_id,
       k.mes,
       coalesce(rec.receita, 0)  as receita,
       coalesce(fat.faturado, 0) as faturado,
       coalesce(desp.despesas, 0) as despesas,
       coalesce(cs.custos, 0)     as custos_servico,
       coalesce(rp.repasses, 0)   as repasses,
       coalesce(rec.receita, 0) - coalesce(desp.despesas, 0) - coalesce(cs.custos, 0) - coalesce(rp.repasses, 0) as resultado
  from chaves k
  left join rec  on rec.empresa_id  = k.empresa_id and rec.mes  = k.mes
  left join fat  on fat.empresa_id  = k.empresa_id and fat.mes  = k.mes
  left join desp on desp.empresa_id = k.empresa_id and desp.mes = k.mes
  left join cs   on cs.empresa_id   = k.empresa_id and cs.mes   = k.mes
  left join rp   on rp.empresa_id   = k.empresa_id and rp.mes   = k.mes;

-- 3) orçamentos (inadimplência = vencido não pago; a_receber = não vencido) -----
create or replace view vw_analise_orcamentos_v2
with (security_invoker = true) as
with venc as (
  select empresa_id,
         sum(coalesce(valor,0)) filter (where data_pagamento is null and vencimento is not null and vencimento <  (now() at time zone 'America/Sao_Paulo')::date) as vencido,
         sum(coalesce(valor,0)) filter (where data_pagamento is null and (vencimento is null or vencimento >= (now() at time zone 'America/Sao_Paulo')::date)) as a_receber,
         sum(coalesce(valor,0)) filter (where data_pagamento is not null) as recebido
    from recebimentos group by empresa_id
)
select o.empresa_id,
       count(*) as total,
       count(*) filter (where status = 'aprovado') as aprovados,
       count(*) filter (where status = 'pendente') as pendentes,
       count(*) filter (where status = 'recusado') as recusados,
       case when count(*) filter (where status = any (array['aprovado','recusado'])) > 0
         then round(count(*) filter (where status = 'aprovado')::numeric / count(*) filter (where status = any (array['aprovado','recusado']))::numeric * 100, 1)
         else 0 end as taxa_aprovacao_pct,
       coalesce(round(avg(total) filter (where status = 'aprovado'), 2), 0) as ticket_medio,
       coalesce(sum(total) filter (where status = 'aprovado'), 0) as total_faturado,
       coalesce(v.recebido, 0)   as total_recebido,
       coalesce(v.vencido, 0)    as inadimplencia,
       coalesce(v.a_receber, 0)  as a_receber
  from orcamentos o
  left join venc v on v.empresa_id = o.empresa_id
 group by o.empresa_id, v.recebido, v.vencido, v.a_receber;
