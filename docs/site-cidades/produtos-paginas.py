"""Páginas de produto e serviço (06/12/2026):
  /gerador-de-cloro-para-piscina/, /areia-para-filtro-de-piscina/, /gerador-de-ozonio-para-piscina/,
  /gerador-de-vapor-para-sauna/ (seletores em assets/seletores.js + catálogos assets/catalogo-{cloro,areia,ozonio,vapor}.json),
  /conserto-de-bomba-de-piscina/ e /automacao-de-piscina/.
Também: grupo "Equipamentos" no rodapé de todas as páginas, links nas páginas relacionadas, CSS, sitemap e llms.txt.
Os números das páginas saem dos catálogos pelas mesmas regras do seletor (node). Idempotente.
Roda por ÚLTIMO na cadeia (depois de aquecedor-paginas.py).
Uso: python3 -I produtos-paginas.py <site_dir>"""
import sys, os, re, json, html, subprocess, glob, urllib.parse
SITE = sys.argv[1]
BASE = 'https://www.fluxapiscinas.com.br'
CSS_V = '1797552000'   # fluxa.css (06/12/2026, páginas de produto)
SEL_V = '1797465600'   # seletores.js
HOJE = '2026-12-06'
PDATA = 'dez/2026'
AFIL = 'Alguns links são de afiliado: podemos receber comissão, sem custo extra para você.'
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def e(s): return html.escape(str(s), quote=True)
def br(x, d=0): return f'{x:,.{d}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
def rs(x): return 'R$ ' + br(x)
def sub1(s, pat, novo, onde=''):
    m = list(re.finditer(pat, s, re.S)); assert len(m) == 1, (onde, pat[:60], len(m))
    return s[:m[0].start()] + (novo(m[0]) if callable(novo) else novo) + s[m[0].end():]
def ic(n): return f'<span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#{n}"/></svg></span>'
def cat(n): return json.load(open(os.path.join(SITE, 'assets', f'catalogo-{n}.json'), encoding='utf-8'))
CL, OZ, VA, AR = cat('cloro'), cat('ozonio'), cat('vapor'), cat('areia')

# ---------- números pelas regras do seletor ----------
JS = r'''const A=process.argv[1]+'/assets/',R=require(A+'seletores.js'),c=n=>require(A+'catalogo-'+n+'.json');
const n=x=>x.map(m=>m.marca+' '+m.modelo);
const out={cloro:{},oz:{},ozAq:{},vapor:{}};
for(const l of [20000,30000,40000,50000,60000]){out.cloro[l]=R.escolherCloro(c('cloro'),l).map(m=>[m.marca,m.modelo,m.vmin||null,m.vmax]);out.oz[l]=R.escolherOzonio(c('ozonio'),l,false).map(m=>[m.marca,m.modelo,m.vmax]);out.ozAq[l]=R.escolherOzonio(c('ozonio'),l,true).map(m=>[m.marca,m.modelo,R.limOzonio(m,true)])}
for(const v of [6,8,10,12,15,20]){out.vapor[v]=R.escolherVapor(c('vapor'),v).map(m=>[m.marca,m.modelo,m.kw,m.vmax])}
const vd=R.volumeSauna(2,2.5,2.2,true,c('vapor'));out.vidro={bruto:vd.bruto,aj:vd.ajustado,maq:R.escolherVapor(c('vapor'),vd.ajustado).map(m=>[m.marca,m.modelo,m.kw])};
const va=R.volumeSauna(2,2.5,2.2,false,c('vapor'));out.alv={maq:R.escolherVapor(c('vapor'),va.ajustado).map(m=>[m.marca,m.modelo,m.kw])};
console.log(JSON.stringify(out));'''
N = json.loads(subprocess.run(['node', '-e', JS, os.path.abspath(SITE)], capture_output=True, text=True, check=True).stdout)

# ---------- molde ----------
T = rd('trocador-de-calor/index.html')
WA_SVG = re.search(r'<svg viewBox="0 0 32 32" aria-hidden="true">.*?</svg>', T, re.S).group(0)
def wa_attr(msg, ev): return f'href="https://wa.me/5547999235475?text={urllib.parse.quote(msg, safe="")}" data-wa="{ev}" data-msg="{e(msg)}"'
DET = lambda q, a: f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>'
def faq_html(F): return ''.join(DET(q, a) for q, a in F)
def crumbs(*itens):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(itens)]}
def faqld(F): return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
    {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in F]}
def servico(nome, desc, url):
    return {'@context': 'https://schema.org', '@type': 'Service', 'name': nome, 'description': desc, 'url': url,
            'provider': {'@type': 'LocalBusiness', 'name': 'Fluxa Piscinas', 'telephone': '+55-47-99923-5475', 'url': BASE + '/'},
            'areaServed': {'@type': 'State', 'name': 'Santa Catarina'}}
def pagina(slug, title, desc, og_title, ld, subnav, main, wa_msg, seletor):
    url = f'{BASE}/{slug}/'
    assert len(desc) <= 155, (slug, len(desc))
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
    P = sub1(P, r'<script src="\.\./assets/calculadora\.js\?v=\d+" defer></script>',
             f'<script src="../assets/seletores.js?v={SEL_V}" defer></script>' if seletor else '', slug)
    P = re.sub(r'\n[ \t]*\n(<script src="\.\./assets/ferramentas)', r'\n\1', P)
    P = re.sub(r'fluxa\.css\?v=\d+', 'fluxa.css?v=' + CSS_V, P)
    assert 'calculadora.js' not in P and 'bomba de calor da Fluxa' not in P and 'Quero falar sobre bomba de calor' not in P, slug
    assert (f'data-sel="{seletor}"' in P) if seletor else ('data-sel=' not in P), slug
    for q in [x for x in ld if x['@type'] == 'FAQPage'][0]['mainEntity']:   # FAQPage = texto do HTML
        assert e(q['acceptedAnswer']['text']) in P and e(q['name']) in P, (slug, q['name'])
    assert not re.search(r'</b>[:.,;)]', P), slug
    os.makedirs(os.path.join(SITE, slug), exist_ok=True)
    wr(f'{slug}/index.html', P)
def hero(crumb, disp1, disp2, h1, sub, ctas):
    return f'''<section class="hero" id="inicio" data-sec="hero">
  <div class="hero-bg" role="img" aria-label="Água de piscina"></div>
  <div class="wrap">
    <p class="crumb"><a href="../">Fluxa</a> / {crumb}</p>
    <p class="hero-display sm">{disp1}<br><span>{disp2}</span></p>
    <h1>{h1}</h1>
    <p class="sub">{sub}</p>
    <div class="hero-ctas">
      {ctas}
    </div>
  </div>
</section>'''
def sec(id_, bg, eyebrow, h2, corpo, sec_=None, cls='sec'):
    st = ' style="background:var(--are)"' if bg == 'a' else ''
    return f'''<section data-bg="{bg}" data-dbg="{bg}" class="{cls}" id="{id_}" data-sec="{sec_ or id_.replace('-', '_')}"{st}>
  <div class="wrap">
    <p class="eyebrow">{eyebrow}</p>
    <h2>{h2}</h2>
    {corpo}
  </div>
</section>'''
def signs(itens): return '<div class="signs">' + ''.join(f'<div class="sign">{ic(i)}<h3>{e(h)}</h3><p>{t}</p></div>' for i, h, t in itens) + '</div>'
def txt(*ps): return '<div class="aq-txt">' + ''.join(f'<p>{p}</p>' for p in ps) + '</div>'
def tabela(cab, linhas, nota=''):
    return ('<div class="calc-tab-wrap"><table class="calc-tab"><thead><tr>' + ''.join(f'<th>{c}</th>' for c in cab) + '</tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in l) + '</tr>' for l in linhas) + '</tbody></table></div>'
            + (f'<p class="calc-tab-nota">{nota}</p>' if nota else ''))
