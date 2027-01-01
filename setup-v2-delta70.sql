-- setup-v2-delta70.sql — Avisos de cobrança por push (Etapa 1) — ADITIVO
-- Registrado em supabase_migrations como "delta70_avisos_cobranca".
--
-- Rotina que manda push pro gestor lembrando de CONFIRMAR pagamento de parcelas
-- (tabela recebimentos). Só pra empresas com a flag caixa_v2. Reaproveita a
-- Edge Function enviar-push (segredo push_internal_secret no Vault) e o pg_cron,
-- mesmo padrão do resumo_manha.
--
-- Regras (pedido do Marcos):
--   • véspera às 18h, no dia às 9h e às 18h, atrasado 1x/dia às 9h.
--   • >3 no mesmo horário → um único push agrupado.
--   • nunca manda mensagem pro CLIENTE (só push interno pro gestor).
--   • tocar no push abre o app (url '/'), sem depender de tela não publicada.
--   • registra cada aviso (parcela, tipo, dia) pra não repetir nem pular.
--
-- Crons (UTC; São Paulo = UTC-3, sem horário de verão):
--   avisos_cobranca_manha  12:00 UTC = 09:00 SP  (dia9 + atrasado)
--   avisos_cobranca_tarde  21:00 UTC = 18:00 SP  (vespera + dia18)
-- O resumo_manha continua às 08:05 SP (11:05 UTC) — é o panorama do dia; estes
-- são os itens de cobrança pra AGIR. Conteúdo distinto (per-parcela/agrupado).
--
-- Prévia sem enviar:  select public.avisos_cobranca('1b2b5a31-6af9-4a9e-b888-e41091f958f7', false);
-- Teste pro aparelho: select public.avisos_cobranca_teste('1b2b5a31-6af9-4a9e-b888-e41091f958f7');

-- log anti-repetição -----------------------------------------------------------
create table if not exists avisos_cobranca_log (
  id bigint generated always as identity primary key,
  empresa_id uuid not null,
  recebimento_id text not null,
  tipo text not null,                 -- vespera | dia9 | dia18 | atrasado
  data_aviso date not null,
  created_at timestamptz default now(),
  unique (empresa_id, recebimento_id, tipo, data_aviso)
);
alter table avisos_cobranca_log enable row level security;
-- sem policy p/ authenticated: só o cron/service_role (SECURITY DEFINER) escreve/lê.

-- helper de envio --------------------------------------------------------------
create or replace function _avisos_push(p_empresa uuid, p_titulo text, p_corpo text, p_user uuid default null)
returns void language plpgsql security definer set search_path to 'public' as $fn$
declare v_secret text; v_body jsonb;
begin
  select decrypted_secret into v_secret from vault.decrypted_secrets where name = 'push_internal_secret';
  if v_secret is null then return; end if;
  v_body := jsonb_build_object('empresa_id', p_empresa, 'titulo', p_titulo, 'corpo', p_corpo, 'url', '/');
  if p_user is not null
    then v_body := v_body || jsonb_build_object('user_ids', jsonb_build_array(p_user));
    else v_body := v_body || jsonb_build_object('perfis_alvo', jsonb_build_array('gestor','master'));
  end if;
  perform net.http_post(
    url := 'https://auoklaiffalbdgazrbdu.supabase.co/functions/v1/enviar-push',
    body := v_body,
    headers := jsonb_build_object('Content-Type','application/json','x-push-secret', v_secret),
    timeout_milliseconds := 5000);
exception when others then null;
end $fn$;

-- rotina principal -------------------------------------------------------------
create or replace function avisos_cobranca(p_empresa uuid default null, p_enviar boolean default true)
returns jsonb language plpgsql security definer set search_path to 'public' as $fn$
declare
  e record;
  v_hoje date := (now() at time zone 'America/Sao_Paulo')::date;
  v_amanha date := ((now() at time zone 'America/Sao_Paulo')::date + 1);
  v_hora int := extract(hour from (now() at time zone 'America/Sao_Paulo'))::int;
  v_periodo text := case when v_hora < 12 then 'manha' else 'tarde' end;
  v_cand jsonb; v_n int; v_total numeric; v_titulo text; v_corpo text;
  it record; v_out jsonb := '[]'::jsonb;
