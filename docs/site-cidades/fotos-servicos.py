"""Fotos reais de serviço da Fluxa (07/12/2026, pacote "fotos-fluxa-site").
As 18 fotos ficam em assets/img/servicos/ (já em WebP, 1200 px no lado maior; não reprocessar).
Coloca a seção "Serviços feitos pela Fluxa" nas páginas de serviço, a seção "Quem atende" na home,
1 foto em /parceiros/, a foto do Marcos no JSON-LD da home e o og:image de /trocador-de-calor/.
Celular: faixa rolável lateral (scroll-snap) ou 2 colunas; nenhuma foto ocupa a tela inteira.
Idempotente (seções marcadas com data-fotos, CSS com marcador). Roda por ÚLTIMO (depois de produtos-paginas.py).
Uso: python3 -I fotos-servicos.py <site_dir>"""
import sys, os, re, html
from PIL import Image

SITE = sys.argv[1]
BASE = 'https://www.fluxapiscinas.com.br'
DIR = 'assets/img/servicos'
CSS_V = '1797638400'   # fluxa.css (07/12/2026, fotos de serviço, 2ª leva)
HOJE = '2026-12-07'

def rd(p):
    with open(os.path.join(SITE, p), encoding='utf-8') as f: return f.read()
def wr(p, s):
    with open(os.path.join(SITE, p), 'w', encoding='utf-8') as f: f.write(s)
e = lambda t: html.escape(t, quote=True)

TAM = {}
for f in os.listdir(os.path.join(SITE, DIR)):
    if f.endswith('.webp'):
        TAM[f] = Image.open(os.path.join(SITE, DIR, f)).size

def img(f, alt, raiz):
    w, h = TAM[f]
    return f'<img src="{raiz}{DIR}/{f}" alt="{e(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async">'

def fig(f, alt, leg, raiz):
    cap = f'<figcaption>{e(leg)}</figcaption>' if leg else ''
    return f'<figure class="fx-foto">{img(f, alt, raiz)}{cap}</figure>'

def grade(fotos, raiz):
    n = len(fotos)
    cls = 'fx-fotos' + (' fx-n1' if n == 1 else ' fx-n2' if n == 2 else '')
    return f'<div class="{cls}">' + ''.join(fig(f, a, l, raiz) for f, a, l in fotos) + '</div>'