def split(id_, bg, eyebrow, h2, lead, card_k, preco, itens, btn_msg, btn_txt, links, sec_=None):
    st = ' style="background:var(--are)"' if bg == 'a' else ''
    pr = (f'<div class="price"><small>a partir de</small><b>{preco}</b></div>' if preco.startswith('R$') else f'<div class="price"><b>{preco}</b></div>')
    return f'''<section data-bg="{bg}" data-dbg="{bg}" class="sec sec-split" id="{id_}" data-sec="{sec_ or id_.replace('-', '_')}"{st}>
  <div class="wrap">
    <div class="txt">
      <p class="eyebrow">{eyebrow}</p>
      <h2>{h2}</h2>
      {lead}
    </div>
    <aside class="act-card">
      <span class="k">{card_k}</span>
      {pr}
      <ul>
{''.join(f'        <li>{ic(i)}{t}</li>{chr(10)}' for i, t in itens)}      </ul>
      <a class="btn btn-lar" {wa_attr(btn_msg, "cartao_servico")}><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-chat"/></svg>{btn_txt}</a>
      <div class="links">{''.join(f'<a href="{h}">{t}</a>' for h, t in links)}</div>
    </aside>
  </div>
</section>'''
def seletor(tipo, eyebrow, h2, lead, fonte):
    return f'''<section data-bg="a" data-dbg="a" class="sec" id="escolha" data-sec="seletor" style="background:var(--are)">
  <div class="wrap">
    <p class="eyebrow">{eyebrow}</p>
    <h2>{h2}</h2>
    <p class="lead">{lead}</p>
    <div class="sel calc-mini" data-sel="{tipo}"><p class="calc-msg">Carregando…</p></div>
    <p class="calc-tab-nota">{fonte}</p>
  </div>
</section>'''
def faq_sec(h2, F, wa_msg, extra=''):
    return f'''<section data-bg="w" data-dbg="w" class="sec faq-sec" id="duvidas" data-sec="duvidas">
  <div class="wrap faq-grid">
    <div class="faq-side">
      <p class="eyebrow">Dúvidas</p>
      <h2>{h2}</h2>
      <p class="lead">Não achou a sua dúvida? Pergunta no WhatsApp que a gente responde.</p>
      <a class="faq-wa" {wa_attr(wa_msg, "duvidas")}>Pergunta direto no WhatsApp →</a>
      {extra}
    </div>
    <div class="faq">{faq_html(F)}</div>
  </div>
</section>'''
def cta(titulo, span, sub, msg):
    return f'''<section class="cta sec" data-sec="cta">
  <div class="wrap">
    <p class="eyebrow">Litoral norte de SC</p>
    <h2 class="cta-h">{titulo} <span>{span}</span></h2>
    <p class="sub">{sub}</p>
    <div class="hero-ctas"><a class="btn btn-lar" {wa_attr(msg, "final")}>{WA_SVG}<span class="d-only">(47) 99923-5475</span><span class="m-only">WhatsApp</span></a>
    <a class="btn btn-ghost" href="tel:+5547999235475" data-ev="phone_click"><span class="m-only"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-fone"/></svg></span>Ligar</a></div>
    <p class="cta-ok"><span>✓ Orçamento sem custo</span><span>✓ A gente indica o modelo certo</span><span>✓ Qualquer marca</span><span>✓ 90 dias de garantia na mão de obra</span></p>
  </div>
</section>'''
def lista(ms, fmt): return ', '.join(fmt(m) for m in ms[:-1]) + (' e ' if len(ms) > 1 else '') + fmt(ms[-1])
PAG = {}   # slug -> (nome curto, descrição pro llms)

# ======================= 1. GERADOR DE CLORO =======================
S = 'gerador-de-cloro-para-piscina'; URL = f'{BASE}/{S}/'
def faixa_gh():
    g = {}
    for m in CL['modelos']:
        if m['link'] and m['gh'] and m['precoVisto']: g.setdefault(m['gh'], []).append(m['precoVisto'])
    return [(gh, min(p), max(p), len(p)) for gh, p in sorted(g.items())]
