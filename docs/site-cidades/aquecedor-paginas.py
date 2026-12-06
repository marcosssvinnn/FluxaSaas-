"""Páginas "qual comprar" (06/12/2026): /melhor-trocador-de-calor-para-piscina/ e 5 páginas por volume
(/aquecedor-para-piscina-20-mil-litros/ … 60), com a calculadora em modo compacto, faixa de preço do Mercado Livre
(precoVisto do catálogo, só modelos com link) e FAQPage. Também: grupo "Qual aquecedor comprar" no rodapé de todas
as páginas, links em /trocador-de-calor/, na calculadora e na home, chamadas de "calculadora" trocadas, CSS do modo
compacto, sitemap e llms.txt. Todos os números saem da própria calculadora (node). Idempotente.
Roda por ÚLTIMO na cadeia (depois de catalogo-dez.py).
Uso: python3 -I aquecedor-paginas.py <site_dir>"""
import sys, os, re, json, html, subprocess, glob, urllib.parse
SITE = sys.argv[1]
BASE = 'https://www.fluxapiscinas.com.br'
CENTRAL = 'melhor-trocador-de-calor-para-piscina'
VOLS = [20, 30, 40, 50, 60]
def vslug(n): return f'aquecedor-para-piscina-{n}-mil-litros'
CSS_V = '1797292800'   # fluxa.css (06/12/2026)
HOJE = '2026-12-06'
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def e(s): return html.escape(str(s), quote=True)
def br(x, d=0): return f'{x:,.{d}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
def rs(x): return 'R$ ' + br(x)
def sub1(s, pat, novo, onde=''):
    m = list(re.finditer(pat, s, re.S)); assert len(m) == 1, (onde, pat[:60], len(m))
    return s[:m[0].start()] + (novo(m[0]) if callable(novo) else novo) + s[m[0].end():]
def ic(n): return f'<span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#{n}"/></svg></span>'

# ---------- números (a mesma conta da calculadora) ----------
JS = r'''const A=process.argv[1]+'/assets/',C=require(A+'calculadora.js'),cfg=require(A+'calculadora-config.json'),cat=require(A+'catalogo-bombas.json').modelos;
const marcas=[...new Set(cat.filter(m=>m.link).map(m=>m.marca))];
function ent(l,capa,epoca){return {formato:'retangular',sabeVolume:true,litros:l,area:C.areaPorVolume(l),ambiente:'aberta',vento:'fraco',capa,epoca,tAtual:cfg.tAguaInicial,tDesejada:28,extras:[],regiao:'sul-litoral'}}
function caso(l,capa,ep){const x=ent(l,capa,ep),r=C.calcular(x,cfg),es=C.escolher(r,x,cat,cfg);
 const pm=marcas.map(mc=>{const s=C.escolher(r,x,cat.filter(m=>m.marca===mc),cfg);const c=s.cards[0];return c?{marca:mc,modelo:c.modelo.modelo,cap:c.capUnit,col:c.col,preco:c.modelo.precoVisto||null}:null}).filter(Boolean);
 return {btu:r.btu,area:r.area,maquinas:pm,grande:C.casoEspecial(r,x,es,cfg).grande}}
const out={vol:{},marcas:{}};
for(const n of %s){const l=n*1000;out.vol[n]={capa:caso(l,true,'ano'),sem:caso(l,false,'ano'),verao:caso(l,true,'verao')}}
for(const mc of marcas){const ms=cat.filter(m=>m.marca===mc&&m.link);out.marcas[mc]={min:Math.min(...ms.map(m=>m.nominal)),max:Math.max(...ms.map(m=>m.nominal)),fab:ms.some(m=>m.cap15Fonte==='fabricante'),todosFab:ms.every(m=>m.cap15Fonte==='fabricante')}}
out.precos=cat.filter(m=>m.link&&m.precoVisto).map(m=>[m.nominal,m.precoVisto,m.precoData]);
console.log(JSON.stringify(out));''' % json.dumps(VOLS)
N = json.loads(subprocess.run(['node', '-e', JS, os.path.abspath(SITE)], capture_output=True, text=True, check=True).stdout)
V = {int(k): v for k, v in N['vol'].items()}
assert all(not V[n][k]['grande'] for n in VOLS for k in ('capa', 'sem'))
PDATA = N['precos'][0][2]
FAIXAS = [('Até 30 mil BTU/h', 0, 30000), ('30 mil a 50 mil BTU/h', 30000, 50000), ('50 mil a 80 mil BTU/h', 50000, 80000),
          ('80 mil a 120 mil BTU/h', 80000, 120000), ('Acima de 120 mil BTU/h', 120000, 10 ** 9)]
def faixa(lo, hi):
    ps = [p for nom, p, _ in N['precos'] if lo < nom <= hi]
    return (min(ps), max(ps), len(ps)) if ps else None
