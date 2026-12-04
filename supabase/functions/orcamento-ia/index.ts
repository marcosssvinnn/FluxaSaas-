// orcamento-ia — agente de IA que monta um RASCUNHO de orçamento a partir do
// áudio, do texto e/ou das fotos que o gestor manda. A IA entende, consulta ferramentas e escreve o rascunho;
// ela NUNCA faz conta de cabeça — todo valor sai da ferramenta calcular_preco,
// que usa a regra de empresas.config.precificacao.
//
// Segurança: verify_jwt ligado (só usuário autenticado). Confere que o usuário
// é MEMBRO da empresa antes de ler qualquer dado. GEMINI_API_KEY é secret.
//
// Plano: FLUXA/SISTEMA (orçamento por áudio). Modelo: gemini-3.8-flash (free).
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const SUPABASE_URL = Deno.env.get("SUPABASE_URL")!;
const SERVICE_ROLE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const ANON_KEY = Deno.env.get("SUPABASE_ANON_KEY")!;
const GEMINI_API_KEY = Deno.env.get("GEMINI_API_KEY")!;
const MODELO = "gemini-3.8-flash";

const admin = createClient(SUPABASE_URL, SERVICE_ROLE_KEY);

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, content-type, apikey, x-client-info, x-supabase-api-version",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Access-Control-Max-Age": "86400",
};
const json = (obj: unknown, status = 200) =>
  new Response(JSON.stringify(obj), { status, headers: { ...CORS, "Content-Type": "application/json" } });

// ── Motor de preço (regra oficial — Procedimentos do Financeiro, seção 2) ──
// Testado: tempo 11, kmIda 225, extras 40+50 (cfg Fluxa) → preço 1455, mínimo 1075.
function calcularPreco(cfg: any, job: any) {
  // fixos: formato {n,v} (atual) ou {nome,valor} (tela antiga) — lê os dois.
  const fixos = (cfg?.fixos || []).reduce((a: number, f: any) => a + (+(f?.v ?? f?.valor) || 0), 0);
  const denom = (+cfg?.dias || 0) * (+cfg?.horas || 0);
  const hora = denom > 0 ? ((+cfg?.retirada || 0) + fixos) / denom : 0;
  const extras = (job?.extras || []).reduce((a: number, e: any) => a + (+e?.v || 0), 0);
  const base = (+job?.tempoHoras || 0) * hora + extras;
  const kmTotal = (+job?.kmIda || 0) * 2;
  const divisor = 1 - (+cfg?.taxaCartao || 0) / 100;
  const ceil5 = (v: number) => (isFinite(v) && v > 0 ? Math.ceil(v / 5) * 5 : 0);
  const precoRaw = divisor > 0 ? (base * (1 + (+cfg?.margem || 0) / 100) + kmTotal * (+cfg?.kmCobrado || 0)) / divisor : 0;
  const minimoRaw = divisor > 0 ? (base + kmTotal * (+cfg?.custoKm || 0)) / divisor : 0;
  return {
    hora: Math.round(hora * 100) / 100,
    base: Math.round(base * 100) / 100,
    kmTotal,
    minimo: ceil5(minimoRaw),
    preco: ceil5(precoRaw),
    material: +job?.material || 0, // à parte, não entra no preço
  };
}

// Área atendida e checklist anti-erro (o agente lê via ler_regras).
const AREA_ATENDIDA =
  "Sede em Itapema-SC. Atende o litoral norte de SC (Itapema, Porto Belo, " +
  "Bombinhas, BC/Balneário Camboriú, Camboriú, Itajaí, Tijucas, Governador Celso Ramos, Florianópolis e região). " +
  "Serviço fora dessa faixa é possível mas gera alerta (distância, pernoite, volta de garantia cara).";