# página -> lista de (arquivo, alt, legenda)
P = {
 'trocador-de-calor': [   # 2ª leva (07/12): galeria antes das cidades, sem repetir fotos da página
  ('instalacao-bomba-de-calor-fluxa.webp', 'Técnico da Fluxa instalando trocador de calor para piscina', 'Instalação de trocador de calor'),
  ('pintura-hidraulica-bomba-de-calor-instalada.webp', 'Pintura da tubulação do trocador de calor para proteger do sol', 'Pintura da tubulação contra o sol'),
  ('eletroduto-instalacao-bomba-de-calor.webp', 'Passagem de eletroduto na instalação de trocador de calor', 'Cabos protegidos em eletroduto'),
  ('eletrica-bomba-de-calor-terminais.webp', 'Ligação elétrica do trocador de calor com terminais nos bornes', 'Elétrica com terminais, sem fio solto')],
 'instalador-de-equipamentos-de-piscina': [
  ('eletroduto-instalacao-bomba-de-calor.webp', 'Passagem de eletroduto na instalação de trocador de calor', 'Cabos protegidos em eletroduto'),
  ('eletrica-instalacao-bomba-de-calor.webp', 'Ligação elétrica de trocador de calor na cobertura', 'Ligação elétrica do equipamento'),
  ('bomba-de-calor-nova-protegida-instalacao.webp', 'Trocador de calor novo protegido durante a instalação', 'Equipamento protegido até o fim da obra'),
  ('eletrica-motobomba-casa-de-maquinas.webp', 'Técnico da Fluxa ligando a elétrica de uma motobomba', 'Ligação de motobomba com tubulação de cabos')],
 'conserto-de-bomba-de-piscina': [
  ('eletrica-motobomba-casa-de-maquinas.webp', 'Instalação elétrica de motobomba de piscina', 'Instalação de motobomba')],
 'bomba-e-filtro': [
  ('eletrica-motobomba-casa-de-maquinas.webp', 'Instalação elétrica de motobomba de piscina', 'Instalação de motobomba')],
 'sauna-e-spa': [
  ('diagnostico-spa-defeito.webp', 'Técnico da Fluxa verificando a casa de máquinas de um spa', 'Diagnóstico de spa'),
  ('manutencao-aquecedor-spa-fluxa.webp', 'Manutenção do aquecedor e da motobomba de um spa', 'Manutenção do aquecedor do spa')],
 'gerador-de-cloro-para-piscina': [
  ('gerador-de-cloro-e-ozonio-instalados.webp', 'Gerador de cloro e gerador de ozônio instalados na casa de máquinas', 'Gerador de cloro e ozônio instalados pela Fluxa'),
  ('gerador-de-cloro-e-ozonio-instalados-2.webp', 'Célula do gerador de cloro instalada na tubulação, com quadro de comando', 'Célula do gerador de cloro na tubulação')],
 'gerador-de-ozonio-para-piscina': [
  ('gerador-de-cloro-e-ozonio-instalados.webp', 'Gerador de cloro e gerador de ozônio instalados na casa de máquinas', 'Gerador de cloro e ozônio instalados pela Fluxa')],
 'gerador-de-cloro-e-led': [
  ('gerador-de-cloro-e-ozonio-instalados-2.webp', 'Célula do gerador de cloro instalada na tubulação, com quadro de comando', 'Célula do gerador de cloro na tubulação')],
 'automacao-de-piscina': [
  ('painel-eletrico-casa-de-maquinas.webp', 'Montagem de quadro de comando em casa de máquinas de piscina', 'Quadro de comando da casa de máquinas'),
  ('gerador-de-cloro-e-ozonio-instalados-2.webp', 'Quadro de comando e gerador de cloro em casa de máquinas', 'Comando e tratamento no mesmo lugar')],
 'parceiros': [
  ('instalacao-bomba-de-calor-fluxa.webp', 'Equipe de instalação trabalhando na instalação de trocador de calor', '')],
}
DIAG = [
  ('diagnostico-trocador-de-calor-antigo.webp', 'Diagnóstico de trocador de calor antigo com a tampa da placa aberta', 'Diagnóstico na placa e nos contatores'),
  ('desinstalacao-trocador-de-calor-antigo.webp', 'Retirada de trocador de calor antigo para substituição', 'Quando não compensa consertar, a gente substitui')]
P['bomba-de-calor-nao-esquenta'] = DIAG
P['codigo-de-erro-bomba-de-calor'] = DIAG

RX_SEC = re.compile(r'\n*<section[^>]*data-fotos="1"[^>]*>.*?</section>\n*', re.S)

def _cor(tag, attr):
    """Fundo efetivo de uma seção: 'w', 'a' ou 'd' (escura)."""
    m = re.search(attr + r'="([wa])"', tag)
    if m: return m.group(1)
    if 'dark' in tag: return 'd'
    if 'var(--are)' in tag: return 'a'
    return 'w'

def bg_para(s, i, o=None):
    """Fundos (celular, computador) diferentes das seções vizinhas. No celular, páginas com
    main.reord são reordenadas por data-o: os vizinhos são os da ordem do celular."""
    tags = [(m.start(), s[m.start():s.find('>', m.start())]) for m in re.finditer(r'<section', s)]
    def viz(pos_key):
        ordem = sorted(tags + [(i - 0.5, None)], key=pos_key)
        k = [t for _, t in ordem].index(None)
        return (ordem[k-1][1] if k > 0 else ''), (ordem[k+1][1] if k + 1 < len(ordem) else '')
    def odo(t):
        m = re.search(r'data-o="(\d+)"', t[1]) if t[1] else None
        return int(m.group(1)) if m else (o if t[1] is None and o is not None else 0)
    reord = 'class="reord' in s and o is not None
    out = []
    for attr in ('data-bg', 'data-dbg'):
        key = (lambda t: (odo(t), t[0])) if (attr == 'data-bg' and reord) else (lambda t: t[0])
        ta, tp = viz(key)
        cor = lambda t: 'd' if (not t or 'hero' in t or 'cta' in t) and not re.search(attr + r'="([wa])"', t or '') else _cor(t, attr)
        a, p = cor(ta), cor(tp)
        livres = [c for c in ('a', 'w') if c != a and c != p] or [c for c in ('a', 'w') if c != a] or ['w']
        out.append(livres[0])
    return out