c40 = N['cloro']['40000']
assert [x[1] for x in c40] == ['Genesis 15', 'KOGC 15G'], c40
def vtxt(x): return (f'de {br(x[2])} a {br(x[3])} m³' if x[2] else f'até {br(x[3])} m³')
F_CL = [
 ('Qual gerador de cloro para piscina de 40 mil litros?',
  f'Pela regra de deixar a piscina em até 80% do volume máximo do fabricante, atendem 40 mil litros o {lista(c40, lambda x: x[0] + " " + x[1] + " (" + vtxt(x) + ")")}. Em piscina com muito uso ou aquecida, costuma valer um modelo acima. Use o seletor desta página com os litros da sua.'),
 ('Gerador de cloro substitui o cloro?',
  'Não substitui o cloro: ele produz o cloro a partir do sal dissolvido na água. A água continua clorada; o que muda é que você não precisa comprar e colocar cloro toda semana. O pH e a alcalinidade continuam precisando de acompanhamento.'),
 ('Quanto sal coloca na piscina com gerador de cloro?',
  'Depende do modelo. Cada fabricante informa no manual a faixa de salinidade em que o gerador trabalha, e a quantidade de sal sai dessa faixa multiplicada pelo volume da piscina. Siga o manual do seu modelo e use sal próprio pra piscina. Na instalação, a Fluxa confere a conta com você.'),
 ('Gerador de cloro funciona em piscina aquecida?',
  'Funciona. A água quente consome mais cloro, então na maioria dos casos o gerador precisa trabalhar mais horas ou ser um modelo acima. Os volumes do manual da Genesis, por exemplo, são pra piscina residencial não aquecida, com 8 horas de filtragem por dia.'),
]
gh_lin = [[f'{gh} g/h', f'de {rs(lo)} a {rs(hi)}' if lo != hi else rs(lo), f'{n} modelo{"s" if n > 1 else ""}'] for gh, lo, hi, n in faixa_gh()]
cl_mod = [[e(m['marca'] + ' ' + m['modelo']), f"{m['gh']} g/h", vtxt([0, 0, m.get('vmin'), m['vmax']])] for m in CL['modelos'] if m['link'] and m['vmax']]
MAIN = f'''<main>
{hero('<a href="../gerador-de-cloro-e-led/">Gerador de cloro e LED</a> / Qual o tamanho', 'Cloro', 'do sal.', 'Gerador de cloro para piscina: qual o <b>tamanho certo</b> para a sua',
      'Coloca os litros da piscina e veja os modelos que atendem, pela tabela de cada fabricante.',
      f'<a class="btn btn-lar" href="#escolha" data-ev="cta_seletor">Ver os modelos ↓</a>{chr(10)}      <a class="btn btn-ghost" {wa_attr("Olá! Vim pela página de gerador de cloro da Fluxa.", "hero")}>Pedir orçamento sem custo</a>')}

{seletor('cloro', 'Qual o tamanho', 'Coloca os litros da sua piscina.', 'A gente mostra, em cada marca, o menor modelo em que a piscina fica em até 80% do volume máximo do fabricante. Essa folga costuma segurar dias de calor e piscina cheia de gente.',
         f'Volumes dos manuais da Fluidra/Veico Genesis (8 horas de filtragem por dia, piscina residencial não aquecida) e da Komeco. A Nautilus não informa o volume no site, então a EasyClor fica fora do seletor. {AFIL}')}

{sec('como-funciona', 'w', 'Cloração salina', 'Como funciona o gerador de cloro', txt(
  'A piscina recebe uma quantidade pequena de sal, bem menor que a da água do mar. Quando a motobomba liga, a água passa pela célula do gerador, que tem placas ligadas na energia. Ali, parte do sal vira cloro, que trata a água.',
  'Depois de agir, o cloro volta a virar sal. Por isso o sal quase não se perde: você repõe só o que sai com a retrolavagem, com a chuva e quando completa a água. O pH e a alcalinidade continuam precisando de acompanhamento, e o calcário da célula precisa ser tirado de tempos em tempos, conforme o manual.',
  'O resultado é uma água com cloro todos os dias, sem precisar comprar e colocar cloro toda semana.'))}

{sec('tamanho', 'a', 'Tamanho', 'O que muda o tamanho do gerador', '<p class="lead">O volume da piscina é o ponto de partida. Estes pontos fazem o gerador trabalhar mais e, às vezes, pedem um modelo acima.</p>' + signs([
  ('i-filtro', 'Horas de filtragem', 'O gerador só produz cloro com a motobomba ligada. Os volumes da tabela da Genesis, por exemplo, contam 8 horas de filtragem por dia.'),
  ('i-calor', 'Piscina aquecida', 'Água quente consome mais cloro. Em piscina aquecida, na maioria dos casos o gerador trabalha mais horas ou vai um modelo acima.'),
  ('i-agenda', 'Uso e temporada', 'Muita gente na água, festa e temporada cheia consomem mais cloro. Na casa de praia, o pico de uso é o que conta.'),
  ('i-gota', 'Sol e chuva', 'Sol forte quebra o cloro e chuva dilui a água. Piscina descoberta, sem capa, costuma pedir mais do gerador.')]), 'tamanho')}

{sec('preco', 'w', 'Preço', 'Quanto custa um gerador de cloro, por tamanho', '<p class="lead">O preço sobe com a produção de cloro, em gramas por hora. A tabela mostra o menor e o maior preço dos modelos com link nesta página.</p>' +
  tabela(['Produção', 'Preço', 'Modelos'], gh_lin, f'Preços vistos no Mercado Livre em {PDATA}. Podem mudar; o valor atual está no link de cada modelo. As versões Pro da Genesis não entram na tabela porque o manual não informa a produção delas.') +
  '<p class="cm-lbl" style="margin:26px 0 10px">Volume máximo pelo fabricante</p>' + tabela(['Modelo', 'Produção', 'Volume'], cl_mod))}

{split('instalacao', 'a', 'Instalação', 'A Fluxa instala o gerador de cloro.', '<p class="lead">A célula vai na tubulação, depois do filtro e depois do aquecimento quando a piscina tem. A parte elétrica fica junto do quadro da motobomba, pra o gerador só trabalhar com a água circulando. Na visita, a gente confere o volume, as horas de filtragem e o ponto de instalação, e deixa a quantidade de sal certa pro seu modelo.</p>',
       'Instalação de gerador de cloro', 'Sob orçamento', [('i-filtro', 'Célula ligada depois do filtro'), ('i-raio', 'Elétrica junto do quadro da motobomba'), ('i-gota', 'Sal e salinidade conferidos'), ('i-escudo', '90 dias de garantia na mão de obra')],
       'Olá! Quero orçamento de instalação de gerador de cloro.', 'Pedir orçamento sem custo', [('/gerador-de-cloro-e-led/', 'Gerador de cloro e LED'), ('/gerador-de-ozonio-para-piscina/', 'Gerador de ozônio'), ('/automacao-de-piscina/', 'Automação de piscina')])}

{faq_sec('O que mais perguntam sobre gerador de cloro.', F_CL, 'Olá! Tenho uma dúvida sobre gerador de cloro:')}

{cta('Mora no litoral norte de SC?', 'A gente instala.', 'Comprou o gerador de cloro ou ainda vai escolher? A gente indica o modelo e passa o orçamento da instalação, sem custo.', 'Olá! Quero orçamento de gerador de cloro pra minha piscina.')}
</main>'''
pagina(S, 'Gerador de cloro para piscina: qual o tamanho certo para a sua | Fluxa',
       'Veja qual gerador de cloro atende a sua piscina pelos litros, pela tabela do fabricante, e quanto custa. Instalação no litoral norte de SC.',
       'Gerador de cloro para piscina: qual o tamanho certo · Fluxa',
       [faqld(F_CL), crumbs(('Fluxa', f'{BASE}/'), ('Gerador de cloro e LED', f'{BASE}/gerador-de-cloro-e-led/'), ('Gerador de cloro para piscina', URL))],
       [('escolha', 'Qual o tamanho'), ('como-funciona', 'Como funciona'), ('preco', 'Preço'), ('instalacao', 'Instalação'), ('duvidas', 'Dúvidas')],
       MAIN, 'Olá! Vim pela página de gerador de cloro da Fluxa.', 'cloro')
PAG[S] = ('Gerador de cloro para piscina', 'qual o tamanho certo pelos litros da piscina (tabela do fabricante, Genesis e Komeco), como funciona a cloração salina, preço por tamanho e instalação.')

# ======================= 2. AREIA DO FILTRO =======================
S = 'areia-para-filtro-de-piscina'; URL = f'{BASE}/{S}/'
fs = AR['filtros']; kmin = min(fs, key=lambda f: f['areiaKg']); kmax = max(fs, key=lambda f: f['areiaKg'])
def cap_txt(f):
    if f['piscinaL']: return f'piscina até {br(f["piscinaL"])} L'
    return f'{br(f["cap8"], 1 if f["cap8"] % 1 else 0)} m³'