NOTA_PRECO = f'Preços vistos no Mercado Livre em {PDATA}. Podem mudar; o valor atual está no link de cada máquina.'
INSTAL = 'Instalação a partir de R$ 1.490 no litoral norte de SC, com material incluso'
PMIN, PMAX = min(p for _, p, _ in N['precos']), max(p for _, p, _ in N['precos'])
MARCAS = ['Komeco', 'Fromtherm', 'Nautilus', 'Sodramar', 'Brustec']
assert set(MARCAS) == set(N['marcas']), N['marcas'].keys()

# ---------- 1. grupo "Qual aquecedor comprar" no rodapé de todas as páginas ----------
FOOT_AQ = ('<p class="foot-cities foot-aq"><span>Qual aquecedor comprar:</span> '
           f'<a href="/{CENTRAL}/">Melhor trocador de calor para piscina</a> · '
           + ' · '.join(f'<a href="/{vslug(n)}/">{n} mil litros</a>' for n in VOLS) + '</p>')
for p in sorted(glob.glob(os.path.join(SITE, '**', 'index.html'), recursive=True)) + [os.path.join(SITE, 'privacidade.html')]:
    rel = os.path.relpath(p, SITE); s = rd(rel)
    if '<p class="foot-cities">' not in s: continue
    s = re.sub(r'[ \t]*<p class="foot-cities foot-aq">.*?</p>\n', '', s)
    s = re.sub(r'\n[ \t]*<div class="copy">', '\n    <div class="copy">', s)   # recuo original
    s = sub1(s, r'(<p class="foot-cities">.*?</p>\n)', lambda m: m.group(1) + '    ' + FOOT_AQ + '\n', rel)
    s = re.sub(r'fluxa\.css\?v=\d+', 'fluxa.css?v=' + CSS_V, s)
    wr(rel, s)

# ---------- 2. chamadas e links nas páginas que já existem ----------
def troca(p, a, b, n=1):   # fora dos <script>; pula se já trocado
    s = rd(p); partes = re.split(r'(<script.*?</script>)', s, flags=re.S)
    fora = [x for i, x in enumerate(partes) if i % 2 == 0]
    if any(b in x for x in fora): return
    assert sum(x.count(a) for x in fora) == n, (p, a[:70])
    wr(p, ''.join(x.replace(a, b) if i % 2 == 0 else x for i, x in enumerate(partes)))
CHAMADA = 'Descubra o trocador de calor certo para a sua piscina'
troca('index.html', 'data-ev="cta_simulador_card">Calcular a potência</a>', f'data-ev="cta_simulador_card">{CHAMADA}</a>')
troca('index.html', 'É ela que deixa a piscina boa de usar fora do verão.</p>',
      f'É ela que deixa a piscina boa de usar fora do verão. <a href="{CENTRAL}/">Qual trocador de calor comprar →</a></p>')
troca('trocador-de-calor/index.html', '<a href="../calculadora-bomba-de-calor/#como-calcula">Como a conta é feita →</a></p>',
      f'<a href="../calculadora-bomba-de-calor/#como-calcula">Como a conta é feita →</a> · <a href="../{CENTRAL}/">Qual trocador de calor comprar →</a></p>')
VOL_LINKS = ' · '.join(f'<a href="../{vslug(n)}/">{n} mil litros</a>' for n in VOLS)
troca('calculadora-bomba-de-calor/index.html', 'o dimensionamento final é confirmado na visita técnica.</p>\n  </div>\n</section>\n\n<section class="sec dark" id="como-calcula"',
      f'o dimensionamento final é confirmado na visita técnica.</p>\n    <p class="calc-tab-nota">Por volume: {VOL_LINKS} · <a href="../{CENTRAL}/">Qual trocador de calor comprar</a></p>\n  </div>\n</section>\n\n<section class="sec dark" id="como-calcula"')
# frases com "calculadora" como chamada (o FAQPage guarda o mesmo texto, sem o link)
A1 = 'A <a href="../calculadora-bomba-de-calor/">calculadora de bomba de calor</a> dá uma estimativa para a sua piscina.'
B1 = f'Pra ter uma estimativa da sua: <a href="../calculadora-bomba-de-calor/">{CHAMADA}</a>.'
troca('bomba-de-calor-nao-esquenta/index.html', A1, B1)
s = rd('bomba-de-calor-nao-esquenta/index.html')
wr('bomba-de-calor-nao-esquenta/index.html', re.sub(r'<script type="application/ld\+json">.*?</script>', lambda m: m.group(0).replace(
    'A calculadora de bomba de calor dá uma estimativa para a sua piscina.', f'Pra ter uma estimativa da sua: {CHAMADA}.'), s, flags=re.S))
troca('instalador-de-equipamentos-de-piscina/index.html',
      'Para bomba de calor, a <a href="/calculadora-bomba-de-calor/">calculadora de bomba de calor</a> dá o BTU/h pelas medidas, pela cidade e pela capa térmica.',
      f'Para bomba de calor: <a href="/calculadora-bomba-de-calor/">{CHAMADA}</a>, com o BTU/h pelas medidas, pela cidade e pela capa térmica.')
