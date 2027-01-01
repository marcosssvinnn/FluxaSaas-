// telegram-entrada — bot de gastos da Fluxa (@contas_sorriso_bot), grupo "Gastos diários".
//
// SEPARADO DO APP. Grava em caixa_entrada / caixa_config (RLS sem policy: anon/authenticated
// não acessam — é gasto pessoal, não aparece no app). Só esta função (service_role) escreve.
//
// O bot é um ASSISTENTE: lê a mensagem (texto + foto/cupom via IA de visão), entende o que veio,
// e pergunta SÓ o que faltar (cartão / à vista ou parcelado / pessoal ou empresa / insumo ou
// revenda / qual orçamento) — por botão OU texto. No fim grava o gasto categorizado e confirma.
//
// Segredos (painel do Supabase): TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET, TELEGRAM_CHAT_ID,
// GEMINI_API_KEY (reaproveitado do orcamento-ia). SUPABASE_URL/KEY são injetados.

import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const BOT = Deno.env.get("TELEGRAM_BOT_TOKEN") || "";
const SECRET = Deno.env.get("TELEGRAM_WEBHOOK_SECRET") || "";
const CHAT = Deno.env.get("TELEGRAM_CHAT_ID") || "";
const GEMINI = Deno.env.get("GEMINI_API_KEY") || "";
const SB_URL = Deno.env.get("SUPABASE_URL")!;
const SB_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const admin = createClient(SB_URL, SB_KEY);

const EMPRESA = "1b2b5a31-6af9-4a9e-b888-e41091f958f7";
const WEBHOOK_URL = "https://auoklaiffalbdgazrbdu.supabase.co/functions/v1/telegram-entrada";
const PDF_MAX = 1024 * 1024;