ar_lin = [[e(f['marca']), e(f['modelo']), br(f['vazao'], 1), f'{br(f["areiaKg"])} kg' + (f' (ou {br(f["zeoliaKg"])} kg de zeólita)' if f['zeoliaKg'] else ''), cap_txt(f)] for f in fs]
F_AR = [
 ('Quantos kg de areia vai no filtro?',
  f'Depende do modelo: vai de {br(kmin["areiaKg"])} kg no {kmin["marca"]} {kmin["modelo"]} a {br(kmax["areiaKg"])} kg no {kmax["marca"]} {kmax["modelo"]}, entre os filtros desta página. Escolha a marca e o modelo do seu filtro no seletor, ou veja a tabela completa.'),
 ('Pode usar areia comum?',
  'Não é o indicado. O filtro usa areia selecionada, com o grão do tamanho certo e sem barro. Areia de construção costuma ter grão irregular e sujeira, que entope a carga ou passa pelas crepinas e volta pra piscina. Use a areia indicada pelo fabricante do filtro.'),
 ('De quanto em quanto tempo trocar a areia do filtro?',
  'Não existe um prazo único. Depende do uso, do tamanho do filtro e da manutenção. O manual do filtro dá a referência do fabricante, e os sinais desta página mostram quando chegou a hora.'),
]
MAIN = f'''<main>
{hero('<a href="../bomba-e-filtro/">Motobomba e filtro</a> / Areia do filtro', 'Quanta', 'areia?', 'Areia para filtro de piscina: <b>quanto colocar</b> e quando trocar',
      'Escolha a marca e o modelo do filtro e veja quantos quilos de areia ele leva, pelo manual do fabricante.',
      f'<a class="btn btn-lar" href="#escolha" data-ev="cta_seletor">Ver a areia do meu filtro ↓</a>{chr(10)}      <a class="btn btn-ghost" {wa_attr("Olá! Vim pela página de areia para filtro da Fluxa.", "hero")}>Pedir orçamento sem custo</a>')}

{seletor('areia', 'Quanto colocar', 'Qual é o seu filtro?', 'O modelo está na etiqueta do tanque. A carga sai da tabela do fabricante, com o número de sacos de 25 kg.',
         'Dancor: manual dos filtros DFR. Sodramar: ficha de revenda, porque o manual não foi encontrado. Nautilus: página de cada modelo no site do fabricante.')}

{sec('tabela', 'w', 'Tabela', 'Areia por modelo de filtro', '<p class="lead">Vazão do filtro, carga de areia e quanto ele filtra em 8 horas, pelos dados de cada fabricante.</p>' +
  tabela(['Marca', 'Modelo', 'Vazão (m³/h)', 'Areia', 'Filtra em 8 h'], ar_lin,
         'Na Sodramar, a ficha informa o tamanho de piscina (e, no FM-75E, o volume em 8 horas). Granulometria: a Sodramar indica areia de 0,5 a 0,8 mm, com cascalho de 1 a 2 mm até cobrir as crepinas; a Dancor recomenda a areia fornecida por ela; a Nautilus não informa.') +
  f'<p class="aq-inst">A areia vem em saco de 25 kg. A Jacuzzi e a Nautilus vendem areia própria pra filtro; o link da Jacuzzi está no seletor acima. {AFIL}</p>')}

{sec('quando-trocar', 'a', 'Quando trocar', 'Os sinais de que a areia chegou no fim', '<p class="lead">Com o tempo, o grão perde a aresta, empedra e a sujeira passa direto. Estes são os sinais mais comuns.</p>' + signs([
  ('i-gota', 'Água turva com o químico em dia', 'O tratamento está certo, mas a água não fica cristalina: a areia costuma estar sem força pra segurar a sujeira fina.'),
  ('i-pressao', 'Retrolavagem toda hora', 'A pressão do manômetro sobe rápido depois da retrolavagem. Costuma ser areia empedrada, com caminhos por onde a água passa sem filtrar.'),
  ('i-alerta', 'Areia voltando pra piscina', 'Areia no fundo perto dos retornos costuma ser crepina quebrada. Aí a troca da areia vem junto com a troca da crepina.'),
  ('i-filtro', 'Areia em bloco', 'Abrindo o filtro, a areia está grudada em placas ou com cheiro forte. Não volta ao normal com retrolavagem.')]))}

{split('troca', 'w', 'A Fluxa', 'A gente troca a areia pra você.', '<p class="lead">A gente leva a carga nova, tira a areia velha sem quebrar as crepinas, confere o tubo central e a válvula seletora e deixa o filtro funcionando, com retrolavagem e teste. A troca de areia é sob orçamento; se o filtro inteiro precisar ser trocado, a troca de filtro sai a partir de R$ 435, com material de instalação incluso.</p>',
       'Troca de areia do filtro', 'Sob orçamento', [('i-filtro', 'Carga nova pro seu modelo'), ('i-chave', 'Crepinas e válvula conferidas'), ('i-pressao', 'Retrolavagem e teste'), ('i-escudo', '90 dias de garantia na mão de obra')],
       'Olá! Quero orçamento de troca de areia do filtro.', 'Pedir orçamento sem custo', [('/troca-de-areia-do-filtro/', 'Troca de areia do filtro'), ('/bomba-e-filtro/', 'Motobomba e filtro'), ('/quanto-custa/', 'Quanto custa')])}

{faq_sec('O que mais perguntam sobre a areia do filtro.', F_AR, 'Olá! Tenho uma dúvida sobre a areia do filtro:')}

{cta('Mora no litoral norte de SC?', 'A gente troca a areia.', 'Manda a marca e o modelo do filtro no WhatsApp: a gente passa o orçamento sem custo.', 'Olá! Quero orçamento de troca de areia do filtro.')}
</main>'''
pagina(S, 'Areia para filtro de piscina: quanto colocar e quando trocar | Fluxa',
       'Quantos kg de areia vai no filtro da sua piscina, por marca e modelo (Dancor, Sodramar, Nautilus), e os sinais de que é hora de trocar.',
       'Areia para filtro de piscina: quanto colocar · Fluxa',
       [faqld(F_AR), crumbs(('Fluxa', f'{BASE}/'), ('Motobomba e filtro', f'{BASE}/bomba-e-filtro/'), ('Areia para filtro de piscina', URL))],
       [('escolha', 'Meu filtro'), ('tabela', 'Tabela'), ('quando-trocar', 'Quando trocar'), ('troca', 'Troca'), ('duvidas', 'Dúvidas')],
       MAIN, 'Olá! Vim pela página de areia para filtro da Fluxa.', 'areia')
PAG[S] = ('Areia para filtro de piscina', 'quantos kg de areia por marca e modelo de filtro (Dancor, Sodramar, Nautilus), tabela completa e sinais de que é hora de trocar.')

# ======================= 3. GERADOR DE OZÔNIO =======================
S = 'gerador-de-ozonio-para-piscina'; URL = f'{BASE}/{S}/'
o40 = N['oz']['40000']
oz_lin = [[e(m['marca'] + ' ' + m['modelo']), f'até {br(m["vmax"])} litros' + (f' ({br(m["vmaxAquecida"])} aquecida)' if m.get('vmaxAquecida') else ''),
           'Ozônio + gerador de cloro' if m.get('cloroGh') else 'Ozônio'] for m in OZ['modelos'] if m['link']]
F_OZ = [
 ('Ozônio substitui o cloro?',
  'Não totalmente. O ozônio ajuda a tratar a água, mas dura pouco nela; o cloro continua necessário pra manter a água protegida entre uma passagem e outra pelo filtro. Na maioria dos casos, o ozônio reduz o consumo de cloro.'),
 ('Qual ozonizador para piscina de 40 mil litros?',
  f'Pelo volume máximo informado pelos fabricantes, atendem 40 mil litros o {lista(o40, lambda x: x[0] + " " + x[1] + " (até " + br(x[2]) + " litros)")}. Se a piscina é aquecida, marque isso no seletor: alguns fabricantes dão um volume menor pra água quente.'),
 ('Gerador de ozônio serve pra piscina aquecida?',
  'Serve. Alguns fabricantes dão um volume menor pra piscina aquecida, como o Panozon Dual. O seletor desta página considera isso quando você marca que a piscina é aquecida.'),
]
MAIN = f'''<main>
{hero('<a href="../gerador-de-cloro-e-led/">Gerador de cloro e LED</a> / Gerador de ozônio', 'Ozônio', 'com cloro.', 'Gerador de ozônio para piscina: <b>como funciona</b> e qual escolher',
      'O ozônio é um equipamento que ajuda no tratamento da água, junto com o cloro. Coloca os litros e veja os modelos que atendem.',
      f'<a class="btn btn-lar" href="#escolha" data-ev="cta_seletor">Ver os modelos ↓</a>{chr(10)}      <a class="btn btn-ghost" {wa_attr("Olá! Vim pela página de gerador de ozônio da Fluxa.", "hero")}>Pedir orçamento sem custo</a>')}

{seletor('ozonio', 'Qual escolher', 'Coloca os litros da sua piscina.', 'A gente mostra, em cada linha, o menor modelo que atende o volume informado pelo fabricante.',
         f'Volumes informados pela Panozon e pela Q1 Ambiental. {AFIL}')}

{sec('como-funciona', 'w', 'Como funciona', 'O que o gerador de ozônio faz na piscina', txt(
  'O gerador produz ozônio a partir do ar e injeta na água que passa pela tubulação, depois do filtro. O ozônio oxida a matéria orgânica, como suor, protetor solar e folhas, e ajuda o filtro e o cloro a deixar a água limpa.',
  'Ele dura pouco na água: age na tubulação e logo se desfaz. Por isso o cloro continua na piscina, em quantidade menor, pra manter a água protegida o tempo todo. Na maioria dos casos, quem instala ozônio passa a gastar menos cloro.',
  'Alguns modelos, como o Panozon Dual, juntam o ozônio e um gerador de cloro no mesmo aparelho. Pra quem quer só o cloro do sal, veja o <a href="../gerador-de-cloro-para-piscina/">gerador de cloro para piscina</a>.'))}

{sec('modelos', 'a', 'Por volume', 'Modelos de gerador de ozônio por tamanho de piscina', '<p class="lead">Volume máximo de cada modelo, pelo fabricante.</p>' +
  tabela(['Modelo', 'Volume', 'Tipo'], oz_lin, 'Os links e o preço atual de cada modelo aparecem no seletor acima. A Q1 Home 125 e a Home 200 não estão à venda pelo link de afiliado e ficam fora.'))}

{split('instalacao', 'w', 'Instalação', 'A Fluxa instala o gerador de ozônio.', '<p class="lead">O ozônio entra na tubulação de retorno, depois do filtro e do aquecimento, por um injetor. A ligação elétrica acompanha a motobomba, pra o equipamento só trabalhar com a água circulando. Na visita, a gente confere o volume, a vazão da motobomba e o espaço na casa de máquinas.</p>',
       'Instalação de gerador de ozônio', 'Sob orçamento', [('i-filtro', 'Injeção depois do filtro'), ('i-raio', 'Elétrica junto da motobomba'), ('i-motobomba', 'Vazão da motobomba conferida'), ('i-escudo', '90 dias de garantia na mão de obra')],
       'Olá! Quero orçamento de instalação de gerador de ozônio.', 'Pedir orçamento sem custo', [('/gerador-de-cloro-e-led/', 'Gerador de cloro e LED'), ('/gerador-de-cloro-para-piscina/', 'Gerador de cloro'), ('/automacao-de-piscina/', 'Automação de piscina')])}

{faq_sec('O que mais perguntam sobre ozônio.', F_OZ, 'Olá! Tenho uma dúvida sobre gerador de ozônio:')}

{cta('Mora no litoral norte de SC?', 'A gente instala.', 'Comprou o gerador de ozônio ou ainda vai escolher? A gente indica o modelo e passa o orçamento da instalação, sem custo.', 'Olá! Quero orçamento de gerador de ozônio pra minha piscina.')}
</main>'''
pagina(S, 'Gerador de ozônio para piscina: como funciona e qual escolher | Fluxa',
       'Como o gerador de ozônio ajuda no tratamento da piscina junto com o cloro e qual modelo atende o seu volume. Instalação no litoral norte de SC.',
       'Gerador de ozônio para piscina: como funciona · Fluxa',
       [faqld(F_OZ), crumbs(('Fluxa', f'{BASE}/'), ('Gerador de cloro e LED', f'{BASE}/gerador-de-cloro-e-led/'), ('Gerador de ozônio para piscina', URL))],
       [('escolha', 'Qual escolher'), ('como-funciona', 'Como funciona'), ('modelos', 'Modelos'), ('instalacao', 'Instalação'), ('duvidas', 'Dúvidas')],
       MAIN, 'Olá! Vim pela página de gerador de ozônio da Fluxa.', 'ozonio')