def inserir(s, secao_html, antes_de):
    s = RX_SEC.sub('\n\n', s)
    i = s.find(antes_de)
    assert i > 0, antes_de
    i = s.rfind('<section', 0, i + 1) if not antes_de.startswith('<section') else i
    # páginas com main.reord reordenam por data-o no celular: herda o da seção-alvo (senão vira order 0, logo após o topo)
    mo = re.match(r'<section[^>]*?data-o="(\d+)"', s[i:i+400])
    bg, dbg = bg_para(s, i, int(mo.group(1)) if mo else None)
    secao_html = secao_html.replace('data-bg="?"', f'data-bg="{bg}" data-dbg="{dbg}"')
    if mo: secao_html = secao_html.replace('<section ', f'<section data-o="{mo.group(1)}" ', 1)
    return s[:i] + secao_html + '\n\n' + s[i:]

def sec_servicos(fotos, raiz):
    return ('<section data-bg="?" class="sec fx-fotos-sec" id="servicos-feitos" data-sec="fotos_servico" data-fotos="1">\n'
            '  <div class="wrap">\n'
            '    <p class="eyebrow">Fotos de atendimento</p>\n'
            '    <h2>Serviços feitos pela Fluxa</h2>\n'
            f'    {grade(fotos, raiz)}\n'
            '  </div>\n</section>')

alteradas = []
for slug, fotos in P.items():
    p = f'{slug}/index.html'
    s = rd(p)
    alvo = ('id="atendimento"' if slug == 'trocador-de-calor'
            else 'id="duvidas"' if 'id="duvidas"' in s else '<section class="cta sec"')
    s2 = inserir(s, sec_servicos(fotos, '../'), alvo)
    if slug == 'trocador-de-calor':
        s2 = re.sub(r'(<meta property="og:image" content=")[^"]*(")',
                    r'\g<1>' + f'{BASE}/{DIR}/organizacao-eletrica-instalacao-bomba-de-calor.webp' + r'\g<2>', s2)
    wr(p, s2); alteradas.append(slug)

# home: "Quem atende"
MARCOS = 'marcos-fluxa-instalacao-e-manutencao.webp'
home_fotos = [
  ('painel-eletrico-casa-de-maquinas.webp', 'Montagem de quadro de comando em casa de máquinas de piscina', 'Quadro de comando da casa de máquinas'),
  ('bomba-de-calor-instalada-acabamento-hidraulica.webp', 'Trocador de calor para piscina instalado, com hidráulica preta e registros', 'Acabamento da hidráulica depois da instalação')]
sec_home = ('<section data-bg="?" class="sec fx-fotos-sec" id="quem-atende" data-sec="quem_atende" data-fotos="1">\n'
            '  <div class="wrap fx-quem">\n'
            f'    <figure class="fx-marcos">{img(MARCOS, "Marcos, da Fluxa, técnico de instalação e manutenção de equipamentos de piscina", "")}</figure>\n'
            '    <div class="fx-quem-txt">\n'
            '      <p class="eyebrow">Quem atende</p>\n'
            '      <h2>Quem vai até a sua casa é o Marcos.</h2>\n'
            '      <p class="lead">Instalação e manutenção de motobomba, filtro, trocador de calor, gerador de cloro e spa em Itapema e região.</p>\n'
            f'      {grade(home_fotos, "")}\n'
            '    </div>\n  </div>\n</section>')
s = rd('index.html')
s = inserir(s, sec_home, 'id="como-funciona"')   # logo depois dos cards de serviço
foto_m = f'{BASE}/{DIR}/{MARCOS}'
s = s.replace('"image": "https://www.fluxapiscinas.com.br/og-image.png"',
              f'"image": ["{foto_m}", "https://www.fluxapiscinas.com.br/og-image.png"]')
assert foto_m in s
wr('index.html', s); alteradas.append('')

# ── 2ª leva (07/12): fotos no topo e dentro das seções da home e de /trocador-de-calor/ ──
def put(s, key, html_, anchor):
    """Insere html_ marcado com <!--fx:key--> antes do 1º anchor; tira a versão anterior antes."""
    s = re.sub(r'<!--fx:' + key + r'-->.*?<!--/fx:' + key + r'-->', '', s, flags=re.S)
    i = s.find(anchor); assert i >= 0, (key, anchor)
    return s[:i] + f'<!--fx:{key}-->' + html_ + f'<!--/fx:{key}-->' + s[i:]

