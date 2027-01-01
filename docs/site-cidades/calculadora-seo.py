"""Página /calculadora-bomba-de-calor/ (SEO): a calculadora no topo + conteúdo que responde ao que as pessoas
pesquisam (tabela de BTU/h por tamanho, como a conta é feita, o que muda a potência, dúvidas com FAQPage).
Usa /trocador-de-calor/ como molde (cabeçalho, rodapé, barra de contato) e a seção #simulador já montada por
calculadora-pagina.py. Também põe os links internos, o sitemap e o llms.txt. Idempotente.
A tabela é calculada pela própria calculadora (node), então muda junto se o config mudar.
Uso: python3 -I calculadora-seo.py <site_dir>   (29/11/2026)"""
import sys, os, re, json, html, subprocess
SITE = sys.argv[1]
BASE = 'https://www.fluxapiscinas.com.br'
SLUG = 'calculadora-bomba-de-calor'
URL = f'{BASE}/{SLUG}/'
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def e(s): return html.escape(s, quote=True)
def sub1(s, pat, novo, onde=SLUG):
    m = list(re.finditer(pat, s, re.S)); assert len(m) == 1, (onde, pat[:60], len(m))
    return s[:m[0].start()] + (novo(m[0]) if callable(novo) else novo) + s[m[0].end():]
def ic(n): return f'<span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#{n}"/></svg></span>'
def br(x, d=0): return f'{x:,.{d}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

# ---------- tabela pela própria calculadora ----------
TAM = [(6, 3, 1.4), (7, 3.5, 1.4), (8, 4, 1.4), (9, 4.5, 1.4), (10, 5, 1.4), (12, 6, 1.5)]
js = '''const C=require(process.argv[1]+'/assets/calculadora.js'),cfg=require(process.argv[1]+'/assets/calculadora-config.json');
const b={formato:'retangular',sabeVolume:false,ambiente:'aberta',vento:'fraco',epoca:'ano',tDesejada:28,tAtual:cfg.tAguaInicial,cidade:0};
console.log(JSON.stringify(%s.map(([c,l,p])=>{const x=Object.assign({},b,{comprimento:c,largura:l,profundidade:p});
return [c,l,p,C.calcular(Object.assign({},x,{capa:true}),cfg).volume,C.calcular(Object.assign({},x,{capa:true}),cfg).btu,C.calcular(Object.assign({},x,{capa:false}),cfg).btu]})))''' % json.dumps(TAM)
LIN = json.loads(subprocess.run(['node', '-e', js, os.path.abspath(SITE)], capture_output=True, text=True, check=True).stdout)
B8 = [l for l in LIN if l[0] == 8][0]