# área opcional no "Já sei o volume"
for p in ('trocador-de-calor/index.html', 'calculadora-bomba-de-calor/index.html'):
    troca(p, '<label for="c-area">Área da superfície</label>', '<label for="c-area">Área da superfície <span class="cw-opc">(opcional)</span></label>')

# ---------- 3. CSS do modo compacto e das páginas novas ----------
MARCA = '/* Qual comprar: calculadora compacta e páginas por volume (06/12/2026) */'
CSS = MARCA + '''
.calc-mini{max-width:1040px;margin:0 auto;background:#fff;border:1px solid #E3DCCD;border-radius:24px;padding:24px;box-shadow:0 34px 70px -46px rgba(10,39,64,.5)}
.cm-form{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1.2fr) minmax(0,1fr) auto;gap:14px;align-items:end}
.cm-form .cw-cid{margin-top:0}
.cm-lbl{font-size:13px;font-weight:700;color:#2E3135}
.cm-form .cw-in{gap:7px}
.cm-form .cw-tile{padding:13px 14px;min-height:0}
.cm-form .cw-tiles{gap:8px}
.cm-go{min-height:54px;justify-content:center;white-space:nowrap}
.cm-pad{font-size:13px;color:#5A6470;margin:12px 0 0}
.cm-res:empty{display:none}
.cm-res{margin-top:20px;display:flex;flex-direction:column;gap:16px}
.cm-res .cw-err{margin:0}
.cm-btu{background:var(--mar);color:#fff;border-radius:18px;padding:20px 22px}
.cm-btu .big{display:flex;align-items:baseline;gap:8px;font-weight:800;font-size:clamp(40px,6vw,58px);line-height:1;color:#fff;margin-top:6px}
.cm-btu .big small{font-size:20px;color:var(--lar)}
.cm-btu .calc-resumo{margin-top:10px;color:#fff}
.cm-fora{margin:0;background:#FFF8F0;border:1px solid #E9B98A;border-radius:14px;padding:14px 16px;font-size:15px;color:#2E3135}
.cm-aj{margin:0;font-size:14px;color:#5A6470}
.cm-aj a{font-weight:800;color:var(--mar);text-decoration:underline;text-decoration-color:var(--lar);text-underline-offset:3px}
.cm-res .calc-afil{margin:0}
@media(max-width:860px){.cm-form{grid-template-columns:1fr 1fr}.cm-go{grid-column:1/-1}}
@media(max-width:560px){.calc-mini{padding:18px 16px;border-radius:20px}.cm-form{grid-template-columns:1fr}.cm-go{width:100%}.cm-aj span{display:block}}
.aq-cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin-top:28px}
.aq-box{background:#fff;border:1px solid #E3DCCD;border-radius:18px;padding:22px}
.aq-box h3{margin:0 0 4px;font-size:19px;color:var(--mar)}
.aq-box .aq-btu{margin:0 0 12px;font-weight:800;color:var(--lar);font-size:15px}
.aq-box ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.aq-box li{display:flex;justify-content:space-between;gap:12px;font-size:15px;color:#111;border-top:1px solid #EFEAE0;padding-top:8px}
.aq-box li span{color:#5A6470;white-space:nowrap}
.aq-box .aq-preco{margin:14px 0 0;font-size:14.5px;color:#2E3135}
.aq-inst{margin:18px 0 0;font-size:15.5px;color:#2E3135}
.aq-inst a{font-weight:800;color:var(--mar)}
.calc-tab td a{color:var(--mar);font-weight:800}
.aq-sub{font-size:14px;opacity:.85;margin:14px 0 0}
.hero .aq-sub{color:#fff}
@media(max-width:700px){.aq-cols{grid-template-columns:1fr}.aq-box li{flex-direction:column;gap:2px}}
@media(max-width:700px){footer .foot-cities.foot-aq{display:block!important;font-size:13px}}
'''
P = 'assets/fluxa.css'; css = rd(P)
if MARCA in css: css = css[:css.index(MARCA)].rstrip('\n') + '\n'
wr(P, css.rstrip('\n') + '\n' + CSS)

# ---------- 4. molde das páginas novas ----------
T = rd('trocador-de-calor/index.html')
WA_SVG = re.search(r'<svg viewBox="0 0 32 32" aria-hidden="true">.*?</svg>', T, re.S).group(0)
def wa_attr(msg, ev): return f'href="https://wa.me/5547999235475?text={urllib.parse.quote(msg, safe="")}" data-wa="{ev}" data-msg="{e(msg)}"'
DET = lambda q, a: f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>'
def faq_html(F, ver_mais=True):
    if len(F) <= 4 or not ver_mais: return ''.join(DET(q, a) for q, a in F)
    return ''.join(DET(q, a) for q, a in F[:4]) + f'<div class="faq-more" id="faq-more" hidden>{"".join(DET(q, a) for q, a in F[4:])}</div><button type="button" class="faq-toggle" data-more="faq-more" aria-expanded="false">Ver mais {len(F) - 4} dúvidas</button>'
