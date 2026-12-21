// search-console — puxa os números do Google Search Console da empresa e guarda em site_busca.
// Quem chama: o banco (gsc_sincronizar, via pg_net) com o header x-gsc-secret, conferido por
// gsc_segredo_confere() (segredo no Vault). A chave do Google é a conta de serviço em GOOGLE_SA_FLUXA.
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const admin = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
const j = (o: unknown, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json" } });
const b64u = (b: ArrayBuffer | Uint8Array) => btoa(String.fromCharCode(...new Uint8Array(b as ArrayBuffer))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const txt = (s: string) => b64u(new TextEncoder().encode(s));
const ymd = (d: Date) => d.toISOString().slice(0, 10);

// Lê a chave do jeito que ela tiver sido colada no painel (JSON puro, entre aspas, com \" escapado,
// em base64 ou com texto antes/depois). Nunca devolve o conteúdo da chave em mensagem de erro.
function lerChave(raw: string): { client_email: string; private_key: string } {
  const tenta = (s: string) => {
    try { let o = JSON.parse(s); if (typeof o === "string") o = JSON.parse(o); return o; } catch { return null; }
  };
  const s = raw.trim().replace(/^\uFEFF/, "");
  const cands = [s];
  if (/^['"`]/.test(s) && s.endsWith(s[0])) cands.push(s.slice(1, -1));
  const i = s.indexOf("{"), f = s.lastIndexOf("}");
  if (i >= 0 && f > i) cands.push(s.slice(i, f + 1));
  try { cands.push(new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s+/g, "")), (c) => c.charCodeAt(0)))); } catch { /* não é base64 */ }
  for (const c of cands) {
    const o = tenta(c) ?? tenta(c.replace(/\\"/g, '"'));
    if (o && o.client_email && o.private_key) return o;
  }
  const em = s.match(/client_email\W+([\w.\-]+@[\w.\-]+)/)?.[1];
  const pk = s.match(/-----BEGIN PRIVATE KEY-----[\s\S]+?-----END PRIVATE KEY-----/)?.[0];
  if (em && pk) return { client_email: em, private_key: pk };
  throw new Error(`A chave GOOGLE_SA_FLUXA não está no formato do arquivo .json (tamanho ${s.length}, começa com "${s.slice(0, 1)}", tem client_email: ${/client_email/.test(s) ? "sim" : "não"}, tem PRIVATE KEY: ${/PRIVATE KEY/.test(s) ? "sim" : "não"}).`);
}

async function tokenGoogle(sa: { client_email: string; private_key: string }) {
  const pem = sa.private_key.replace(/\\n/g, "\n").replace(/-----[^-]+-----/g, "").replace(/\s+/g, "");
  const der = Uint8Array.from(atob(pem), (c) => c.charCodeAt(0));
  const key = await crypto.subtle.importKey("pkcs8", der, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["sign"]);
  const agora = Math.floor(Date.now() / 1000);
  const corpo = txt(JSON.stringify({ alg: "RS256", typ: "JWT" })) + "." + txt(JSON.stringify({
    iss: sa.client_email, scope: "https://www.googleapis.com/auth/webmasters.readonly",
    aud: "https://oauth2.googleapis.com/token", iat: agora, exp: agora + 3600,
  }));
  const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", key, new TextEncoder().encode(corpo));
  const r = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion: corpo + "." + b64u(sig) }),
  });
  const d = await r.json();
  if (!r.ok || !d.access_token) throw new Error("Google recusou a chave: " + (d.error_description || d.error || r.status));
  return d.access_token as string;
}