FAQ = [
 ('Quantos BTU/h pra aquecer uma piscina de 8 x 4 m?',
  f'No litoral de SC, uma piscina de 8 x 4 x 1,4 m, aberta, com capa térmica e vento fraco, precisa de cerca de {br(B8[4])} BTU/h pra ir de 20 °C a 28 °C e se manter assim o ano inteiro. Sem capa, sobe pra cerca de {br(B8[5])} BTU/h. Pra outro tamanho ou outra cidade, usa a calculadora desta página.'),
 ('Como calcular a bomba de calor da piscina?',
  'Some duas partes: a potência pra subir a água 1 °C em até 4 horas (volume em litros × 1,163 ÷ 4, em watts) e o que a piscina perde pela superfície no dia mais frio de uso (área × um fator do vento × a diferença entre a água e o ar × um fator da capa). O total, multiplicado por 3,412, dá os BTU/h. É o que a calculadora faz.'),
 ('Qual a diferença entre BTU/h e kW?',
  'Os dois medem potência de aquecimento: 1 kW térmico é cerca de 3.412 BTU/h. Os fabricantes de bomba de calor pra piscina costumam informar a capacidade em BTU/h, por isso a calculadora mostra o resultado assim.'),
 ('A capa térmica faz diferença?',
  'Faz, e muito. Sem capa, a maior parte do calor vai embora pela superfície, principalmente à noite e com vento. Na conta, a capa corta essas perdas pela metade numa piscina aberta, o que muitas vezes permite uma bomba de calor menor.'),
 ('Quanto tempo a bomba de calor leva pra esquentar a piscina?',
  'O primeiro aquecimento é o mais demorado: numa piscina de 8 x 4 m, com a máquina certa, costuma levar mais de um dia, porque a água sai da temperatura do ambiente. Depois disso, a bomba de calor só repõe o que a piscina perde e mantém a temperatura.'),
 ('A calculadora substitui a visita técnica?',
  'Não. Ela dá uma estimativa boa pra você não comprar uma máquina pequena ou grande demais. Na visita, a gente confere a ventilação do lugar, a vazão da motobomba e a elétrica, que também decidem se a bomba de calor vai render.'),
 ('Vocês instalam a bomba de calor?',
  'Sim, em Itapema e região, de qualquer marca. A instalação de bomba de calor sai a partir de R$ 1.490, com material de instalação incluso, e a mão de obra tem 90 dias de garantia. O orçamento é sem custo, pedido pelo WhatsApp.'),
]
COMO = [
 ('i-termo', 'Aquecer a água', 'A potência pra subir a água 1 °C em até 4 horas. Quanto maior o volume, mais potência.'),
 ('i-gota', 'Perdas pela superfície', 'O calor que a piscina perde pro ar no dia mais frio de uso. Depende da área, do vento e da capa.'),
 ('i-calor', 'Rendimento no frio', 'Com ar abaixo de 20 °C, a máquina rende menos, cerca de 75% do catálogo. A calculadora já considera isso.'),
 ('i-escudo', 'Margem de 5%', 'Uma máquina que entrega pelo menos 95% do calculado atende. É a mesma tolerância dos fabricantes.'),
]
MUDA = [
 ('i-escudo', 'Capa térmica', 'Usada todo dia, corta pela metade o que a piscina perde pela superfície.'),
 ('i-ruido', 'Vento', 'Litoral, morro e cobertura aumentam as perdas. Muro ao redor ajuda.'),
 ('i-pin', 'Época de uso', 'Quanto mais frio o ar no período em que você usa a piscina, maior a bomba de calor. Usar o ano inteiro pede mais do que usar só fora do inverno.'),
 ('i-caixa', 'Piscina coberta', 'Perde bem menos calor, e o ar em volta é mais quente. A potência cai bastante.'),
]

T = rd('trocador-de-calor/index.html')
sec = re.search(r'<section[^>]*id="simulador".*?</section>', T, re.S).group(0)
sec = sec.replace('id="simulador" data-sec="simulador"', 'id="calculadora" data-sec="calculadora"', 1)
sec = sub1(sec, r'<p class="eyebrow">[^<]*</p>\s*<h2>[^<]*</h2>\s*<p class="lead">.*?</p>',
           '<p class="eyebrow">Calculadora</p>\n    <h2>Calcule a bomba de calor da sua piscina.</h2>\n    '
           '<p class="lead">Duas etapas rápidas e o resultado aparece na hora, sem cadastro. Depois, a gente te mostra as máquinas que podemos sugerir.</p>')

