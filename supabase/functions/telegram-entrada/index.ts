// telegram-entrada — bot de gastos da Fluxa (@contas_sorriso_bot), grupo "Gastos diários".
//
// SEPARADO DO APP. Fonte de verdade = caixa_entrada. O widget "Minhas contas" lê
// caixa_entrada direto (status completo, só leitura) — NÃO mexer nos nomes das colunas.
//
// PADRÃO = TEXTO (decisão do Marcos, jan/2027): a IA não lê mais foto (dava muita dor de cabeça /
// timeout / 503). Foto/PDF chega -> guarda como COMPROVANTE junto do gasto e o bot PERGUNTA o valor.
// O bot é ASSISTENTE: lê a mensagem de texto, entende o que
// veio e pergunta SÓ o que faltar (forma de pagamento / parcelas / pessoal ou empresa /
// insumo ou revenda / qual orçamento) — por botão OU texto. No fim grava o gasto.
//
// Integração com o sistema, ao fechar um gasto de EMPRESA (uma vez só, com vínculo ao id):
//   - insumo            -> despesas (N linhas = N parcelas, modelo delta71; compra_id=tg_<id>)
//   - revenda + orçamento-> orcamentos.custos_servico (sem despesa, p/ não contar 2x)
//   - revenda sem orçam. -> não grava (fica pendente p/ o Marcos vincular)
//   - PESSOAL           -> nunca sai da caixa_entrada
//
// Segredos: TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET, TELEGRAM_CHAT_ID, GEMINI_API_KEY.

import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const BOT = Deno.env.get("TELEGRAM_BOT_TOKEN") || "";
const SECRET = Deno.env.get("TELEGRAM_WEBHOOK_SECRET") || "";
const CHAT = Deno.env.get("TELEGRAM_CHAT_ID") || "";
const GEMINI = Deno.env.get("GEMINI_API_KEY") || "";
const ANTHROPIC = Deno.env.get("ANTHROPIC_API_KEY") || "";
const IA_MODELO = Deno.env.get("ANTHROPIC_MODELO") || "claude-haiku-5-5";
const SB_URL = Deno.env.get("SUPABASE_URL")!;
const SB_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const admin = createClient(SB_URL, SB_KEY);

const EMPRESA = "1b2b5a31-6af9-4a9e-b888-e41091f958f7";
const WEBHOOK_URL = "https://auoklaiffalbdgazrbdu.supabase.co/functions/v1/telegram-entrada";
const PDF_MAX = 1024 * 1024;

