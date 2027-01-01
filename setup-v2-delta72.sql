-- setup-v2-delta72.sql — de-duplicar resumo_manha x avisos_cobranca
-- Registrado como "delta72_resumo_manha_sem_dinheiro".
--
-- Pedido do Marcos: "Não duplicar com o resumo_manha das 08:05". A rotina nova
-- avisos_cobranca (delta70) manda, às 09:00, os lembretes de dinheiro por parcela
-- ("a receber hoje" e "atrasado"). O resumo_manha das 08:05 repetia essas duas
-- linhas no panorama do dia. Aqui removemos SÓ essas duas linhas do resumo_manha
-- (e as contas que as alimentavam). O resumo_manha continua mandando o resto, que
-- avisos_cobranca NÃO cobre: serviços de hoje, clientes pra retornar (follow-up) e
-- aprovados sem data de pagamento.
--
-- Mudança: recria resumo_manha sem v_rec_hoje/v_atras. Tudo o mais idêntico.

create or replace function public.resumo_manha(p_empresa uuid default null::uuid, p_enviar boolean default true)
returns jsonb language plpgsql security definer set search_path to 'public'
as $function$
DECLARE
  e record; v_hoje date := (now() at time zone 'America/Sao_Paulo')::date;
  v_fu int; v_os int; v_sem int;
  v_partes text[]; v_corpo text; v_secret text; v_out jsonb := '[]'::jsonb;
BEGIN
  FOR e IN SELECT id, nome, coalesce(config->>'caixa_inicio','2026-12') AS cxini FROM empresas
           WHERE ativo IS NOT FALSE
             AND coalesce((config->'flags'->>'resumo_manha')::boolean, false)
             AND (p_empresa IS NULL OR id = p_empresa)
  LOOP
    SELECT count(*) INTO v_fu FROM orcamentos
      WHERE empresa_id = e.id AND status IN ('pendente','aprovado') AND proximo_contato IS NOT NULL AND proximo_contato <= v_hoje;
    SELECT count(*) INTO v_os FROM ordens_servico
      WHERE empresa_id = e.id AND status IN ('agendado','em_andamento') AND data_servico = v_hoje::text;
    SELECT count(*) INTO v_sem FROM orcamentos o
      WHERE o.empresa_id = e.id AND o.status = 'aprovado' AND coalesce(o.total,0) > 0
        AND coalesce(o.valor_recebido,0) < o.total
        AND to_char(coalesce(o.data_aprovacao, o.data_criacao) AT TIME ZONE 'UTC','YYYY-MM') >= e.cxini
        AND NOT EXISTS (SELECT 1 FROM recebimentos r WHERE r.orcamento_id = o.id);

    v_partes := ARRAY[]::text[];
    IF v_os > 0 THEN v_partes := v_partes || (v_os || ' serviço' || CASE WHEN v_os>1 THEN 's' ELSE '' END || ' hoje'); END IF;
    IF v_fu > 0 THEN v_partes := v_partes || (v_fu || ' cliente' || CASE WHEN v_fu>1 THEN 's' ELSE '' END || ' pra retornar'); END IF;
    IF v_sem > 0 THEN v_partes := v_partes || (v_sem || ' aprovado' || CASE WHEN v_sem>1 THEN 's' ELSE '' END || ' sem data de pagamento'); END IF;

    IF array_length(v_partes,1) IS NULL THEN CONTINUE; END IF;
    v_corpo := array_to_string(v_partes, ' · ');
    v_out := v_out || jsonb_build_object('empresa', e.nome, 'corpo', v_corpo);

    IF p_enviar THEN
      BEGIN
        SELECT decrypted_secret INTO v_secret FROM vault.decrypted_secrets WHERE name = 'push_internal_secret';
        IF v_secret IS NOT NULL THEN
          PERFORM net.http_post(
            url := 'https://auoklaiffalbdgazrbdu.supabase.co/functions/v1/enviar-push',
            body := jsonb_build_object('empresa_id', e.id, 'titulo', '☀️ Seu dia', 'corpo', v_corpo,
                                       'url', '/#painel', 'perfis_alvo', jsonb_build_array('gestor','master')),
            headers := jsonb_build_object('Content-Type','application/json','x-push-secret', v_secret),
            timeout_milliseconds := 5000);
        END IF;
      EXCEPTION WHEN OTHERS THEN NULL;
      END;
    END IF;
  END LOOP;
  RETURN v_out;
END $function$;
