-- delta63 (20/12/2026): registro próprio de eventos do site (fluxapiscinas.com.br).
-- Conta visitas por página e cliques de contato (WhatsApp, telefone, Mercado Livre, calculadora)
-- sem depender do Google Analytics, do Meta nem do aviso de cookies.
-- Nenhum dado pessoal: só evento, página, botão, origem da visita e um código aleatório da aba.
-- 100% aditivo.

CREATE TABLE IF NOT EXISTS site_eventos (
  id bigserial PRIMARY KEY,
  empresa_id uuid NOT NULL REFERENCES empresas(id) ON DELETE CASCADE,
  criado_em timestamptz NOT NULL DEFAULT now(),
  evento text NOT NULL,
  pagina text,
  local text,
  origem text,
  sessao text,
  extra jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_site_eventos_emp_data ON site_eventos (empresa_id, criado_em DESC);
CREATE INDEX IF NOT EXISTS idx_site_eventos_evento ON site_eventos (empresa_id, evento, criado_em DESC);

ALTER TABLE site_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS site_eventos_sel ON site_eventos;
CREATE POLICY site_eventos_sel ON site_eventos FOR SELECT TO authenticated
  USING (meu_perfil(empresa_id) IN ('gestor','master'));
-- sem policy de insert/update/delete: só a RPC abaixo grava

CREATE OR REPLACE FUNCTION registrar_evento_site(
  p_empresa uuid, p_evento text, p_pagina text DEFAULT NULL, p_local text DEFAULT NULL,
  p_origem text DEFAULT NULL, p_sessao text DEFAULT NULL, p_extra jsonb DEFAULT '{}'
) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE
  v_ev text := left(btrim(coalesce(p_evento, '')), 40);
BEGIN
  -- só eventos conhecidos (barra lixo)
  IF v_ev !~ '^[a-z0-9_]{3,40}$' OR v_ev NOT IN (
       'pagina_vista','whatsapp_click','phone_click','instagram_click',
       'calculadora_calculou','calculadora_ver_maquinas','calculadora_whatsapp','calculadora_mercadolivre',
       'calculadora_lead','calculadora_caso_especial_whatsapp','calculadora_compacta',
       'seletor_usado','seletor_whatsapp','seletor_mercadolivre',
       'simulador_whatsapp','teste_whatsapp','indicacao_vista','avaliacoes_google') THEN
    RETURN false;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM empresas WHERE id = p_empresa AND coalesce(ativo, true)
                 AND coalesce((config->'flags'->>'eventos_site')::boolean, false)) THEN
    RETURN false;
  END IF;
  -- limites contra abuso: 30 eventos por aba em 10 min; 3000 por hora na empresa
  IF (p_sessao IS NOT NULL AND (SELECT count(*) FROM site_eventos WHERE empresa_id = p_empresa
        AND sessao = left(p_sessao, 40) AND criado_em > now() - interval '10 minutes') >= 30)
     OR (SELECT count(*) FROM site_eventos WHERE empresa_id = p_empresa AND criado_em > now() - interval '1 hour') >= 3000 THEN
    RETURN false;
  END IF;
  IF length(coalesce(p_extra, '{}')::text) > 600 THEN p_extra := '{}'; END IF;
  INSERT INTO site_eventos (empresa_id, evento, pagina, local, origem, sessao, extra)
  VALUES (p_empresa, v_ev, left(p_pagina, 60), left(p_local, 60), left(p_origem, 80), left(p_sessao, 40), coalesce(p_extra, '{}'));
  RETURN true;
END $$;

REVOKE ALL ON FUNCTION registrar_evento_site(uuid,text,text,text,text,text,jsonb) FROM public;
GRANT EXECUTE ON FUNCTION registrar_evento_site(uuid,text,text,text,text,text,jsonb) TO anon, authenticated;

-- liga só na Fluxa
UPDATE empresas SET config = jsonb_set(coalesce(config,'{}'), '{flags,eventos_site}', 'true', true)
WHERE id = '1b2b5a31-6af9-4a9e-b888-e41091f958f7';

-- resumo por dia e evento (o app/consultas leem daqui; security_invoker respeita a RLS)
CREATE OR REPLACE VIEW vw_site_eventos_dia WITH (security_invoker = true) AS
SELECT empresa_id, (criado_em AT TIME ZONE 'America/Sao_Paulo')::date AS dia, evento, pagina, local, origem,
       count(*) AS total, count(DISTINCT sessao) AS visitas
FROM site_eventos GROUP BY 1,2,3,4,5,6;