WA_MSG = 'Olá! Vim pela calculadora de bomba de calor da Fluxa.'
P = T
P = sub1(P, r'<title>.*?</title>', '<title>Calculadora de bomba de calor para piscina (BTU/h) | Fluxa</title>')
DESC = 'Descubra quantos BTU/h a bomba de calor da sua piscina precisa pelas medidas, cidade, vento e capa térmica. Resultado na hora e sem cadastro.'
P = sub1(P, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(DESC)}">')
P = sub1(P, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{URL}">')
P = sub1(P, r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="index,follow,max-image-preview:large">')
P = sub1(P, r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="Calculadora de bomba de calor para piscina · Fluxa">')
P = sub1(P, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{e(DESC)}">')
P = sub1(P, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{URL}">')
P = re.sub(r'<style>\.hero-bg\{background-image:url\([^)]*\)\}</style>\n?', '', P)
ld = [
 {'@context': 'https://schema.org', '@type': 'WebApplication', 'name': 'Calculadora de bomba de calor para piscina', 'url': URL,
  'applicationCategory': 'UtilitiesApplication', 'operatingSystem': 'Web', 'inLanguage': 'pt-BR', 'isAccessibleForFree': True,
  'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'BRL'}, 'provider': {'@id': f'{BASE}/#empresa'},
  'description': 'Calcula quantos BTU/h a bomba de calor de uma piscina precisa a partir das medidas, da região, do vento, da capa térmica e da temperatura desejada.'},
 {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ]},
 {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
   {'@type': 'ListItem', 'position': 1, 'name': 'Fluxa', 'item': f'{BASE}/'},
   {'@type': 'ListItem', 'position': 2, 'name': 'Bomba de calor', 'item': f'{BASE}/trocador-de-calor/'},
   {'@type': 'ListItem', 'position': 3, 'name': 'Calculadora de bomba de calor', 'item': URL}]},
]
P = sub1(P, r'<script type="application/ld\+json">.*?</script>', '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>')
P = sub1(P, r'<body data-page="[^"]*">', '<body data-page="calculadora">')
P = sub1(P, r'<nav class="wrap subnav" aria-label="Nesta página">.*?</nav>',
         '<nav class="wrap subnav" aria-label="Nesta página"><a href="#calculadora">Calculadora</a><a href="#tabela">Tabela</a><a href="#como-calcula">Como calcula</a><a href="#o-que-muda">O que muda</a><a href="#duvidas">Dúvidas</a></nav>')
P = P.replace(' aria-current="page"', '')
def wa_attr(msg, ev): return f'href="https://wa.me/5547999235475?text={html.escape(msg)}" data-wa="{ev}" data-msg="{e(msg)}"'
WA_SVG = re.search(r'<svg viewBox="0 0 32 32" aria-hidden="true">.*?</svg>', T, re.S).group(0)
P = re.sub(r'data-msg="Olá! Vim pela página de bomba de calor da Fluxa\."', f'data-msg="{e(WA_MSG)}"', P)
P = re.sub(r'data-msg="Olá! Quero falar sobre bomba de calor pra minha piscina\."', f'data-msg="{e(WA_MSG)}"', P)

linhas = ''.join(f'<tr><td>{br(c, 1 if c % 1 else 0)} x {br(l, 1 if l % 1 else 0)} x {br(p, 1)} m</td><td>{br(v / 1000, 1)} mil L</td><td class="v">{br(bc)}</td><td class="v">{br(bs)}</td></tr>'
                 for c, l, p, v, bc, bs in LIN)
DET = lambda q, a: f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>'
MAIN = f'''<main>
<section class="hero" id="inicio" data-sec="hero">
  <div class="hero-bg" role="img" aria-label="Água de piscina"></div>
  <div class="wrap">
    <p class="crumb"><a href="../">Fluxa</a> / <a href="../trocador-de-calor/">Bomba de calor</a> / Calculadora</p>
    <p class="hero-display sm">Quantos<br><span>BTU/h?</span></p>
    <h1>Calculadora de <b>bomba de calor para piscina</b>: quantos BTU/h a sua piscina precisa.</h1>
    <p class="sub">Não sabe que potência comprar? Coloca as medidas, a cidade e como você usa a piscina. A calculadora faz a conta como os fabricantes: até 4 horas pra subir 1 °C, mais o que a piscina perde pela superfície. E a gente te indica as máquinas que atendem, sem custo.</p>
    <div class="hero-ctas">
      <a class="btn btn-lar" href="#calculadora" data-ev="cta_calcular">Calcular agora ↓</a>
      <a class="btn btn-ghost" {wa_attr(WA_MSG, "hero")}>Pedir orçamento sem custo</a>
    </div>
    <p class="hero-price">Instalação de bomba de calor a partir de R$ 1.490, com material de instalação incluso · orçamento sem custo pelo WhatsApp · <a href="../quanto-custa/">Quanto custa</a></p>
  </div>
</section>

{sec}

<section data-bg="w" data-dbg="w" class="sec" id="tabela" data-sec="tabela">
  <div class="wrap">
    <p class="eyebrow">Referência rápida</p>
    <h2>Quantos BTU/h por tamanho de piscina.</h2>
    <p class="lead">Piscina aberta no litoral de SC, vento fraco, água de 20 °C pra 28 °C e uso o ano inteiro. Pra piscina coberta, outra cidade ou outra temperatura, usa a calculadora.</p>
    <div class="calc-tab-wrap"><table class="calc-tab">
      <thead><tr><th>Piscina</th><th>Volume</th><th>Com capa</th><th>Sem capa</th></tr></thead>
      <tbody>{linhas}</tbody>
    </table></div>
    <p class="calc-tab-nota">Valores em BTU/h, arredondados pra cima na centena. Estimativa orientativa: o dimensionamento final é confirmado na visita técnica.</p>
  </div>
</section>

<section class="sec dark" id="como-calcula" data-sec="como_calcula">
  <div class="wrap">
    <p class="eyebrow">Como a conta é feita</p>
    <h2>Aquecer a água e repor o que ela perde.</h2>
    <p class="lead" style="color:rgba(255,255,255,.72)">A calculadora soma duas partes e mostra o total em BTU/h, a unidade que os fabricantes usam.</p>
    <div class="signs">
{''.join(f'      <div class="sign">{ic(i)}<h3>{e(h)}</h3><p>{e(t)}</p></div>{chr(10)}' for i, h, t in COMO)}    </div>
  </div>
</section>

<section data-bg="a" data-dbg="a" class="sec" id="o-que-muda" data-sec="o_que_muda" style="background:var(--are)">
  <div class="wrap">
    <p class="eyebrow">O que muda a potência</p>
    <h2>Por que duas piscinas do mesmo tamanho pedem máquinas diferentes.</h2>
    <div class="signs">
{''.join(f'      <div class="sign">{ic(i)}<h3>{e(h)}</h3><p>{e(t)}</p></div>{chr(10)}' for i, h, t in MUDA)}    </div>
    <p style="margin-top:34px"><a class="btn btn-mar" href="#calculadora">Fazer a conta da minha piscina</a></p>
  </div>
</section>

<section data-bg="w" data-dbg="w" class="sec faq-sec" id="duvidas" data-sec="duvidas">
  <div class="wrap faq-grid">
    <div class="faq-side">
      <p class="eyebrow">Dúvidas sobre a potência</p>
      <h2>O que mais perguntam pra gente.</h2>
      <p class="lead">Não achou a sua dúvida? Pergunta no WhatsApp que a gente responde.</p>
      <a class="faq-wa" {wa_attr("Olá! Tenho uma dúvida sobre a bomba de calor da minha piscina:", "duvidas")}>Pergunta direto no WhatsApp →</a>
      <p class="cities-l" style="margin-top:28px">Veja também: <a href="../trocador-de-calor/">Bomba de calor</a> · <a href="../bomba-de-calor-nao-esquenta/">Bomba de calor não esquenta</a> · <a href="../quanto-custa/">Quanto custa</a></p>
    </div>
    <div class="faq">{''.join(DET(q, a) for q, a in FAQ[:4])}<div class="faq-more" id="faq-more" hidden>{''.join(DET(q, a) for q, a in FAQ[4:])}</div><button type="button" class="faq-toggle" data-more="faq-more" aria-expanded="false">Ver mais {len(FAQ) - 4} dúvidas</button></div>
  </div>
</section>

<section class="cta sec" data-sec="cta">
  <div class="wrap">
    <p class="eyebrow">Orçamento pelo WhatsApp</p>
    <h2 class="cta-h">Já sabe os BTU/h? <span>A gente indica a máquina.</span></h2>
    <p class="sub">Manda as medidas e o resultado da calculadora. A gente te passa os modelos que atendem e o orçamento da instalação, sem custo.</p>
    <div class="hero-ctas"><a class="btn btn-lar" {wa_attr(WA_MSG, "final")}>{WA_SVG}<span class="d-only">(47) 99923-5475</span><span class="m-only">WhatsApp</span></a>
    <a class="btn btn-ghost" href="tel:+5547999235475" data-ev="phone_click"><span class="m-only"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-fone"/></svg></span>Ligar</a></div>
    <p class="cta-ok"><span>✓ Orçamento sem custo</span><span>✓ A gente indica o modelo certo</span><span>✓ Qualquer marca</span><span>✓ 90 dias de garantia na mão de obra</span></p>
  </div>
</section>
</main>'''
P = sub1(P, r'<main[^>]*>.*?</main>', MAIN)
P = re.sub(r'href="https://wa\.me/[^"]*" (data-wa="[^"]*") data-msg="([^"]*)"',
           lambda m: f'href="https://wa.me/5547999235475?text={__import__("urllib.parse").parse.quote(html.unescape(m.group(2)), safe="")}" {m.group(1)} data-msg="{m.group(2)}"', P)
assert 'Tijucas' in P and 'id="calc"' in P and 'Quero falar sobre bomba de calor' not in P
os.makedirs(os.path.join(SITE, SLUG), exist_ok=True)
wr(f'{SLUG}/index.html', P)

# ---------- links internos, sitemap, llms.txt ----------
def troca(p, a, b):   # só fora dos <script> (o JSON-LD guarda o texto puro)
    s = rd(p); partes = re.split(r'(<script.*?</script>)', s, flags=re.S)
    fora = [x for i, x in enumerate(partes) if i % 2 == 0]
    if any(b in x for x in fora): return
    assert any(a in x for x in fora), (p, a[:70])
    wr(p, ''.join(x.replace(a, b, 1) if i % 2 == 0 else x for i, x in enumerate(partes)))
troca('index.html', 'href="trocador-de-calor/#simulador" data-ev="cta_simulador_card">Calcular a potência</a>',
      'href="calculadora-bomba-de-calor/" data-ev="cta_simulador_card">Calcular a potência</a>')
troca('trocador-de-calor/index.html', 'e a gente te mostra as máquinas que podemos sugerir. Antes de instalar, a gente confirma tudo no local.</p>',
      'e a gente te mostra as máquinas que podemos sugerir. Antes de instalar, a gente confirma tudo no local. <a href="../calculadora-bomba-de-calor/#como-calcula">Como a conta é feita →</a></p>')
troca('bomba-de-calor-nao-esquenta/index.html', 'A calculadora do site dá uma estimativa para a sua piscina.',
      'A <a href="../calculadora-bomba-de-calor/">calculadora de bomba de calor</a> dá uma estimativa para a sua piscina.')
# o FAQPage (JSON-LD) guarda o mesmo texto, sem o link
P2 = 'bomba-de-calor-nao-esquenta/index.html'; s2 = rd(P2)
wr(P2, re.sub(r'<script type="application/ld\+json">.*?</script>', lambda m: m.group(0).replace(
    'A calculadora do site dá uma estimativa para a sua piscina.', 'A calculadora de bomba de calor dá uma estimativa para a sua piscina.'), s2, flags=re.S))
sm = rd('sitemap.xml')
if f'/{SLUG}/' not in sm:
    a = '  <url><loc>https://www.fluxapiscinas.com.br/trocador-de-calor/</loc>'
    i = sm.index(a); j = sm.index('\n', i) + 1
    sm = sm[:j] + f'  <url><loc>{URL}</loc><lastmod>2026-11-29</lastmod><priority>0.8</priority></url>\n' + sm[j:]
    wr('sitemap.xml', sm)
import xml.dom.minidom; xml.dom.minidom.parse(os.path.join(SITE, 'sitemap.xml'))
L = rd('llms.txt')
ln = f'- [Calculadora de bomba de calor]({URL}): quantos BTU/h a piscina precisa (medidas, cidade, vento, capa e temperatura), com tabela por tamanho de piscina; mostra na hora os modelos que atendem, de 5 marcas, com link para ver o preço.\n'
L = re.sub(r'^- \[Calculadora de bomba de calor\]\([^\n]*\n', '', L, flags=re.M)   # troca a linha se o texto mudou
if ln not in L:
    a = '- [Motobomba e filtro]('
    assert a in L; L = L.replace(a, ln + a, 1); wr('llms.txt', L)
print('ok', len(LIN), 'linhas na tabela')

# ---------- página secreta /indicacao/?c=CÓDIGO (fora do Google, sem link no site) ----------
IND_URL = f'{BASE}/indicacao/'
I = rd('trocador-de-calor/index.html')
I = sub1(I, r'<title>.*?</title>', '<title>Máquinas indicadas pra sua piscina | Fluxa</title>', 'indicacao')
I = sub1(I, r'<meta name="description" content="[^"]*">', '<meta name="description" content="As bombas de calor que a Fluxa indica pra sua piscina, a partir do cálculo de BTU/h.">', 'indicacao')
I = sub1(I, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{IND_URL}">', 'indicacao')
I = sub1(I, r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex,nofollow">', 'indicacao')
I = sub1(I, r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="Máquinas indicadas pra sua piscina · Fluxa">', 'indicacao')
I = sub1(I, r'<meta property="og:description" content="[^"]*">', '<meta property="og:description" content="As bombas de calor que a Fluxa indica pra sua piscina.">', 'indicacao')
I = sub1(I, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{IND_URL}">', 'indicacao')
I = re.sub(r'<style>\.hero-bg\{background-image:url\([^)]*\)\}</style>\n?', '', I)
I = sub1(I, r'<script type="application/ld\+json">.*?</script>\n?', '', 'indicacao')
I = sub1(I, r'<body data-page="[^"]*">', '<body data-page="indicacao">', 'indicacao')
I = sub1(I, r'<div class="subnav-row chips">.*?</div>\n?</header>', '</header>', 'indicacao')
I = I.replace(' aria-current="page"', '')
IND_MAIN = f'''<main>
<section class="hero" id="inicio" data-sec="hero">
  <div class="hero-bg" role="img" aria-label="Água de piscina"></div>
  <div class="wrap">
    <p class="hero-display sm">Sua bomba<br><span>de calor.</span></p>
    <h1>As máquinas que a Fluxa indica <b>pra sua piscina</b>.</h1>
    <p class="sub">A partir das medidas que você passou, separamos as bombas de calor que dão conta da sua piscina. Escolhe a que cabe no seu bolso, e a gente cuida da instalação.</p>
  </div>
</section>
<section data-bg="a" data-dbg="a" class="sec" id="maquinas" data-sec="indicacao" style="background:var(--are)">
  <div class="wrap">
    <div id="indicacao" aria-live="polite"><p class="calc-msg">Carregando as máquinas…</p></div>
    <p class="sim-preco"><b>Instalação de bomba de calor a partir de R$&nbsp;1.490</b>, com o material de hidráulica e elétrica incluso: ligação na tubulação existente, circuito próprio com disjuntor, programação e teste. A mão de obra tem 90 dias de garantia. <a href="../quanto-custa/#o-que-entra">O que entra no valor →</a></p>
  </div>
</section>
</main>'''
I = sub1(I, r'<main[^>]*>.*?</main>', IND_MAIN, 'indicacao')
I = re.sub(r'data-msg="Olá! Vim pela página de bomba de calor da Fluxa\."', 'data-msg="Olá! Recebi a indicação das máquinas da Fluxa."', I)
I = re.sub(r'href="https://wa\.me/[^"]*" (data-wa="[^"]*") data-msg="([^"]*)"',
           lambda m: f'href="https://wa.me/5547999235475?text={__import__("urllib.parse").parse.quote(html.unescape(m.group(2)), safe="")}" {m.group(1)} data-msg="{m.group(2)}"', I)
assert 'id="indicacao"' in I and 'calculadora.js' in I and 'noindex' in I
os.makedirs(os.path.join(SITE, 'indicacao'), exist_ok=True)
wr('indicacao/index.html', I)
assert '/indicacao/' not in rd('sitemap.xml')
print('indicacao ok')
