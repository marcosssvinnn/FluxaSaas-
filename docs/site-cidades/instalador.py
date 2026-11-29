"""Página /instalador-de-equipamentos-de-piscina/ + "instalador" nas 4 páginas de serviço
+ coerência (faixa de preço com material, Brusque no rodapé, material incluso junto do preço).
Idempotente. Uso: python3 instalador.py <site_dir>   (29/11/2026)"""
import sys, os, re, json
from urllib.parse import quote
SITE = sys.argv[1]
DOCS = os.path.dirname(os.path.abspath(__file__))
SLUG = 'instalador-de-equipamentos-de-piscina'
URL = f'https://www.fluxapiscinas.com.br/{SLUG}/'
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def rep(s, a, b, n, onde=''):
    c = s.count(a); assert c == n, (onde, a[:80], c); return s.replace(a, b)
def sub1(s, pat, novo, onde=''):
    m = list(re.finditer(pat, s, re.S)); assert len(m) == 1, (onde, pat[:60], len(m))
    return s[:m[0].start()] + (novo(m[0]) if callable(novo) else novo) + s[m[0].end():]
def ic(n): return f'<span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#{n}"/></svg></span>'
CIDADES12 = ['Itapema', 'Balneário Camboriú', 'Camboriú', 'Porto Belo', 'Bombinhas', 'Itajaí', 'Navegantes',
             'Tijucas', 'Governador Celso Ramos', 'Penha', 'Balneário Piçarras', 'Brusque']
CID_TXT = ', '.join(CIDADES12[:-1]) + ' e ' + CIDADES12[-1]

base = rd('bomba-e-filtro/index.html')
WA_SVG = re.search(r'<svg viewBox="0 0 32 32" aria-hidden="true">.*?</svg>', base, re.S).group(0)
def wa(cls, ev, msg, txt):
    return f'<a class="btn {cls}" href="https://wa.me/5547999235475?text={quote(msg, safe="")}" data-wa="{ev}" data-msg="{msg}">{WA_SVG}{txt}</a>'