const json = (o: unknown, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json" } });
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const norm = (s: string) => (s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

// ───────────────────────────────── Telegram ─────────────────────────────────
const apiUrl = (m: string) => `https://api.telegram.org/bot${BOT}/${m}`;
async function tg(method: string, body: Record<string, unknown>) {
  try {
    const r = await fetch(apiUrl(method), {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    return await r.json();
  } catch (e) { console.warn("[tg]", method, (e as Error)?.message || e); return null; }
}
const b = (text: string, data: string) => ({ text, callback_data: data });
function linhas<T>(arr: T[], n: number): T[][] {
  const out: T[][] = [];
  for (let i = 0; i < arr.length; i += n) out.push(arr.slice(i, i + n));
  return out;
}
const responder = (text: string, replyTo?: number, keyboard?: unknown[][]) =>
  tg("sendMessage", { chat_id: CHAT, text, reply_to_message_id: replyTo,
    reply_markup: keyboard ? { inline_keyboard: keyboard } : undefined });
const tirarBotoes = (msgId: number) =>
  tg("editMessageReplyMarkup", { chat_id: CHAT, message_id: msgId, reply_markup: { inline_keyboard: [] } });
const editarTexto = (msgId: number, text: string) =>
  tg("editMessageText", { chat_id: CHAT, message_id: msgId, text });
const answerCb = (id: string, text?: string) =>
  tg("answerCallbackQuery", { callback_query_id: id, text });

async function baixarArquivo(fileId: string): Promise<string> {
  const g = await fetch(apiUrl(`getFile?file_id=${encodeURIComponent(fileId)}`));
  const gj = await g.json();
  if (!gj.ok) throw new Error("getFile: " + (gj.description || g.status));
  const f = await fetch(`https://api.telegram.org/file/bot${BOT}/${gj.result.file_path}`);
  if (!f.ok) throw new Error("download: " + f.status);
  const buf = new Uint8Array(await f.arrayBuffer());
  let bin = ""; const chunk = 0x8000;
  for (let i = 0; i < buf.length; i += chunk) bin += String.fromCharCode(...buf.subarray(i, i + chunk));
  return btoa(bin);
}
function escolherFoto(fotos: any[]): any {
  const cabem = fotos.filter((p) => (p.width || 0) <= 1280);
  if (cabem.length) return cabem.reduce((a, b2) => (a.width >= b2.width ? a : b2));
  return fotos.reduce((a, b2) => (a.width <= b2.width ? a : b2));
}

// ───────────────────────────── Config / sistema ─────────────────────────────
async function cartoes(): Promise<string[]> {
  try {
    const { data } = await admin.from("caixa_config").select("valor")
      .eq("empresa_id", EMPRESA).eq("chave", "cartoes").maybeSingle();
    return Array.isArray(data?.valor) ? data!.valor as string[] : [];
  } catch { return []; }
}
async function aprenderCartao(nome: string): Promise<string[]> {
  const atual = await cartoes();
  const n = (nome || "").trim();
  if (!n || atual.some((c) => c.toLowerCase() === n.toLowerCase())) return atual;
  const novo = [...atual, n];
  await admin.from("caixa_config").upsert(
    { empresa_id: EMPRESA, chave: "cartoes", valor: novo, atualizado_em: new Date().toISOString() },
    { onConflict: "empresa_id,chave" });
  return novo;
}
async function orcamentosAbertos() {
  try {
    const { data } = await admin.from("orcamentos").select("id,numero,cliente,total,status")
      .eq("empresa_id", EMPRESA).in("status", ["aprovado", "pendente"])
      .order("numero", { ascending: false }).limit(6);
    return data || [];
  } catch { return []; }
}
async function lojaFluxa(): Promise<string | null> {
  try {
    const { data } = await admin.from("lojas").select("id").eq("empresa_id", EMPRESA).limit(1);
    return data && data[0] ? data[0].id : null;
  } catch { return null; }
}
// casa um texto com um cartão conhecido (todas as palavras presentes, sem ambiguidade)
function cartaoMatch(texto: string, cards: string[]): string | null {
  const t = norm(texto);
  const exato = cards.find((c) => norm(c) === t);
  if (exato) return exato;
  const cand = cards.filter((c) => {
    const ws = norm(c).split(/\s+/).filter((w) => w.length >= 3);
    return ws.length && ws.every((w) => t.includes(w));
  });
  return cand.length === 1 ? cand[0] : null;
}

// ───────────── IA: Claude (Anthropic) principal, Gemini de reserva ────────────
function promptIA(cards: string[]): string {
  return `Você extrai os dados de UM gasto a partir de uma mensagem curta de texto. Responda SOMENTE um JSON, sem texto fora dele:
{"valor": número ou null, "descricao": texto ou null, "cartao": texto ou null, "forma": "cartao"|"pix"|"dinheiro"|"debito"|null, "parcelas": número ou null, "tipo": "pessoal"|"empresa"|null, "subtipo": "insumo"|"revenda"|null}
Regras:
- valor: TOTAL pago em reais (ex 85.5). NÃO confunda com final de cartão, data, CNPJ, troco ou quantidade. Se não der, null.
- descricao: resumo curto (estabelecimento ou o que foi comprado).
- forma/cartao: se citar Pix/dinheiro/débito, ponha em forma. Se citar cartão, forma="cartao" e case com esta lista quando fizer sentido: ${JSON.stringify(cards)} (cartão fora da lista, devolva como veio). Se não citar, null.
- parcelas: 1 se à vista; N se parcelado; null se não disser. Só no cartão.
- tipo: "empresa" se for de trabalho; "pessoal" se for da casa/pessoal; null se não der.
- subtipo: só quando tipo="empresa". "insumo"=consumo pra trabalhar (combustível, material hidráulico/elétrico, fios, areia). "revenda"=equipamento/peça comprada pra vender num serviço (cabeçote, motobomba, bomba de calor, aquecedor). null se não der.`;
}
function extrairJSON(t: string | null): any | null {
  if (!t) return null;
  const a = t.indexOf("{"); const b = t.lastIndexOf("}");
  if (a < 0 || b <= a) return null;
  try { return JSON.parse(t.slice(a, b + 1)); } catch { return null; }
}
const eRetentavel = (s: number) => s === 429 || s === 529 || s >= 500;

// SÓ TEXTO. Timeout por tentativa (AbortSignal) pra NUNCA pendurar a função:
// sem isso, uma conexão presa do Gemini estoura o limite de 150s do request e
// a função morre sem gravar nada (aconteceu com o id 13). Retry curto; se falhar,
// o leitor local cobre (e o que faltar o bot pergunta).
const GEMINI_TIMEOUT = 8000;
async function extrairIAgemini(texto: string | null, cards: string[]) {
  const body = JSON.stringify({ contents: [{ parts: [{ text: promptIA(cards) + "\n\nMensagem: " + (texto || "") }] }], generationConfig: { temperature: 0, responseMimeType: "application/json" } });
  let ultimo = "gemini falhou";
  for (let tent = 0; tent < 3; tent++) {
    try {
      const r = await fetch("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent", {
        method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": GEMINI },
        body, signal: AbortSignal.timeout(GEMINI_TIMEOUT),
      });
      if (eRetentavel(r.status)) { ultimo = "gemini " + r.status; if (tent < 2) { await sleep(700 * (tent + 1)); continue; } return { _erro: ultimo }; }
      const j = await r.json();
      const obj = extrairJSON(j?.candidates?.[0]?.content?.parts?.[0]?.text);
      if (!obj) return { _erro: "gemini sem texto", _resp: JSON.stringify(j).slice(0, 200) };
      return obj;
    } catch (e) {
      ultimo = "gemini " + String((e as Error)?.message || e).slice(0, 100); // inclui timeout (AbortError)
      if (tent < 2) { await sleep(700 * (tent + 1)); continue; }
      return { _erro: ultimo };
    }
  }
  return { _erro: ultimo };
}

// SÓ TEXTO — foto não é lida por IA (decisão: padrão escrito). Sem chave, ou falhando, o leitor local cobre.
async function extrairIA(texto: string | null, cards: string[]) {
  if (!texto) return { _erro: "sem texto" };
  if (GEMINI) return await extrairIAgemini(texto, cards);
  return { _erro: "sem IA configurada" };
}

// ───────────── Leitor local (instantâneo, não depende da IA) ─────────────
const CARD_KW = /nubank|santander|mercado|livre|itau|bradesco|caixa|inter|c6|visa|master|elo|cart[ao]|final|\*{2,}/;
// converte número BR em float (1.234,56 -> 1234.56; 1.234 -> 1234; 85,5 -> 85.5)
function brToNum(s: string): number | null {
  let v = (s || "").replace(/\s/g, "");
  if (v.includes(",")) v = v.replace(/\./g, "").replace(",", ".");
  else if (/\.\d{3}\b/.test(v)) v = v.replace(/\./g, "");
  const n = parseFloat(v);
  return isNaN(n) ? null : n;
}
// "Nx de V" / "em N vezes de V" / "N parcelas de V" -> total = N × V (#3: "10x de 50" = 500)
function parcelaDeValor(low: string): { parcelas: number; valorTotal: number } | null {
  let m = low.match(/(\d{1,2})\s*(?:x|vezes|parcelas?)\s*de\s+(?:r\$\s*)?(\d[\d.,]*)/);
  if (!m) m = low.match(/em\s+(\d{1,2})\s*(?:x|vezes)?\s*de\s+(?:r\$\s*)?(\d[\d.,]*)/);
  if (!m) return null;
  const n = parseInt(m[1]); const pv = brToNum(m[2]);
  if (!n || n < 1 || n > 60 || pv == null) return null;
  return { parcelas: n, valorTotal: Math.round(pv * n * 100) / 100 };
}
// valor esperto: ignora parcela, data, quantidade e final de cartão; na dúvida deixa null
function valorLocal(low: string): number | null {
  const conv = brToNum;
  // 1) valor com marca de dinheiro (R$ / reais / decimais)
  const money: number[] = [];
  const reMoney = /r\$\s*([\d.]+(?:,\d{2})?)|(\d{1,3}(?:\.\d{3})+,\d{2})\b|([\d]+,\d{2})\b|(\d+)\s*reais/gi;
  let m: RegExpExecArray | null;
  while ((m = reMoney.exec(low))) { const v = conv(m[1] || m[2] || m[3] || m[4] || ""); if (v != null) money.push(v); }
  if (money.length === 1) return money[0];
  if (money.length > 1) return null;
  // 2) sem marca: tira parcelas, datas, quantidades; separa finais de cartão
  const s = low
    .replace(/\d{1,2}\/\d{1,2}(?:\/\d{2,4})?/g, " ")            // datas
    .replace(/\d+\s*x\b/g, " ").replace(/\bem\s*\d+/g, " ")      // parcelas
    .replace(/\d+\s*vezes/g, " ").replace(/\d+\s*parc\w*/g, " ")
    .replace(/\d+\s*(un|und|unid|pc|pcs|pecas?|kg|g|l|m|cx|caixas?)\b/g, " "); // quantidades
  const toks = s.split(/\s+/);
  const nums: { v: number; cardEnd: boolean }[] = [];
  for (let i = 0; i < toks.length; i++) {
    if (!/^\d{1,3}(?:\.\d{3})+$|^\d+$/.test(toks[i])) continue;
    const v = conv(toks[i]); if (v == null) continue;
    const digits = toks[i].replace(/\D/g, "");
    const prev = norm((toks[i - 1] || "") + " " + (toks[i - 2] || ""));
    const cardEnd = digits.length === 4 && CARD_KW.test(prev);
    nums.push({ v, cardEnd });
  }
  // só um número e ele parece final de cartão → na dúvida, null (pergunta o valor)
  const pool = nums.filter((x) => !x.cardEnd);
  if (pool.length === 1) return pool[0].v;
  return null;
}
function formaLocal(lown: string): { forma?: string; parcelas?: number } {
  if (/\bpix\b/.test(lown)) return { forma: "pix", parcelas: 1 };
  if (/\bdinheiro\b|\bespecie\b|em maos/.test(lown)) return { forma: "dinheiro", parcelas: 1 };
  if (/\bdebito\b|no debito/.test(lown)) return { forma: "debito", parcelas: 1 };
  return {};
}
function parseLocal(texto: string | null, cards: string[]) {
  const out: any = {};
  if (!texto) return out;
  const low = texto.toLowerCase();
  const lown = norm(low);
  // "Nx de V" -> total = N×V + N parcelas (#3); senão valor normal + parcela só com marca clara (#1)
  const pdv = parcelaDeValor(low);
  if (pdv) { out.valor = pdv.valorTotal; out.parcelas = pdv.parcelas; }
  else {
    const v = valorLocal(low); if (v != null) out.valor = v;
    const p = parseParcelasMarcada(low); if (p != null) out.parcelas = p;
  }
  const f = formaLocal(lown); if (f.forma) { out.forma = f.forma; if (f.parcelas != null) out.parcelas = f.parcelas; }
  const c = cartaoMatch(texto, cards); if (c) { out.cartao = c; out.forma = "cartao"; }
  if (/revend|revender|\bvender\b|pra vender|cabec|motobomb|aquece|bomba de calor|trocador/.test(lown)) { out.tipo = "empresa"; out.subtipo = "revenda"; }
  else if (/insum|combust|gasolin|\bdiesel\b|hidraul|eletric|\bfios?\b|\bareia\b|\bcano\b|conex/.test(lown)) { out.tipo = "empresa"; out.subtipo = "insumo"; }
  else if (/pessoal|pessoais|da casa|minha casa|farmac|comida|remedio/.test(lown)) { out.tipo = "pessoal"; }
  out.descricao = texto.trim().slice(0, 80);
  return out;
}

// ───────────────────────── Interpretar respostas ─────────────────────────
function parseValor(t: string): number | null {
  const m = (t || "").replace(/r\$/i, "").match(/-?\d{1,3}(?:[.\s]\d{3})*(?:,\d+)?|-?\d+(?:[.,]\d+)?/);
  if (!m) return null;
  let s = m[0].replace(/\s/g, "");
  if (s.includes(",")) s = s.replace(/\./g, "").replace(",", ".");
  const v = parseFloat(s);
  return isNaN(v) ? null : v;
}
// parcelas COM marca clara (à vista / 3x / em 3 vezes / 3 parcelas). SEM número solto —
// senão "60 pedágio nubank fluxa" viraria 60 parcelas (#1). Usado ao ler um gasto novo.
function parseParcelasMarcada(t: string): number | null {
  const s = (t || "").toLowerCase();
  if (/(à|a)\s*vista|avista|1x\b|uma vez/.test(s)) return 1;
  const m = s.match(/(\d{1,2})\s*x\b|em\s*(\d{1,2})\s*(?:x|vezes)|(\d{1,2})\s*vezes|(\d{1,2})\s*parc/);
  if (m) { const n = parseInt(m[1] || m[2] || m[3] || m[4]); if (n >= 1 && n <= 60) return n; }
  return null;
}
// resposta à pergunta de parcelas: aceita marca OU número solto, mas só se a msg for SÓ o número.
function parseParcelasResposta(t: string): number | null {
  const marc = parseParcelasMarcada(t);
  if (marc != null) return marc;
  const s = (t || "").trim();
  if (/^\d{1,2}$/.test(s)) { const n = parseInt(s); if (n >= 1 && n <= 60) return n; }
  return null;
}
// a msg parece um GASTO NOVO? (tem valor E descrição) — aí não é resposta a uma pergunta (#2)
const STOP_DESC = new Set(["pix", "dinheiro", "debito", "credito", "especie", "vista", "avista", "vezes", "vez",
  "reais", "real", "cartao", "parcelas", "parcela", "pessoal", "pessoais", "empresa", "insumo", "revenda",
  "da", "de", "do", "no", "na", "em", "a", "o", "com", "pra", "pro", "foi", "e"]);
function ehGastoNovo(texto: string, cards: string[]): boolean {
  const low = (texto || "").toLowerCase();
  const temValor = valorLocal(low) != null || parcelaDeValor(low) != null;
  if (!temValor) return false;
  const lown = norm(low);
  const palavrasCartao = new Set(cards.flatMap((c) => norm(c).split(/\s+/)).filter((w) => w.length >= 3));
  // tem alguma palavra de descrição (alfabética, >=3, fora das stopwords e dos nomes de cartão)?
  const temDescricao = (lown.match(/[a-z]{3,}/g) || []).some((w) => !STOP_DESC.has(w) && !palavrasCartao.has(w));
  return temDescricao;
}
// um texto "parece" resposta pro campo aberto? (senão, é gasto novo)
function pareceResposta(campo: string, texto: string, cards: string[]): boolean {
  const t = (texto || "").trim(); const low = norm(t);
  if (campo === "valor") return /^\s*r?\$?\s*\d[\d.,\s]*(reais)?\s*$/i.test(t) && parseValor(t) != null;
  if (campo === "cartao_outro") return true;
  if (campo === "forma") return /^(pix|dinheiro|debito)\b/.test(low) || cartaoMatch(t, cards) != null;
  if (campo === "parcelas" || campo === "parcelas_outro") return parseParcelasResposta(low) != null;
  if (campo === "tipo") return /\b(pessoal|empresa|casa|trabalho|fluxa|minha|meu)\b/.test(low);
  if (campo === "subtipo") return /\b(insumo|revenda|vender|venda|consumo|material|cabe|combust)\b/.test(low);
  return false;
}
async function aplicarResposta(e: any, campo: string, texto: string): Promise<boolean> {
  const t = (texto || "").trim(); const low = norm(t); const patch: Record<string, unknown> = {};
  if (campo === "valor") {
    const v = parseValor(t); if (v == null) { await responder("Não peguei o valor. Me manda só o número (ex: 120 ou 85,50)."); return false; }
    patch.valor = v;
  } else if (campo === "forma") {
    if (/^pix\b/.test(low)) { patch.forma = "pix"; patch.parcelas = 1; patch.cartao = null; }
    else if (/^dinheiro\b/.test(low)) { patch.forma = "dinheiro"; patch.parcelas = 1; patch.cartao = null; }
    else if (/^debito\b/.test(low)) { patch.forma = "debito"; patch.parcelas = 1; patch.cartao = null; }
    else { const c = cartaoMatch(t, await cartoes()); if (!c) { await responder("Não reconheci. Toca num dos botões (ou \"Outro cartão\" pra cadastrar um novo)."); return false; } patch.forma = "cartao"; patch.cartao = c; }
  } else if (campo === "cartao_outro") {
    if (!t) { await responder("Me escreve o nome do cartão."); return false; }
    await aprenderCartao(t); patch.forma = "cartao"; patch.cartao = t;
  } else if (campo === "parcelas" || campo === "parcelas_outro") {
    const n = parseParcelasResposta(t); if (n == null) { await responder("Quantas vezes? Escreve o número (ou 'à vista')."); return false; } patch.parcelas = n;
  } else if (campo === "tipo") {
    patch.tipo = /empres|trabalh|servi|fluxa/.test(low) ? "empresa" : /pessoa|casa|minha|meu/.test(low) ? "pessoal" : null;
    if (!patch.tipo) { await responder("É pessoal ou da empresa?"); return false; }
  } else if (campo === "subtipo") {
    patch.subtipo = /revend|vender|venda|cabe|motobomb|aquece|bomba/.test(low) ? "revenda" : /insum|consum|combust|material|hidrau|eletr/.test(low) ? "insumo" : null;
    if (!patch.subtipo) { await responder("Foi insumo ou material de revenda?"); return false; }
  } else return false;
  Object.assign(e, patch);
  await admin.from("caixa_entrada").update({ ...patch, pergunta_campo: null }).eq("id", e.id);
  return true;
}

// ───────────────────────────── Fluxo de perguntas ─────────────────────────────
function faltando(e: any): string | null {
  if (e.valor == null) return "valor";
  if (!e.forma) return "forma";
  if (e.forma === "cartao" && e.parcelas == null) return "parcelas";
  if (!e.tipo) return "tipo";
  if (e.tipo === "empresa" && !e.subtipo) return "subtipo";
  if (e.tipo === "empresa" && e.subtipo === "revenda" && !e.orcamento_id && !e.sem_orcamento) return "orcamento";
  return null;
}
async function perguntar(e: any, campo: string) {
  let text = ""; let kb: any[][] | undefined; const id = e.id;
  if (campo === "valor") {
    text = (e.arquivo_tipo === "photo" || e.arquivo_tipo === "pdf" || e.arquivo_tipo === "documento")
      ? "📷 Recebi o comprovante (guardo junto com o gasto). Me manda o valor (ex: 85,50)."
      : "Quanto foi? Me manda o valor (ex: 85,50).";
  } else if (campo === "forma") {
    const cards = await cartoes();
    text = "Como pagou?";
    kb = linhas(cards.map((c, i) => b(c, `k|${id}|${i}`)), 2);
    kb.push([b("Pix", `f|${id}|pix`), b("Dinheiro", `f|${id}|din`), b("Débito", `f|${id}|deb`)]);
    kb.push([b("Outro cartão", `k|${id}|x`)]);
  } else if (campo === "parcelas") {
    text = "Em quantas vezes no cartão?";
    kb = [
      [b("À vista", `p|${id}|1`), b("2x", `p|${id}|2`), b("3x", `p|${id}|3`)],
      [b("4x", `p|${id}|4`), b("6x", `p|${id}|6`), b("10x", `p|${id}|10`)],
      [b("12x", `p|${id}|12`), b("Outro", `p|${id}|m`)],
    ];
  } else if (campo === "tipo") {
    text = "É gasto pessoal ou da empresa?";
    kb = [[b("Pessoal", `t|${id}|p`), b("Empresa", `t|${id}|e`)]];
  } else if (campo === "subtipo") {
    text = "Na empresa: insumo (consumo/trabalho) ou material de revenda (pra vender)?";
    kb = [[b("Insumo", `s|${id}|i`), b("Revenda", `s|${id}|r`)]];
  } else if (campo === "orcamento") {
    const orcs = await orcamentosAbertos();
    text = "É material de revenda — de qual orçamento?";
    kb = orcs.map((o: any) =>
      [b(`#${o.numero ?? String(o.id).slice(0, 6)} ${o.cliente || ""} (R$ ${Math.round(o.total || 0)})`.slice(0, 60), `o|${id}|${o.id}`)]);
    kb.push([b("Nenhum / depois", `o|${id}|n`)]);
  }
  const msg = await responder(text, e.message_id, kb);
  const bmid = msg?.result?.message_id ?? null;
  await admin.from("caixa_entrada").update({ status: "perguntando", pergunta_campo: campo, bot_msg_id: bmid }).eq("id", id);
}

async function avancar(e: any) {
  const campo = faltando(e);
  if (!campo) return finalizar(e);
  return perguntar(e, campo); // foto sem valor cai aqui também: pergunta o valor (padrão escrito)
}

function rotuloForma(e: any): string {
  if (e.forma === "cartao") return (e.cartao || "cartão") + (e.parcelas && e.parcelas > 1 ? ` ${e.parcelas}x` : " à vista");
  if (e.forma === "pix") return "Pix";
  if (e.forma === "dinheiro") return "dinheiro";
  if (e.forma === "debito") return "débito";
  return "";
}
async function finalizar(e: any) {
  await sincronizarSistema(e); // grava/atualiza no sistema (idempotente)
  await admin.from("caixa_entrada")
    .update({ status: "completo", pergunta_campo: null, processado_em: new Date().toISOString() })
    .eq("id", e.id);
  const cat = e.tipo === "empresa" ? `empresa/${e.subtipo || "?"}` : "pessoal";
  const val = e.valor != null ? `R$ ${Number(e.valor).toFixed(2).replace(".", ",")}` : "";
  let linha = [e.descricao || "Gasto", val, rotuloForma(e), cat].filter(Boolean).join(" · ");
  if (e.sistema_destino === "custo") linha += " · no orçamento";
  else if (e.sistema_destino === "despesa") linha += " · lançado no sistema";
  else if (e.sistema_destino === "pendente") linha += " · (revenda sem orçamento — pendente)";
  // #7: gasto de empresa que DEVIA ir pro sistema mas falhou a gravação — avisa, não mente "lançado"
  else if (e.tipo === "empresa" && e._sincErro) linha += " · ⚠️ NÃO consegui lançar no sistema, confira";
  const extra = (e.arquivo_tipo === "photo" || e.arquivo_tipo === "pdf") ? " 📎 comprovante guardado" : "";
  const kb = [[b("✏️ Corrigir", `fix|${e.id}`), b("🗑 Apagar", `del|${e.id}`)]];
  await responder("✅ Anotado: " + linha + extra, e.message_id, kb);
}

// ──────────────── Integração: despesas / custos_servico ────────────────
// soma k meses a uma data YYYY-MM-DD, grudando no último dia do mês (#5: 31/01 +1 = 28/02, não 03/03)
function addMeses(iso: string, k: number): string {
  const [y, m, d] = iso.split("-").map(Number);
  const alvo = (m - 1) + k;                                   // mês alvo, base 0
  const ultimoDia = new Date(Date.UTC(y, alvo + 1, 0)).getUTCDate();
  return new Date(Date.UTC(y, alvo, Math.min(d, ultimoDia))).toISOString().slice(0, 10);
}
// data da compra no fuso America/Sao_Paulo (#4: gasto após 21h não pode pular pro dia seguinte, UTC)
function dataGasto(e: any): string {
  const src = e.enviado_em || e.criado_em || new Date().toISOString();
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit",
  }).format(new Date(src)); // en-CA => YYYY-MM-DD
}
// regras de fatura por cartão (fecha/vence) — moram no BANCO (nome do cartão é dado pessoal, não vai no repo)
async function faturaRegras(): Promise<Record<string, { fecha: number; vence: number }>> {
  try {
    const { data } = await admin.from("caixa_config").select("valor")
      .eq("empresa_id", EMPRESA).eq("chave", "cartoes_fatura").maybeSingle();
    const raw = (data?.valor && typeof data.valor === "object") ? data.valor as Record<string, any> : {};
    const out: Record<string, { fecha: number; vence: number }> = {};
    for (const k of Object.keys(raw)) {
      const r = raw[k];
      if (r && Number(r.fecha) >= 1 && Number(r.vence) >= 1) out[norm(k)] = { fecha: Number(r.fecha), vence: Number(r.vence) };
    }
    return out;
  } catch { return {}; }
}
// vencimento da fatura p/ uma compra no cartão; null se o cartão não tem regra conhecida
function vencimentoFatura(dataCompraISO: string, cartao: string | null, regras: Record<string, { fecha: number; vence: number }>): string | null {
  const cfg = regras[norm(cartao || "")];
  if (!cfg) return null;
  const [y, m, dd] = dataCompraISO.split("-").map(Number);
  const mesFecha = (dd <= cfg.fecha) ? m : m + 1;            // fatura que fecha DEPOIS da compra (1-based)
  const offset = (cfg.vence > cfg.fecha) ? 0 : 1;            // vence no mesmo mês do fechamento ou no seguinte
  const mesVence0 = (mesFecha - 1) + offset;                 // base 0, a partir de janeiro do ano y
  const ultimoDia = new Date(Date.UTC(y, mesVence0 + 1, 0)).getUTCDate();
  return new Date(Date.UTC(y, mesVence0, Math.min(cfg.vence, ultimoDia))).toISOString().slice(0, 10);
}
async function desfazerSistema(e: any) {
  try { await admin.from("despesas").delete().eq("empresa_id", EMPRESA).eq("compra_id", "tg_" + e.id); }
  catch (er) { console.warn("[undo-desp]", (er as Error)?.message || er); }
  if (e.orcamento_id) {
    try {
      const { data } = await admin.from("orcamentos").select("custos_servico").eq("id", e.orcamento_id).maybeSingle();
      let lista: any = data?.custos_servico;
      if (typeof lista === "string") { try { lista = JSON.parse(lista); } catch { lista = []; } }
      if (Array.isArray(lista)) {
        const nova = lista.filter((c: any) => c?.origem !== "tg:" + e.id);
        if (nova.length !== lista.length) await admin.from("orcamentos").update({ custos_servico: nova }).eq("id", e.orcamento_id);
      }
    } catch (er) { console.warn("[undo-custo]", (er as Error)?.message || er); }
  }
}
async function gravarDespesa(e: any) {
  const loja = await lojaFluxa();
  const regras = await faturaRegras();
  const n = e.forma === "cartao" ? Math.max(1, e.parcelas || 1) : 1;
  const total = Number(e.valor) || 0;
  const cent = Math.round(total * 100);
  const base = Math.floor(cent / n);
  const d0 = dataGasto(e);                                    // data da compra (BRT)
  // vencimento: no cartão = vencimento da fatura (#6); 1ª parcela pela regra, demais +1 mês cada.
  // sem regra de fatura conhecida, ou não-cartão = vence na data da compra.
  const venc1 = e.forma === "cartao" ? vencimentoFatura(d0, e.cartao, regras) : null;
  const compra = "tg_" + e.id;
  const foto = e.arquivo_tipo === "photo" ? e.arquivo_base64 : null;
  const rows: any[] = [];
  for (let i = 1; i <= n; i++) {
    const vc = i < n ? base : cent - base * (n - 1);
    const vencimento = venc1 ? addMeses(venc1, i - 1) : addMeses(d0, i - 1);
    rows.push({
      id: `${compra}_p${i}`, empresa_id: EMPRESA, loja_id: loja, natureza: "empresa", tipo: "Insumo",
      descricao: (e.descricao || "Gasto") + (n > 1 ? ` (${i}/${n})` : ""),
      forma: e.forma || "cartao", cartao: e.forma === "cartao" ? e.cartao : null,
      orcamento_id: e.orcamento_id || null, compra_id: compra, parcela_n: i, parcelas_total: n,
      valor: vc / 100, data: d0, vencimento, pago_por: "empresa", status: "pendente",
      foto_base64: i === 1 ? foto : null,
    });
  }
  const { error } = await admin.from("despesas").upsert(rows, { onConflict: "id" });
  if (error) throw error; // #7: não deixa dizer "lançado" sem ter gravado
}
async function gravarCusto(e: any) {
  const { data, error: selErr } = await admin.from("orcamentos").select("custos_servico").eq("id", e.orcamento_id).maybeSingle();
  if (selErr) throw selErr;
  let lista: any = data?.custos_servico;
  if (typeof lista === "string") { try { lista = JSON.parse(lista); } catch { lista = []; } }
  if (!Array.isArray(lista)) lista = [];
  lista = lista.filter((c: any) => c?.origem !== "tg:" + e.id);
  lista.push({ id: "tg_" + e.id, tipo: "peca", desc: e.descricao || "Material (revenda)", valor: Number(e.valor) || 0, data: dataGasto(e), origem: "tg:" + e.id });
  const { error } = await admin.from("orcamentos").update({ custos_servico: lista }).eq("id", e.orcamento_id);
  if (error) throw error; // #7
}
// grava/atualiza no sistema conforme a categoria (idempotente: desfaz antes)
async function sincronizarSistema(e: any) {
  let destino: string | null = null; let erro: string | null = null;
  try {
    await desfazerSistema(e);
    if (e.tipo === "empresa") {
      if (e.subtipo === "revenda") {
        if (e.orcamento_id) { await gravarCusto(e); destino = "custo"; }
        else destino = "pendente"; // revenda sem orçamento: fica pendente
      } else { await gravarDespesa(e); destino = "despesa"; } // insumo
    }
  } catch (er) { erro = (er as Error)?.message || String(er); console.warn("[sinc-sistema]", erro); }
  e.sistema_destino = destino;
  e._sincErro = erro;                                          // #7: finalizar avisa se falhou
  await admin.from("caixa_entrada").update({ sistema_destino: destino }).eq("id", e.id);
}

// ─────────────────── Extrair (local + IA) e mesclar no registro ───────────────────
async function extrairEmesclar(e: any) {
  const cards = await cartoes();
  const loc: any = parseLocal(e.texto, cards);
  // SÓ TEXTO: foto não é mais lida por IA (decisão: padrão escrito). A foto fica guardada
  // como comprovante; se não vier valor no texto, o bot pergunta (fluxo normal).
  const ia: any = await extrairIA(e.texto, cards);
  const patch: Record<string, unknown> = { ia_json: ia };
  const valor = typeof ia.valor === "number" ? ia.valor : (typeof loc.valor === "number" ? loc.valor : null);
  if (valor != null) patch.valor = valor;
  const descr = ia.descricao || loc.descricao; if (descr) patch.descricao = String(descr).slice(0, 200);
  let forma = (["cartao", "pix", "dinheiro", "debito"].includes(ia.forma)) ? ia.forma : (loc.forma || null);
  const cartaoBruto = ia.cartao || loc.cartao;
  if (cartaoBruto) {
    const achou = cards.find((c) => c.toLowerCase() === String(cartaoBruto).toLowerCase());
    patch.cartao = achou || String(cartaoBruto);
    if (!achou) await aprenderCartao(String(cartaoBruto));
    forma = "cartao";
  }
  if (forma) patch.forma = forma;
  const parc = typeof ia.parcelas === "number" ? ia.parcelas : (typeof loc.parcelas === "number" ? loc.parcelas : null);
  if (parc != null && parc >= 1) patch.parcelas = parc;
  else if (forma && forma !== "cartao") patch.parcelas = 1;
  const tipo = (ia.tipo === "pessoal" || ia.tipo === "empresa") ? ia.tipo : (loc.tipo || null);
  if (tipo) patch.tipo = tipo;
  const subtipo = (ia.subtipo === "insumo" || ia.subtipo === "revenda") ? ia.subtipo : (loc.subtipo || null);
  if (subtipo) patch.subtipo = subtipo;
  Object.assign(e, patch);
  await admin.from("caixa_entrada").update(patch).eq("id", e.id);
}

// ───────────────────────────────── Handler ─────────────────────────────────
Deno.serve(async (req) => {
  const reqUrl = new URL(req.url);
  const action = reqUrl.searchParams.get("action");

  // Setup administrativo (protegido pelo segredo do webhook) — o token fica só no env
  if (action) {
    if (!SECRET || req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== SECRET)
      return new Response("forbidden", { status: 401 });
    if (!BOT) return json({ erro: "TELEGRAM_BOT_TOKEN ainda não foi definido no painel" }, 400);
    if (action === "chats") {
      await fetch(apiUrl("deleteWebhook")).catch(() => {});
      const u = await (await fetch(apiUrl("getUpdates") + "?limit=100")).json();
      const chats: Record<string, string> = {};
      for (const x of (u.result || [])) {
        const m = x.message || x.edited_message || x.channel_post || x.my_chat_member;
        if (m?.chat) chats[String(m.chat.id)] = m.chat.title || m.chat.type || "";
      }
      return json({ ok: true, chats });
    }
    if (action === "register") {
      const sw = await (await fetch(apiUrl("setWebhook"), {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: WEBHOOK_URL, secret_token: SECRET, allowed_updates: ["message", "edited_message", "callback_query"] }),
      })).json();
      const info = await (await fetch(apiUrl("getWebhookInfo"))).json();
      return json({ setWebhook: sw, webhookInfo: info.result });
    }
    if (action === "info") {
      const info = await (await fetch(apiUrl("getWebhookInfo"))).json();
      return json({ webhookInfo: info.result });
    }
    // destrava um registro preso (ex.: ficou 'novo'/'aguardando_ia' de uma versão antiga):
    // roda o leitor de novo (texto) e segue o fluxo — pergunta o que faltar no grupo.
    if (action === "reprocessar") {
      const id = Number(reqUrl.searchParams.get("id"));
      const { data: rows } = await admin.from("caixa_entrada").select("*").eq("id", id).limit(1);
      const e = rows?.[0];
      if (!e) return json({ erro: "id não encontrado" }, 404);
      if (["cancelado", "completo", "anexo"].includes(e.status)) return json({ ok: true, id, status: e.status, pulado: true });
      if (e.status === "aguardando_ia") { await admin.from("caixa_entrada").update({ status: "novo" }).eq("id", id); e.status = "novo"; }
      await extrairEmesclar(e);
      await avancar(e);
      return json({ ok: true, id, valor: e.valor ?? null, falta: faltando(e) });
    }
    return json({ erro: "ação desconhecida" }, 400);
  }

  if (req.method !== "POST") return new Response("ok");
  if (!SECRET || req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== SECRET)
    return new Response("forbidden", { status: 401 });

  let upd: any;
  try { upd = await req.json(); } catch { return new Response("bad request", { status: 400 }); }

  // responde JÁ ao Telegram (evita "Read timeout expired" quando a IA demora)
  // e processa a mensagem em 2º plano (EdgeRuntime.waitUntil mantém a função viva).
  const tarefa = processarUpdate(upd).catch((e) => console.warn("[process]", (e as Error)?.message || e));
  try { (globalThis as any).EdgeRuntime?.waitUntil(tarefa); } catch { /* fallback: tarefa já está rodando */ }
  return json({ ok: true });
});

