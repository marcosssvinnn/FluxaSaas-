-- delta49 — Orçamento feito pelo assistente (Claude) num projeto à parte,
-- conectado ao Supabase. Duas funções, SÓ para o dono do banco (postgres /
-- service_role, que é o que o conector usa). Ninguém do app nem da internet
-- consegue chamar (REVOKE de public/anon/authenticated).
--
-- 1) orcamento_assistente_preco: a MESMA conta da edge function orcamento-ia
--    (calcularPreco) + preço de partida (pisos). O assistente nunca faz conta
--    de cabeça: pede o preço aqui.
-- 2) orcamento_assistente_criar: cria o orçamento como o app cria (número da
--    sequência da empresa, cliente achado ou cadastrado, total somado aqui,
--    validade, loja padrão) e devolve id, número e o link do portal do cliente.

CREATE OR REPLACE FUNCTION public.orcamento_assistente_preco(
  p_empresa uuid, p_horas numeric, p_km_ida numeric,
  p_extras jsonb DEFAULT '[]'::jsonb, p_piso text DEFAULT NULL)
RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = public AS $$
DECLARE
  c jsonb; fixos numeric := 0; extras numeric := 0; hora numeric := 0; base numeric;
  divisor numeric; preco_raw numeric; minimo_raw numeric; preco numeric; minimo numeric;
  piso jsonb; res jsonb;
BEGIN
  SELECT config->'precificacao' INTO c FROM empresas WHERE id = p_empresa;
  IF c IS NULL OR coalesce((c->>'retirada')::numeric,0) <= 0 THEN
    RAISE EXCEPTION 'precificação não configurada (Gestão → Precificação)';
  END IF;
  SELECT coalesce(sum(coalesce((f->>'v')::numeric,(f->>'valor')::numeric,0)),0) INTO fixos
    FROM jsonb_array_elements(coalesce(c->'fixos','[]'::jsonb)) f;
  SELECT coalesce(sum(coalesce((e->>'v')::numeric,0)),0) INTO extras
    FROM jsonb_array_elements(coalesce(p_extras,'[]'::jsonb)) e;
  IF coalesce((c->>'dias')::numeric,0) * coalesce((c->>'horas')::numeric,0) > 0 THEN
    hora := (coalesce((c->>'retirada')::numeric,0) + fixos)
            / ((c->>'dias')::numeric * (c->>'horas')::numeric);
  END IF;
  base := coalesce(p_horas,0) * hora + extras;
  divisor := 1 - coalesce((c->>'taxaCartao')::numeric,0)/100;
  preco_raw := (base * (1 + coalesce((c->>'margem')::numeric,0)/100)
               + coalesce(p_km_ida,0)*2 * coalesce((c->>'kmCobrado')::numeric,0)) / divisor;
  minimo_raw := (base + coalesce(p_km_ida,0)*2 * coalesce((c->>'custoKm')::numeric,0)) / divisor;
  preco := CASE WHEN preco_raw > 0 THEN ceil(preco_raw/5)*5 ELSE 0 END;
  minimo := CASE WHEN minimo_raw > 0 THEN ceil(minimo_raw/5)*5 ELSE 0 END;
  res := jsonb_build_object('hora', round(hora,2), 'base', round(base,2),
    'km_total', coalesce(p_km_ida,0)*2, 'minimo', minimo, 'preco', preco);
  IF p_piso IS NOT NULL AND p_piso <> '' THEN
    SELECT p INTO piso FROM jsonb_array_elements(coalesce(c->'pisos','[]'::jsonb)) p
      WHERE p->>'chave' = p_piso LIMIT 1;
    IF piso IS NOT NULL AND preco < (piso->>'valor')::numeric THEN
      res := res || jsonb_build_object('preco_calculado', preco,
        'preco', (piso->>'valor')::numeric, 'piso_aplicado', piso->>'nome');
    END IF;
  END IF;
  RETURN res || jsonb_build_object('precos_de_partida', coalesce(c->'pisos','[]'::jsonb));
END $$;