PAG[S] = ('Gerador de ozônio para piscina', 'como o ozônio ajuda no tratamento junto com o cloro, modelos por volume (Panozon, Q1 Ambiental) e instalação.')

# ======================= 4. GERADOR DE VAPOR =======================
S = 'gerador-de-vapor-para-sauna'; URL = f'{BASE}/{S}/'
v10 = N['vapor']['10']; vd = N['vidro']; va = N['alv']
va_lin = [[e(m['marca'] + ' ' + m['modelo']), f'{m["kw"]} kW', f'até {br(m["vmax"], 1 if m["vmax"] % 1 else 0)} m³', e(m['tensao'])] for m in VA['modelos'] if m['link']]
F_VA = [
 ('Quantos kW para sauna de 10 m³?',
  f'Numa sauna de alvenaria com 10 m³, pela tabela dos fabricantes, atendem o {lista(v10, lambda x: x[0] + " " + x[1] + " (até " + br(x[3], 1 if x[3] % 1 else 0) + " m³)")}. Com vidro, revestimento frio ou pé-direito alto, a conta sobe e pode pedir um modelo acima.'),
 ('Sauna de vidro precisa de mais potência?',
  f'Na maioria dos casos, sim. O vidro perde mais calor que a alvenaria, e a Sodramar orienta somar de 20% a 30% ao volume. O seletor desta página usa 30%: uma sauna de 2 x 2,5 x 2,2 m tem {br(vd["bruto"], 1)} m³ e, com vidro, conta como {br(vd["aj"], 1)} m³.'),
 ('Gerador de vapor precisa de rede trifásica?',
  'Os modelos menores costumam funcionar em 220 V. Os maiores, em geral a partir de 12 kW, costumam pedir rede trifásica. Confira a tensão do modelo antes de comprar; a Fluxa confere o quadro na visita.'),
]
MAIN = f'''<main>
{hero('<a href="../sauna-e-spa/">Sauna e spa</a> / Gerador de vapor', 'Vapor', 'na medida.', 'Gerador de vapor para sauna: qual <b>potência</b> para o tamanho da sua',
      'Coloca as medidas da sauna e o material e veja quantos kW ela pede, pela tabela de cada fabricante.',
      f'<a class="btn btn-lar" href="#escolha" data-ev="cta_seletor">Ver a potência ↓</a>{chr(10)}      <a class="btn btn-ghost" {wa_attr("Olá! Vim pela página de gerador de vapor para sauna da Fluxa.", "hero")}>Pedir orçamento sem custo</a>')}

{seletor('vapor', 'Qual potência', 'Coloca as medidas da sauna.', 'Largura x comprimento x altura dão o volume. Sauna de vidro perde mais calor, então a conta soma 30%. A gente mostra o menor modelo de cada marca que atende.',
         f'Volumes das tabelas da Sodramar e da Impercap. Ajuste do vidro pela orientação da Sodramar. {AFIL}')}

{sec('potencia', 'w', 'Como calcular', 'Como a potência do gerador de vapor é escolhida', txt(
  'O ponto de partida é o volume da sauna: largura x comprimento x altura, em metros. Cada fabricante tem uma tabela com o volume máximo de cada modelo, e o certo é o menor modelo que cobre o volume da sua sauna.',
  'Alguns pontos fazem a sauna perder mais calor e aumentam a conta. Pela orientação da Sodramar: vidro soma de 20% a 30% ao volume; revestimento frio, como pedra ou porcelanato, soma cerca de 10%; e pé-direito alto, mais 10%.',
  f'Exemplo: uma sauna de alvenaria de 2 x 2,5 x 2,2 m tem {br(vd["bruto"], 0)} m³ e pede {lista(va["maq"], lambda x: x[0] + " " + str(x[2]) + " kW")}. A mesma sauna em vidro conta como {br(vd["aj"], 1)} m³ e pede {lista(vd["maq"], lambda x: x[0] + " " + str(x[2]) + " kW")}.'))}

{sec('modelos', 'a', 'Tabela', 'Modelos de gerador de vapor por volume', '<p class="lead">Potência, volume máximo e tensão de cada modelo, pelo fabricante.</p>' +
  tabela(['Modelo', 'Potência', 'Volume', 'Tensão'], va_lin, 'Os links e o preço atual de cada modelo aparecem no seletor acima. Na Impercap, a tensão varia por versão; confira no anúncio.'))}

{split('instalacao', 'w', 'Instalação', 'A Fluxa instala o gerador de vapor.', '<p class="lead">O gerador pede circuito elétrico próprio, com disjuntor do tamanho certo, e os maiores pedem rede trifásica. Também precisa de ponto de água, dreno e a saída de vapor bem posicionada dentro da sauna. Na visita, a gente confere o volume, o quadro elétrico e o ponto de instalação antes de indicar o modelo.</p>',
       'Instalação de gerador de vapor', 'Sob orçamento', [('i-raio', 'Circuito e disjuntor conferidos'), ('i-gota', 'Ponto de água e dreno'), ('i-sauna', 'Saída de vapor posicionada'), ('i-escudo', '90 dias de garantia na mão de obra')],
       'Olá! Quero orçamento de instalação de gerador de vapor para sauna.', 'Pedir orçamento sem custo', [('/sauna-e-spa/', 'Sauna e spa'), ('/quanto-custa/', 'Quanto custa'), ('/automacao-de-piscina/', 'Automação')])}

{faq_sec('O que mais perguntam sobre gerador de vapor.', F_VA, 'Olá! Tenho uma dúvida sobre gerador de vapor para sauna:')}

{cta('Mora no litoral norte de SC?', 'A gente instala.', 'Comprou o gerador de vapor ou ainda vai escolher? A gente indica o modelo e passa o orçamento da instalação, sem custo.', 'Olá! Quero orçamento de gerador de vapor para sauna.')}
</main>'''
pagina(S, 'Gerador de vapor para sauna: qual potência para o tamanho da sua | Fluxa',
       'Quantos kW o gerador de vapor da sua sauna precisa, pelas medidas e pelo material (alvenaria ou vidro), com a tabela do fabricante.',
       'Gerador de vapor para sauna: qual potência · Fluxa',
       [faqld(F_VA), crumbs(('Fluxa', f'{BASE}/'), ('Sauna e spa', f'{BASE}/sauna-e-spa/'), ('Gerador de vapor para sauna', URL))],
       [('escolha', 'Qual potência'), ('potencia', 'Como calcular'), ('modelos', 'Modelos'), ('instalacao', 'Instalação'), ('duvidas', 'Dúvidas')],
       MAIN, 'Olá! Vim pela página de gerador de vapor para sauna da Fluxa.', 'vapor')