async function processarUpdate(upd: any) {
  // ── Botão tocado (callback_query) ──
  if (upd.callback_query) {
    const cb = upd.callback_query;
    await answerCb(cb.id);
    if (String(cb.message?.chat?.id) !== String(CHAT)) return json({ ok: true, ignored: true });
    const [kind, idStr, val] = String(cb.data || "").split("|");
    const id = Number(idStr);
    const { data: rows } = await admin.from("caixa_entrada").select("*").eq("id", id).limit(1);
    const e = rows?.[0];
    if (!e) return json({ ok: true });
    const msgId = cb.message?.message_id;

    // Apagar: cancela e desfaz o que foi pro sistema
    if (kind === "del") {
      await desfazerSistema(e);
      await admin.from("caixa_entrada").update({ status: "cancelado", pergunta_campo: null, sistema_destino: null }).eq("id", id);
      if (msgId) await editarTexto(msgId, "🗑 Apagado.");
      return json({ ok: true });
    }
    // Corrigir: mostra o que dá pra mudar / re-pergunta o campo escolhido
    if (kind === "fix") {
      if (!val) {
        if (msgId) await tirarBotoes(msgId);
        const kb: any[][] = [[b("Valor", `fix|${id}|valor`), b("Forma", `fix|${id}|forma`)]];
        if (e.forma === "cartao") kb.push([b("Parcelas", `fix|${id}|parcelas`)]);
        kb.push([b("Pessoal/Empresa", `fix|${id}|tipo`)]);
        if (e.tipo === "empresa") kb.push([b("Insumo/Revenda", `fix|${id}|subtipo`), b("Orçamento", `fix|${id}|orcamento`)]);
        await responder("O que corrigir?", e.message_id, kb);
        return json({ ok: true });
      }
      if (val === "orcamento") { await admin.from("caixa_entrada").update({ orcamento_id: null, sem_orcamento: false }).eq("id", id); e.orcamento_id = null; e.sem_orcamento = false; }
      await perguntar(e, val);
      return json({ ok: true });
    }

    if (msgId) await tirarBotoes(msgId);
    const patch: Record<string, unknown> = {};
    if (kind === "k") {
      if (val === "x") { await admin.from("caixa_entrada").update({ pergunta_campo: "cartao_outro" }).eq("id", id); await responder("Qual o nome do cartão? Me escreve.", e.message_id); return json({ ok: true }); }
      const cards = await cartoes(); patch.forma = "cartao"; patch.cartao = cards[Number(val)] ?? null;
    } else if (kind === "f") {
      patch.forma = val === "pix" ? "pix" : val === "din" ? "dinheiro" : "debito"; patch.parcelas = 1; patch.cartao = null;
    } else if (kind === "p") {
      if (val === "m") { await admin.from("caixa_entrada").update({ pergunta_campo: "parcelas_outro" }).eq("id", id); await responder("Em quantas vezes? Escreve o número.", e.message_id); return json({ ok: true }); }
      patch.parcelas = Number(val);
    } else if (kind === "t") { patch.tipo = val === "e" ? "empresa" : "pessoal"; }
    else if (kind === "s") { patch.subtipo = val === "r" ? "revenda" : "insumo"; }
    else if (kind === "o") { if (val === "n") patch.sem_orcamento = true; else patch.orcamento_id = val; }
    else return json({ ok: true });
    Object.assign(e, patch);
    await admin.from("caixa_entrada").update({ ...patch, pergunta_campo: null }).eq("id", id);
    await avancar(e);
    return json({ ok: true });
  }

  const isEdit = !!(upd.edited_message || upd.edited_channel_post);
  const msg = upd.message || upd.edited_message || upd.channel_post || upd.edited_channel_post;
  if (!msg || !msg.chat) return json({ ok: true, skip: "sem mensagem" });
  const chatId = msg.chat.id;
  if (String(chatId) !== String(CHAT)) return json({ ok: true, ignored: true });

  const messageId = msg.message_id;
  const mgid = msg.media_group_id || null;
  const texto = msg.text || msg.caption || null;
  const replyTo = msg.reply_to_message?.message_id || null;
  const autor = msg.from
    ? ([msg.from.first_name, msg.from.last_name].filter(Boolean).join(" ") || msg.from.username || String(msg.from.id))
    : null;
  const enviadoEm = msg.date ? new Date(msg.date * 1000).toISOString() : null;
  const editadoEm = msg.edit_date ? new Date(msg.edit_date * 1000).toISOString() : null;

  const temFoto = Array.isArray(msg.photo) && msg.photo.length;
  const temDoc = !!msg.document;

  // áudio/voz: não grava
  if (msg.voice || msg.audio) {
    await responder("Ainda não ouço áudio, manda por texto", messageId);
    return json({ ok: true, audio: true });
  }

  // baixa arquivo (foto/pdf) se houver
  let arquivoB64: string | null = null, arquivoTipo: string | null = null, resultado = "ok";
  try {
    if (temFoto) { arquivoTipo = "photo"; arquivoB64 = await baixarArquivo(escolherFoto(msg.photo).file_id); }
    else if (temDoc && msg.document.mime_type === "application/pdf") {
      arquivoTipo = "pdf";
      if ((msg.document.file_size || 0) > PDF_MAX) resultado = "pdf maior que 1MB — não baixei";
      else arquivoB64 = await baixarArquivo(msg.document.file_id);
    } else if (temDoc) { arquivoTipo = "documento"; resultado = "documento não-pdf — guardei só a referência"; }
  } catch (e) { resultado = "falha ao baixar arquivo: " + ((e as Error)?.message || e); }

  // ── Mensagem EDITADA: reprocessa e atualiza o que já foi gravado ──
  if (isEdit) {
    const { data: up } = await admin.from("caixa_entrada")
      .update({ texto, arquivo_base64: arquivoB64, arquivo_tipo: arquivoTipo, editado_em: editadoEm || new Date().toISOString(), resultado })
      .eq("chat_id", chatId).eq("message_id", messageId).select("*");
    const e = up && up[0];
    if (e && e.status !== "cancelado" && e.status !== "anexo") {
      await extrairEmesclar(e);
      await avancar(e); // re-pergunta o que faltar ou re-finaliza (re-sincroniza o sistema)
      return json({ ok: true, editado: true });
    }
    return json({ ok: true, editado: !!e });
  }

  // ── Texto que responde a uma pergunta aberta (não cria gasto novo) ──
  if (texto && !temFoto && !temDoc) {
    const { data: pend } = await admin.from("caixa_entrada").select("*")
      .eq("status", "perguntando").order("id", { ascending: false }).limit(1);
    const e = pend?.[0];
    if (e && e.pergunta_campo) {
      const cards = await cartoes();
      // reply direto à pergunta do robô SEMPRE responde; senão, só se NÃO parecer gasto novo (#2):
      // "25 padaria, pix" com forma aberta é gasto novo, não resposta.
      const respostaDireta = !!(replyTo && e.bot_msg_id && replyTo === e.bot_msg_id);
      const ehResposta = respostaDireta || (!ehGastoNovo(texto, cards) && pareceResposta(e.pergunta_campo, texto, cards));
      if (ehResposta) {
        const ok = await aplicarResposta(e, e.pergunta_campo, texto);
        if (ok) await avancar(e);
        return json({ ok: true, resposta: true });
      }
      // parece gasto novo → segue abaixo e cria um novo
    }
  }

  // ── Álbum: 1º vira gasto; os demais ficam como anexo ──
  let ehAnexo = false;
  if (mgid) {
    const { count } = await admin.from("caixa_entrada")
      .select("id", { count: "exact", head: true }).eq("media_group_id", mgid);
    ehAnexo = (count ?? 0) > 0;
  }

  // ── Grava o registro ──
  let novo: any = null;
  try {
    const { data: ins, error } = await admin.from("caixa_entrada").upsert({
      empresa_id: EMPRESA, update_id: upd.update_id, chat_id: chatId, message_id: messageId,
      media_group_id: mgid, autor, texto, arquivo_base64: arquivoB64, arquivo_tipo: arquivoTipo,
      enviado_em: enviadoEm, editado_em: editadoEm, resultado, status: ehAnexo ? "anexo" : "novo",
    }, { onConflict: "update_id", ignoreDuplicates: true }).select("*");
    if (error) throw error;
    novo = ins && ins.length ? ins[0] : null; // null = update_id repetido (retry)
  } catch (e) {
    console.warn("[store]", (e as Error)?.message || e);
    await responder("Não consegui salvar aqui, manda de novo.", messageId);
    return json({ ok: false, erro: "store" });
  }

  // anexo de álbum: se trouxe legenda e o gasto do grupo ainda está sem texto, aproveita
  if (ehAnexo) {
    if (texto) {
      const { data: gr } = await admin.from("caixa_entrada").select("*")
        .eq("media_group_id", mgid).neq("status", "anexo").order("id", { ascending: true }).limit(1);
      const main = gr?.[0];
      if (main && !main.texto && main.status !== "cancelado" && main.status !== "completo") {
        await admin.from("caixa_entrada").update({ texto }).eq("id", main.id);
        main.texto = texto;
        await extrairEmesclar(main);
        await avancar(main);
      }
    }
    return json({ ok: true, anexo: true });
  }
  if (!novo) return json({ ok: true, dup: true });

  await extrairEmesclar(novo);
  await avancar(novo);
  return json({ ok: true, novo: true });
}
