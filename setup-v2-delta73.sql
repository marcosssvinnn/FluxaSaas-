-- setup-v2-delta73.sql — Entrada de compras pelo Telegram (SEPARADO do app)
-- Registrado em supabase_migrations como "caixa_entrada_telegram". ADITIVO.
--
-- Tabela que recebe, via a Edge Function telegram-entrada, cada mensagem do grupo
-- "Gastos diários" do bot @contas_sorriso_bot. GUARDA GASTOS PESSOAIS — por isso a
-- RLS fica ligada SEM nenhuma policy: anon e authenticated (o app) não leem nem
-- escrevem nada aqui. Só a service_role (a Edge Function) acessa. NÃO expor no app.
--
-- Fluxo: Telegram → webhook → Edge Function telegram-entrada (verify_jwt off, valida
-- o header X-Telegram-Bot-Api-Secret-Token e o TELEGRAM_CHAT_ID) → grava aqui.
-- Um processador futuro lê as linhas com processado_em IS NULL e vira lançamento.

create table if not exists caixa_entrada (
  id bigint generated always as identity primary key,
  update_id bigint unique,          -- id do update do Telegram (dedup de reentrega)
  chat_id bigint,
  message_id bigint,
  media_group_id text,              -- álbum: várias fotos com o mesmo id (legenda vem em uma só)
  autor text,
  texto text,                       -- mensagem ou legenda
  arquivo_base64 text,              -- foto (até 1280px) ou pdf (até 1MB)
  arquivo_tipo text,                -- 'photo' | 'pdf' | 'documento'
  enviado_em timestamptz,
  editado_em timestamptz,
  processado_em timestamptz,        -- quando um processador transformar em lançamento
  resultado text,
  criado_em timestamptz default now()
);
create index if not exists idx_caixa_entrada_chat_msg on caixa_entrada(chat_id, message_id);
create index if not exists idx_caixa_entrada_grupo on caixa_entrada(media_group_id) where media_group_id is not null;

alter table caixa_entrada enable row level security;
revoke all on table caixa_entrada from anon, authenticated;
-- sem policy: ninguém além da service_role acessa.

-- Edge Function: supabase/functions/telegram-entrada/index.ts (deploy via Management API).
-- Segredos (no painel do Supabase, NUNCA em código/commit/log):
--   TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET, TELEGRAM_CHAT_ID
