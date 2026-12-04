-- delta57 (04/12/2026) — APLICADO. Corrige o gatilho que preenche tecnico_user_id.
-- max(uuid) não existe no Postgres: toda OS/vistoria/despesa com técnico preenchido
-- era recusada pelo banco (PostgREST devolvia 404). As OS ficavam presas no aparelho
-- e o app tentava de novo sem parar (1.457 tentativas em 24h), gastando o contador.
CREATE OR REPLACE FUNCTION public._preencher_tecnico_user_id()
 RETURNS trigger LANGUAGE plpgsql AS $function$
DECLARE
  v_count int;
  v_uid uuid;
BEGIN
  IF NEW.tecnico IS NULL OR trim(NEW.tecnico) = '' THEN
    RETURN NEW;
  END IF;
  IF TG_OP = 'UPDATE' AND NEW.tecnico IS NOT DISTINCT FROM OLD.tecnico THEN
    RETURN NEW;
  END IF;
  SELECT count(*), max(user_id::text)::uuid INTO v_count, v_uid
  FROM membros
  WHERE empresa_id = NEW.empresa_id AND lower(trim(nome)) = lower(trim(NEW.tecnico));
  IF v_count = 1 THEN NEW.tecnico_user_id := v_uid; ELSE NEW.tecnico_user_id := NULL; END IF;
  RETURN NEW;
END;
$function$;
-- Contador de OS da Fluxa voltou pra 1278 (as tentativas falhas tinham levado a 7200).
