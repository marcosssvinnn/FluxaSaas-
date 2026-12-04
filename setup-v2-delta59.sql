-- delta59 (04/12/2026) — APLICADO. Orçamento: prazo de execução, valor fechado na aprovação e repasse a terceiros.
alter table orcamentos add column if not exists prazo_dias integer;          -- dias a partir de data_servico (previsão de início)
alter table orcamentos add column if not exists valor_enviado numeric;        -- total enviado antes do ajuste na aprovação
alter table orcamentos add column if not exists negociado_em timestamptz;
alter table orcamentos add column if not exists negociado_por text;
alter table orcamentos add column if not exists motivo_ajuste text;
alter table orcamentos add column if not exists repasses jsonb default '[]'::jsonb; -- [{id,para,desc,valor,vencimento,pago_em,criado_em,criado_por,pago_por,pago_registrado_em}]