PAG[S] = ('Gerador de vapor para sauna', 'qual potência (kW) pelas medidas e pelo material da sauna, tabela da Sodramar e da Impercap, e instalação.')

# ======================= 5. CONSERTO DE MOTOBOMBA =======================
S = 'conserto-de-bomba-de-piscina'; URL = f'{BASE}/{S}/'
F_CB = [
 ('Quanto custa consertar a motobomba da piscina?',
  'Depende do defeito: trocar um selo ou um capacitor é bem diferente de rebobinar o motor. A Fluxa passa o orçamento sem custo pelo WhatsApp, com a foto da plaqueta e um vídeo do barulho ou do vazamento. Se for trocar, a instalação de motobomba sai a partir de R$ 265, com material de instalação incluso.'),
 ('Vale a pena consertar ou trocar a motobomba?',
  'Selo mecânico, capacitor e rolamento costumam ter conserto que compensa. Com o enrolamento queimado, a carcaça trincada ou uma motobomba antiga sem peça, na maioria dos casos trocar sai melhor. A gente passa os dois caminhos com o valor de cada um, e você decide.'),
 ('Por que a motobomba desarma o disjuntor?',
  'As causas mais comuns são água no motor por um selo vazando, capacitor com defeito, motor travado ou ligação elétrica errada. Se o disjuntor desarmar de novo depois de religar uma vez, deixe desligado: insistir pode queimar o motor.'),
 ('Onde a Fluxa atende?',
  'A base é em Itapema. A Fluxa atende Itapema, Balneário Camboriú, Camboriú, Itajaí, Navegantes, Porto Belo, Bombinhas e outras cidades do litoral norte de SC. Quando há deslocamento, ele entra no orçamento, e você fica sabendo antes de fechar.'),
]
MAIN = f'''<main>
{hero('<a href="../bomba-e-filtro/">Motobomba e filtro</a> / Conserto de motobomba', 'Parou', 'de novo?', 'Conserto de <b>motobomba de piscina</b> em Itapema e região',
      'Não liga, faz barulho, vaza ou desarma? Manda a foto da plaqueta no WhatsApp: a gente diz se vale consertar ou trocar, com orçamento sem custo.',
      f'<a class="btn btn-lar" {wa_attr("Oi! A motobomba da minha piscina está com problema. Vou mandar a foto da plaqueta.", "hero")}>Mandar foto da plaqueta</a>{chr(10)}      <a class="btn btn-ghost" href="#sinais" data-ev="cta_sinais">Ver os sinais ↓</a>')}

{sec('sinais', 'a', 'Sinais', 'O que a motobomba costuma mostrar quando precisa de conserto', '<p class="lead">Cada sinal aponta pra algumas causas mais comuns. A conferência final é na visita.</p>' + signs([
  ('i-power', 'Não liga', 'Disjuntor desarmado, fio solto ou capacitor com defeito. Se ela só zumbe e não gira, o eixo pode estar travado: desligue e não insista.'),
  ('i-ruido', 'Faz barulho', 'Chiado ou ronco costuma ser rolamento gasto. Barulho de pedra rolando costuma ser falta de água ou ar na sucção.'),
  ('i-gota', 'Vaza', 'Água pingando embaixo do motor costuma ser selo mecânico gasto. Trocar logo evita que a água chegue no rolamento e no enrolamento.'),
  ('i-raio', 'Desarma', 'Água no motor, capacitor fraco, motor forçado ou ligação errada. Religue uma vez só; se desarmar de novo, deixe desligado.'),
  ('i-filtro', 'Não puxa água', 'Cesto do pré-filtro cheio, registro fechado, nível baixo no skimmer ou entrada de ar na tampa. Costuma ter conserto simples.')]))}

{sec('conferir', 'w', 'Antes de chamar', 'O que dá pra conferir primeiro', '<p class="lead">Conferências simples e seguras, com a motobomba desligada. Se não resolver, é hora de chamar.</p>' + signs([
  ('i-power', 'Disjuntor e tomada', 'Veja se o disjuntor está ligado e se o timer ou o quadro de comando não desligou a motobomba no horário.'),
  ('i-filtro', 'Cesto do pré-filtro', 'Com tudo desligado, abra a tampa, limpe o cesto e confira se a borracha da tampa está no lugar.'),
  ('i-gota', 'Nível da água', 'A água precisa cobrir a boca do skimmer. Com o nível baixo, a motobomba puxa ar.'),
  ('i-chave', 'Registros', 'Confira se os registros de sucção e retorno estão abertos e se a válvula do filtro está na posição filtrar.')]))}

{sec('consertar-ou-trocar', 'a', 'Consertar ou trocar', 'Quando vale consertar e quando vale trocar', txt(
  'Selo mecânico, capacitor e rolamento costumam ter conserto que compensa: são peças que gastam com o uso, ainda mais perto do mar, e a motobomba volta a trabalhar bem depois da troca.',
  'Quando o enrolamento queimou, a carcaça trincou ou a motobomba é antiga e não tem mais peça, na maioria dos casos trocar sai melhor. Nesse caso, a gente indica um modelo com a vazão certa pro seu filtro e a sua piscina.',
  'A gente sempre passa os dois caminhos com o valor de cada um, e você decide. Se a motobomba queimou de vez, veja também <a href="../motor-de-piscina-queimou/">o que fazer quando o motor da piscina queima</a>.'))}

{sec('preventiva', 'w', 'Manutenção preventiva', 'Como fazer a motobomba durar mais', '<p class="lead">Cuidados simples que costumam evitar a maioria dos consertos.</p>' + signs([
  ('i-filtro', 'Cesto limpo', 'Cesto do pré-filtro limpo toda semana deixa a motobomba trabalhar sem esforço.'),
  ('i-gota', 'Nunca a seco', 'Sem água, o selo esquenta e estraga em pouco tempo. Confira o nível antes de ligar.'),
  ('i-calor', 'Ventilação', 'Casa de máquinas abafada esquenta o motor. Deixe uma entrada de ar livre.'),
  ('i-agenda', 'Revisão anual', 'Uma revisão por ano pega selo começando a pingar e rolamento fazendo barulho antes de virar troca.')]))}

{split('o-que-a-gente-faz', 'a', 'A Fluxa', 'Conserto ou troca, a gente resolve.', '<p class="lead">Pela foto da plaqueta e um vídeo, a gente já tem uma ideia do defeito e passa o orçamento. Na visita, confere a motobomba, a ligação elétrica e a tubulação, faz o conserto ou a troca e testa na hora, com você junto. Conserto é sob orçamento; a instalação de motobomba nova sai a partir de R$ 265, com material de instalação incluso.</p>',
       'Instalação de motobomba', 'R$ 265', [('i-motobomba', 'Vazão, tensão e conexões conferidas'), ('i-caixa', 'Material de instalação incluso'), ('i-chave', 'Conserto sob orçamento'), ('i-escudo', '90 dias de garantia na mão de obra')],
       'Oi! A motobomba da minha piscina está com problema. Vou mandar a foto da plaqueta.', 'Mandar foto no WhatsApp',
       [('/motor-de-piscina-queimou/', 'Motor de piscina queimou'), ('/bomba-e-filtro/', 'Motobomba e filtro'), ('/quanto-custa/', 'Quanto custa')])}

{faq_sec('O que mais perguntam sobre conserto de motobomba.', F_CB, 'Olá! Tenho uma dúvida sobre a motobomba da minha piscina:')}

{cta('Motobomba com problema?', 'Manda a foto da plaqueta.', 'A gente diz se vale consertar ou trocar e passa o orçamento sem custo.', 'Oi! A motobomba da minha piscina está com problema. Vou mandar a foto da plaqueta.')}
</main>'''
pagina(S, 'Conserto de bomba de piscina (motobomba) em Itapema e região | Fluxa',
       'Motobomba que não liga, faz barulho, vaza ou desarma: conserto ou troca em Itapema e região. Instalação a partir de R$ 265. Orçamento sem custo.',
       'Conserto de bomba de piscina (motobomba) · Fluxa',
       [faqld(F_CB), crumbs(('Fluxa', f'{BASE}/'), ('Motobomba e filtro', f'{BASE}/bomba-e-filtro/'), ('Conserto de bomba de piscina', URL)),
        servico('Conserto de motobomba de piscina', 'Conserto e troca de motobomba de piscina em Itapema e região.', URL)],
       [('sinais', 'Sinais'), ('conferir', 'Conferir'), ('consertar-ou-trocar', 'Consertar ou trocar'), ('preventiva', 'Preventiva'), ('duvidas', 'Dúvidas')],
       MAIN, 'Olá! Vim pela página de conserto de motobomba da Fluxa.', None)
