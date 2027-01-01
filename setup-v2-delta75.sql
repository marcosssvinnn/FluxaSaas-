-- delta75: colunas de controle do bot de gastos (Telegram -> caixa_entrada)
-- Aditivo. Aplicado via Management API (migração caixa_entrada_forma_sistema).
-- forma: cartao | pix | dinheiro | debito
-- sistema_destino: despesa | custo | pendente | null (pessoal/empresa nao gravado)
alter table caixa_entrada add column if not exists forma text;
alter table caixa_entrada add column if not exists sistema_destino text;
