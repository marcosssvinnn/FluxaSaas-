-- delta76: lista de itens do cupom lida pela IA (bot de gastos Telegram)
-- Aditivo. Aplicado via Management API (migração caixa_entrada_itens).
-- itens: jsonb array de {desc, valor} extraído da foto do cupom/nota pela IA.
alter table caixa_entrada add column if not exists itens jsonb;