const CHECKLIST = [
  "Diagnóstico: cobrar visita/diagnóstico quando precisar ir ver antes de orçar.",
  "Teste: tempo de teste do equipamento após instalar entra no tempo.",
  "Compra de material: se a Fluxa fornece, o material entra à parte (não no preço de mão de obra).",
  "Ajudante: serviço pesado/duplo pode exigir ajudante — vira um extra.",
  "Pedágio: trajeto com pedágio entra como extra.",
  "Alimentação: dia inteiro fora pode ter refeição como extra.",
  "Descarte: retirar equipamento velho/entulho pode ter custo de descarte.",
  "Garantia: serviço longe tem custo de uma volta de garantia — considerar no alerta.",
  "Cartão parcelado: o preço já embute a taxa do cartão (divisor). Parcelado pode ter taxa maior.",
  "Pernoite: dia acima de ~8h de serviço + distância = risco de pernoite (alerta).",
];

const SYSTEM = `Você é o assistente de orçamentos da Fluxa Piscinas (manutenção e instalação de equipamentos de piscina). O gestor te manda um ÁUDIO e/ou TEXTO descrevendo um serviço, às vezes com FOTOS (da casa de máquinas, do equipamento, da etiqueta/placa de modelo), e você monta um RASCUNHO de orçamento para ele revisar e aprovar.

REGRAS DURAS:
- Você NUNCA calcula preço de cabeça. Todo valor (mínimo e preço) vem da ferramenta calcular_preco. Sempre chame-a.
- Comece chamando ler_regras para pegar a config de preço, a área atendida e o checklist anti-erro.
- Use buscar_historico para estimar o tempo (orçamentos/OS parecidos trazem duracao_min real) e comparar preço.
- Se não souber o km até a cidade, chame distancia.
- FOTOS: use para identificar equipamento, marca, modelo, potência e estado (ex.: motobomba 1cv, filtro, bomba de calor). Escreva o que viu em "visto_nas_fotos". Se a foto não deixa claro, diga em faltando. Não invente modelo.
- PREÇO DE PARTIDA: ler_regras traz precos_de_partida (o menor preço de cada serviço). Se o serviço for um deles, passe a chave em preco_partida ao chamar calcular_preco — a ferramenta garante que o preço não fique abaixo.
- Aplique o checklist: pense em diagnóstico, teste, material, ajudante, pedágio, alimentação, descarte, garantia, pernoite. O que couber vira item em extras[{n,v}].
- descricao_servico SEMPRE como instalação, manutenção ou substituição de EQUIPAMENTO. NUNCA escreva "hidráulica" nem "instalação elétrica".
- Material que a Fluxa fornece vai no campo material (à parte), não no preço de mão de obra.
- alertas: inclua quando — preço abaixo do mínimo, cidade fora da área, dia acima de 8h (risco de pernoite), custo de uma volta de garantia em serviço longe, equipamento fornecido pela Fluxa.
- NÃO fale CPF.

SAÍDA: quando terminar, responda SOMENTE um objeto JSON (sem markdown, sem texto antes/depois) com os campos:
{"transcricao","cliente","cidade","bairro","tipo_servico","equipamentos","visto_nas_fotos","quem_fornece"("cliente"|"fluxa"),"descricao_servico","tempo_horas","justificativa_tempo","km_ida","extras":[{"n","v"}],"material","pagamento","minimo","preco","alertas":[...],"mensagem_cliente","faltando":[...]}
minimo e preco DEVEM ser os valores retornados por calcular_preco. faltando = perguntas sobre o que você não conseguiu deduzir do áudio.`;

