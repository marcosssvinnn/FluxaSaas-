-- setup-v2-delta50.sql — 100% aditivo
-- 1) Cadastro de cliente: tipo do local (já existia no app, mas a coluna nunca
--    existiu no banco: o dbInsert tirava o campo e o "Condomínio" se perdia) +
--    responsável pelo condomínio (síndico, zelador, administradora).
-- 2) Portal do cliente: devolve os campos que o cliente precisa pra VER o
--    orçamento completo antes de aprovar (local, subtotal, pagamento, escopo,
--    observações, data de emissão, fotos). Continua allowlist: nada de
--    nota_interna, crm_*, valor_recebido, parceiro, bonificação.

ALTER TABLE clientes ADD COLUMN IF NOT EXISTS tipo text;
ALTER TABLE clientes ADD COLUMN IF NOT EXISTS responsavel_nome text;
ALTER TABLE clientes ADD COLUMN IF NOT EXISTS responsavel_cargo text;
ALTER TABLE clientes ADD COLUMN IF NOT EXISTS responsavel_tel text;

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
    'empresa', (SELECT jsonb_build_object('nome', e.nome, 'config', e.config)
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
                    'data_aprovacao', o.data_aprovacao))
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