# ===================== PARTE 1: página nova =====================
TITLE = 'Instalador de equipamentos de piscina: comprou, a gente instala | Fluxa'
META = 'Comprou bomba de calor, motobomba, filtro ou gerador de cloro pela internet? A Fluxa instala, com material incluso. Itapema e região.'
MSG = 'Olá! Comprei um equipamento pra piscina e preciso instalar. Vou mandar a foto.'
MSG_ANTES = 'Olá! Vou comprar um equipamento pra piscina. Vou mandar o link e a foto da casa de máquinas.'
FAQ = [
    ('Vocês instalam equipamento comprado em qualquer loja ou site?', 'Sim, de qualquer marca. Só pedimos a foto ou o link antes, pra confirmar que o modelo serve na sua piscina.'),
    ('E se o equipamento vier com defeito?', 'A gente testa na instalação e registra tudo com fotos. Se aparecer defeito, o relatório ajuda você a acionar a loja ou o fabricante.'),
    ('O material de instalação está incluso?', 'Sim: canos, conexões, cabos e proteção elétrica de uma instalação padrão. Se a sua casa de máquinas pedir adaptação, isso aparece no valor fechado pela foto.'),
    ('Em quais cidades?', f'{CID_TXT}.'),
]
CARDS = [
    ('../trocador-de-calor/', 'i-calor', 'Bomba de calor (trocador de calor)', 'A partir de R$&nbsp;1.490'),
    ('../bomba-e-filtro/', 'i-motobomba', 'Motobomba', 'A partir de R$&nbsp;265'),
    ('../bomba-e-filtro/', 'i-filtro', 'Filtro', 'A partir de R$&nbsp;435'),
    ('../gerador-de-cloro-e-led/', 'i-painel', 'Gerador de cloro, LED, painéis e comandos', 'Sob orçamento'),
    ('../sauna-e-spa/', 'i-sauna', 'Sauna e spa', 'Sob orçamento'),
]
PASSOS = [
    ('i-camera', 'Manda a foto', 'Do equipamento (ou do link da compra) e da casa de máquinas.'),
    ('i-preco', 'Valor fechado', 'A gente responde com o valor e o que entra, antes de agendar.'),
    ('i-motobomba', 'Instalação e teste', 'Hidráulica, elétrica, programação e teste com a piscina funcionando.'),
    ('i-relatorio', 'Relatório com fotos', 'E 90 dias de garantia na mão de obra.'),
]
LD = [
    {"@context": "https://schema.org", "@type": "Service", "name": "Instalação de equipamentos de piscina",
     "serviceType": "Instalador de equipamentos de piscina", "provider": {"@id": "https://www.fluxapiscinas.com.br/#empresa"},
     "areaServed": [{"@type": "City", "name": f"{c}, SC"} for c in CIDADES12], "url": URL},
    {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]},
    {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Fluxa", "item": "https://www.fluxapiscinas.com.br/"},
        {"@type": "ListItem", "position": 2, "name": "Comprou? A gente instala", "item": URL}]},
]
MAIN = f'''<main class="reord">
<section data-o="0" class="hero" id="inicio" data-sec="hero">
  <div class="hero-bg" role="img" aria-label="Água de piscina"></div>
  <div class="wrap">
    <p class="crumb"><a href="../">Fluxa</a> / Comprou? A gente instala</p>
    <h1 class="h1-big">Comprou o equipamento? <b>A gente instala.</b></h1>
    <p class="sub">Bomba de calor, motobomba, filtro, gerador de cloro e LED de qualquer marca, comprados onde você preferir. A Fluxa faz a instalação com material de hidráulica e elétrica incluso, testa com a piscina funcionando e explica como usar.</p>
    <div class="hero-ctas">
      {wa('btn-lar', 'hero', MSG, 'Mandar foto no WhatsApp')}
      <a class="btn btn-ghost" href="../quanto-custa/" data-ev="cta_instalador_valores">Ver valores →</a>
    </div>
  </div>
</section>

<section data-bg="w" data-dbg="a" data-o="1" class="sec" id="antes" data-sec="antes_comprar" style="background:var(--are)">
  <div class="wrap">
    <p class="eyebrow">Antes de comprar</p>
    <h2>Antes de comprar, manda pra gente.</h2>
    <p class="lead">Antes de fechar a compra, manda o link do equipamento e uma foto da casa de máquinas. A gente confere se a potência, a bitola e a tensão servem na sua piscina. Evita comprar um modelo que depois não encaixa na hidráulica ou no quadro.</p>
    <p style="margin-top:30px">{wa('btn-lar', 'antes_comprar', MSG_ANTES, 'Mandar o link e a foto')}</p>
  </div>
</section>

<section data-bg="w" data-dbg="w" data-o="2" class="sec os-sec" id="o-que-instala" data-sec="o_que_instala">
  <div class="wrap">
    <p class="eyebrow">O que a gente instala</p>
    <h2>De qualquer marca, comprado onde você preferir.</h2>
    <div class="os-grid">{"".join(f'<a class="os-card" href="{h}">{ic(i)}<b>{t}</b><span>{p}</span></a>' for h, i, t, p in CARDS)}</div>
    <p class="lead" style="font-size:15px;margin-top:22px">Valores com material de instalação incluso. <a href="../quanto-custa/#o-que-entra">O que entra em cada um →</a></p>
  </div>
</section>

<section data-bg="a" data-dbg="a" data-o="3" class="online sec" id="como-funciona" data-sec="como_funciona">
  <div class="wrap">
    <p class="eyebrow" style="color:var(--mar)">Como funciona</p>
    <h2>Da foto à piscina funcionando.</h2>
    <div class="steps">
{chr(10).join(f'      <div class="step reveal">{ic(i)}<div class="n">{k:02d}</div><h3>{t}</h3><p>{p}</p></div>' for k, (i, t, p) in enumerate(PASSOS, 1))}
    </div>
    <p style="margin-top:34px">{wa('btn-mar', 'como_funciona', MSG, 'Mandar foto no WhatsApp')}</p>
  </div>
</section>

<section data-bg="w" data-dbg="w" data-o="4" class="sec faq-sec" id="duvidas" data-sec="duvidas">
  <div class="wrap faq-grid">
    <div class="faq-side">
      <p class="eyebrow">Dúvidas sobre a instalação</p>
      <h2>Antes de comprar.</h2>
      <p class="lead">As perguntas que mais chegam no WhatsApp. Não achou a sua?</p>
      <a class="faq-wa" href="https://wa.me/5547999235475?text={quote('Olá! Tenho uma dúvida sobre a instalação de um equipamento:', safe='')}" data-wa="duvidas" data-msg="Olá! Tenho uma dúvida sobre a instalação de um equipamento:">Pergunta direto no WhatsApp →</a>
    </div>
    <div class="faq">{"".join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in FAQ)}</div>
  </div>
</section>

<section data-o="7" class="cta sec" data-sec="cta">
  <div class="wrap">
    <p class="eyebrow">Orçamento pelo WhatsApp</p>
    <h2 class="cta-h">Comprou o equipamento? <span>Manda a foto.</span></h2>
    <p class="sub">Foto do equipamento (ou o link da compra) e da casa de máquinas. A gente responde com o valor fechado.</p>
    <div class="hero-ctas">{wa('btn-lar', 'final', MSG, '<span class="d-only">(47) 99923-5475</span><span class="m-only">WhatsApp</span>')}
    <a class="btn btn-ghost" href="tel:+5547999235475" data-ev="phone_click"><span class="m-only"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-fone"/></svg></span>Ligar</a></div>
    <p class="cta-ok"><span>✓ Material de instalação incluso</span><span>✓ Qualquer marca</span><span>✓ Relatório com fotos</span><span>✓ 90 dias de garantia na mão de obra</span></p>
    <ul class="cta-sel">CTASEL</ul>
  </div>
</section>
</main>'''