PAG[S] = ('Conserto de bomba de piscina', 'sinais de defeito na motobomba (não liga, barulho, vazamento, desarma, não puxa água), o que conferir antes, consertar ou trocar e manutenção preventiva; instalação de motobomba a partir de R$ 265.')

# ======================= 6. AUTOMAÇÃO =======================
S = 'automacao-de-piscina'; URL = f'{BASE}/{S}/'
F_AU = [
 ('O que é o quadro de comando da piscina?',
  'É o quadro que liga e protege os equipamentos da piscina: disjuntores, contatores, timer e, em alguns modelos, controle pelo celular. Ele decide a hora que a motobomba filtra, acende o LED e libera o aquecimento, e protege os motores de sobrecarga.'),
 ('Dá pra automatizar uma piscina que já existe?',
  'Na maioria dos casos, dá. O quadro de comando vai na casa de máquinas e aproveita a tubulação e os equipamentos que você já tem. Às vezes é preciso passar cabo novo ou ajustar a elétrica; a gente confere isso na visita.'),
 ('Dá pra controlar a piscina pelo celular?',
  'Dá, com um quadro ou um módulo com Wi-Fi. Pelo aplicativo, você liga a filtragem, o LED e o aquecimento e ajusta os horários. O sinal de Wi-Fi precisa chegar na casa de máquinas.'),
 ('Quanto custa a automação de piscina?',
  'Depende do que vai ser automatizado e do quadro escolhido. A instalação é sob orçamento: manda fotos da casa de máquinas e do quadro atual no WhatsApp, que a gente passa o orçamento sem custo.'),
]
MAIN = f'''<main>
{hero('<a href="../gerador-de-cloro-e-led/">Gerador de cloro e LED</a> / Automação', 'Tudo no', 'horário.', 'Automação de piscina e <b>quadro de comando</b> em Itapema e região',
      'Filtragem, LED e aquecimento no horário certo, e comando pelo celular. A gente instala na piscina que você já tem.',
      f'<a class="btn btn-lar" {wa_attr("Olá! Quero orçamento de automação da minha piscina. Vou mandar fotos da casa de máquinas.", "hero")}>Pedir orçamento sem custo</a>{chr(10)}      <a class="btn btn-ghost" href="#automatizar" data-ev="cta_automatizar">O que dá pra automatizar ↓</a>')}

{sec('quadro', 'a', 'Quadro de comando', 'O que o quadro de comando faz', txt(
  'O quadro de comando reúne em um lugar só a ligação dos equipamentos da piscina: disjuntores, contatores pra acionar a motobomba e o aquecimento, e um timer que decide os horários.',
  'Além de organizar, ele protege. Cada equipamento fica com a proteção do tamanho certo, e a motobomba não fica ligada e desligada na mão, que é quando costuma esquecer ligada a noite toda ou desligada a semana inteira.',
  'Nos quadros com controle pelo celular, tudo isso também fica no aplicativo.'))}

{sec('automatizar', 'w', 'O que dá pra automatizar', 'O que dá pra automatizar na piscina', '<p class="lead">Dá pra começar por um item e ir somando com o tempo.</p>' + signs([
  ('i-motobomba', 'Filtragem', 'A motobomba liga e desliga sozinha nos horários certos, todo dia, sem esquecer.'),
  ('i-led', 'LED', 'Iluminação acesa no horário, e troca de cor pelo controle ou pelo celular, nos modelos que têm.'),
  ('i-calor', 'Aquecimento', 'Bomba de calor ou trocador ligados junto com a filtragem, pra só aquecer com a água circulando.'),
  ('i-gota', 'Gerador de cloro', 'O gerador trabalha nas horas de filtragem, pra produzir cloro só com a água passando pela célula.'),
  ('i-fone', 'Comando pelo celular', 'Com um quadro ou módulo com Wi-Fi, você liga e ajusta tudo pelo aplicativo, de casa ou de longe.'),
  ('i-power', 'Cascata e hidro', 'Cascata, hidromassagem e outros motores com botão próprio ou no horário.')]))}

{sec('piscina-existente', 'a', 'Piscina que já existe', 'Automatizar a piscina que você já tem', txt(
  'Na maioria dos casos, não precisa mexer na piscina nem na tubulação. O quadro novo vai na casa de máquinas e aproveita a motobomba, o filtro, o LED e o aquecimento que já estão lá.',
  'O que pode pedir ajuste é a elétrica: cabo do tamanho certo até o quadro, aterramento e, pra comando pelo celular, sinal de Wi-Fi chegando na casa de máquinas. A gente confere tudo isso antes de passar o orçamento.',
  'Se a piscina ainda vai receber gerador de cloro ou LED, dá pra deixar o quadro pronto pra eles. Veja <a href="../gerador-de-cloro-e-led/">gerador de cloro e LED</a>.'))}

{split('instalacao', 'w', 'Instalação', 'A Fluxa monta e instala.', '<p class="lead">A gente olha a casa de máquinas, lista o que vai ser automatizado, indica o quadro e instala com a proteção certa pra cada equipamento. No fim, programa os horários com você e mostra como usar o controle ou o aplicativo.</p>',
       'Automação e quadro de comando', 'Sob orçamento', [('i-painel', 'Quadro indicado pro que você tem'), ('i-raio', 'Proteção certa pra cada equipamento'), ('i-agenda', 'Horários programados com você'), ('i-escudo', '90 dias de garantia na mão de obra')],
       'Olá! Quero orçamento de automação da minha piscina. Vou mandar fotos da casa de máquinas.', 'Mandar fotos no WhatsApp',
       [('/gerador-de-cloro-e-led/', 'Gerador de cloro e LED'), ('/gerador-de-cloro-para-piscina/', 'Gerador de cloro'), ('/conserto-de-bomba-de-piscina/', 'Conserto de motobomba')])}

{faq_sec('O que mais perguntam sobre automação.', F_AU, 'Olá! Tenho uma dúvida sobre automação de piscina:')}

{cta('Mora no litoral norte de SC?', 'A gente automatiza.', 'Manda fotos da casa de máquinas e do quadro atual no WhatsApp: a gente passa o orçamento sem custo.', 'Olá! Quero orçamento de automação da minha piscina. Vou mandar fotos da casa de máquinas.')}
</main>'''
pagina(S, 'Automação de piscina e quadro de comando: instalação em Itapema e região | Fluxa',
       'Automação de piscina e quadro de comando: filtragem, LED e aquecimento no horário e comando pelo celular. Instalação em Itapema e região.',
       'Automação de piscina e quadro de comando · Fluxa',
       [faqld(F_AU), crumbs(('Fluxa', f'{BASE}/'), ('Gerador de cloro e LED', f'{BASE}/gerador-de-cloro-e-led/'), ('Automação de piscina', URL)),
        servico('Automação de piscina e quadro de comando', 'Instalação de quadro de comando e automação de piscina em Itapema e região.', URL)],
       [('quadro', 'Quadro'), ('automatizar', 'O que automatizar'), ('piscina-existente', 'Piscina existente'), ('instalacao', 'Instalação'), ('duvidas', 'Dúvidas')],
       MAIN, 'Olá! Vim pela página de automação de piscina da Fluxa.', None)