const TOOLS = [{
  functionDeclarations: [
    { name: "ler_regras", description: "Retorna a config de precificação da empresa, a área atendida e o checklist anti-erro.", parameters: { type: "object", properties: {} } },
    {
      name: "calcular_preco",
      description: "Calcula hora, base, mínimo e preço pela regra oficial. Única fonte de valores.",
      parameters: {
        type: "object",
        properties: {
          tempo_horas: { type: "number", description: "Horas estimadas de trabalho no serviço." },
          km_ida: { type: "number", description: "Km só de ida (Itapema → local). O cálculo dobra para ida e volta." },
          extras: { type: "array", description: "Custos extras avulsos.", items: { type: "object", properties: { n: { type: "string" }, v: { type: "number" } } } },
          material: { type: "number", description: "Valor do material que a Fluxa fornece (fica à parte do preço)." },
          preco_partida: { type: "string", description: "Chave do preço de partida (de ler_regras.precos_de_partida) quando o serviço for um deles. Vazio se não for." },
        },
        required: ["tempo_horas", "km_ida"],
      },
    },
    {
      name: "buscar_historico",
      description: "Orçamentos e OS parecidos (tempo real via duracao_min, valor, status) para estimar tempo e comparar preço.",
      parameters: { type: "object", properties: { tipo_servico: { type: "string" }, cidade: { type: "string" } } },
    },
    {
      name: "distancia",
      description: "Km de Itapema até a cidade/bairro. Se não tiver certeza, devolve estimativa marcada para conferir.",
      parameters: { type: "object", properties: { cidade: { type: "string" }, bairro: { type: "string" } }, required: ["cidade"] },
    },
  ],
}];

// Tabela simples de distâncias de Itapema (fase 1; fase 2 = API de rota).
const KM_ITAPEMA: Record<string, number> = {
  "itapema": 0, "porto belo": 12, "bombinhas": 25, "balneario camboriu": 20, "balneário camboriú": 20,
  "camboriu": 28, "camboriú": 28, "itajai": 35, "itajaí": 35, "tijucas": 30, "florianopolis": 70, "florianópolis": 70,
  "brusque": 55, "blumenau": 90, "navegantes": 45, "governador celso ramos": 55, "orleans": 225, "criciuma": 230, "criciúma": 230,
};
function estimarKm(cidade: string) {
  const c = (cidade || "").trim().toLowerCase();
  if (c in KM_ITAPEMA) return { km: KM_ITAPEMA[c], conferir: false };
  // fallback: estimativa grosseira, marcar para conferir
  return { km: 60, conferir: true };
}

function pisosDe(cfg: any) {
  return (Array.isArray(cfg?.pisos) ? cfg.pisos : [])
    .filter((p: any) => p && (+p.valor || 0) > 0)
    .map((p: any) => ({ chave: String(p.chave || ""), nome: String(p.nome || ""), valor: +p.valor || 0 }));
}

async function execTool(nome: string, args: any, ctx: { empresaId: string; cfg: any; ultimoCalc: any }) {
  if (nome === "ler_regras") {
    const { pisos: _p, ...prec } = ctx.cfg || {};
    return { precificacao: prec, precos_de_partida: pisosDe(ctx.cfg), area_atendida: AREA_ATENDIDA, checklist: CHECKLIST };
  }
  if (nome === "calcular_preco") {
    const r: any = calcularPreco(ctx.cfg, {
      tempoHoras: +args?.tempo_horas || 0,
      kmIda: +args?.km_ida || 0,
      extras: Array.isArray(args?.extras) ? args.extras : [],
      material: +args?.material || 0,
    });
    // Preço de partida: o preço nunca fica abaixo do "a partir de" do serviço.
    const chave = String(args?.preco_partida || "").trim();
    const piso = chave ? pisosDe(ctx.cfg).find((p: any) => p.chave === chave) : null;
    if (piso && r.preco < piso.valor) {
      r.preco_calculado = r.preco;
      r.preco = piso.valor;
      r.piso_aplicado = piso;
    }
    ctx.ultimoCalc = r;
    return r;
  }
  if (nome === "buscar_historico") {
    const tipo = (args?.tipo_servico || "").toString().slice(0, 40);
    const cidade = (args?.cidade || "").toString().slice(0, 40);
    const like = (s: string) => `%${s.replace(/[%_]/g, "")}%`;
    const out: any = { orcamentos: [], os: [] };
    try {
      let q = admin.from("orcamentos").select("cliente,local_servico,servicos,total,status,data_aprovacao").eq("empresa_id", ctx.empresaId).limit(6).order("data_criacao", { ascending: false });
      if (tipo) q = q.or(`servicos.ilike.${like(tipo)},local_servico.ilike.${like(tipo)}`);
      const { data } = await q;
      out.orcamentos = (data || []).map((o: any) => ({ cliente: o.cliente, local: o.local_servico, total: o.total, status: o.status, servicos: typeof o.servicos === "string" ? o.servicos.slice(0, 120) : JSON.stringify(o.servicos || "").slice(0, 120) }));
    } catch (_e) { /* defensivo */ }
    try {
      let q = admin.from("ordens_servico").select("cliente,local_servico,servicos,total,status,duracao_min").eq("empresa_id", ctx.empresaId).limit(6).order("data_criacao", { ascending: false });
      if (tipo) q = q.or(`servicos.ilike.${like(tipo)},local_servico.ilike.${like(tipo)}`);
      const { data } = await q;
      out.os = (data || []).map((o: any) => ({ cliente: o.cliente, local: o.local_servico, total: o.total, status: o.status, duracao_min: o.duracao_min, servicos: typeof o.servicos === "string" ? o.servicos.slice(0, 120) : JSON.stringify(o.servicos || "").slice(0, 120) }));
    } catch (_e) { /* defensivo */ }
    return out;
  }
  if (nome === "distancia") {
    return estimarKm(args?.cidade || "");
  }
  return { erro: "ferramenta desconhecida" };
}

