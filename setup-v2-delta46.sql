-- delta46 — leads da calculadora do site (fluxapiscinas.com.br) — 29/11/2026
-- 100% aditivo. Aplicar via Management API.
--
-- Fluxo: o site (anônimo) chama registrar_lead_site(); a função valida, limita
-- abuso, grava em leads_site e manda push pro gestor (mesmo padrão do delta25/
-- delta40: segredo no Vault, falha de push nunca derruba a gravação). O app lê
-- os leads no Funil (RLS por empresa e perfil). Só aceita lead de empresa com a
-- flag config.flags.leads_site = true (ligada só na Fluxa piscinas).

CREATE TABLE IF NOT EXISTS leads_site (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  empresa_id uuid NOT NULL REFERENCES empresas(id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  origem text NOT NULL DEFAULT 'calculadora',
  nome text NOT NULL,
  whatsapp text NOT NULL,              -- só dígitos, com DDD (ex.: 47999990000)
  cidade text,
  dados jsonb NOT NULL DEFAULT '{}',   -- o cálculo: medidas, região, BTU/h, código...
  maquinas jsonb NOT NULL DEFAULT '[]',-- [{marca, modelo, n, cap}] mostradas à pessoa
  utm jsonb NOT NULL DEFAULT '{}',     -- origem da visita (utm/gclid/fbclid/referrer)
  consentimento_em timestamptz NOT NULL,
  status text NOT NULL DEFAULT 'novo' CHECK (status IN ('novo','contatado','orcamento','descartado')),
  contatado_em timestamptz,
  orcamento_id uuid,
  notas text
);
CREATE INDEX IF NOT EXISTS idx_leads_site_empresa ON leads_site (empresa_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_leads_site_whats ON leads_site (empresa_id, whatsapp, created_at DESC);

ALTER TABLE leads_site ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "lead sel" ON leads_site;
DROP POLICY IF EXISTS "lead upd" ON leads_site;
DROP POLICY IF EXISTS "lead del" ON leads_site;
CREATE POLICY "lead sel" ON leads_site FOR SELECT TO authenticated USING (meu_perfil(empresa_id) IN ('gestor','master','vendas'));
CREATE POLICY "lead upd" ON leads_site FOR UPDATE TO authenticated USING (meu_perfil(empresa_id) IN ('gestor','master','vendas'));
CREATE POLICY "lead del" ON leads_site FOR DELETE TO authenticated USING (meu_perfil(empresa_id) IN ('gestor','master'));
-- sem policy de INSERT: só a função abaixo grava (anon não toca a tabela)
REVOKE ALL ON leads_site FROM anon;
ALTER TABLE leads_site REPLICA IDENTITY FULL;
DO $$ BEGIN
  ALTER PUBLICATION supabase_realtime ADD TABLE leads_site;
EXCEPTION WHEN duplicate_object THEN NULL; WHEN undefined_object THEN NULL; END $$;

CREATE OR REPLACE FUNCTION public.registrar_lead_site(
  p_empresa uuid, p_nome text, p_whatsapp text, p_cidade text,
  p_dados jsonb, p_maquinas jsonb, p_utm jsonb, p_consentimento boolean, p_origem text DEFAULT 'calculadora')
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public'
AS $function$
DECLARE
  v_nome text := left(btrim(coalesce(p_nome, '')), 80);
  v_tel text := regexp_replace(coalesce(p_whatsapp, ''), '\D', '', 'g');
  v_cid text := nullif(left(btrim(coalesce(p_cidade, '')), 60), '');
  v_id uuid;
  v_secret text;
  v_btu text;
BEGIN
  IF p_consentimento IS NOT TRUE THEN RETURN jsonb_build_object('ok', false, 'erro', 'consentimento'); END IF;
  IF length(v_nome) < 2 THEN RETURN jsonb_build_object('ok', false, 'erro', 'nome'); END IF;
  IF v_tel LIKE '55%' AND length(v_tel) >= 12 THEN v_tel := substr(v_tel, 3); END IF;
  IF length(v_tel) NOT BETWEEN 10 AND 11 THEN RETURN jsonb_build_object('ok', false, 'erro', 'whatsapp'); END IF;
  IF NOT EXISTS (SELECT 1 FROM empresas WHERE id = p_empresa AND coalesce(ativo, true)
                 AND coalesce((config->'flags'->>'leads_site')::boolean, false)) THEN
    RETURN jsonb_build_object('ok', false, 'erro', 'empresa');
  END IF;
  -- limites contra abuso: mesmo WhatsApp no máximo 3 por dia; empresa no máximo 60 por hora
  IF (SELECT count(*) FROM leads_site WHERE empresa_id = p_empresa AND whatsapp = v_tel AND created_at > now() - interval '1 day') >= 3
     OR (SELECT count(*) FROM leads_site WHERE empresa_id = p_empresa AND created_at > now() - interval '1 hour') >= 60 THEN
    RETURN jsonb_build_object('ok', true, 'repetido', true);   -- não grava de novo, mas o site libera as máquinas
  END IF;
  -- tamanho máximo dos jsonb (o site manda pouco; isto barra lixo)
  IF length(coalesce(p_dados, '{}')::text) > 4000 OR length(coalesce(p_maquinas, '[]')::text) > 4000 OR length(coalesce(p_utm, '{}')::text) > 2000 THEN
    RETURN jsonb_build_object('ok', false, 'erro', 'dados');
  END IF;

  INSERT INTO leads_site (empresa_id, origem, nome, whatsapp, cidade, dados, maquinas, utm, consentimento_em)
  VALUES (p_empresa, left(coalesce(p_origem, 'calculadora'), 30), v_nome, v_tel, v_cid,
          coalesce(p_dados, '{}'), coalesce(p_maquinas, '[]'), coalesce(p_utm, '{}'), now())
  RETURNING id INTO v_id;

  BEGIN
    v_btu := p_dados->>'btu';
    SELECT decrypted_secret INTO v_secret FROM vault.decrypted_secrets WHERE name = 'push_internal_secret';
    IF v_secret IS NOT NULL THEN
      PERFORM net.http_post(
        url := 'https://auoklaiffalbdgazrbdu.supabase.co/functions/v1/enviar-push',
        body := jsonb_build_object(
          'empresa_id', p_empresa,
          'titulo', '📥 Novo lead da calculadora',
          'corpo', v_nome || coalesce(' · ' || v_cid, '') || coalesce(' · ' || to_char(v_btu::numeric, 'FM999G999G999') || ' BTU/h', ''),
          'url', '/#crm',
          'perfis_alvo', jsonb_build_array('gestor','master')
        ),
        headers := jsonb_build_object('Content-Type','application/json','x-push-secret', v_secret),
        timeout_milliseconds := 5000
      );
    END IF;
  EXCEPTION WHEN OTHERS THEN
    NULL; -- push nunca derruba a gravação do lead
  END;

  RETURN jsonb_build_object('ok', true, 'id', v_id);
END $function$;

REVOKE ALL ON FUNCTION public.registrar_lead_site(uuid, text, text, text, jsonb, jsonb, jsonb, boolean, text) FROM public;
GRANT EXECUTE ON FUNCTION public.registrar_lead_site(uuid, text, text, text, jsonb, jsonb, jsonb, boolean, text) TO anon, authenticated;

-- flag ligada só na Fluxa piscinas (rollback = false, sem deploy)
UPDATE empresas
  SET config = jsonb_set(coalesce(config, '{}'::jsonb), '{flags,leads_site}', 'true'::jsonb, true)
  WHERE id = '1b2b5a31-6af9-4a9e-b888-e41091f958f7';

NOTIFY pgrst, 'reload schema';