PAG[S] = ('Automação de piscina', 'quadro de comando, timer, filtragem, LED, aquecimento e comando pelo celular, inclusive em piscina que já existe; instalação sob orçamento.')

# ---------- 7. rodapé de todas as páginas ----------
FOOT = ('<p class="foot-cities foot-eq"><span>Equipamentos e serviços:</span> ' + ' · '.join(
    f'<a href="/{s}/">{n}</a>' for s, n in [('gerador-de-cloro-para-piscina', 'Gerador de cloro'), ('gerador-de-ozonio-para-piscina', 'Gerador de ozônio'),
                                           ('areia-para-filtro-de-piscina', 'Areia do filtro'), ('gerador-de-vapor-para-sauna', 'Gerador de vapor'),
                                           ('conserto-de-bomba-de-piscina', 'Conserto de motobomba'), ('automacao-de-piscina', 'Automação')]) + '</p>')
for p in sorted(glob.glob(os.path.join(SITE, '**', 'index.html'), recursive=True)) + [os.path.join(SITE, 'privacidade.html')]:
    rel = os.path.relpath(p, SITE); s = rd(rel)
    if '<p class="foot-cities">' not in s: continue
    s = re.sub(r'[ \t]*<p class="foot-cities foot-eq">.*?</p>\n', '', s)
    s = sub1(s, r'(<p class="foot-cities foot-aq">.*?</p>\n)', lambda m: m.group(1) + '    ' + FOOT + '\n', rel)
    s = re.sub(r'fluxa\.css\?v=\d+', 'fluxa.css?v=' + CSS_V, s)
    wr(rel, s)

# ---------- 8. links nas páginas relacionadas (lado do FAQ) ----------
REL = {'gerador-de-cloro-e-led': [('gerador-de-cloro-para-piscina', 'Qual gerador de cloro comprar'), ('gerador-de-ozonio-para-piscina', 'Gerador de ozônio'), ('automacao-de-piscina', 'Automação de piscina')],
       'troca-de-areia-do-filtro': [('areia-para-filtro-de-piscina', 'Quanta areia vai no seu filtro')],
       'sauna-e-spa': [('gerador-de-vapor-para-sauna', 'Qual potência de gerador de vapor')],
       'bomba-e-filtro': [('conserto-de-bomba-de-piscina', 'Conserto de motobomba'), ('areia-para-filtro-de-piscina', 'Areia para filtro')],
       'motor-de-piscina-queimou': [('conserto-de-bomba-de-piscina', 'Conserto de motobomba')]}
for pg, ls in REL.items():
    rel = f'{pg}/index.html'; s = rd(rel)
    s = re.sub(r'\n[ \t]*<p class="cities-l foot-vt"[^>]*>.*?</p>', '', s)
    vt = '<p class="cities-l foot-vt" style="margin-top:28px">Veja também: ' + ' · '.join(f'<a href="/{a}/">{t}</a>' for a, t in ls) + '</p>'
    s = sub1(s, r'(<div class="faq-side">.*?<a class="faq-wa"[^>]*>[^<]*</a>)', lambda m: m.group(1) + '\n      ' + vt, rel)
    wr(rel, s)

# ---------- 9. CSS ----------
MARCA = '/* Páginas de produto: seletores (06/12/2026) */'
CSS = MARCA + '''
.sel-form{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr) minmax(0,1fr) auto;gap:14px;align-items:end}
.sel-vapor{grid-template-columns:minmax(0,2fr) minmax(0,1fr) minmax(0,1fr) auto}
.sel-areia{grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1fr) auto}
.sel-med{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
.sel-med .cw-u input{padding-right:34px;font-size:18px}
.sel-form .cw-tiles{gap:8px}
.sel-form .cw-tile{padding:13px 12px;min-height:0}
.sel-form select{font:inherit;font-size:16px;font-weight:600;padding:14px;border:1.5px solid #E3DCCD;border-radius:14px;background:#fff;color:#111;width:100%}
.sel-form select:disabled{opacity:.6}
.sel-form select:focus{outline:2px solid var(--lar);outline-offset:1px;border-color:transparent}
.sel-go{min-height:54px;justify-content:center;white-space:nowrap}
.sel-res:empty{display:none}
.sel-res{margin-top:20px;display:flex;flex-direction:column;gap:14px}
.sel-res .cw-err,.sel-res .calc-afil{margin:0}
.sel-out{margin:0;font-size:16px;line-height:1.55;color:#2E3135}
.sel-inst{margin:0;font-size:14px;color:#5A6470}
.sel-areia-out{background:#fff;border:1px solid #E3DCCD;border-radius:18px;padding:20px 22px;display:flex;flex-direction:column;gap:10px}
.sel-kg{margin:0;display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;color:var(--mar)}
.sel-kg b{font-size:clamp(36px,5vw,48px);line-height:1;font-weight:800}
.sel-kg span{font-size:16px;font-weight:800;color:var(--lar)}
.sel .maq img{object-fit:contain}
@media(max-width:900px){.sel-form,.sel-vapor,.sel-areia{grid-template-columns:1fr 1fr}.sel-vapor .sel-med{grid-column:1/-1}.sel-go{grid-column:1/-1}}
@media(max-width:560px){.sel-form,.sel-vapor,.sel-areia{grid-template-columns:1fr}.sel-go{width:100%}}
.sec h2+.aq-txt{margin-top:18px}
@media(min-width:701px){.signs:has(>:nth-child(6):last-child){grid-template-columns:repeat(3,minmax(0,1fr))!important}}
@media(max-width:700px){footer .foot-cities.foot-eq{display:block!important;font-size:13px}}
'''
P = 'assets/fluxa.css'; css = rd(P)
if MARCA in css: css = css[:css.index(MARCA)].rstrip('\n') + '\n'
wr(P, css.rstrip('\n') + '\n' + CSS)

# ---------- 10. sitemap e llms.txt ----------
sm = rd('sitemap.xml')
sm = re.sub(r'  <url><loc>https://www\.fluxapiscinas\.com\.br/(' + '|'.join(PAG) + r')/</loc>[^\n]*\n', '', sm)
a = '  <url><loc>https://www.fluxapiscinas.com.br/gerador-de-cloro-e-led/</loc>'
j = sm.index('\n', sm.index(a)) + 1
sm = sm[:j] + ''.join(f'  <url><loc>{BASE}/{s}/</loc><lastmod>{HOJE}</lastmod><priority>0.7</priority></url>\n' for s in PAG) + sm[j:]
for s in REL:
    sm = re.sub(r'(<loc>https://www\.fluxapiscinas\.com\.br/' + s + r'/</loc>\s*<lastmod>)[^<]*', r'\g<1>' + HOJE, sm)
wr('sitemap.xml', sm)
import xml.dom.minidom; xml.dom.minidom.parse(os.path.join(SITE, 'sitemap.xml'))
L = rd('llms.txt')
L = re.sub(r'^- \[(' + '|'.join(re.escape(v[0]) for v in PAG.values()) + r')\]\([^\n]*\n', '', L, flags=re.M)
ln = ''.join(f'- [{n}]({BASE}/{s}/): {d}\n' for s, (n, d) in PAG.items())
a = '- [Gerador de cloro e LED]('
assert L.count(a) == 1, 'llms âncora'
j = L.index('\n', L.index(a)) + 1
wr('llms.txt', L[:j] + ln + L[j:])
print('ok:', ', '.join(PAG))
