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
CSS_V = '1797552000'   # fluxa.css (07/12/2026, fotos de serviço)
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
 'trocador-de-calor': [
  ('instalacao-bomba-de-calor-fluxa.webp', 'Técnico da Fluxa instalando trocador de calor para piscina', 'Instalação de trocador de calor'),
  ('hidraulica-instalacao-bomba-de-calor.webp', 'Montagem da hidráulica de entrada e saída de um trocador de calor', 'Hidráulica com registros para manutenção'),
  ('eletrica-bomba-de-calor-terminais.webp', 'Ligação elétrica do trocador de calor com terminais nos bornes', 'Elétrica com terminais, sem fio solto'),
  ('pintura-hidraulica-bomba-de-calor-instalada.webp', 'Pintura da tubulação do trocador de calor para proteger do sol', 'Pintura da tubulação contra o sol'),
  ('bomba-de-calor-instalada-acabamento-hidraulica.webp', 'Trocador de calor instalado com acabamento na hidráulica', 'Acabamento final')],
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

def bg_para(s, i):
    """Fundos (celular, computador) diferentes da seção anterior (e da seguinte, se a anterior é escura)."""
    ant = s.rfind('<section', 0, i); tag_a = s[ant:s.find('>', ant)]
    tag_p = s[i:s.find('>', i)]
    out = []
    for attr in ('data-bg', 'data-dbg'):
        a, p = _cor(tag_a, attr), _cor(tag_p, attr)
        ref = p if a == 'd' else a
        out.append('a' if ref == 'w' else 'w')
    return out

def inserir(s, secao_html, antes_de):
    s = RX_SEC.sub('\n\n', s)
    i = s.find(antes_de)
    assert i > 0, antes_de
    i = s.rfind('<section', 0, i + 1) if not antes_de.startswith('<section') else i
    bg, dbg = bg_para(s, i)
    secao_html = secao_html.replace('data-bg="?"', f'data-bg="{bg}" data-dbg="{dbg}"')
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
    alvo = 'id="duvidas"' if 'id="duvidas"' in s else '<section class="cta sec"'
    s2 = inserir(s, sec_servicos(fotos, '../'), alvo)
    if slug == 'trocador-de-calor':
        s2 = re.sub(r'(<meta property="og:image" content=")[^"]*(")',
                    r'\g<1>' + f'{BASE}/{DIR}/organizacao-eletrica-instalacao-bomba-de-calor.webp' + r'\g<2>', s2)
    wr(p, s2); alteradas.append(slug)

# home: "Quem atende"
MARCOS = 'marcos-fluxa-instalacao-e-manutencao.webp'
home_fotos = [
  ('organizacao-eletrica-instalacao-bomba-de-calor.webp', 'Instalação de trocador de calor na cobertura, com hidráulica e elétrica organizadas', 'Instalação de trocador de calor, com hidráulica e elétrica organizadas'),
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
s = inserir(s, sec_home, 'id="duvidas"')
foto_m = f'{BASE}/{DIR}/{MARCOS}'
s = s.replace('"image": "https://www.fluxapiscinas.com.br/og-image.png"',
              f'"image": ["{foto_m}", "https://www.fluxapiscinas.com.br/og-image.png"]')
assert foto_m in s
wr('index.html', s); alteradas.append('')

# CSS
CSS_MARK = '/* Fotos de serviço (07/12/2026) */'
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