begin
  for e in select id, nome, coalesce(config->>'caixa_inicio','2026-12') cxini
             from empresas
            where ativo is not false
              and coalesce((config->'flags'->>'caixa_v2')::boolean, false)
              and (p_empresa is null or id = p_empresa)
  loop
    with cand as (
      select r.id::text as rid, coalesce(r.valor,0)::numeric as valor,
             coalesce(r.parcela_n,0) as parcela_n, coalesce(r.parcelas_total,0) as parcelas_total,
             o.cliente,
             case
               when v_periodo='manha' and r.vencimento = v_hoje  then 'dia9'
               when v_periodo='manha' and r.vencimento < v_hoje  then 'atrasado'
               when v_periodo='tarde' and r.vencimento = v_amanha then 'vespera'
               when v_periodo='tarde' and r.vencimento = v_hoje  then 'dia18'
             end as tipo
        from recebimentos r
        left join orcamentos o on o.id = r.orcamento_id
       where r.empresa_id = e.id and r.data_pagamento is null and r.vencimento is not null
         and ( (v_periodo='manha' and r.vencimento <= v_hoje)
            or (v_periodo='tarde' and r.vencimento in (v_hoje, v_amanha)) )
         and ( case when r.orcamento_id is not null and o.id is not null
                    then to_char(coalesce(o.data_aprovacao, o.data_criacao) at time zone 'UTC','YYYY-MM') >= e.cxini
                    else to_char(coalesce(r.data_pagamento, r.vencimento),'YYYY-MM') >= e.cxini end )
    )
    select coalesce(jsonb_agg(to_jsonb(c)), '[]'::jsonb) into v_cand
      from cand c
     where c.tipo is not null
       and not exists (select 1 from avisos_cobranca_log l
                        where l.empresa_id = e.id and l.recebimento_id = c.rid
                          and l.tipo = c.tipo and l.data_aviso = v_hoje);

    v_n := jsonb_array_length(v_cand);
    if v_n = 0 then continue; end if;
    select coalesce(sum((x->>'valor')::numeric),0) into v_total from jsonb_array_elements(v_cand) x;

    if v_n > 3 then
      -- agrupado: um único push
      v_titulo := '💰 Pagamentos a confirmar';
      v_corpo := v_n || ' pagamentos · R$ ' || translate(to_char(v_total,'FM999G999G990D00'),',.','.,');
      v_out := v_out || jsonb_build_object('empresa', e.nome, 'agrupado', true, 'n', v_n, 'corpo', v_corpo);
      if p_enviar then perform _avisos_push(e.id, v_titulo, v_corpo); end if;
    else
      for it in select * from jsonb_to_recordset(v_cand)
                 as x(rid text, valor numeric, parcela_n int, parcelas_total int, cliente text, tipo text)
      loop
        v_titulo := case it.tipo
                      when 'atrasado' then '🔴 Pagamento atrasado'
                      when 'vespera'  then '⏰ Vence amanhã'
                      else '💰 Vence hoje' end;
        v_corpo := coalesce(it.cliente,'Recebimento')
                   || case when it.parcelas_total > 1 then ' · parcela '||it.parcela_n||'/'||it.parcelas_total else '' end
                   || ' · R$ ' || translate(to_char(it.valor,'FM999G999G990D00'),',.','.,');
        v_out := v_out || jsonb_build_object('empresa', e.nome, 'rid', it.rid, 'tipo', it.tipo, 'corpo', v_corpo);
        if p_enviar then perform _avisos_push(e.id, v_titulo, v_corpo); end if;
      end loop;
    end if;

    if p_enviar then
      insert into avisos_cobranca_log (empresa_id, recebimento_id, tipo, data_aviso)
      select e.id, (x->>'rid'), (x->>'tipo'), v_hoje from jsonb_array_elements(v_cand) x
      on conflict do nothing;
    end if;
  end loop;
  return v_out;
end $fn$;

-- teste pro aparelho do gestor -------------------------------------------------
create or replace function avisos_cobranca_teste(p_empresa uuid, p_user uuid default null)
returns text language plpgsql security definer set search_path to 'public' as $fn$
begin
  perform _avisos_push(p_empresa, '🔔 Teste Fluxa',
    'Se você recebeu isto, os avisos de cobrança estão ativos neste aparelho.', p_user);
  return 'push disparado (chega só em aparelho com notificações ativas)';
end $fn$;

-- só o cron/postgres chama ------------------------------------------------------
revoke all on function _avisos_push(uuid,text,text,uuid) from public, anon, authenticated;
revoke all on function avisos_cobranca(uuid,boolean) from public, anon, authenticated;
revoke all on function avisos_cobranca_teste(uuid,uuid) from public, anon, authenticated;

-- agenda (idempotente por nome) ------------------------------------------------
select cron.schedule('avisos_cobranca_manha', '0 12 * * *', $$select public.avisos_cobranca(null, true)$$);
select cron.schedule('avisos_cobranca_tarde', '0 21 * * *', $$select public.avisos_cobranca(null, true)$$);