async function consulta(tok: string, site: string, ini: string, fim: string, dims: string[]) {
  const linhas: any[] = [];
  for (let start = 0; start < 100000; start += 25000) {
    const r = await fetch(`https://www.googleapis.com/webmasters/v3/sites/${encodeURIComponent(site)}/searchAnalytics/query`, {
      method: "POST", headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
      body: JSON.stringify({ startDate: ini, endDate: fim, dimensions: dims, rowLimit: 25000, startRow: start, dataState: "all" }),
    });
    const d = await r.json();
    if (!r.ok) throw new Error("Search Console: " + (d.error?.message || r.status));
    const rows = d.rows || [];
    linhas.push(...rows);
    if (rows.length < 25000) break;
  }
  return linhas;
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return j({ erro: "método" }, 405);
  const { data: ok } = await admin.rpc("gsc_segredo_confere", { p: req.headers.get("x-gsc-secret") || "" });
  if (ok !== true) return j({ erro: "não autorizado" }, 401);
  let body: any = {};
  try { body = await req.json(); } catch { return j({ erro: "JSON inválido" }, 400); }
  const emp = body.empresa_id as string;
  const dias = Math.min(Math.max(+body.dias || 30, 3), 480);
  if (!emp) return j({ erro: "empresa_id" }, 400);
  const marca = async (okv: boolean, msg: string, prop?: string) => {
    await admin.from("site_busca_sync").upsert({ empresa_id: emp, ultima_em: new Date().toISOString(), ok: okv, mensagem: msg.slice(0, 500), propriedade: prop ?? null });
  };
  try {
    // 1º: autorização da conta Google da Fluxa (gsc-oauth). 2º: conta de serviço GOOGLE_SA_FLUXA.
    let tok = "", quem = "";
    const { data: rt } = await admin.rpc("gsc_token_ler");
    const { data: cli } = await admin.rpc("gsc_oauth_cliente");
    const cid = Deno.env.get("GOOGLE_OAUTH_CLIENT_ID") || cli?.id, csec = Deno.env.get("GOOGLE_OAUTH_CLIENT_SECRET") || cli?.secret;
    if (rt && cid && csec) {
      const r = await fetch("https://oauth2.googleapis.com/token", {
        method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ refresh_token: rt as string, client_id: cid, client_secret: csec, grant_type: "refresh_token" }),
      });
      const d = await r.json();
      if (!r.ok || !d.access_token) throw new Error("A autorização da conta Google venceu ou foi revogada (" + (d.error || r.status) + "). Abra o link do gsc-oauth de novo.");
      tok = d.access_token; quem = "conta Google da Fluxa";
    } else {
      const raw = Deno.env.get("GOOGLE_SA_FLUXA");
      if (!raw) { await marca(false, "Falta ligar o Search Console (link gsc-oauth) ou a chave GOOGLE_SA_FLUXA."); return j({ erro: "sem chave" }, 503); }
      const sa = lerChave(raw);
      tok = await tokenGoogle(sa); quem = sa.client_email;
    }
    const sr = await fetch("https://www.googleapis.com/webmasters/v3/sites", { headers: { Authorization: "Bearer " + tok } });
    const sd = await sr.json();
    const sites = (sd.siteEntry || []).map((s: any) => s.siteUrl as string).filter((u: string) => /fluxapiscinas\.com\.br/.test(u));
    const site = sites.find((u: string) => u.startsWith("sc-domain:")) || sites[0];
    if (!site) { await marca(false, `Chave OK (${quem}), mas essa conta ainda não foi adicionada como usuária da propriedade fluxapiscinas.com.br no Search Console.`); return j({ erro: "sem propriedade" }, 403); }
    const fim = new Date(Date.now() - 86400000), ini = new Date(Date.now() - dias * 86400000);
    // Totais por dia, por página (o Google não esconde) e por busca+página (o Google esconde as buscas raras).
    const [tot, pag, det] = await Promise.all([
      consulta(tok, site, ymd(ini), ymd(fim), ["date"]),
      consulta(tok, site, ymd(ini), ymd(fim), ["date", "page"]),
      consulta(tok, site, ymd(ini), ymd(fim), ["date", "query", "page"]),
    ]);
    const agora = new Date().toISOString();
    const reg = [
      ...tot.map((r) => ({ empresa_id: emp, dia: r.keys[0], consulta: "", pagina: "", cliques: r.clicks, impressoes: r.impressions, posicao: +(+r.position).toFixed(2), atualizado_em: agora })),
      ...pag.map((r) => ({ empresa_id: emp, dia: r.keys[0], consulta: "", pagina: String(r.keys[1] || "").replace(/^https?:\/\/[^/]+/, "").slice(0, 300) || "/", cliques: r.clicks, impressoes: r.impressions, posicao: +(+r.position).toFixed(2), atualizado_em: agora })),
      ...det.map((r) => ({ empresa_id: emp, dia: r.keys[0], consulta: String(r.keys[1] || "").slice(0, 300), pagina: String(r.keys[2] || "").replace(/^https?:\/\/[^/]+/, "").slice(0, 300) || "/", cliques: r.clicks, impressoes: r.impressions, posicao: +(+r.position).toFixed(2), atualizado_em: agora })),
    ];
    // Com propriedade de domínio, a mesma página vem com e sem www: junta antes de gravar.
    const junto = new Map<string, any>();
    for (const r of reg) {
      const k = r.dia + "\u0001" + r.consulta + "\u0001" + r.pagina;
      const a = junto.get(k);
      if (!a) { junto.set(k, { ...r, _pp: r.posicao * r.impressoes }); continue; }
      a.cliques += r.cliques; a.impressoes += r.impressoes; a._pp += r.posicao * r.impressoes;
    }
    reg.length = 0;
    for (const a of junto.values()) {
      if (a.impressoes > 0) a.posicao = +(a._pp / a.impressoes).toFixed(2);
      delete a._pp; reg.push(a);
    }
    for (let i = 0; i < reg.length; i += 1000) {
      const { error } = await admin.from("site_busca").upsert(reg.slice(i, i + 1000), { onConflict: "empresa_id,dia,consulta,pagina" });
      if (error) throw new Error("gravar: " + error.message);
    }
    await marca(true, `${tot.length} dias, ${pag.length} linhas por página, ${det.length} linhas de busca`, site);
    return j({ ok: true, propriedade: site, dias: tot.length, paginas: pag.length, linhas: det.length });
  } catch (e) {
    const m = (e as Error)?.message || String(e);
    await marca(false, m);
    return j({ erro: m }, 500);
  }
});
