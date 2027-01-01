"""Rodada de 09/12/2026 na /quanto-custa/ (análise do Search Console: posição 6, CTR 0,5%):
- title/og:title com o serviço e o preço junto (o "R$ 265" colado na motobomba, não na bomba de calor);
- topo sem "Quanto custa?" repetido (vira "Tabela de preços.");
- seção nova #valor-total: quanto fica no total com a bomba de calor, por tamanho de piscina
  (potência e faixa de preço lidas das páginas de 20 a 60 mil litros, quadro "com capa, o ano inteiro");
- pergunta nova no FAQ + FAQPage do JSON-LD refeito a partir do HTML.
Roda por ÚLTIMO (depois de fotos-servicos.py). Idempotente.
Uso: python3 quanto-custa-dez.py <site_dir>"""
import sys, os, re, json, html
SITE = sys.argv[1]
HOJE = '2026-12-09'
INST = 1490
P = 'quanto-custa/index.html'
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def brl(v): return 'R$\u00a0' + f'{v:,.0f}'.replace(',', '.')
def num(t): return int(t.replace('.', ''))

TIT = 'Instalação de motobomba a partir de R$ 265, bomba de calor e filtro'
s = rd(P); s0 = s
s = re.sub(r'<title>[^<]*</title>', f'<title>{TIT} | Fluxa</title>', s, count=1)
s = re.sub(r'(<meta property="og:title" content=")[^"]*', r'\g<1>' + TIT + ' · Fluxa', s, count=1)
s = re.sub(r'(<meta name="twitter:title" content=")[^"]*', r'\g<1>' + TIT + ' · Fluxa', s, count=1)
s = s.replace('<p class="hero-display sm">Quanto<br><span>custa?</span></p>',
              '<p class="hero-display sm">Tabela<br><span>de preços.</span></p>')

# --- quanto fica no total, a partir das páginas de volume ---
linhas, faixa = [], []
for v in (20, 30, 40, 50, 60):
    pg = rd(f'aquecedor-para-piscina-{v}-mil-litros/index.html')
    box = re.search(r'<h3>Com capa térmica, o ano inteiro</h3>(.*?)</div>', pg, re.S)
    assert box, v
    btu = re.search(r'Precisa de cerca de ([\d.]+) BTU/h', box.group(1)).group(1)
    pmin, pmax = re.search(r'custavam de <b>R\$ ([\d.]+)</b> a <b>R\$ ([\d.]+)</b>', box.group(1)).groups()
    tmin, tmax = num(pmin) + INST, num(pmax) + INST
    faixa.append((v, tmin, tmax))
    linhas.append(f'<li><b><a href="../aquecedor-para-piscina-{v}-mil-litros/">Piscina de {v} mil litros</a></b>'
                  f'<span style="white-space:normal">cerca de {btu}\u00a0BTU/h · máquina de R$\u00a0{pmin} a R$\u00a0{pmax} + instalação · '
                  f'total de {brl(tmin)} a {brl(tmax)}</span></li>')
SEC = f'''<section data-bg="a" data-dbg="a" class="sec" id="valor-total" data-sec="valor_total">
  <div class="wrap">
    <p class="eyebrow">Bomba de calor</p>
    <h2>Quanto fica no total pra aquecer a piscina.</h2>
    <p class="lead">A instalação é a menor parte da conta: o que pesa é a máquina, e ela depende do tamanho da piscina. Abaixo, a máquina mais barata e a mais cara entre as que dão conta de cada tamanho, com capa térmica e pra usar o ano inteiro, somadas à instalação a partir de {brl(INST)}.</p>
    <div class="aq-cols" style="grid-template-columns:1fr"><div class="aq-box"><h3>Máquina + instalação, por tamanho</h3><ul>{''.join(linhas)}</ul><p class="aq-preco">Sem capa a piscina pede mais potência, e a máquina sai mais cara.</p></div></div>
    <p class="calc-tab-nota">Preços das máquinas vistos no Mercado Livre em dez/2026. Podem mudar; a gente indica o modelo e você compra onde preferir.</p>
    <p class="aq-inst">Quer a conta da sua piscina? <a href="../calculadora-bomba-de-calor/">Use a calculadora de bomba de calor →</a></p>
  </div>
</section>
'''
if 'id="valor-total"' in s:
    s = re.sub(r'<section[^>]*id="valor-total".*?</section>\n', SEC, s, count=1, flags=re.S)
else:
    a = '<section class="sec dark" id="o-que-muda"'
    assert s.count(a) == 1
    s = s.replace(a, SEC + '\n' + a)

# --- FAQ ---
v0, t0, _ = faixa[0]; v1, _, t1 = faixa[-1]
Q = 'Quanto fica no total pra aquecer a piscina com bomba de calor?'
A = (f'Somando máquina e instalação, uma piscina de {v0} mil litros fica a partir de cerca de {brl(t0)}, '
     f'e uma de {v1} mil litros pode chegar a {brl(t1)}, com capa térmica e pra usar o ano inteiro. '
     f'A instalação é a partir de {brl(INST)}; o resto é a máquina, que depende do tamanho e de onde você compra.')
if f'<summary>{Q}</summary>' in s:
    s = re.sub(r'<details><summary>' + re.escape(Q) + r'</summary><p>.*?</p></details>',
               f'<details><summary>{Q}</summary><p>{A}</p></details>', s, count=1, flags=re.S)
else:
    m = re.search(r'<div class="faq">(.*?)</div>', s, re.S); assert m
    k = m.group(1).find('<details><summary>Tem garantia?</summary>')
    corpo = m.group(1)[:k] + f'<details><summary>{Q}</summary><p>{A}</p></details>' + m.group(1)[k:]
    s = s[:m.start(1)] + corpo + s[m.end(1):]

vis = [(html.unescape(re.sub(r'<[^>]+>', '', q)).strip(), html.unescape(re.sub(r'<[^>]+>', '', a)).strip())
       for q, a in re.findall(r'<details><summary>(.*?)</summary>(.*?)</details>', s, re.S)]
def fix(m):
    d = json.loads(m.group(1)); achou = False
    for o in (d if isinstance(d, list) else [d]):
        if o.get('@type') == 'FAQPage':
            achou = True
            o['mainEntity'] = [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in vis]
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + '</script>' if achou else m.group(0)
s = re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, s, flags=re.S)

if s != s0:
    wr(P, s)
    sm = rd('sitemap.xml')
    sm = re.sub(r'(<loc>https://www\.fluxapiscinas\.com\.br/quanto-custa/</loc>\s*<lastmod>)[^<]*', r'\g<1>' + HOJE, sm)
    wr('sitemap.xml', sm)
print('quanto-custa:', 'alterada' if s != s0 else 'sem mudança', '| faixas:', faixa)