CREATE OR REPLACE FUNCTION public.orcamento_assistente_criar(p_empresa uuid, p jsonb)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
DECLARE
  v_loja text; v_cli_id text; v_tok uuid; v_num integer; v_id uuid;
  v_svcs jsonb := '[]'::jsonb; s jsonb; v_sub numeric := 0; v_desc numeric := 0;
  v_tot numeric; v_qty numeric; v_unit numeric; v_dias integer; v_nome text; v_tel text;
  v_n integer;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM empresas WHERE id = p_empresa) THEN
    RAISE EXCEPTION 'empresa não encontrada';
  END IF;
  v_nome := nullif(trim(coalesce(p->>'cliente','')),'');
  IF v_nome IS NULL THEN RAISE EXCEPTION 'falta o nome do cliente'; END IF;
  IF jsonb_typeof(p->'servicos') <> 'array' OR jsonb_array_length(p->'servicos') = 0 THEN
    RAISE EXCEPTION 'falta pelo menos um serviço';
  END IF;
  v_tel := nullif(regexp_replace(coalesce(p->>'telefone',''),'\D','','g'),'');

  SELECT id INTO v_loja FROM lojas WHERE empresa_id = p_empresa ORDER BY data_criacao NULLS LAST LIMIT 1;

  -- Cliente: o id informado; senão o único com o mesmo nome (ou mesmo telefone); senão cadastra.
  v_cli_id := nullif(p->>'cliente_id','');
  IF v_cli_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM clientes WHERE id = v_cli_id AND empresa_id = p_empresa) THEN
    RAISE EXCEPTION 'cliente_id não pertence a esta empresa';
  END IF;
  IF v_cli_id IS NULL THEN
    SELECT count(*), min(id) INTO v_n, v_cli_id FROM clientes
      WHERE empresa_id = p_empresa AND lower(trim(nome)) = lower(v_nome);
    IF v_n <> 1 THEN v_cli_id := NULL; END IF;
  END IF;
  IF v_cli_id IS NULL AND v_tel IS NOT NULL AND length(v_tel) >= 8 THEN
    SELECT count(*), min(id) INTO v_n, v_cli_id FROM clientes
      WHERE empresa_id = p_empresa AND regexp_replace(coalesce(telefone,''),'\D','','g') LIKE '%' || right(v_tel,8);
    IF v_n <> 1 THEN v_cli_id := NULL; END IF;
  END IF;
  IF v_cli_id IS NULL THEN
    v_cli_id := 'cli_' || (extract(epoch from clock_timestamp())*1000)::bigint || '_ia';
    INSERT INTO clientes (id, empresa_id, nome, telefone, endereco, loja_id, cpf, cnpj)
    VALUES (v_cli_id, p_empresa, v_nome, p->>'telefone', p->>'local', v_loja,
            nullif(p->>'cpf',''), nullif(p->>'cnpj',''));
  END IF;

  -- Itens no formato do app: {qty, desc, preco, precoUnit, produto_id}
  FOR s IN SELECT * FROM jsonb_array_elements(p->'servicos') LOOP
    v_qty := greatest(coalesce((s->>'qty')::numeric,1),1);
    v_unit := coalesce((s->>'preco_unit')::numeric,(s->>'precoUnit')::numeric,(s->>'preco')::numeric,0);
    IF nullif(trim(coalesce(s->>'desc','')),'') IS NULL THEN RAISE EXCEPTION 'serviço sem descrição'; END IF;
    v_svcs := v_svcs || jsonb_build_array(jsonb_build_object('qty', v_qty, 'desc', s->>'desc',
      'preco', v_unit*v_qty, 'precoUnit', v_unit, 'produto_id', null));
    v_sub := v_sub + v_unit*v_qty;
  END LOOP;
  IF coalesce(p->>'desconto_tipo','') = '%' THEN
    v_desc := round(v_sub * coalesce((p->>'desconto_valor')::numeric,0)/100, 2);
  ELSE
    v_desc := coalesce((p->>'desconto_valor')::numeric,0);
  END IF;
  v_tot := greatest(v_sub - v_desc, 0);
  v_dias := coalesce((p->>'validade_dias')::int, 5);

  -- Número na mesma sequência do app (contador atômico por empresa)
  INSERT INTO contadores (empresa_id, tipo, valor) VALUES (p_empresa, 'orcamento', 1)
  ON CONFLICT (empresa_id, tipo) DO UPDATE SET valor = contadores.valor + 1
  RETURNING valor INTO v_num;

  INSERT INTO orcamentos (empresa_id, numero, cliente, cliente_id, local_servico, tel_cliente,
    servicos, subtotal, desconto, total, pagamento, pag_cod, validade_dias, validade_data,
    data_servico, escopo, obs, status, nota_interna, loja_id, origem_cliente,
    desconto_tipo, desconto_valor, cpf_cliente, cnpj, etapa_desde)
  VALUES (p_empresa, v_num, v_nome, v_cli_id, p->>'local', p->>'telefone',
    v_svcs, v_sub, v_desc, v_tot, coalesce(nullif(p->>'pagamento',''),'A combinar'),
    coalesce(nullif(p->>'pagamento',''),'A combinar'), v_dias,
    to_char((now() AT TIME ZONE 'America/Sao_Paulo')::date + v_dias, 'DD/MM/YYYY'),
    coalesce(p->>'data_servico',''), p->>'escopo', p->>'obs', 'pendente',
    concat_ws(E'\n', '— Montado pelo assistente (Claude) —', nullif(p->>'nota_interna','')),
    v_loja, coalesce(nullif(p->>'origem',''),'WhatsApp direto'),
    nullif(p->>'desconto_tipo',''), nullif(p->>'desconto_valor','')::numeric,
    nullif(p->>'cpf',''), nullif(p->>'cnpj',''), now())
  RETURNING id INTO v_id;

  SELECT portal_token INTO v_tok FROM clientes WHERE id = v_cli_id;
  RETURN jsonb_build_object('id', v_id, 'numero', v_num, 'cliente_id', v_cli_id,
    'subtotal', v_sub, 'desconto', v_desc, 'total', v_tot,
    'link_pdf', 'https://marcosssvinnn.github.io/FluxaSaas-/#orc/' || v_id,
    'link_cliente', CASE WHEN v_tok IS NULL THEN NULL
      ELSE 'https://marcosssvinnn.github.io/FluxaSaas-/#portal/' || v_tok END);
END $$;

REVOKE ALL ON FUNCTION public.orcamento_assistente_preco(uuid,numeric,numeric,jsonb,text) FROM public, anon, authenticated;
REVOKE ALL ON FUNCTION public.orcamento_assistente_criar(uuid,jsonb) FROM public, anon, authenticated;