if not os.path.exists(os.path.join(SITE, SLUG, 'index.html')):
    s = base
    chk = re.search(r'<ul class="cta-sel"><li>(<svg.*?</svg>)', s, re.S).group(1)
    s = sub1(s, r'<title>.*?</title>', f'<title>{TITLE}</title>')
    s = sub1(s, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{META}">')
    s = sub1(s, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{URL}">')
    s = sub1(s, r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="Comprou? A gente instala · Fluxa">')
    s = sub1(s, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{META}">')
    s = sub1(s, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{URL}">')
    s = sub1(s, r'<meta property="og:image" content="[^"]*">', '<meta property="og:image" content="https://www.fluxapiscinas.com.br/assets/og/home.png">')
    s = sub1(s, r'<script type="application/ld\+json">.*?</script>', '<script type="application/ld+json">' + json.dumps(LD, ensure_ascii=False) + '</script>')
    s = rep(s, '<body data-page="bomba">', '<body data-page="instalador">', 1)
    s = s.replace(' aria-current="page"', '')
    s = sub1(s, r'<nav class="wrap subnav" aria-label="Nesta página">.*?</nav>',
             '<nav class="wrap subnav" aria-label="Nesta página"><a href="#antes">Antes de comprar</a><a href="#o-que-instala">O que a gente instala</a><a href="#como-funciona">Como funciona</a><a href="#duvidas">Dúvidas</a></nav>')
    # topo e barra fixa: mesma mensagem
    s, k = re.subn(r'href="https://wa\.me/5547999235475\?text=[^"]*"( data-wa="(?:topo|barra_fixa)") data-msg="[^"]*"',
                   lambda m: f'href="https://wa.me/5547999235475?text={quote(MSG, safe="")}"{m.group(1)} data-msg="{MSG}"', s)
    assert k == 2, k
    s = sub1(s, r'<main class="reord">.*?</main>',
             MAIN.replace('CTASEL', ''.join(f'<li>{chk}{x}</li>' for x in ['Material de instalação incluso', 'Relatório com fotos', '90 dias de garantia na mão de obra'])))
    s = rep(s, '\n<script src="../assets/ferramentas.js?v=1795280961" defer></script>', '', 1)
    os.makedirs(os.path.join(SITE, SLUG), exist_ok=True)
    wr(f'{SLUG}/index.html', s)

# ===================== PARTE 2: "instalador" nas 4 páginas =====================
LINK = f'<a href="/{SLUG}/">Comprou? A gente instala →</a>'
INST = {
    'trocador-de-calor': ('De qualquer marca. A instalação é o que define se ela entrega o que promete.</p>',
                          'Procurando instalador de bomba de calor? A Fluxa instala de qualquer marca, comprada onde você preferir.'),
    'bomba-e-filtro': ('Comprada na loja de sua preferência. A gente confere antes se ela combina com o filtro e com a piscina.</p>',
                       'Procurando instalador de motobomba e filtro? A Fluxa instala de qualquer marca, comprados onde você preferir.'),
    'gerador-de-cloro-e-led': ('Se ainda não tem o equipamento, a gente passa a especificação pelo volume da piscina.</p>',
                               'Procurando instalador de gerador de cloro, LED e comandos? A Fluxa instala de qualquer marca, comprados onde você preferir.'),
    'sauna-e-spa': ('De qualquer marca. Se ainda não tem o equipamento, a gente passa a especificação pela medida da sauna.</p>',
                    'Procurando instalador de equipamentos de sauna e spa? A Fluxa instala de qualquer marca, comprados onde você preferir.'),
}
for pg, (ancora, frase) in INST.items():
    p = f'{pg}/index.html'; s = rd(p)
    if SLUG in s.split('<footer>')[0]: continue
    s = rep(s, ancora, ancora + f'\n    <p class="lead" style="font-size:15px">{frase} {LINK}</p>', 1, p)
    wr(p, s)

# ===================== PARTE 3: coerência =====================
FAIXA_OLD = 'Mão de obra a partir de R$ 265 · valor fechado pela foto'
FAIXA_NEW = 'A partir de R$ 265, com material de instalação · valor fechado pela foto'
OSC_OLD = '<span>Mão de obra a partir de quanto e como fechar o valor.</span>'
OSC_NEW = '<span>A partir de quanto, com material de instalação incluso, e como fechar o valor.</span>'
PRECO = {
    'bomba-e-filtro/index.html': ('Instalação de motobomba a partir de R$ 265 · valor fechado pela foto', 'Instalação de motobomba a partir de R$ 265, com material de instalação incluso · valor fechado pela foto'),
    'motor-de-piscina-queimou/index.html': ('Instalação de motobomba a partir de R$ 265, com 90 dias de garantia na mão de obra.', 'Instalação de motobomba a partir de R$ 265, com material de instalação incluso e 90 dias de garantia na mão de obra.'),
    'troca-de-areia-do-filtro/index.html': ('a troca do filtro sai a partir de R$ 435.', 'a troca do filtro sai a partir de R$ 435, com material de instalação incluso.'),
}
SERV_LI = lambda pre: f'<li><a href="{pre}gerador-de-cloro-e-led/">Gerador de cloro e LED</a></li><li><a href="{pre}quanto-custa/">Quanto custa</a></li>'
SERV_NEW = lambda pre: f'<li><a href="{pre}gerador-de-cloro-e-led/">Gerador de cloro e LED</a></li><li><a href="{pre}{SLUG}/">Comprou? A gente instala</a></li><li><a href="{pre}quanto-custa/">Quanto custa</a></li>'

def coerencia(s, rel):
    s = s.replace(FAIXA_OLD, FAIXA_NEW).replace(OSC_OLD, OSC_NEW)
    # bug do gerar.py (trocava "Bombinhas" pelo nome da cidade também nos links): link de /bombinhas/ sempre "Bombinhas"
    s = re.sub(r'(<a href="(?:\.\./|/)?bombinhas/">)(?!Bombinhas<)[^<]*(</a>)', r'\1Bombinhas\2', s)
    if rel in PRECO and PRECO[rel][1] not in s:
        s = rep(s, PRECO[rel][0], PRECO[rel][1], 1, rel)
    m = re.search(r'<p class="foot-cities">(.*?)</p>', s, re.S)
    if m and 'Brusque' not in m.group(1):
        s = s[:m.end(1)] + ' · Brusque' + s[m.end(1):]
    if '<p class="fh">SERVIÇOS</p>' in s and f'{SLUG}/">Comprou' not in s:
        pre = re.search(r'<li><a href="([^"]*)gerador-de-cloro-e-led/">Gerador de cloro e LED</a></li><li><a href="\1quanto-custa/">Quanto custa</a></li>', s).group(1)
        s = rep(s, SERV_LI(pre), SERV_NEW(pre), 1, rel)
    return s

for root, _, fs in os.walk(SITE):
    if '.netlify' in root: continue
    for f in fs:
        if not f.endswith('.html'): continue
        rel = os.path.relpath(os.path.join(root, f), SITE)
        s = rd(rel); n = coerencia(s, rel)
        if n != s: wr(rel, n)

# modelo das páginas de cidade e gerar.py: mesmas mudanças, pra não voltar ao regenerar
mp = os.path.join(DOCS, 'modelo-bombinhas-original.html'); m0 = open(mp, encoding='utf-8').read()
m1 = coerencia(m0, 'modelo')
if m1 != m0: open(mp, 'w', encoding='utf-8').write(m1)
gp = os.path.join(DOCS, 'gerar.py'); g = open(gp, encoding='utf-8').read()
if "bombinhas/\">Bombinhas</a>'" not in g:
    g = rep(g, "    T = T.replace('Bombinhas', n)\n", "    T = T.replace('Bombinhas', n)\n    T = T.replace(f'bombinhas/\">{n}</a>', 'bombinhas/\">Bombinhas</a>')  # o link continua sendo de Bombinhas\n", 1, 'gerar.py')
    open(gp, 'w', encoding='utf-8').write(g)
if "{links(ORDEM, pre)} · Brusque</p>" not in g:
    g = rep(g, "{links(ORDEM, pre)}</p>', T)", "{links(ORDEM, pre)} · Brusque</p>', T)", 1, 'gerar.py')
    open(gp, 'w', encoding='utf-8').write(g)

# home: bloco de chamada logo depois dos serviços
s = rd('index.html')
if 'class="inst-call' not in s:
    bloco = (f'\n    <div class="inst-call reveal"><div><h3>Comprou o equipamento? A gente instala.</h3>'
             f'<p>Bomba de calor, motobomba, filtro, gerador de cloro e LED de qualquer marca, comprados onde você preferir. Com material de hidráulica e elétrica incluso.</p></div>'
             f'<div class="inst-call-ctas">{wa("btn-lar", "home_instalador", MSG, "Mandar foto no WhatsApp")}<a class="btn btn-ghost" href="{SLUG}/" data-ev="cta_home_instalador">Como funciona →</a></div></div>')
    s = sub1(s, r'(<section data-bg="a" data-dbg="a" class="sec" id="servicos".*?</article>\n    </div>)', lambda m: m.group(1) + bloco)
    wr('index.html', s)
c = rd('assets/fluxa.css')
if '.h1-big' not in c:
    c += ('\n/* /instalador-de-equipamentos-de-piscina/: o H1 é o título grande; preço dos cards visível no celular */\n'
          '.hero h1.h1-big{font-size:clamp(38px,6.2vw,84px);font-weight:900;line-height:.98;letter-spacing:-.035em;max-width:980px;margin-top:18px}\n'
          '.hero h1.h1-big b{color:var(--lar)!important;font-weight:900}\n'
          '#o-que-instala .os-card span:not(.ic-c){display:block}\n')
    wr('assets/fluxa.css', c)
if '.inst-call' not in c:
    wr('assets/fluxa.css', c + '\n/* home: chamada "Comprou? A gente instala" logo depois dos serviços */\n'
       '.inst-call{display:flex;align-items:center;justify-content:space-between;gap:28px;margin-top:34px;padding:30px 34px;border-radius:var(--r);background:var(--mar);color:#fff}\n'
       '.inst-call .eyebrow{color:var(--lar)}\n.inst-call h3{color:#fff;font-size:clamp(22px,2.4vw,30px);margin:6px 0 10px}\n.inst-call p{color:rgba(255,255,255,.8);margin:0;max-width:620px}\n'
       '.inst-call-ctas{display:flex;flex-wrap:wrap;gap:12px;flex-shrink:0}\n'
       '@media(max-width:800px){.inst-call{flex-direction:column;align-items:flex-start;padding:24px 20px}.inst-call-ctas{width:100%}.inst-call-ctas .btn{flex:1 1 100%;justify-content:center}}\n')

# sitemap e llms.txt
s = rd('sitemap.xml')
if SLUG not in s:
    s = rep(s, '<url><loc>https://www.fluxapiscinas.com.br/quanto-custa/</loc>',
            f'<url><loc>{URL}</loc><lastmod>2026-11-29</lastmod><priority>0.8</priority></url>\n<url><loc>https://www.fluxapiscinas.com.br/quanto-custa/</loc>', 1)
    for pg in ['index', 'trocador-de-calor', 'bomba-e-filtro', 'sauna-e-spa', 'gerador-de-cloro-e-led', 'motor-de-piscina-queimou', 'troca-de-areia-do-filtro']:
        loc = 'https://www.fluxapiscinas.com.br/' + ('' if pg == 'index' else pg + '/')
        s, k = re.subn(r'(<loc>' + re.escape(loc) + r'</loc><lastmod>)[^<]*', r'\g<1>2026-11-29', s); assert k == 1, pg
    wr('sitemap.xml', s)
s = rd('llms.txt')
if SLUG not in s:
    s = rep(s, '- [Quanto custa]', f'- [Comprou? A gente instala]({URL}): instalação de equipamento comprado em qualquer loja ou site (bomba de calor, motobomba, filtro, gerador de cloro, LED, sauna e spa), com material de instalação incluso; antes de comprar, a Fluxa confere pelo link se o modelo serve.\n- [Quanto custa]', 1)
    wr('llms.txt', s)

# ===================== conferência =====================
erros = []
for root, _, fs in os.walk(SITE):
    if '.netlify' in root: continue
    for f in fs:
        p = os.path.join(root, f); rel = os.path.relpath(p, SITE)
        if not f.endswith(('.html', '.txt', '.xml')): continue
        t = open(p, encoding='utf-8').read()
        for x in ['Mão de obra a partir', 'material à parte', '1.265', '[X]']:
            if x in t: erros.append((rel, x))
        for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S): json.loads(b)
        if f.endswith('.html') and '<footer>' in t:
            fc = re.search(r'<p class="foot-cities">(.*?)</p>', t, re.S).group(1)
            falta = [c for c in CIDADES12 if c not in re.sub('<[^>]+>', '', fc)]
            if falta: erros.append((rel, 'rodapé sem', falta))
for pg in [SLUG] + list(INST):
    if 'instalador' not in rd(f'{pg}/index.html').split('<footer>')[0].lower(): erros.append((pg, 'sem instalador'))
assert not erros, erros
print('ok')
