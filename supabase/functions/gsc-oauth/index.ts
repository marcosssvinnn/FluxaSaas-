// gsc-oauth — liga o Search Console pela conta Google da empresa (em vez da conta de serviço).
// 1) Abrir https://<projeto>.supabase.co/functions/v1/gsc-oauth → vai pro Google pedir só leitura do Search Console.
// 2) O Google volta aqui com ?code=…; troca por refresh token, confere que a conta enxerga fluxapiscinas.com.br,
//    guarda no Vault (gsc_token_salvar) e já dispara a 1ª sincronização (480 dias).
// ID e chave do cliente OAuth ("Aplicativo da Web"): Vault (gsc_oauth_cliente()) ou segredos GOOGLE_OAUTH_CLIENT_ID/SECRET.
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const admin = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
const REDIRECT = Deno.env.get("SUPABASE_URL")!.replace(/\/$/, "") + "/functions/v1/gsc-oauth";
const SCOPE = "https://www.googleapis.com/auth/webmasters.readonly";
const t = (m: string, s = 200) => new Response(m, { status: s, headers: { "Content-Type": "text/plain; charset=utf-8" } });

Deno.serve(async (req) => {
  const { data: cli } = await admin.rpc("gsc_oauth_cliente");
  const cid = Deno.env.get("GOOGLE_OAUTH_CLIENT_ID") || cli?.id, csec = Deno.env.get("GOOGLE_OAUTH_CLIENT_SECRET") || cli?.secret;
  if (!cid || !csec) return t("Falta o ID/chave do cliente OAuth (Vault gsc_oauth_client_id/secret).", 503);
  const u = new URL(req.url);
  const code = u.searchParams.get("code"), state = u.searchParams.get("state"), erro = u.searchParams.get("error");
  if (erro) return t("O Google não autorizou: " + erro + ". Pode fechar esta aba e tentar de novo.", 400);

  if (!code) {
    const st = crypto.randomUUID();
    await admin.from("gsc_oauth_estado").delete().lt("criado_em", new Date(Date.now() - 3600_000).toISOString());
    await admin.from("gsc_oauth_estado").insert({ state: st });
    const g = new URL("https://accounts.google.com/o/oauth2/v2/auth");
    g.search = new URLSearchParams({ client_id: cid, redirect_uri: REDIRECT, response_type: "code", scope: SCOPE,
      access_type: "offline", prompt: "consent", include_granted_scopes: "true", state: st }).toString();
    return Response.redirect(g.toString(), 302);
  }

  const { data: est } = await admin.from("gsc_oauth_estado").delete().eq("state", state || "").select("criado_em");
  if (!est?.length || Date.now() - new Date(est[0].criado_em).getTime() > 3600_000)
    return t("Link vencido ou inválido. Abra o link de ligar o Search Console de novo.", 400);

  const r = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ code, client_id: cid, client_secret: csec, redirect_uri: REDIRECT, grant_type: "authorization_code" }),
  });
  const d = await r.json();
  if (!r.ok || !d.refresh_token) return t("O Google não devolveu a autorização (" + (d.error_description || d.error || r.status) + "). Tente de novo.", 400);

  const sr = await fetch("https://www.googleapis.com/webmasters/v3/sites", { headers: { Authorization: "Bearer " + d.access_token } });
  const sd = await sr.json();
  const tem = (sd.siteEntry || []).some((s: any) => /fluxapiscinas\.com\.br/.test(s.siteUrl));
  if (!tem) return t("Essa conta Google não tem acesso à propriedade fluxapiscinas.com.br no Search Console. Entre com a conta da Fluxa e tente de novo.", 403);

  const { error } = await admin.rpc("gsc_token_salvar", { p: d.refresh_token });
  if (error) return t("Não consegui guardar a autorização: " + error.message, 500);
  await admin.rpc("gsc_sincronizar", { p_empresa: null, p_dias: 480 });
  return t("Pronto! O Search Console da Fluxa está ligado ao sistema. Os números dos últimos 16 meses estão sendo copiados agora. Pode fechar esta aba.");
});