def img_hero(f, alt, raiz):
    w, h = TAM[f]
    return f'<img src="{raiz}{DIR}/{f}" alt="{e(alt)}" width="{w}" height="{h}" fetchpriority="high" decoding="async">'

def fig_cls(cls, f, alt, leg, raiz, extra=''):
    cap = f'<figcaption>{e(leg)}</figcaption>' if leg else ''
    return f'<figure class="{cls}">{extra}{img(f, alt, raiz)}{cap}</figure>'

s = rd('index.html')
s = put(s, 'hero', '<figure class="fx-hero-foto">' + img_hero('organizacao-eletrica-instalacao-bomba-de-calor-recorte.webp',
        'Técnico da Fluxa instalando trocador de calor na cobertura, com hidráulica e elétrica organizadas', '') + '</figure>\n    ',
        '<div class="hero-panel d-only">')
s = put(s, 'inst', fig_cls('fx-inst-foto', 'bomba-de-calor-nova-protegida-instalacao.webp',
        'Trocador de calor novo protegido durante a instalação', 'Equipamento protegido até o fim da obra', ''),
        '<div class="inst-call-ctas">')
wr('index.html', s)

T = 'trocador-de-calor/index.html'
s = rd(T)
if 'fx-hero-split' not in s:
    s = s.replace('<div class="wrap">\n    <p class="crumb">', '<div class="wrap fx-hero-split">\n    <p class="crumb">', 1)
assert 'fx-hero-split' in s
s = put(s, 'hero', '<figure class="fx-hero-foto">' + img_hero('organizacao-eletrica-instalacao-bomba-de-calor-recorte.webp',
        'Instalação de trocador de calor na cobertura, com hidráulica e elétrica organizadas', '../') + '</figure>\n    ',
        '<p class="hero-price">')
s = put(s, 'invA', '<div class="fx-split"><div>', '<p class="eyebrow">Inverter ou on/off</p>')
s = put(s, 'invB', '</div>' + fig_cls('fx-split-foto', 'eletrica-instalacao-bomba-de-calor.webp',
        'Ligação elétrica de trocador de calor na cobertura', 'Ligação elétrica do equipamento', '../') + '</div>\n    ',
        '<div class="cmp">')
AD = ('<div class="fx-ad">'
      + fig_cls('fx-ad-f', 'antes-instalacao-bomba-de-calor-cobertura.webp',
                'Antes: trocador de calor antigo na cobertura, com fiação exposta e tubulação sem acabamento',
                'Antes: fiação solta e tubulação sem acabamento.', '../', '<span class="fx-tag">Antes</span>')
      + fig_cls('fx-ad-f', 'depois-instalacao-bomba-de-calor-cobertura.webp',
                'Depois: trocador de calor novo instalado pela Fluxa, com hidráulica e registros e elétrica em eletroduto',
                'Depois: hidráulica com registros e elétrica protegida.', '../', '<span class="fx-tag fx-tag-d">Depois</span>')
      + '</div>\n    ')
s = put(s, 'ad', AD, '<div class="steps flowing">')
PASSOS = [('Confere antes', 'bomba-de-calor-nova-protegida-instalacao.webp', 'Trocador de calor novo protegido durante a instalação'),
          ('Hidráulica e elétrica', 'hidraulica-instalacao-bomba-de-calor.webp', 'Montagem da hidráulica de entrada e saída de um trocador de calor'),
          ('Programado e explicado', 'bomba-de-calor-instalada-acabamento-hidraulica.webp', 'Trocador de calor instalado com acabamento na hidráulica')]
for n, (tit, f, alt) in enumerate(PASSOS):
    s = re.sub(r'<!--fx:passo' + str(n) + r'-->.*?<!--/fx:passo' + str(n) + r'-->', '', s, flags=re.S)
    ini = s.index('id="instalacao"')
    j = s.index(f'<h3>{tit}</h3>', ini)
    k2 = s.rindex('<div class="step reveal">', ini, j) + len('<div class="step reveal">')
    s = (s[:k2] + f'<!--fx:passo{n}-->' + img(f, alt, '../').replace('<img ', '<img class="fx-step-img" ')
         + f'<!--/fx:passo{n}-->' + s[k2:])