const json = (o: unknown, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json" } });

// ───────────────────────── Telegram ─────────────────────────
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

// ───────────────────────── Config (cartões) ─────────────────────────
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

// ───────────────────────── IA (Gemini) ─────────────────────────
async function extrairIA(texto: string | null, fotoB64: string | null, fotoTipo: string | null, cards: string[]) {
  if (!GEMINI) return {};
  const sys = `Você extrai os dados de UM gasto a partir de uma mensagem curta (e às vezes a foto de um cupom/nota fiscal). Responda SOMENTE um JSON, sem nada fora dele, com estas chaves:
{"valor": número ou null, "descricao": texto ou null, "cartao": texto ou null, "parcelas": número ou null, "tipo": "pessoal" ou "empresa" ou null, "subtipo": "insumo" ou "revenda" ou null}
Regras:
- valor: valor total em reais como número (ex 85.5). Da foto do cupom, pegue o TOTAL. Se não der pra saber, null.
- descricao: o que foi comprado ou o estabelecimento, bem curto.
- cartao: se a pessoa citar a forma de pagamento, case com um desta lista quando fizer sentido: ${JSON.stringify(cards)}. Se citar um fora da lista, devolva como veio. Se não citar, null.
- parcelas: 1 se à vista; N se parcelado em N vezes; null se não disser.
- tipo: "empresa" se for gasto de trabalho (material, combustível, peça); "pessoal" se for da casa/pessoal; null se não der pra saber.
- subtipo: só quando tipo="empresa". "insumo" = consumo pra trabalhar (combustível, material hidráulico/elétrico, fios, areia). "revenda" = equipamento/peça comprada pra vender num serviço (ex: cabeçote, motobomba, bomba de calor, aquecedor). null se não der.`;
  const parts: any[] = [{ text: sys + "\n\nMensagem: " + (texto || "(sem texto, veja a foto)") }];
  if (fotoB64 && fotoTipo === "photo") parts.push({ inline_data: { mime_type: "image/jpeg", data: fotoB64 } });
  try {
    const r = await fetch("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent", {
      method: "POST", headers: { "Content-Type": "application/json", "x-goog-api-key": GEMINI },
      body: JSON.stringify({ contents: [{ parts }], generationConfig: { temperature: 0, responseMimeType: "application/json" } }),
    });
    const j = await r.json();
    const t = j?.candidates?.[0]?.content?.parts?.[0]?.text;
    if (!t) return {};
    const obj = JSON.parse(t);
    return obj && typeof obj === "object" ? obj : {};
  } catch (e) { console.warn("[gemini]", (e as Error)?.message || e); return {}; }
}

// ───────────────────────── Fluxo de perguntas ─────────────────────────
function faltando(e: any): string | null {
  if (e.valor == null) return "valor";
  if (!e.cartao) return "cartao";
  if (e.parcelas == null) return "parcelas";
  if (!e.tipo) return "tipo";
  if (e.tipo === "empresa" && !e.subtipo) return "subtipo";
  if (e.tipo === "empresa" && e.subtipo === "revenda" && !e.orcamento_id && !e.sem_orcamento) return "orcamento";
  return null;
}

async function perguntar(e: any, campo: string) {
  let text = ""; let kb: any[][] | undefined;
  if (campo === "valor") {
    text = "Quanto foi? Me manda o valor (ex: 85,50).";
  } else if (campo === "cartao") {
    const cards = await cartoes();
    text = "Qual cartão?";
    kb = linhas(cards.map((c, i) => b(c, `k|${e.id}|${i}`)), 2);
    kb.push([b("Outro", `k|${e.id}|x`)]);
  } else if (campo === "parcelas") {
    text = "À vista ou parcelado?";
    kb = [
      [b("À vista", `p|${e.id}|1`), b("2x", `p|${e.id}|2`), b("3x", `p|${e.id}|3`)],
      [b("4x", `p|${e.id}|4`), b("6x", `p|${e.id}|6`), b("10x", `p|${e.id}|10`)],
      [b("12x", `p|${e.id}|12`), b("Outro", `p|${e.id}|m`)],
    ];
  } else if (campo === "tipo") {
    text = "É gasto pessoal ou da empresa?";
    kb = [[b("Pessoal", `t|${e.id}|p`), b("Empresa", `t|${e.id}|e`)]];
  } else if (campo === "subtipo") {
    text = "Na empresa: insumo (consumo/trabalho) ou material de revenda (pra vender)?";
    kb = [[b("Insumo", `s|${e.id}|i`), b("Revenda", `s|${e.id}|r`)]];
  } else if (campo === "orcamento") {
    const orcs = await orcamentosAbertos();
    text = "É material de revenda — de qual orçamento?";
    kb = orcs.map((o: any) =>
      [b(`#${o.numero ?? String(o.id).slice(0, 6)} ${o.cliente || ""} (R$ ${Math.round(o.total || 0)})`.slice(0, 60), `o|${e.id}|${o.id}`)]);
    kb.push([b("Nenhum / depois", `o|${e.id}|n`)]);
  }
  const msg = await responder(text, e.message_id, kb);
  const bmid = msg?.result?.message_id ?? null;
  await admin.from("caixa_entrada").update({ status: "perguntando", pergunta_campo: campo, bot_msg_id: bmid }).eq("id", e.id);
}

async function finalizar(e: any) {
  await admin.from("caixa_entrada")
    .update({ status: "completo", pergunta_campo: null, processado_em: new Date().toISOString() })
    .eq("id", e.id);
  const parc = e.parcelas && e.parcelas > 1 ? `${e.parcelas}x` : "à vista";
  const cat = e.tipo === "empresa" ? `empresa/${e.subtipo || "?"}` : "pessoal";
  const val = e.valor != null ? `R$ ${Number(e.valor).toFixed(2).replace(".", ",")}` : "";
  let linha = [e.descricao || "Gasto", val, e.cartao, parc, cat].filter(Boolean).join(" · ");
  if (e.subtipo === "revenda" && e.orcamento_id) linha += " · orçamento vinculado";
  await responder("✅ Anotado: " + linha, e.message_id);
}

async function avancar(e: any) {
  const campo = faltando(e);
  if (!campo) return finalizar(e);
  return perguntar(e, campo);
}

// ───────────────────────── Interpretar respostas de texto ─────────────────────────
function parseValor(t: string): number | null {
  const m = (t || "").replace(/r\$/i, "").match(/-?\d{1,3}(?:[.\s]\d{3})*(?:,\d+)?|-?\d+(?:[.,]\d+)?/);
  if (!m) return null;
  let s = m[0].replace(/\s/g, "");
  if (s.includes(",")) s = s.replace(/\./g, "").replace(",", ".");
  const v = parseFloat(s);
  return isNaN(v) ? null : v;
}
function parseParcelas(t: string): number | null {
  const s = (t || "").toLowerCase();
  if (/(à|a)\s*vista|avista|1x\b|uma vez/.test(s)) return 1;
  const m = s.match(/(\d{1,2})\s*x|em\s*(\d{1,2})|(\d{1,2})\s*vezes|(\d{1,2})\s*parc/);
  if (m) { const n = parseInt(m[1] || m[2] || m[3] || m[4]); if (n >= 1 && n <= 60) return n; }
  const n = parseInt(s); return (!isNaN(n) && n >= 1 && n <= 60) ? n : null;
}

async function aplicarResposta(e: any, campo: string, texto: string): Promise<boolean> {
  const t = (texto || "").trim(); const patch: Record<string, unknown> = {};
  if (campo === "valor") { const v = parseValor(t); if (v == null) { await responder("Não peguei o valor. Me manda só o número (ex: 120 ou 85,50)."); return false; } patch.valor = v; }
  else if (campo === "cartao" || campo === "cartao_outro") {
    const cards = await cartoes();
    const achou = cards.find((c) => c.toLowerCase() === t.toLowerCase())
      || cards.find((c) => c.toLowerCase().includes(t.toLowerCase()) || t.toLowerCase().includes(c.toLowerCase()));
    const nome = achou || t;
    if (!achou && nome) await aprenderCartao(nome);
    patch.cartao = nome;
  } else if (campo === "parcelas" || campo === "parcelas_outro") { const n = parseParcelas(t); if (n == null) { await responder("Quantas vezes? Escreve o número (ou 'à vista')."); return false; } patch.parcelas = n; }
  else if (campo === "tipo") { patch.tipo = /empres|trabalh|servi|fluxa/.test(t.toLowerCase()) ? "empresa" : /pessoa|casa|minha|meu/.test(t.toLowerCase()) ? "pessoal" : null; if (!patch.tipo) { await responder("É pessoal ou da empresa?"); return false; } }
  else if (campo === "subtipo") { patch.subtipo = /revend|vender|venda|cabe|motobomb|aquece|bomba/.test(t.toLowerCase()) ? "revenda" : /insum|consum|combust|material|hidrau|eletr/.test(t.toLowerCase()) ? "insumo" : null; if (!patch.subtipo) { await responder("Foi insumo ou material de revenda?"); return false; } }
  else return false;
  Object.assign(e, patch);
  await admin.from("caixa_entrada").update({ ...patch, pergunta_campo: null }).eq("id", e.id);
  return true;
}

// ───────────────────────── Handler ─────────────────────────
Deno.serve(async (req) => {
  const reqUrl = new URL(req.url);
  const action = reqUrl.searchParams.get("action");

  // Setup administrativo (uso único, protegido pelo segredo do webhook) — o token fica só no env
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
    return json({ erro: "ação desconhecida" }, 400);
  }

  if (req.method !== "POST") return new Response("ok");
  if (!SECRET || req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== SECRET)
    return new Response("forbidden", { status: 401 });

  let upd: any;
  try { upd = await req.json(); } catch { return new Response("bad request", { status: 400 }); }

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
    if (cb.message?.message_id) await tirarBotoes(cb.message.message_id);
    const patch: Record<string, unknown> = {};
    if (kind === "k") {
      if (val === "x") { await admin.from("caixa_entrada").update({ pergunta_campo: "cartao_outro" }).eq("id", id); await responder("Qual o nome do cartão? Me escreve.", e.message_id); return json({ ok: true }); }
      const cards = await cartoes(); patch.cartao = cards[Number(val)] ?? null;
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
  const autor = msg.from
    ? ([msg.from.first_name, msg.from.last_name].filter(Boolean).join(" ") || msg.from.username || String(msg.from.id))
    : null;
  const enviadoEm = msg.date ? new Date(msg.date * 1000).toISOString() : null;
  const editadoEm = msg.edit_date ? new Date(msg.edit_date * 1000).toISOString() : null;

  // áudio/voz: não grava, só avisa
  if (msg.voice || msg.audio) {
    await responder("Ainda não ouço áudio, manda por texto", messageId);
    return json({ ok: true, audio: true });
  }

  // ── Texto que responde a uma pergunta aberta (não cria gasto novo) ──
  const temFoto = Array.isArray(msg.photo) && msg.photo.length;
  const temDoc = !!msg.document;
  if (!isEdit && texto && !temFoto && !temDoc) {
    const { data: pend } = await admin.from("caixa_entrada").select("*")
      .eq("status", "perguntando").order("id", { ascending: false }).limit(1);
    const e = pend?.[0];
    if (e && e.pergunta_campo) {
      const ok = await aplicarResposta(e, e.pergunta_campo, texto);
      if (ok) await avancar(e);
      return json({ ok: true, resposta: true });
    }
  }

  // ── Gasto novo (texto / foto / pdf) ──
  let arquivoB64: string | null = null, arquivoTipo: string | null = null, resultado = "ok";
  try {
    if (temFoto) { arquivoTipo = "photo"; arquivoB64 = await baixarArquivo(escolherFoto(msg.photo).file_id); }
    else if (temDoc && msg.document.mime_type === "application/pdf") {
      arquivoTipo = "pdf";
      if ((msg.document.file_size || 0) > PDF_MAX) resultado = "pdf maior que 1MB — não baixei";
      else arquivoB64 = await baixarArquivo(msg.document.file_id);
    } else if (temDoc) { arquivoTipo = "documento"; resultado = "documento não-pdf — guardei só a referência"; }
  } catch (e) { resultado = "falha ao baixar arquivo: " + ((e as Error)?.message || e); }

  // álbum: só o primeiro do grupo vira gasto; os demais ficam como anexo
  let ehAnexo = false;
  if (mgid) {
    const { count } = await admin.from("caixa_entrada")
      .select("id", { count: "exact", head: true }).eq("media_group_id", mgid);
    ehAnexo = (count ?? 0) > 0;
  }

  let novo: any = null;
  try {
    if (isEdit) {
      const { data: up } = await admin.from("caixa_entrada")
        .update({ texto, arquivo_base64: arquivoB64, arquivo_tipo: arquivoTipo,
          editado_em: editadoEm || new Date().toISOString(), processado_em: null, resultado })
        .eq("chat_id", chatId).eq("message_id", messageId).select("*");
      if (up && up.length) return json({ ok: true, editado: true });
      // edição de mensagem nunca vista → cai como nova
    }
    const { data: ins, error } = await admin.from("caixa_entrada").upsert({
      empresa_id: EMPRESA, update_id: upd.update_id, chat_id: chatId, message_id: messageId,
      media_group_id: mgid, autor, texto, arquivo_base64: arquivoB64, arquivo_tipo: arquivoTipo,
      enviado_em: enviadoEm, editado_em: editadoEm, resultado, status: ehAnexo ? "anexo" : "novo",
    }, { onConflict: "update_id", ignoreDuplicates: true }).select("*");
    if (error) throw error;
    novo = ins && ins.length ? ins[0] : null; // null = update_id repetido (retry do Telegram)
  } catch (e) {
    console.warn("[store]", (e as Error)?.message || e);
    await responder("Não consegui salvar aqui, manda de novo.", messageId);
    return json({ ok: false, erro: "store" });
  }

  if (!novo || ehAnexo) return json({ ok: true, novo: !!novo, anexo: ehAnexo });

  // IA lê o que veio (texto + foto) e preenche o que der; depois pergunta o que faltar
  try {
    const cards = await cartoes();
    const ia: any = await extrairIA(texto, arquivoB64, arquivoTipo, cards);
    const patch: Record<string, unknown> = { ia_json: ia };
    if (typeof ia.valor === "number") patch.valor = ia.valor;
    if (ia.descricao) patch.descricao = String(ia.descricao).slice(0, 200);
    if (ia.cartao) { const achou = cards.find((c) => c.toLowerCase() === String(ia.cartao).toLowerCase()); patch.cartao = achou || String(ia.cartao); if (!achou) await aprenderCartao(String(ia.cartao)); }
    if (typeof ia.parcelas === "number" && ia.parcelas >= 1) patch.parcelas = ia.parcelas;
    if (ia.tipo === "pessoal" || ia.tipo === "empresa") patch.tipo = ia.tipo;
    if (ia.subtipo === "insumo" || ia.subtipo === "revenda") patch.subtipo = ia.subtipo;
    Object.assign(novo, patch);
    await admin.from("caixa_entrada").update(patch).eq("id", novo.id);
  } catch (e) { console.warn("[ia-merge]", (e as Error)?.message || e); }

  await avancar(novo);
  return json({ ok: true, novo: true });
});