def pagina(slug, title, desc, og_title, ld, subnav, main, wa_msg):
    url = f'{BASE}/{slug}/'
    P = T
    P = sub1(P, r'<title>.*?</title>', f'<title>{e(title)}</title>', slug)
    P = sub1(P, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(desc)}">', slug)
    P = sub1(P, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', slug)
    P = sub1(P, r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="index,follow,max-image-preview:large">', slug)
    P = sub1(P, r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{e(og_title)}">', slug)
    P = sub1(P, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{e(desc)}">', slug)
    P = sub1(P, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', slug)
    P = re.sub(r'<style>\.hero-bg\{background-image:url\([^)]*\)\}</style>\n?', '', P)
    P = sub1(P, r'<script type="application/ld\+json">.*?</script>', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>', slug)
    P = sub1(P, r'<body data-page="[^"]*">', f'<body data-page="{slug}">', slug)
    P = sub1(P, r'<nav class="wrap subnav" aria-label="Nesta página">.*?</nav>',
             '<nav class="wrap subnav" aria-label="Nesta página">' + ''.join(f'<a href="#{a}">{e(t)}</a>' for a, t in subnav) + '</nav>', slug)
    P = P.replace(' aria-current="page"', '')
    P = sub1(P, r'<main[^>]*>.*?</main>', main, slug)
    P = re.sub(r'data-msg="Olá! (Vim pela página de bomba de calor da Fluxa|Quero falar sobre bomba de calor pra minha piscina)\."', f'data-msg="{e(wa_msg)}"', P)
    P = re.sub(r'href="https://wa\.me/[^"]*" (data-wa="[^"]*") data-msg="([^"]*)"',
               lambda m: f'href="https://wa.me/5547999235475?text={urllib.parse.quote(html.unescape(m.group(2)), safe="")}" {m.group(1)} data-msg="{m.group(2)}"', P)
    assert 'calculadora.js' in P and 'class="calc-mini"' in P and 'Quero falar sobre bomba de calor' not in P, slug
    for q in [x for x in ld if x['@type'] == 'FAQPage'][0]['mainEntity']:   # FAQPage = texto do HTML
        assert e(q['acceptedAnswer']['text']) in P and e(q['name']) in P, (slug, q['name'])
    os.makedirs(os.path.join(SITE, slug), exist_ok=True)
    wr(f'{slug}/index.html', P)
def crumbs(*itens):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(itens)]}
def faqld(F): return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
    {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in F]}
def cta(titulo, span, sub, msg, ev):
    return f'''<section class="cta sec" data-sec="cta">
  <div class="wrap">
    <p class="eyebrow">Litoral norte de SC</p>
    <h2 class="cta-h">{titulo} <span>{span}</span></h2>
    <p class="sub">{sub}</p>
    <div class="hero-ctas"><a class="btn btn-lar" {wa_attr(msg, ev)}>{WA_SVG}<span class="d-only">(47) 99923-5475</span><span class="m-only">WhatsApp</span></a>
    <a class="btn btn-ghost" href="tel:+5547999235475" data-ev="phone_click"><span class="m-only"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-fone"/></svg></span>Ligar</a></div>
    <p class="cta-ok"><span>✓ Orçamento sem custo</span><span>✓ A gente indica o modelo certo</span><span>✓ Qualquer marca</span><span>✓ 90 dias de garantia na mão de obra</span></p>
  </div>
</section>'''
def mini_sec(litros, titulo, lead):
    return f'''<section data-bg="a" data-dbg="a" class="sec" id="calcule" data-sec="calculadora_compacta" style="background:var(--are)">
  <div class="wrap">
    <p class="eyebrow">Descubra o trocador de calor certo para a sua piscina</p>
    <h2>{titulo}</h2>
    <p class="lead">{lead}</p>
    <div class="calc-mini"{f' data-litros="{litros}"' if litros else ''}><p class="calc-msg">Carregando a calculadora…</p></div>
  </div>
</section>'''
def lista_maq(c):
    return ''.join(f'<li><b>{e(m["marca"] + " " + m["modelo"])}</b><span>{br(m["cap"])} BTU/h com ar a {15 if m["col"] == "cap15" else 26} °C</span></li>' for m in c['maquinas'])
def preco_faixa(c):
    ps = [m['preco'] for m in c['maquinas'] if m['preco']]
    return (min(ps), max(ps)) if ps else None
WA_MSG = 'Olá! Vim pela página de qual trocador de calor comprar da Fluxa.'

# ---------- 5. página central ----------
URLC = f'{BASE}/{CENTRAL}/'
faixas_linhas = ''
for nome, lo, hi in FAIXAS:
    f = faixa(lo, hi); assert f, nome
    faixas_linhas += f'<tr><td>{nome}</td><td class="v">de {rs(f[0])} a {rs(f[1])}</td><td>{f[2]} modelo{"s" if f[2] > 1 else ""}</td></tr>'
marcas_linhas = ''.join(
    f'<tr><td><b>{m}</b></td><td>{br(N["marcas"][m]["min"])} a {br(N["marcas"][m]["max"])} BTU/h</td>'
    f'<td>{"Sim, publicada pelo fabricante" if N["marcas"][m]["fab"] else "Não; a calculadora estima"}</td><td>Mercado Livre</td></tr>' for m in MARCAS)
tam_linhas = ''.join(f'<tr><td>{n} mil litros</td><td class="v">{br(V[n]["capa"]["btu"])}</td><td class="v">{br(V[n]["sem"]["btu"])}</td>'
                     f'<td><a href="../{vslug(n)}/">Ver os modelos →</a></td></tr>' for n in VOLS)
FAQC = [
 ('Qual o melhor aquecedor para piscina?',
  'Pra quem quer usar a piscina aquecida em boa parte do ano, o trocador de calor (bomba de calor) inverter costuma ser a escolha mais equilibrada: tira o calor do ar, gasta bem menos energia que um aquecedor elétrico de resistência e funciona com sol ou sem sol. O melhor modelo é o que tem a potência certa pro volume, a região e o uso da sua piscina. A calculadora desta página mostra quais atendem.'),
 ('Qual a melhor marca de trocador de calor?',
  'A gente instala e acompanha Komeco, Fromtherm, Nautilus, Sodramar e Brustec. Entre elas, a escolha é mais de potência e de preço do que de marca. Komeco e Brustec publicam a capacidade da máquina com ar a 15 °C, o que ajuda a dimensionar pro inverno; nas outras, a calculadora estima esse valor.'),
 ('Trocador de calor inverter vale a pena?',
  'Na maioria dos casos, sim. O inverter ajusta a potência: trabalha forte no primeiro aquecimento e depois só repõe o calor que a piscina perde, gastando menos energia e fazendo menos barulho que um on/off, que liga e desliga sempre na potência máxima. Custa mais na compra, e a diferença costuma voltar na conta de luz ao longo do uso.'),
 ('Quanto custa aquecer uma piscina com trocador de calor?',
  f'Depende do tamanho da piscina, da região, da capa e de quantos meses você usa. Na compra, os trocadores inverter que a gente indica estavam entre {rs(PMIN)} e {rs(PMAX)} no Mercado Livre em {PDATA}, conforme a potência. A instalação sai a partir de R$ 1.490 no litoral norte de SC, com material incluso. No uso, o que mais pesa na conta de luz é a capa térmica: sem ela, a máquina trabalha bem mais pra repor o calor perdido.'),
 ('Trocador de calor, aquecedor solar ou a gás: qual escolher?',
  'O aquecedor solar tem o menor custo pra funcionar, mas depende de sol e de espaço no telhado, e rende pouco no inverno e em dias nublados. O aquecedor a gás esquenta rápido e não depende do tempo, mas o gás pesa no custo pra quem usa com frequência. O trocador de calor usa energia elétrica com bom rendimento e mantém a temperatura em qualquer época, com custo de compra maior que o do solar. Tem quem combine solar com trocador de calor. A escolha depende de quanto você usa a piscina e do espaço que tem.'),
]
INV = [('i-calor', 'Ajusta a potência', 'Trabalha forte no primeiro aquecimento e depois reduz, só pra repor o calor que a piscina perde.'),
       ('i-termo', 'Gasta menos depois que esquenta', 'Com a água na temperatura, roda devagar a maior parte do tempo, em vez de ligar e desligar na potência máxima.'),
       ('i-ruido', 'Mais silencioso', 'Rodando em baixa rotação, faz menos barulho, o que conta muito quando a máquina fica perto da casa ou do vizinho.')]
MAIN_C = f'''<main>
<section class="hero" id="inicio" data-sec="hero">
  <div class="hero-bg" role="img" aria-label="Água de piscina"></div>
  <div class="wrap">
    <p class="crumb"><a href="../">Fluxa</a> / <a href="../trocador-de-calor/">Bomba de calor</a> / Qual comprar</p>
    <p class="hero-display sm">Qual<br><span>comprar?</span></p>
    <h1>Qual o melhor <b>trocador de calor</b> para a sua piscina</h1>
    <p class="sub">O melhor é o que tem a potência certa para a sua piscina. Coloca os litros e a gente mostra, entre as marcas que a gente instala e indica, as que dão conta.</p>
    <div class="hero-ctas">
      <a class="btn btn-lar" href="#calcule" data-ev="cta_calcular">Ver as máquinas ↓</a>
      <a class="btn btn-ghost" {wa_attr(WA_MSG, "hero")}>Pedir orçamento sem custo</a>
    </div>
  </div>
</section>

{mini_sec(0, 'Coloca os litros da sua piscina.', 'O resultado aparece na hora, sem cadastro: a potência que a piscina precisa e as máquinas que atendem.')}

<section data-bg="w" data-dbg="w" class="sec" id="inverter" data-sec="inverter">
  <div class="wrap">
    <p class="eyebrow">Inverter ou on/off</p>
    <h2>Trocador de calor inverter: por que é a escolha certa hoje</h2>
    <p class="lead">O trocador de calor on/off trabalha sempre na potência máxima: liga, esquenta, desliga e liga de novo. O inverter muda a velocidade do compressor conforme a necessidade. Na prática, isso faz diferença em três pontos.</p>
    <div class="signs">
{''.join(f'      <div class="sign">{ic(i)}<h3>{e(h)}</h3><p>{e(t)}</p></div>{chr(10)}' for i, h, t in INV)}    </div>
    <p class="aq-inst">Todas as máquinas que a calculadora indica são inverter. <a href="../trocador-de-calor/#inverter-onoff">Mais sobre inverter e on/off →</a></p>
  </div>
</section>

<section data-bg="a" data-dbg="a" class="sec" id="quanto-custa" data-sec="quanto_custa" style="background:var(--are)">
  <div class="wrap">
    <p class="eyebrow">Preço</p>
    <h2>Quanto custa um trocador de calor para piscina</h2>
    <p class="lead">O preço sobe com a potência. A tabela mostra o menor e o maior preço dos modelos inverter que a gente indica em cada faixa.</p>
    <div class="calc-tab-wrap"><table class="calc-tab">
      <thead><tr><th>Potência</th><th>Preço</th><th>Modelos</th></tr></thead>
      <tbody>{faixas_linhas}</tbody>
    </table></div>
    <p class="calc-tab-nota">{e(NOTA_PRECO)}</p>
    <p class="aq-inst">{INSTAL}. <a href="../quanto-custa/">Quanto custa a instalação →</a></p>
  </div>
</section>

<section data-bg="w" data-dbg="w" class="sec" id="marcas" data-sec="marcas">
  <div class="wrap">
    <p class="eyebrow">Marcas</p>
    <h2>As 5 marcas que a gente indica</h2>
    <p class="lead">São as marcas que a gente instala e acompanha na manutenção. A escolha entre elas é mais de potência e de preço do que de marca.</p>
    <div class="calc-tab-wrap"><table class="calc-tab">
      <thead><tr><th>Marca</th><th>Potência disponível</th><th>Capacidade no frio (ar a 15 °C)</th><th>Onde comprar</th></tr></thead>
      <tbody>{marcas_linhas}</tbody>
    </table></div>
    <p class="calc-tab-nota">Potência nominal dos modelos inverter com link nas máquinas indicadas. Quando o fabricante não publica a capacidade com ar a 15 °C, a calculadora usa uma estimativa.</p>
  </div>
</section>

<section data-bg="a" data-dbg="a" class="sec" id="tamanho" data-sec="tamanho" style="background:var(--are)">
  <div class="wrap">
    <p class="eyebrow">Tamanho certo</p>
    <h2>Qual o tamanho certo para a sua piscina</h2>
    <p class="lead">Piscina aberta com 1,4 m de profundidade média, no litoral do Sul, vento fraco, água de 20 °C pra 28 °C e uso o ano inteiro.</p>
    <div class="calc-tab-wrap"><table class="calc-tab">
      <thead><tr><th>Volume</th><th>Com capa</th><th>Sem capa</th><th>Modelos</th></tr></thead>
      <tbody>{tam_linhas}</tbody>
    </table></div>
    <p class="calc-tab-nota">Valores em BTU/h, pela mesma conta da calculadora. Estimativa orientativa: o dimensionamento final é confirmado na visita técnica. <a href="../calculadora-bomba-de-calor/">Calcular com as medidas da sua piscina →</a></p>
  </div>
</section>

<section data-bg="w" data-dbg="w" class="sec faq-sec" id="duvidas" data-sec="duvidas">
  <div class="wrap faq-grid">
    <div class="faq-side">
      <p class="eyebrow">Dúvidas</p>
      <h2>O que mais perguntam antes de comprar.</h2>
      <p class="lead">Não achou a sua dúvida? Pergunta no WhatsApp que a gente responde.</p>
      <a class="faq-wa" {wa_attr("Olá! Tenho uma dúvida sobre qual trocador de calor comprar:", "duvidas")}>Pergunta direto no WhatsApp →</a>
      <p class="cities-l" style="margin-top:28px">Por volume: {VOL_LINKS}</p>
    </div>
    <div class="faq">{faq_html(FAQC)}</div>
  </div>
</section>

{cta('Mora no litoral norte de SC?', 'A gente instala.', 'Comprou o trocador de calor ou ainda vai escolher? A gente indica o modelo e passa o orçamento da instalação, sem custo.', WA_MSG, 'final')}
</main>'''
TITLE_C = 'Melhor trocador de calor para piscina: qual comprar para a sua | Fluxa'
DESC_C = 'Komeco, Fromtherm, Nautilus, Sodramar ou Brustec? Coloque os litros da sua piscina e veja na hora qual trocador de calor inverter atende.'
assert len(DESC_C) <= 155
pagina(CENTRAL, TITLE_C, DESC_C, 'Qual o melhor trocador de calor para a sua piscina · Fluxa',
       [faqld(FAQC), crumbs(('Fluxa', f'{BASE}/'), ('Bomba de calor', f'{BASE}/trocador-de-calor/'), ('Qual comprar', URLC))],
       [('calcule', 'Calcular'), ('inverter', 'Inverter'), ('quanto-custa', 'Preço'), ('marcas', 'Marcas'), ('tamanho', 'Tamanho'), ('duvidas', 'Dúvidas')],
       MAIN_C, WA_MSG)

# ---------- 6. páginas por volume ----------
for n in VOLS:
    v = V[n]; slug = vslug(n); url = f'{BASE}/{slug}/'
    cc, cs_, cv = v['capa'], v['sem'], v['verao']
    resp = (f'Uma piscina de {n} mil litros precisa de cerca de {br(cc["btu"])} BTU/h com capa e {br(cs_["btu"])} BTU/h sem capa '
            f'para usar o ano inteiro; só no verão, cerca de {br(cv["btu"])} BTU/h com capa.')
    supos = (f'Conta pra piscina aberta com 1,4 m de profundidade média (área estimada de {br(cc["area"], 1)} m²), vento fraco, '
             'água de 20 °C pra 28 °C, no litoral do Sul. Pra outra região, troca no campo abaixo.')
    nomes_c = [m['marca'] + ' ' + m['modelo'] for m in cc['maquinas']]
    lista_txt = ', '.join(nomes_c[:-1]) + ' e ' + nomes_c[-1]
    FAQV = [
     (f'Qual o melhor aquecedor para piscina de {n} mil litros?',
      f'Um trocador de calor (bomba de calor) inverter com pelo menos {br(cc["btu"])} BTU/h com ar a 15 °C, se a piscina tiver capa e for usada o ano inteiro; sem capa, {br(cs_["btu"])} BTU/h. Entre as marcas que a gente indica, atendem com capa: {lista_txt}. A escolha entre elas é mais de preço do que de marca.'),
     (f'Quantos BTU para aquecer {n} mil litros?',
      f'Cerca de {br(cc["btu"])} BTU/h com capa e {br(cs_["btu"])} BTU/h sem capa, pra usar o ano inteiro; só no verão, cerca de {br(cv["btu"])} BTU/h com capa. É a conta da calculadora: até 4 horas pra subir 1 °C, mais o que a piscina perde pela superfície, com piscina aberta, 1,4 m de profundidade média, vento fraco e água a 28 °C, no litoral do Sul.'),
     ('Trocador de calor ou aquecedor elétrico?',
      f'Pra manter aquecida uma piscina de {n} mil litros, o trocador de calor gasta bem menos energia: ele tira o calor do ar e entrega várias vezes a energia elétrica que consome. O aquecedor elétrico de resistência transforma cada kWh de energia em 1 kWh de calor, então a conta de luz fica alta. O elétrico costuma fazer sentido só em spa pequeno ou uso de vez em quando.'),
    ]
    def box(tit, c):
        pf = preco_faixa(c)
        return (f'<div class="aq-box"><h3>{tit}</h3><p class="aq-btu">Precisa de cerca de {br(c["btu"])} BTU/h</p><ul>{lista_maq(c)}</ul>'
                + (f'<p class="aq-preco">No Mercado Livre em {PDATA}, essas máquinas custavam de <b>{rs(pf[0])}</b> a <b>{rs(pf[1])}</b>.</p>' if pf else '') + '</div>')
    outras = ' · '.join(f'<a href="../{vslug(x)}/">{x} mil litros</a>' for x in VOLS if x != n)
    MAIN_V = f'''<main>
<section class="hero" id="inicio" data-sec="hero">
  <div class="hero-bg" role="img" aria-label="Água de piscina"></div>
  <div class="wrap">
    <p class="crumb"><a href="../">Fluxa</a> / <a href="../{CENTRAL}/">Qual comprar</a> / {n} mil litros</p>
    <p class="hero-display sm">{n} mil<br><span>litros.</span></p>
    <h1>Aquecedor para piscina de <b>{n} mil litros</b>: qual trocador de calor comprar</h1>
    <p class="sub">{e(resp)}</p>
    <p class="aq-sub">{e(supos)}</p>
    <div class="hero-ctas">
      <a class="btn btn-lar" href="#calcule" data-ev="cta_calcular">Ver as máquinas ↓</a>
      <a class="btn btn-ghost" {wa_attr(WA_MSG, "hero")}>Pedir orçamento sem custo</a>
    </div>
  </div>
</section>

{mini_sec(n * 1000, f'As máquinas para {n} mil litros.', 'Troca a região ou a capa e o resultado muda na hora. Pra medidas exatas, vento e época de uso, ajusta os detalhes.')}

<section data-bg="w" data-dbg="w" class="sec" id="modelos" data-sec="modelos">
  <div class="wrap">
    <p class="eyebrow">Modelos que atendem</p>
    <h2>Qual trocador de calor atende {n} mil litros</h2>
    <p class="lead">Em cada marca que a gente indica, o menor modelo inverter que dá conta da piscina no inverno, com ar a 15 °C.</p>
    <div class="aq-cols">{box('Com capa térmica, o ano inteiro', cc)}{box('Sem capa, o ano inteiro', cs_)}</div>
    <p class="calc-tab-nota">{e(NOTA_PRECO)} Alguns links das máquinas são de afiliado: podemos receber comissão, sem custo extra para você.</p>
    <p class="aq-inst">{INSTAL}. <a href="../quanto-custa/">Quanto custa a instalação →</a></p>
  </div>
</section>

<section data-bg="a" data-dbg="a" class="sec faq-sec" id="duvidas" data-sec="duvidas" style="background:var(--are)">
  <div class="wrap faq-grid">
    <div class="faq-side">
      <p class="eyebrow">Dúvidas</p>
      <h2>Sobre piscina de {n} mil litros.</h2>
      <p class="lead">Quer comparar marcas, preço e inverter ou on/off? <a href="../{CENTRAL}/">Veja qual o melhor trocador de calor para a sua piscina →</a></p>
      <a class="faq-wa" {wa_attr(f"Olá! Tenho uma piscina de {n} mil litros e quero ajuda pra escolher o trocador de calor.", "duvidas")}>Pergunta direto no WhatsApp →</a>
      <p class="cities-l" style="margin-top:28px">Outros volumes: {outras}</p>
    </div>
    <div class="faq">{faq_html(FAQV)}</div>
  </div>
</section>

{cta('Mora no litoral norte de SC?', 'A gente instala.', f'Manda os litros da piscina. A gente confere a potência, indica o modelo e passa o orçamento da instalação, sem custo.', f"Olá! Tenho uma piscina de {n} mil litros e quero orçamento de trocador de calor.", 'final')}
</main>'''
    title = f'Aquecedor para piscina de {n} mil litros: qual trocador de calor comprar | Fluxa'
    desc = f'Piscina de {n} mil litros precisa de cerca de {br(cc["btu"])} BTU/h com capa pra usar o ano inteiro. Veja os trocadores de calor inverter que atendem e o preço.'
    assert len(desc) <= 155, (n, len(desc))
    pagina(slug, title, desc, f'Aquecedor para piscina de {n} mil litros · Fluxa',
           [faqld(FAQV), crumbs(('Fluxa', f'{BASE}/'), ('Qual comprar', URLC), (f'{n} mil litros', url))],
           [('calcule', 'Calcular'), ('modelos', 'Modelos'), ('duvidas', 'Dúvidas')], MAIN_V,
           f'Olá! Vim pela página de aquecedor para piscina de {n} mil litros da Fluxa.')

# ---------- 7. sitemap e llms.txt ----------
sm = rd('sitemap.xml')
novas = [(CENTRAL, '0.8')] + [(vslug(n), '0.7') for n in VOLS]
sm = re.sub(r'  <url><loc>https://www\.fluxapiscinas\.com\.br/(melhor-trocador-de-calor-para-piscina|aquecedor-para-piscina-\d+-mil-litros)/</loc>[^\n]*\n', '', sm)
a = '  <url><loc>https://www.fluxapiscinas.com.br/calculadora-bomba-de-calor/</loc>'
j = sm.index('\n', sm.index(a)) + 1
sm = sm[:j] + ''.join(f'  <url><loc>{BASE}/{s}/</loc><lastmod>{HOJE}</lastmod><priority>{pr}</priority></url>\n' for s, pr in novas) + sm[j:]
for s in ('trocador-de-calor', 'calculadora-bomba-de-calor'):
    sm = re.sub(r'(<loc>https://www\.fluxapiscinas\.com\.br/' + s + r'/</loc>\s*<lastmod>)[^<]*', r'\g<1>' + HOJE, sm)
wr('sitemap.xml', sm)
import xml.dom.minidom; xml.dom.minidom.parse(os.path.join(SITE, 'sitemap.xml'))
L = rd('llms.txt')
L = re.sub(r'^- \[(Qual trocador de calor comprar|Aquecedor para piscina de \d+ mil litros)\]\([^\n]*\n', '', L, flags=re.M)
ln = (f'- [Qual trocador de calor comprar]({URLC}): as 5 marcas que a Fluxa indica (Komeco, Fromtherm, Nautilus, Sodramar, Brustec), inverter x on/off, faixa de preço por potência e calculadora pelos litros da piscina.\n'
      + ''.join(f'- [Aquecedor para piscina de {n} mil litros]({BASE}/{vslug(n)}/): quantos BTU/h com e sem capa e os modelos que atendem.\n' for n in VOLS))
a = '- [Calculadora de bomba de calor]('
i = L.index(a); j = L.index('\n', i) + 1
wr('llms.txt', L[:j] + ln + L[j:])
print('ok: central +', len(VOLS), 'páginas por volume; faixas', [faixa(lo, hi)[:2] for _, lo, hi in FAIXAS])
