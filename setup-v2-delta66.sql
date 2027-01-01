-- setup-v2-delta66.sql — Financeiro "Caixa v2" (etapa 1: fundação) — ADITIVO
--
-- Parte do pedido do Marcos de melhorar o financeiro. Tudo atrás da flag
-- caixa_v2 (ligada só na Fluxa); com a flag desligada nada muda.
--
-- 1) Liga a flag caixa_v2 só na Fluxa piscinas (1b2b5a31-…).
-- 2) Cria DUAS views novas (sufixo _v2) que medem a receita pela tabela
--    recebimentos (data_pagamento = dinheiro que ENTROU de verdade), em vez de
--    orcamentos.valor_recebido (que está zerado no modelo de parcelas). As views
--    antigas (vw_analise_financeiro_mensal / vw_analise_orcamentos) ficam
--    INTACTAS — o app só lê as _v2 quando a flag caixa_v2 está ligada, então
--    empresa sem a flag continua exatamente como hoje.
--
-- security_invoker=true: a RLS de recebimentos (restrita a gestor/master) vale
-- pra quem consulta — dado financeiro não vaza pra vendas/técnico nem pro anon.
--
-- Aplicar via Management API. Conferir depois:
--   select (config->'flags'->>'caixa_v2') from empresas where id='1b2b5a31-6af9-4a9e-b888-e41091f958f7';
--   select * from vw_analise_financeiro_mensal_v2 where empresa_id='1b2b5a31-6af9-4a9e-b888-e41091f958f7';

-- 1) flag ----------------------------------------------------------------------
update empresas
   set config = jsonb_set(coalesce(config,'{}'::jsonb), '{flags,caixa_v2}', 'true'::jsonb, true)
 where id = '1b2b5a31-6af9-4a9e-b888-e41091f958f7';

-- 2a) financeiro mensal (receita = recebimentos pagos no mês) -------------------
create or replace view vw_analise_financeiro_mensal_v2
with (security_invoker = true) as
with rec as (
  select empresa_id,
         to_char(data_pagamento, 'YYYY-MM') as mes,
         sum(coalesce(valor, 0)) as receita
    from recebimentos
   where data_pagamento is not null
   group by empresa_id, to_char(data_pagamento, 'YYYY-MM')
), fat as (
  select empresa_id,
         to_char(coalesce(data_aprovacao, data_criacao), 'YYYY-MM') as mes,
         sum(coalesce(total, 0)) as faturado
    from orcamentos
   where status = any (array['aprovado','pago','concluido'])
   group by empresa_id, to_char(coalesce(data_aprovacao, data_criacao), 'YYYY-MM')
), desp as (
  select empresa_id,
         to_char(coalesce(data::timestamptz, data_criacao), 'YYYY-MM') as mes,
         sum(coalesce(valor, 0)) as despesas
    from despesas
   group by empresa_id, to_char(coalesce(data::timestamptz, data_criacao), 'YYYY-MM')
), chaves as (
  select empresa_id, mes from rec
  union
  select empresa_id, mes from fat
  union
  select empresa_id, mes from desp
)
select k.empresa_id,
       k.mes,
       coalesce(rec.receita, 0)  as receita,
       coalesce(fat.faturado, 0) as faturado,
       coalesce(desp.despesas, 0) as despesas,
       coalesce(rec.receita, 0) - coalesce(desp.despesas, 0) as resultado
  from chaves k
  left join rec  on rec.empresa_id  = k.empresa_id and rec.mes  = k.mes
  left join fat  on fat.empresa_id  = k.empresa_id and fat.mes  = k.mes
  left join desp on desp.empresa_id = k.empresa_id and desp.mes = k.mes;

-- 2b) orçamentos (total_recebido/inadimplência via recebimentos) ---------------
create or replace view vw_analise_orcamentos_v2
with (security_invoker = true) as
select o.empresa_id,
       count(*) as total,
       count(*) filter (where status = 'aprovado') as aprovados,
       count(*) filter (where status = 'pendente') as pendentes,
       count(*) filter (where status = 'recusado') as recusados,
       case
         when count(*) filter (where status = any (array['aprovado','recusado'])) > 0
         then round(count(*) filter (where status = 'aprovado')::numeric
                    / count(*) filter (where status = any (array['aprovado','recusado']))::numeric * 100, 1)
         else 0
       end as taxa_aprovacao_pct,
       coalesce(round(avg(total) filter (where status = 'aprovado'), 2), 0) as ticket_medio,
       coalesce(sum(total) filter (where status = 'aprovado'), 0) as total_faturado,
       coalesce((select sum(r.valor) from recebimentos r
                  where r.empresa_id = o.empresa_id and r.data_pagamento is not null), 0) as total_recebido,
       coalesce(sum(total) filter (where status = 'aprovado'), 0)
         - coalesce((select sum(r.valor) from recebimentos r
                      where r.empresa_id = o.empresa_id and r.data_pagamento is not null), 0) as inadimplencia
  from orcamentos o
 group by o.empresa_id;
