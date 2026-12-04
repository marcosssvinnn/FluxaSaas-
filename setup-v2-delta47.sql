-- delta47 — Parceiros que indicam + bonificação, orçamento "aguardando",
-- e o tipo de desconto do orçamento.
--
-- 100% ADITIVO: uma tabela nova e colunas novas em orcamentos. Nada é
-- renomeado nem apagado. Enquanto este delta não rodar, o app continua
-- funcionando (os wrappers dbInsert/dbUpdate tiram as colunas que faltam);
-- os parceiros ficam só no aparelho até a tabela existir.

-- ── Parceiros (quem indica cliente: construtora, arquiteto, loja, piscineiro) ──
CREATE TABLE IF NOT EXISTS parceiros (
  id text PRIMARY KEY,               -- 'par_' + timestamp (gerado no app)
  empresa_id uuid,
  nome text NOT NULL,
  tipo text,                         -- construtora | arquiteto | loja | piscineiro | cliente | outro
  telefone text,
  bonif_tipo text DEFAULT 'nenhuma', -- '%' | 'R$' | 'nenhuma'
  bonif_valor numeric(12,2),
  obs text,
  ativo boolean DEFAULT true,
  created_at timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_parceiros_empresa ON parceiros(empresa_id);

ALTER TABLE parceiros ENABLE ROW LEVEL SECURITY;

-- Vendas precisa ler e cadastrar (escolhe o parceiro no orçamento).
-- Editar/excluir (inclui o valor da bonificação) fica com gestor/master.
DROP POLICY IF EXISTS "parc sel" ON parceiros;
CREATE POLICY "parc sel" ON parceiros FOR SELECT TO authenticated
  USING (empresa_id IN (SELECT empresa_id FROM minhas_empresas()) AND meu_perfil(empresa_id) IN ('gestor','master','vendas'));
DROP POLICY IF EXISTS "parc ins" ON parceiros;
CREATE POLICY "parc ins" ON parceiros FOR INSERT TO authenticated
  WITH CHECK (empresa_id IN (SELECT empresa_id FROM minhas_empresas()) AND meu_perfil(empresa_id) IN ('gestor','master','vendas'));
DROP POLICY IF EXISTS "parc upd" ON parceiros;
CREATE POLICY "parc upd" ON parceiros FOR UPDATE TO authenticated
  USING (empresa_id IN (SELECT empresa_id FROM minhas_empresas()) AND meu_perfil(empresa_id) IN ('gestor','master'));
DROP POLICY IF EXISTS "parc del" ON parceiros;
CREATE POLICY "parc del" ON parceiros FOR DELETE TO authenticated
  USING (empresa_id IN (SELECT empresa_id FROM minhas_empresas()) AND meu_perfil(empresa_id) IN ('gestor','master'));

-- ── Colunas novas em orcamentos ──
ALTER TABLE orcamentos ADD COLUMN IF NOT EXISTS parceiro_id text;
ALTER TABLE orcamentos ADD COLUMN IF NOT EXISTS bonificacao_paga_em date;
ALTER TABLE orcamentos ADD COLUMN IF NOT EXISTS bonificacao_paga_valor numeric(12,2);
-- Desconto: guardava só o valor em R$; um desconto de 10% voltava como R$ ao reabrir.
ALTER TABLE orcamentos ADD COLUMN IF NOT EXISTS desconto_tipo text;      -- '%' | 'R$'
ALTER TABLE orcamentos ADD COLUMN IF NOT EXISTS desconto_valor numeric(12,2);
-- Aprovado mas ainda não dá pra agendar (equipamento chegando, cliente definir data...).
ALTER TABLE orcamentos ADD COLUMN IF NOT EXISTS aguardando_motivo text;
ALTER TABLE orcamentos ADD COLUMN IF NOT EXISTS aguardando_previsao date;
CREATE INDEX IF NOT EXISTS idx_orc_parceiro ON orcamentos(parceiro_id) WHERE parceiro_id IS NOT NULL;

-- Obs.: portal_dados() é allowlist — nenhuma destas colunas aparece pro
-- cliente no portal (de propósito: parceiro e bonificação são internos).