DG = ('<div class="fx-diag">'
      + fig_cls('fx-diag-g', 'diagnostico-trocador-de-calor-antigo.webp',
                'Diagnóstico de trocador de calor antigo com a tampa da placa aberta', 'Diagnóstico na placa e nos contatores', '../')
      + fig_cls('fx-diag-p', 'desinstalacao-trocador-de-calor-antigo.webp',
                'Retirada de trocador de calor antigo para substituição', 'Quando não compensa consertar, a gente substitui.', '../')
      + '</div>\n    ')
s = put(s, 'diag', DG, '<p class="lead" style="color:rgba(255,255,255,.72);margin-top:26px">Na revisão')
wr(T, s)
for pg in ('index.html', T):   # nenhuma foto repetida na mesma página
    srcs = re.findall(r'src="[^"]*' + DIR + r'/([^"]+)"', rd(pg))
    assert len(srcs) == len(set(srcs)), (pg, srcs)

# CSS
CSS_MARK ='/* Fotos de serviço (07/12/2026) */'
CSS = CSS_MARK + '''
.fx-fotos{display:flex;flex-wrap:wrap;justify-content:flex-start;gap:18px;margin-top:32px}
.fx-foto{margin:0;width:200px;flex:0 0 200px}
.fx-foto img,.fx-marcos img{display:block;width:100%;height:auto;border-radius:14px;background:var(--are)}
.fx-foto img{aspect-ratio:9/16;object-fit:cover}
.fx-foto figcaption{font-size:14px;line-height:1.35;color:var(--mut);margin-top:10px}
.fx-quem{display:grid;grid-template-columns:minmax(0,340px) minmax(0,1fr);gap:48px;align-items:center}
.fx-marcos{margin:0}
.fx-quem .fx-fotos{justify-content:flex-start}
.fx-quem .fx-foto{width:180px;flex-basis:180px}
@media(max-width:700px){
  .fx-fotos{flex-wrap:nowrap;justify-content:flex-start;overflow-x:auto;scroll-snap-type:x mandatory;gap:12px;margin:24px -16px 0;padding:0 16px 8px;scroll-padding:0 16px;-webkit-overflow-scrolling:touch}
  .fx-foto{width:58vw;max-width:240px;flex:0 0 auto;scroll-snap-align:start}
  .fx-fotos.fx-n2{display:grid;grid-template-columns:1fr 1fr;overflow:visible;margin:24px 0 0;padding:0}
  .fx-fotos.fx-n2 .fx-foto,.fx-quem .fx-fotos.fx-n2 .fx-foto{width:auto;max-width:none}
  .fx-fotos.fx-n1{justify-content:flex-start;overflow:visible;margin:24px 0 0;padding:0}
  .fx-quem{grid-template-columns:1fr;gap:24px}
  .fx-marcos{max-width:240px;margin:0 auto}
}
/* 2ª leva: topo, antes e depois, passos, diagnóstico */
.fx-hero-foto{margin:0}
.fx-hero-foto img{display:block;width:100%;object-fit:cover;object-position:72% 50%;border-radius:16px}
.hero-water .fx-hero-foto img{height:300px}
.fx-hero-split .fx-hero-foto img{height:300px;margin-top:22px}
@media(min-width:1101px){
  .hero .wrap.hero-grid{row-gap:18px!important}
  .hero-water .hero-txt{grid-column:1;grid-row:1/span 2}
  .hero-water .fx-hero-foto{grid-column:2;grid-row:1;align-self:end}
  .hero-water .fx-hero-foto img{height:250px}
  .hero-water .hero-panel{grid-column:2;grid-row:2}
  .fx-hero-split{display:grid;grid-template-columns:minmax(0,1fr) 340px;column-gap:56px}
  .fx-hero-split>*{grid-column:1/-1}
  .fx-hero-split>h1,.fx-hero-split>.sub,.fx-hero-split>.hero-ctas,.fx-hero-split>.hero-price{grid-column:1}
  .fx-hero-split .fx-hero-foto{grid-column:2;grid-row:3/span 3;position:relative;min-height:240px}
  .fx-hero-split .fx-hero-foto img{position:absolute;inset:0;height:100%;margin:0}
}
@media(max-width:700px){
  .hero-water .hero-txt{display:contents}
  .hero-water .hero-txt>*{order:0}
  .hero-water .hero-txt>.hero-ctas~*{order:2}
  .hero-water .fx-hero-foto{order:1;margin-top:14px}
  .hero-water .fx-hero-foto img{height:240px}
  .fx-hero-split .fx-hero-foto img{height:200px;margin-top:16px}
}
.inst-call .fx-inst-foto{margin:0;flex:0 0 170px;width:170px}
.fx-inst-foto img{display:block;width:100%;height:210px;object-fit:cover;border-radius:12px}
.fx-inst-foto figcaption{font-size:13px;color:rgba(255,255,255,.75);margin-top:8px;line-height:1.35}
@media(max-width:800px){.inst-call .fx-inst-foto{width:100%;flex-basis:auto}.fx-inst-foto img{height:220px}}
.fx-split{display:grid;grid-template-columns:minmax(0,1fr) 260px;gap:40px;align-items:start}
.fx-split-foto{margin:0}
.fx-split-foto img{display:block;width:100%;height:320px;object-fit:cover;border-radius:14px}
.fx-split-foto figcaption,.fx-ad-f figcaption{font-size:14px;line-height:1.35;color:var(--mut);margin-top:10px}
@media(max-width:700px){.fx-split{grid-template-columns:1fr;gap:18px}.fx-split-foto img{height:220px}}
.fx-ad{display:grid;grid-template-columns:repeat(2,minmax(0,300px));gap:18px;margin-top:32px}
.fx-ad-f{margin:0;position:relative}
.fx-ad-f img{display:block;width:100%;aspect-ratio:3/4;height:auto;object-fit:cover;border-radius:14px}
.fx-tag{position:absolute;top:10px;left:10px;z-index:1;background:var(--mar);color:#fff;font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;padding:5px 10px;border-radius:999px}
.fx-tag-d{background:var(--lar)}
.online .fx-ad-f figcaption{color:var(--mar)}
@media(max-width:700px){.fx-ad{grid-template-columns:1fr 1fr;gap:10px;margin-top:20px}.fx-ad-f figcaption{font-size:13px}}
.fx-step-img{display:block;width:100%;height:220px;object-fit:cover;border-radius:12px;margin-bottom:14px}
@media(max-width:700px){.steps .step .fx-step-img{grid-column:1/-1;height:180px;margin:0 0 12px}}
.fx-diag{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:20px;align-items:start;margin-top:32px;max-width:720px}
.fx-diag figure{margin:0}
.fx-diag img{display:block;width:100%;object-fit:cover;border-radius:14px}
.fx-diag-g img{height:440px}.fx-diag-p img{height:280px}
.fx-diag figcaption{font-size:14px;line-height:1.35;color:rgba(255,255,255,.75);margin-top:10px}
@media(max-width:700px){.fx-diag{grid-template-columns:3fr 2fr;gap:10px}.fx-diag-g img{height:280px}.fx-diag-p img{height:190px}.fx-diag figcaption{font-size:13px}}
'''
css = rd('assets/fluxa.css')
k = css.find(CSS_MARK)
if k >= 0:
    css = css[:k].rstrip('\n') + '\n'
css = css.rstrip('\n') + '\n' + CSS
wr('assets/fluxa.css', css)

# ?v= do fluxa.css em todas as páginas
for raiz, _, arqs in os.walk(SITE):
    for a in arqs:
        if a.endswith('.html'):
            p = os.path.relpath(os.path.join(raiz, a), SITE)
            t = rd(p)
            t2 = re.sub(r'fluxa\.css\?v=\d+', f'fluxa.css?v={CSS_V}', t)
            if t2 != t: wr(p, t2)

# sitemap: lastmod das páginas alteradas
sm = rd('sitemap.xml')
for slug in alteradas:
    loc = f'{BASE}/{slug}/' if slug else f'{BASE}/'
    sm = re.sub(r'(<loc>' + re.escape(loc) + r'</loc>\s*<lastmod>)[^<]*', r'\g<1>' + HOJE, sm)
wr('sitemap.xml', sm)
print('páginas:', ', '.join('/' + (s + '/' if s else '') for s in alteradas))
