-- delta74_caixa_entrada_inteligencia
-- Bot de gastos do Telegram vira assistente: além de capturar a mensagem, o bot
-- categoriza o gasto (IA lê texto + foto do cupom) e pergunta só o que faltar
-- (cartão / à vista ou parcelado / pessoal ou empresa / insumo ou revenda / orçamento).
-- Tudo SEPARADO do app (RLS sem policy: anon/authenticated não acessam).

-- Campos estruturados do gasto + estado da conversa
alter table caixa_entrada add column if not exists empresa_id uuid default '1b2b5a31-6af9-4a9e-b888-e41091f958f7';
alter table caixa_entrada add column if not exists status text default 'novo';          -- novo | perguntando | completo | anexo
alter table caixa_entrada add column if not exists valor numeric;
alter table caixa_entrada add column if not exists descricao text;
alter table caixa_entrada add column if not exists cartao text;
alter table caixa_entrada add column if not exists parcelas int;                          -- 1 = à vista
alter table caixa_entrada add column if not exists tipo text;                             -- pessoal | empresa
alter table caixa_entrada add column if not exists subtipo text;                          -- insumo | revenda
alter table caixa_entrada add column if not exists orcamento_id uuid;
alter table caixa_entrada add column if not exists sem_orcamento boolean default false;
alter table caixa_entrada add column if not exists pergunta_campo text;                   -- campo aguardando resposta
alter table caixa_entrada add column if not exists bot_msg_id bigint;                     -- msg da pergunta do bot
alter table caixa_entrada add column if not exists ia_json jsonb;                         -- o que a IA extraiu (debug)

create index if not exists idx_caixa_entrada_perguntando on caixa_entrada(status) where status='perguntando';

-- Config própria do bot (cartões etc) — totalmente separada do app, só service_role
create table if not exists caixa_config (
  empresa_id uuid not null,
  chave text not null,
  valor jsonb,
  atualizado_em timestamptz default now(),
  primary key (empresa_id, chave)
);
alter table caixa_config enable row level security;
revoke all on table caixa_config from anon, authenticated;

-- Cartões da Fluxa: seed feito direto no banco (via Management API), NÃO versionado aqui —
-- os nomes dos cartões são dados pessoais e o repositório é público. Formato esperado:
-- insert into caixa_config (empresa_id, chave, valor) values
--   ('<empresa_id>', 'cartoes', '["Cartão A","Cartão B"]'::jsonb)
--   on conflict (empresa_id, chave) do update set valor=excluded.valor, atualizado_em=now();
-- O bot também aprende cartões novos sozinho (aprenderCartao) conforme o uso.
