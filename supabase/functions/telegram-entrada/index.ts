// telegram-entrada — recebe o webhook do bot do Telegram (@contas_sorriso_bot) e
// grava cada mensagem do grupo "Gastos diários" na tabela caixa_entrada.
//
// SEPARADO DO APP. A tabela caixa_entrada tem RLS sem policy (anon/authenticated
// não acessam) — guarda gastos pessoais, NÃO pode aparecer no app. Só esta função
// (service_role) escreve nela.
//
// Segurança:
//   1. Exige o header X-Telegram-Bot-Api-Secret-Token == TELEGRAM_WEBHOOK_SECRET.
//   2. Só aceita mensagens do chat TELEGRAM_CHAT_ID. Qualquer outro chat é ignorado
//      sem gravar nada.
//   verify_jwt fica DESLIGADO (é webhook público do Telegram) — a autenticação é o
//   segredo do header acima.
//
// Segredos (definidos no painel do Supabase, nunca no código):
//   TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET, TELEGRAM_CHAT_ID
// (SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY são injetados automaticamente.)

import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const BOT = Deno.env.get("TELEGRAM_BOT_TOKEN") || "";
const SECRET = Deno.env.get("TELEGRAM_WEBHOOK_SECRET") || "";
const CHAT = Deno.env.get("TELEGRAM_CHAT_ID") || "";
const SB_URL = Deno.env.get("SUPABASE_URL")!;
const SB_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const admin = createClient(SB_URL, SB_KEY);

const PDF_MAX = 1024 * 1024; // 1 MB
const json = (o: unknown, status = 200) =>
  new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json" } });

function bytesToB64(buf: Uint8Array): string {
  let bin = "";
  const chunk = 0x8000;
  for (let i = 0; i < buf.length; i += chunk) {
    bin += String.fromCharCode(...buf.subarray(i, i + chunk));
  }
  return btoa(bin);
}

async function baixarArquivo(fileId: string): Promise<string> {
  const g = await fetch(`https://api.telegram.org/bot${BOT}/getFile?file_id=${encodeURIComponent(fileId)}`);
  const gj = await g.json();
  if (!gj.ok) throw new Error("getFile: " + (gj.description || g.status));
  const path = gj.result.file_path;
  const f = await fetch(`https://api.telegram.org/file/bot${BOT}/${path}`);
  if (!f.ok) throw new Error("download: " + f.status);
  return bytesToB64(new Uint8Array(await f.arrayBuffer()));
}

