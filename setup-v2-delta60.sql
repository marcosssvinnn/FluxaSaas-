-- setup-v2-delta60.sql — resumo_manha respeita o início do caixa (CFG.caixa_inicio)
-- Pendência da sessão de 04/12 (PROXIMOS-PASSOS-caixa-painel.md, item FALTA 2):
-- o resumo da manhã somava "a receber hoje", "atrasado" e "aprovados sem data de
-- pagamento" SEM respeitar o mês de início do caixa — então atrasados anteriores a
-- dezembro/2026 (que o Marcos decidiu que "não importam") continuavam aparecendo no
-- push matinal. Agora cada empresa lê config.caixa_inicio (padrão '2026-12') e só
-- conta recebimentos/aprovados a partir desse mês, usando a MESMA regra do app
-- (_cxRecConta/_cxOrcConta em app.js):
--   • recebimento com orçamento vinculado → conta se o orçamento foi aprovado
--     (data_aprovacao, senão data_criacao) em mês >= caixa_inicio;
--   • recebimento sem orçamento → conta pelo mês de data_pagamento||vencimento.
-- "Serviços hoje" (v_os) e "clientes pra retornar" (v_fu) NÃO são gating de caixa —
-- seguem inalterados (são operação do dia, não dinheiro do fluxo).
-- Timestamptz comparado em UTC (AT TIME ZONE 'UTC') pra bater com o slice(0,7) da
-- string ISO que o cliente usa. Resto do corpo idêntico ao delta55.

CREATE OR REPLACE FUNCTION public.resumo_manha(p_empresa uuid DEFAULT NULL::uuid, p_enviar boolean DEFAULT true)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
DECLARE
  e record; v_hoje date := (now() at time zone 'America/Sao_Paulo')::date;
  v_fu int; v_rec_hoje numeric; v_rec_hoje_n int; v_atras numeric; v_atras_n int; v_os int; v_sem int;
  v_partes text[]; v_corpo text; v_secret text; v_out jsonb := '[]'::jsonb;
BEGIN
  FOR e IN SELECT id, nome, coalesce(config->>'caixa_inicio','2026-12') AS cxini FROM empresas
           WHERE ativo IS NOT FALSE
             AND coalesce((config->'flags'->>'resumo_manha')::boolean, false)
             AND (p_empresa IS NULL OR id = p_empresa)
  LOOP
    SELECT count(*) INTO v_fu FROM orcamentos
      WHERE empresa_id = e.id AND status IN ('pendente','aprovado') AND proximo_contato IS NOT NULL AND proximo_contato <= v_hoje;
    SELECT coalesce(sum(valor),0), count(*) INTO v_rec_hoje, v_rec_hoje_n FROM recebimentos r
      WHERE r.empresa_id = e.id AND r.data_pagamento IS NULL AND r.vencimento = v_hoje
        AND (CASE WHEN r.orcamento_id IS NOT NULL AND EXISTS(SELECT 1 FROM orcamentos o WHERE o.id = r.orcamento_id)
                  THEN EXISTS(SELECT 1 FROM orcamentos o WHERE o.id = r.orcamento_id
                              AND to_char(coalesce(o.data_aprovacao, o.data_criacao) AT TIME ZONE 'UTC','YYYY-MM') >= e.cxini)
                  ELSE to_char(coalesce(r.data_pagamento, r.vencimento),'YYYY-MM') >= e.cxini END);
    SELECT coalesce(sum(valor),0), count(*) INTO v_atras, v_atras_n FROM recebimentos r
      WHERE r.empresa_id = e.id AND r.data_pagamento IS NULL AND r.vencimento < v_hoje
        AND (CASE WHEN r.orcamento_id IS NOT NULL AND EXISTS(SELECT 1 FROM orcamentos o WHERE o.id = r.orcamento_id)
                  THEN EXISTS(SELECT 1 FROM orcamentos o WHERE o.id = r.orcamento_id
                              AND to_char(coalesce(o.data_aprovacao, o.data_criacao) AT TIME ZONE 'UTC','YYYY-MM') >= e.cxini)
                  ELSE to_char(coalesce(r.data_pagamento, r.vencimento),'YYYY-MM') >= e.cxini END);
    SELECT count(*) INTO v_os FROM ordens_servico
      WHERE empresa_id = e.id AND status IN ('agendado','em_andamento') AND data_servico = v_hoje::text;
    SELECT count(*) INTO v_sem FROM orcamentos o
      WHERE o.empresa_id = e.id AND o.status = 'aprovado' AND coalesce(o.total,0) > 0
        AND coalesce(o.valor_recebido,0) < o.total
        AND to_char(coalesce(o.data_aprovacao, o.data_criacao) AT TIME ZONE 'UTC','YYYY-MM') >= e.cxini
        AND NOT EXISTS (SELECT 1 FROM recebimentos r WHERE r.orcamento_id = o.id);

    v_partes := ARRAY[]::text[];
    IF v_os > 0 THEN v_partes := v_partes || (v_os || ' serviço' || CASE WHEN v_os>1 THEN 's' ELSE '' END || ' hoje'); END IF;
    IF v_rec_hoje_n > 0 THEN v_partes := v_partes || ('R$ ' || translate(to_char(v_rec_hoje,'FM999G999G990D00'),',.','.,') || ' a receber hoje'); END IF;
    IF v_atras_n > 0 THEN v_partes := v_partes || ('R$ ' || translate(to_char(v_atras,'FM999G999G990D00'),',.','.,') || ' atrasado'); END IF;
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