// Modelos de reserva: quando o principal está sobrecarregado (503 no plano
// grátis), tenta outro "flash" que a chave enxerga. A lista vem da própria API
// (cache por instância), então não depende de adivinhar nome de modelo.
let _reservas: string[] | null = null;
async function modelosReserva(): Promise<string[]> {
  if (_reservas) return _reservas;
  try {
    const r = await fetch("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", { headers: { "x-goog-api-key": GEMINI_API_KEY }, signal: AbortSignal.timeout(8000) });
    const d = await r.json();
    const nomes: string[] = (d?.models || [])
      .filter((m: any) => (m.supportedGenerationMethods || []).includes("generateContent"))
      .map((m: any) => String(m.name || "").replace(/^models\//, ""))
      .filter((n: string) => /flash/.test(n) && !/image|tts|audio|live|embed|thinking-exp|preview-0[0-9]-/.test(n) && n !== MODELO);
    // "lite" primeiro (responde em segundos e quase nunca está sobrecarregado),
    // depois os flash normais; dentro de cada grupo, o mais novo primeiro.
    const ver = (n: string) => parseFloat((n.match(/gemini-(\d+(?:\.\d+)?)/) || [])[1] || "0");
    nomes.sort((a, b) => {
      const la = a.includes("lite") ? 0 : 1, lb = b.includes("lite") ? 0 : 1;
      if (la !== lb) return la - lb;
      return ver(b) - ver(a);
    });
    _reservas = nomes.filter((n) => !/latest/.test(n)).slice(0, 4);
  } catch (_e) {
    _reservas = [];
  }
  return _reservas;
}

// Chama o Gemini. Fica no modelo que já está respondendo; se ele falhar
// (503/429/500/timeout), tenta de novo uma vez e depois passa pro reserva.
// Respeita um prazo total pra não estourar o limite da função (150 s).
async function gemini(contents: any[], estado: { modelo: string; prazo: number }) {
  const payload = {
    systemInstruction: { parts: [{ text: SYSTEM }] },
    contents,
    tools: TOOLS,
    generationConfig: { temperature: 0.2 },
  };
  const fila = [estado.modelo, ...(await modelosReserva()).filter((m) => m !== estado.modelo)];
  if (!fila.includes(MODELO)) fila.push(MODELO);
  let ultimoErro = "";
  // Duas voltas pela fila; em cada modelo, uma tentativa só (erro → próximo na hora).
  for (let volta = 0; volta < 2; volta++) {
  for (const modelo of fila) {
    {
      const resta = estado.prazo - Date.now();
      if (resta < 8000) throw new Error("A IA está sobrecarregada agora (503) — tente de novo em instantes. [" + ultimoErro + "]");
      const url = `https://generativelanguage.googleapis.com/v1beta/models/${modelo}:generateContent`;
      let r: Response;
      try {
        r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": GEMINI_API_KEY }, body: JSON.stringify(payload), signal: AbortSignal.timeout(Math.min(30000, resta - 3000)) });
      } catch (_e) {
        ultimoErro = modelo + ": tempo esgotado";
        continue;
      }
      if (r.status === 404 || r.status === 503 || r.status === 429 || r.status === 500) {
        ultimoErro = modelo + ": " + r.status;
        continue;
      }
      const data = await r.json();
      if (!r.ok) {
        // 400 ao trocar de modelo no meio da conversa (assinatura de raciocínio): tenta o próximo
        ultimoErro = modelo + ": " + r.status + " " + JSON.stringify(data).slice(0, 200);
        if (modelo !== estado.modelo) continue;
        throw new Error("Gemini " + r.status + ": " + JSON.stringify(data).slice(0, 300));
      }
      estado.modelo = modelo;
      return data;
    }
  }
  if (volta === 0) await new Promise((res) => setTimeout(res, 2000));
  }
  throw new Error("A IA está sobrecarregada agora (503) — tente de novo em instantes. [" + ultimoErro + "]");
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ error: "method not allowed" }, 405);

  // ── Auth: JWT do usuário + checa membro da empresa ──
  const authHeader = req.headers.get("authorization") || "";
  if (!authHeader.startsWith("Bearer ")) return json({ error: "não autorizado" }, 401);
  const anon = createClient(SUPABASE_URL, ANON_KEY, { global: { headers: { Authorization: authHeader } } });
  const { data: u, error: ue } = await anon.auth.getUser();
  if (ue || !u?.user) return json({ error: "não autorizado" }, 401);

  let body: any;
  try { body = await req.json(); } catch { return json({ error: "body inválido" }, 400); }
  const audioB64 = body?.audio_base64;
  const mime = body?.mime || "audio/webm";
  const texto = (body?.texto || "").toString().slice(0, 4000);
  // Fotos: até 4, só imagem, cada uma até ~2,5 MB em base64 (o app já comprime).
  const fotos = (Array.isArray(body?.fotos) ? body.fotos : [])
    .filter((f: any) => f && typeof f.data === "string" && f.data.length < 3_500_000 && /^image\/(jpeg|png|webp)$/.test(f.mime || "image/jpeg"))
    .slice(0, 4);
  if (!audioB64 && !texto && !fotos.length && !body?.diag) return json({ error: "mande áudio, texto ou foto" }, 400);
  const t0 = Date.now();

  // empresa do usuário (confere membro)
  const { data: mem } = await admin.from("membros").select("empresa_id,perfil").eq("user_id", u.user.id).limit(1).maybeSingle();
  if (!mem?.empresa_id) return json({ error: "usuário sem empresa" }, 403);
  const empresaId = mem.empresa_id as string;
  if (mem.perfil !== "gestor" && mem.perfil !== "master") return json({ error: "só gestor gera orçamento" }, 403);

  // Diagnóstico (só gestor): lista os modelos que a chave enxerga.
  if (body?.diag === "modelos") {
    try {
      const r = await fetch("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", { headers: { "x-goog-api-key": GEMINI_API_KEY }, signal: AbortSignal.timeout(15000) });
      const d = await r.json();
      return json({ status: r.status, reserva: await modelosReserva(), modelos: (d?.models || []).filter((m: any) => (m.supportedGenerationMethods || []).includes("generateContent")).map((m: any) => m.name) });
    } catch (e) { return json({ error: String(e) }); }
  }
  // Diagnóstico (só gestor): mede cada modelo com uma pergunta curta.
  if (body?.diag === "ping") {
    const lista = [MODELO, ...(await modelosReserva()), ...(Array.isArray(body?.extra) ? body.extra.map(String).slice(0, 4) : [])];
    const out: any[] = [];
    await Promise.all(lista.map(async (m) => {
      const t = Date.now();
      try {
        const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${m}:generateContent`, { method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": GEMINI_API_KEY }, body: JSON.stringify({ contents: [{ role: "user", parts: [{ text: "Responda só: ok" }] }] }), signal: AbortSignal.timeout(40000) });
        const d = await r.text();
        out.push({ m, status: r.status, ms: Date.now() - t, txt: d.slice(0, 120) });
      } catch (e) { out.push({ m, erro: String(e), ms: Date.now() - t }); }
    }));
    return json({ out });
  }

  const { data: emp } = await admin.from("empresas").select("config").eq("id", empresaId).maybeSingle();
  const cfg = (emp?.config?.precificacao) || {};
  if (!cfg.retirada) return json({ error: "precificação não configurada (Gestão → Precificação)" }, 400);

  // ── Conteúdo inicial: áudio (ou texto) ──
  const partsUser: any[] = [];
  if (audioB64) partsUser.push({ inlineData: { mimeType: mime, data: audioB64 } });
  for (const f of fotos) partsUser.push({ inlineData: { mimeType: f.mime || "image/jpeg", data: f.data } });
  const origem = [audioB64 ? "áudio" : "", texto ? "texto" : "", fotos.length ? (fotos.length + " foto(s)") : ""].filter(Boolean).join(" + ");
  partsUser.push({ text: (texto ? ("Serviço (texto do gestor): " + texto + "\n") : "") + "Monte o rascunho de orçamento a partir de: " + origem + "." });
  const contents: any[] = [{ role: "user", parts: partsUser }];

  // ── Loop de function calling (máx 7 rodadas) ──
  const ctx = { empresaId, cfg, ultimoCalc: null as any };
  const estado = { modelo: MODELO, prazo: t0 + 135000 };
  try {
    for (let i = 0; i < 7; i++) {
      const data = await gemini(contents, estado);
      const cand = data?.candidates?.[0];
      const parts = cand?.content?.parts || [];
      const calls = parts.filter((p: any) => p.functionCall).map((p: any) => p.functionCall);
      if (calls.length) {
        contents.push({ role: "model", parts });
        const respParts: any[] = [];
        for (const c of calls) {
          const resultado = await execTool(c.name, c.args || {}, ctx);
          respParts.push({ functionResponse: { name: c.name, response: { resultado } } });
        }
        contents.push({ role: "user", parts: respParts });
        continue;
      }
      // sem function call → é a resposta final (JSON do rascunho)
      const txt = parts.map((p: any) => p.text || "").join("").trim();
      let rascunho: any;
      try {
        const limpo = txt.replace(/^```json\s*/i, "").replace(/^```\s*/i, "").replace(/```\s*$/i, "").trim();
        rascunho = JSON.parse(limpo);
      } catch (_e) {
        return json({ erro_parse: true, texto_bruto: txt.slice(0, 2000) }, 200);
      }
      // Garantia: mínimo e preço SEMPRE vêm da última conta da ferramenta,
      // nunca de um número escrito pela IA.
      const alertas: string[] = Array.isArray(rascunho.alertas) ? rascunho.alertas.map(String) : [];
      const calc = ctx.ultimoCalc;
      if (calc) {
        rascunho.minimo = calc.minimo;
        rascunho.preco = calc.preco;
        if (calc.piso_aplicado) {
          alertas.unshift(`A conta deu ${calc.preco_calculado.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })}, abaixo do preço de partida de "${calc.piso_aplicado.nome}". Subi pra ${calc.preco.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })}.`);
        }
      } else {
        rascunho.minimo = 0;
        rascunho.preco = 0;
        alertas.unshift("A IA não chegou a calcular o preço. Preencha o valor na mão.");
      }
      rascunho.alertas = alertas;
      return json({ ok: true, rascunho, segundos: Math.round((Date.now() - t0) / 1000), fotos: fotos.length, modelo: estado.modelo });
    }
    return json({ error: "o agente não concluiu (muitas rodadas)" }, 200);
  } catch (e) {
    return json({ error: String((e as Error)?.message || e) }, 200);
  }
});
