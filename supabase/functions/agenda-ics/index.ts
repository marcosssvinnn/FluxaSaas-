// Agenda da empresa em formato iCalendar (.ics), pra assinar no Google Agenda
// ("Adicionar agenda > Por URL"). Sem login: o link carrega um token secreto
// por empresa (empresas.agenda_token, gerado/renovado pela RPC agenda_link,
// só gestor). Renovar o token derruba o link antigo.
// Traz as OS agendadas/em andamento/concluídas de 60 dias atrás até 1 ano à frente.
import { createClient } from "npm:@supabase/supabase-js@2";

const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, {
  auth: { persistSession: false },
});

function esc(s: unknown): string {
  return String(s ?? "").replace(/\\/g, "\\\\").replace(/;/g, "\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n");
}
// Linhas do iCal têm limite de 75 octetos: dobra com CRLF + espaço.
function dobra(l: string): string {
  const enc = new TextEncoder(); const out: string[] = []; let cur = "";
  for (const ch of l) {
    if (enc.encode(cur + ch).length > 73) { out.push(cur); cur = " " + ch; } else cur += ch;
  }
  out.push(cur); return out.join("\r\n");
}
function dt(d: string, h?: string | null): string {
  const [y, m, dd] = d.split("-");
  const [hh, mi] = (h || "08:00").slice(0, 5).split(":");
  return `${y}${m}${dd}T${(hh || "08").padStart(2, "0")}${(mi || "00").padStart(2, "0")}00`;
}
function soma(d: string, h: string | null | undefined, min: number): string {
  const [y, m, dd] = d.split("-").map(Number);
  const [hh, mi] = (h || "08:00").slice(0, 5).split(":").map(Number);
  const t = new Date(Date.UTC(y, m - 1, dd, hh || 8, mi || 0) + min * 60000);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${t.getUTCFullYear()}${p(t.getUTCMonth() + 1)}${p(t.getUTCDate())}T${p(t.getUTCHours())}${p(t.getUTCMinutes())}00`;
}

Deno.serve(async (req) => {
  const u = new URL(req.url);
  const t = (u.searchParams.get("t") || "").replace(/\.ics$/i, "");
  if (!/^[0-9a-f-]{36}$/i.test(t)) return new Response("Link inválido", { status: 404 });
  const { data: emp } = await sb.from("empresas").select("id,nome").eq("agenda_token", t).maybeSingle();
  if (!emp) return new Response("Link inválido", { status: 404 });

  const ini = new Date(Date.now() - 60 * 86400000).toISOString().slice(0, 10);
  const fim = new Date(Date.now() + 366 * 86400000).toISOString().slice(0, 10);
  const { data: os } = await sb.from("ordens_servico")
    .select("id,numero,cliente,local_servico,data_servico,hora,tecnico,servicos,status,duracao_min")
    .eq("empresa_id", emp.id).in("status", ["agendado", "em_andamento", "concluido"])
    .gte("data_servico", ini).lte("data_servico", fim).limit(2000);

  const agora = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
  const linhas = [
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Fluxa//Agenda//PT-BR", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
    `X-WR-CALNAME:${esc(emp.nome || "Fluxa")} · Serviços`, "X-WR-TIMEZONE:America/Sao_Paulo",
    "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H",
  ];
  for (const o of os || []) {
    if (!o.data_servico || !/^\d{4}-\d{2}-\d{2}$/.test(String(o.data_servico))) continue;
    const svcs = (Array.isArray(o.servicos) ? o.servicos : []).map((s: any) => typeof s === "string" ? s : s?.desc).filter(Boolean);
    const dur = Math.max(30, Number(o.duracao_min) || 120);
    const num = String(o.numero || "").padStart(3, "0");
    const tit = `${o.status === "concluido" ? "✅ " : ""}OS #${num} · ${o.cliente || "Cliente"}`;
    const desc = [svcs.length ? "Serviços: " + svcs.join(", ") : "", o.tecnico ? "Técnico: " + o.tecnico : ""].filter(Boolean).join("\n");
    linhas.push("BEGIN:VEVENT", `UID:os-${o.id}@fluxa`, `DTSTAMP:${agora}`,
      `DTSTART;TZID=America/Sao_Paulo:${dt(o.data_servico, o.hora)}`,
      `DTEND;TZID=America/Sao_Paulo:${soma(o.data_servico, o.hora, dur)}`,
      dobra(`SUMMARY:${esc(tit)}`));
    if (o.local_servico) linhas.push(dobra(`LOCATION:${esc(o.local_servico)}`));
    if (desc) linhas.push(dobra(`DESCRIPTION:${esc(desc)}`));
    linhas.push("END:VEVENT");
  }
  linhas.push("END:VCALENDAR");
  return new Response(linhas.join("\r\n") + "\r\n", {
    headers: { "Content-Type": "text/calendar; charset=utf-8", "Cache-Control": "max-age=900",
      "Content-Disposition": 'inline; filename="fluxa-agenda.ics"' },
  });
});
