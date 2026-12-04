-- setup-v2-delta54.sql — portal_dados:
-- 1) 🔴 empresa.config virou allowlist (antes ia o jsonb inteiro pro navegador de
--    qualquer um com link de portal: pin, emailjs, precificacao, tecnicos,
--    locais_vistoria com dados de outros clientes, flags).
-- 2) cada orçamento traz suas parcelas (vencimento, valor, pago) pro cliente
--    ver e pagar por Pix.
CREATE OR REPLACE FUNCTION public.portal_dados(p_token uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
DECLARE v_cli clientes%ROWTYPE; v_out jsonb;
BEGIN
  SELECT * INTO v_cli FROM clientes
    WHERE portal_token = p_token AND portal_ativo = true
    LIMIT 1;
  IF v_cli.id IS NULL THEN RETURN NULL; END IF;
  SELECT jsonb_build_object(
    'cliente', jsonb_build_object(
      'id', v_cli.id, 'nome', v_cli.nome, 'telefone', v_cli.telefone,
      'endereco', v_cli.endereco, 'cnpj', v_cli.cnpj),
    -- Só o que o cliente vê. Antes ia o config INTEIRO (pin, emailjs,
    -- precificação, técnicos, locais_vistoria com dados de outros clientes).
    'empresa', (SELECT jsonb_build_object('nome', e.nome, 'config', jsonb_strip_nulls(jsonb_build_object(
                    'nome', e.config->'nome', 'appName', e.config->'appName', 'sub', e.config->'sub',
                    'tagline', e.config->'tagline', 'logoB64', e.config->'logoB64',
                    'cor', e.config->'cor', 'cor2', e.config->'cor2', 'tel', e.config->'tel',
                    'cidades', e.config->'cidades', 'whatsapp', e.config->'whatsapp',
                    'pix_chave', e.config->'pix_chave', 'pix_nome', e.config->'pix_nome',
                    'pix_cidade', e.config->'pix_cidade', 'avaliacao_google', e.config->'avaliacao_google')))
                  FROM empresas e WHERE e.id = v_cli.empresa_id),
    'orcamentos', COALESCE((SELECT jsonb_agg(jsonb_build_object(
                    'id', o.id, 'numero', o.numero, 'cliente', o.cliente,
                    'cnpj', o.cnpj, 'servicos', o.servicos,
                    'desconto', o.desconto, 'total', o.total,
                    'validade_data', o.validade_data, 'validade_dias', o.validade_dias,
                    'status', o.status,
                    'local_servico', o.local_servico, 'subtotal', o.subtotal,
                    'pagamento', o.pagamento, 'escopo', o.escopo, 'obs', o.obs,
                    'data_criacao', o.data_criacao, 'loja_id', o.loja_id,
                    'ocultar_valores', o.ocultar_valores, 'foto_base64', o.foto_base64,
                    'data_aprovacao', o.data_aprovacao,
                    -- Parcelas do próprio orçamento (pra o cliente ver quando vence e pagar por Pix).
                    'parcelas', COALESCE((SELECT jsonb_agg(jsonb_build_object(
                        'id', r.id, 'parcela_n', r.parcela_n, 'parcelas_total', r.parcelas_total,
                        'vencimento', r.vencimento, 'valor', r.valor, 'pago', r.data_pagamento IS NOT NULL,
                        'entrada', coalesce(r.obs,'')='Entrada') ORDER BY r.vencimento)
                      FROM recebimentos r WHERE r.orcamento_id = o.id AND r.empresa_id = o.empresa_id), '[]'::jsonb)))
                  FROM orcamentos o
                  WHERE o.empresa_id = v_cli.empresa_id
                    AND (o.cliente_id = v_cli.id OR (o.cliente_id IS NULL AND o.cliente = v_cli.nome))), '[]'::jsonb),
    'ordens_servico', COALESCE(
      (SELECT jsonb_agg(
          jsonb_build_object(
            'id', s.id, 'status', s.status, 'data_servico', s.data_servico,
            'servicos', s.servicos, 'tecnico', s.tecnico, 'hora', s.hora,
            'data_criacao', s.data_criacao, 'numero', s.numero,
            'relatorio_enviado_em', s.relatorio_enviado_em
          ) || CASE WHEN s.relatorio_enviado_em IS NOT NULL THEN
            jsonb_build_object(
              'local_servico', s.local_servico, 'checklist', s.checklist,
              'materiais', s.materiais, 'obs_tecnica', s.obs_tecnica,
              'fotos', s.fotos, 'checkin_time', s.checkin_time,
              'checkout_time', s.checkout_time, 'duracao_min', s.duracao_min,
              'loja_id', s.loja_id, 'orcamento_id', s.orcamento_id
            )
          ELSE '{}'::jsonb END
        )
       FROM ordens_servico s
       WHERE s.empresa_id = v_cli.empresa_id
         AND (s.cliente_id = v_cli.id OR (s.cliente_id IS NULL AND s.cliente = v_cli.nome))
      ), '[]'::jsonb),
    'vistorias', COALESCE((SELECT jsonb_agg(to_jsonb(v))
                  FROM vistorias v
                  WHERE v.empresa_id = v_cli.empresa_id
                    AND (v.cliente_id = v_cli.id OR (v.cliente_id IS NULL AND v.cliente = v_cli.nome))), '[]'::jsonb),
    'equipamentos', COALESCE((SELECT jsonb_agg(to_jsonb(eq) - 'foto_base64')
                  FROM equipamentos eq
                  WHERE eq.empresa_id = v_cli.empresa_id AND eq.cliente_nome = v_cli.nome AND eq.ativo = true), '[]'::jsonb)
  ) INTO v_out;
  RETURN v_out;
END $function$;
