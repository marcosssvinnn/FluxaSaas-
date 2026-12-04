-- delta48 — corrige o filtro de empresa nas policies de recebimentos e
-- vistoria_rascunhos.
--
-- O problema: `empresa_id IN (SELECT empresa_id FROM minhas_empresas())`.
-- minhas_empresas() devolve SETOF uuid SEM coluna chamada empresa_id, então o
-- Postgres resolve `empresa_id` pra coluna da PRÓPRIA tabela — a subconsulta
-- vira "a empresa da linha, repetida", e o IN fica sempre verdadeiro pra
-- quem é membro de qualquer empresa.
--   - recebimentos: o isolamento continuava valendo por causa do
--     meu_perfil(empresa_id) na mesma policy (NULL pra empresa alheia).
--   - vistoria_rascunhos: NÃO tinha segunda trava — qualquer usuário logado
--     de qualquer empresa lia/escrevia rascunho de qualquer outra. Achado em
--     03/12/2026 com 1 empresa e 0 rascunhos no banco: nada exposto de fato.
-- Fix: a forma correta, igual às demais tabelas: `SELECT minhas_empresas()`.

DROP POLICY IF EXISTS "receb sel" ON recebimentos;
CREATE POLICY "receb sel" ON recebimentos FOR SELECT TO authenticated
  USING (empresa_id IN (SELECT minhas_empresas()) AND meu_perfil(empresa_id) IN ('gestor','master'));
DROP POLICY IF EXISTS "receb ins" ON recebimentos;
CREATE POLICY "receb ins" ON recebimentos FOR INSERT TO authenticated
  WITH CHECK (empresa_id IN (SELECT minhas_empresas()) AND meu_perfil(empresa_id) IN ('gestor','master'));
DROP POLICY IF EXISTS "receb upd" ON recebimentos;
CREATE POLICY "receb upd" ON recebimentos FOR UPDATE TO authenticated
  USING (empresa_id IN (SELECT minhas_empresas()) AND meu_perfil(empresa_id) IN ('gestor','master'));
DROP POLICY IF EXISTS "receb del" ON recebimentos;
CREATE POLICY "receb del" ON recebimentos FOR DELETE TO authenticated
  USING (empresa_id IN (SELECT minhas_empresas()) AND meu_perfil(empresa_id) IN ('gestor','master'));

DROP POLICY IF EXISTS "rascunho por empresa" ON vistoria_rascunhos;
CREATE POLICY "rascunho por empresa" ON vistoria_rascunhos FOR ALL TO authenticated
  USING (empresa_id IN (SELECT minhas_empresas()))
  WITH CHECK (empresa_id IN (SELECT minhas_empresas()));
