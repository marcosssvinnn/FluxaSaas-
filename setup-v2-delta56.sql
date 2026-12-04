-- setup-v2-delta56.sql — Google Agenda automático por assinatura de URL (aplicado 04/12/2026)
ALTER TABLE empresas ADD COLUMN IF NOT EXISTS agenda_token uuid;
-- agenda_link(p_empresa, p_renovar): só gestor/master (meu_perfil); cria ou renova o token.
-- A edge function agenda-ics (verify_jwt off, valida o token) devolve as OS em .ics.
-- Corpo completo da função: ver migration delta56_agenda_ics no Supabase.