// escolhe a versão da foto de até 1280 px (a maior que caiba; senão a menor)
function escolherFoto(fotos: any[]): any {
  const cabem = fotos.filter((p) => (p.width || 0) <= 1280);
  if (cabem.length) return cabem.reduce((a, b) => (a.width >= b.width ? a : b));
  return fotos.reduce((a, b) => (a.width <= b.width ? a : b));
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return new Response("ok"); // healthcheck
  // 1) segredo do webhook
  const hdr = req.headers.get("X-Telegram-Bot-Api-Secret-Token");
  if (!SECRET || hdr !== SECRET) return new Response("forbidden", { status: 401 });

  let upd: any;
  try { upd = await req.json(); } catch { return new Response("bad request", { status: 400 }); }

  const isEdit = !!(upd.edited_message || upd.edited_channel_post);
  const msg = upd.message || upd.edited_message || upd.channel_post || upd.edited_channel_post;
  if (!msg || !msg.chat) return json({ ok: true, skip: "sem mensagem" });

  const chatId = msg.chat.id;
  // 2) só o grupo configurado — o resto é ignorado SEM gravar
  if (String(chatId) !== String(CHAT)) return json({ ok: true, ignored: true });

  const messageId = msg.message_id;
  const mgid = msg.media_group_id || null;
  const texto = msg.text || msg.caption || null;
  const autor = msg.from
    ? ([msg.from.first_name, msg.from.last_name].filter(Boolean).join(" ") || msg.from.username || String(msg.from.id))
    : null;
  const enviadoEm = msg.date ? new Date(msg.date * 1000).toISOString() : null;
  const editadoEm = msg.edit_date ? new Date(msg.edit_date * 1000).toISOString() : null;

  const responder = async (text: string) => {
    if (!BOT) return;
    try {
      await fetch(`https://api.telegram.org/bot${BOT}/sendMessage`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ chat_id: chatId, text, reply_to_message_id: messageId }),
      });
    } catch (e) { console.warn("[reply]", (e as Error)?.message || e); }
  };

  // áudio/voz: não grava, só avisa
  if (msg.voice || msg.audio) {
    await responder("Ainda não ouço áudio, manda por texto");
    return json({ ok: true, audio: true });
  }

  // arquivo (foto até 1280px / pdf até 1MB)
  let arquivoB64: string | null = null;
  let arquivoTipo: string | null = null;
  let resultado = "ok";
  try {
    if (Array.isArray(msg.photo) && msg.photo.length) {
      arquivoTipo = "photo";
      arquivoB64 = await baixarArquivo(escolherFoto(msg.photo).file_id);
    } else if (msg.document && msg.document.mime_type === "application/pdf") {
      arquivoTipo = "pdf";
      if ((msg.document.file_size || 0) > PDF_MAX) resultado = "pdf maior que 1MB — não baixei";
      else arquivoB64 = await baixarArquivo(msg.document.file_id);
    } else if (msg.document) {
      arquivoTipo = "documento";
      resultado = "documento não-pdf — guardei só a referência";
    }
  } catch (e) {
    resultado = "falha ao baixar arquivo: " + ((e as Error)?.message || e);
  }

  // grava
  let criouNovo = false;
  try {
    if (isEdit) {
      const { data: upRows, error } = await admin
        .from("caixa_entrada")
        .update({ texto, arquivo_base64: arquivoB64, arquivo_tipo: arquivoTipo,
                  editado_em: editadoEm || new Date().toISOString(), processado_em: null, resultado })
        .eq("chat_id", chatId).eq("message_id", messageId)
        .select("id");
      if (error) throw error;
      if (!upRows || upRows.length === 0) {
        // edição de mensagem que nunca vimos → grava como nova
        criouNovo = await inserirNovo();
      }
    } else {
      criouNovo = await inserirNovo();
    }
  } catch (e) {
    console.warn("[store]", (e as Error)?.message || e);
    await responder("Não consegui salvar aqui, manda de novo.");
    return json({ ok: false, erro: "store" });
  }

  async function inserirNovo(): Promise<boolean> {
    const { data, error } = await admin
      .from("caixa_entrada")
      .upsert({
        update_id: upd.update_id, chat_id: chatId, message_id: messageId,
        media_group_id: mgid, autor, texto,
        arquivo_base64: arquivoB64, arquivo_tipo: arquivoTipo,
        enviado_em: enviadoEm, editado_em: editadoEm, resultado,
      }, { onConflict: "update_id", ignoreDuplicates: true })
      .select("id");
    if (error) throw error;
    return Array.isArray(data) && data.length > 0; // false = update_id repetido (retry do Telegram)
  }

  // resposta no grupo — só quando gravou um registro novo (não em retry nem edição já existente)
  if (criouNovo) {
    let resp: string | null = null;
    const temTexto = !!texto;
    if (arquivoTipo === "photo" && mgid) {
      // álbum: responde uma vez só (no primeiro do grupo)
      let primeiro = true;
      try {
        const { count } = await admin.from("caixa_entrada")
          .select("id", { count: "exact", head: true }).eq("media_group_id", mgid);
        primeiro = (count ?? 1) <= 1;
      } catch { /* na dúvida, responde */ }
      if (primeiro) resp = temTexto ? "Anotado" : "Anotado. Qual cartão e para que foi?";
    } else if (arquivoTipo === "photo") {
      resp = temTexto ? "Anotado" : "Anotado. Qual cartão e para que foi?";
    } else {
      resp = "Anotado"; // texto ou pdf
    }
    if (resp) await responder(resp);
  }

  return json({ ok: true, novo: criouNovo, editado: isEdit });
});
