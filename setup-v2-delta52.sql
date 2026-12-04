-- setup-v2-delta52.sql — custos reais do serviço lançados depois de aprovado (peças/material comprados, deslocamento, ajudante...). Lista [{id,tipo,desc,valor,data}]. Fica fora do portal (allowlist).
ALTER TABLE orcamentos ADD COLUMN IF NOT EXISTS custos_servico jsonb DEFAULT '[]'::jsonb;
