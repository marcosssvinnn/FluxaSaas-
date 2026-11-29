"""Revisão 4 · parte 1 (design): foto do topo das páginas internas, pílulas das cidades,
texto longo das cidades recolhido, seções "texto + cartão de ação" e CSS das grades.
Idempotente. Rodar DEPOIS de gerar.py/nap.py/instalador.py. Uso: python3 revisao4-design.py <site_dir>  (29/11/2026)"""
import sys, os, re
from urllib.parse import quote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cidades import CIDADES
SITE = sys.argv[1]
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def ic(n): return f'<span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#{n}"/></svg></span>'
WA_CHAT = '<svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-chat"/></svg>'

# 1. foto do topo das páginas internas (as que não têm foto própria)
css = rd('assets/fluxa.css')
css = css.replace('.hero-bg{position:absolute;inset:0;background:url(stock_villa_noite.webp) center/cover;opacity:.32}',
                  '.hero-bg{position:absolute;inset:0;background:url(agua_hero.webp) center/cover;opacity:.32}')
assert 'stock_villa_noite' not in css

# 5. CSS
MARCA = '/* Ajustes Revisão 4 */'
BLOCO = MARCA + r'''
@media (min-width:701px){
 /* F1 grades do tamanho certo */
 .signs:has(>:nth-child(3):last-child),.steps:has(>:nth-child(3):last-child){grid-template-columns:repeat(3,minmax(0,1fr))!important}
 .signs:has(>:nth-child(5):last-child),.steps.steps-5{grid-template-columns:repeat(6,minmax(0,1fr))!important}
 .signs:has(>:nth-child(5):last-child)>*,.steps.steps-5>*{grid-column:span 2}
 .signs:has(>:nth-child(5):last-child)>:nth-child(4),.signs:has(>:nth-child(5):last-child)>:nth-child(5),.steps.steps-5>:nth-child(4),.steps.steps-5>:nth-child(5){grid-column:span 3}
 /* F3 cards legíveis */
 .steps.steps-5 .step{background:#fff!important;border:1px solid #E3DCCD!important}
 .steps.steps-5 .step h3{color:#0A2740!important;opacity:1!important}
 .steps.steps-5 .step p{color:#2E3135!important;opacity:1!important}
 /* F2 seção dividida: texto + cartão de ação */
 .sec-split .wrap{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(340px,.85fr);gap:64px;align-items:center}
 .sec-split .wrap>.txt>.lead{max-width:none}
 .act-card{background:#fff;border:1px solid #E3DCCD;border-radius:22px;padding:28px;box-shadow:0 24px 48px -30px rgba(10,39,64,.35);display:flex;flex-direction:column;gap:16px}
 .sec[style*="--are"] .act-card{border-color:#fff}
 .act-card .k{font-size:11.5px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:#0A2740;opacity:.7}
 .act-card .price{display:flex;align-items:baseline;gap:8px;color:#0A2740}
 .act-card .price small{font-size:13px;font-weight:600;color:#2E3135}
 .act-card .price b{font-size:40px;font-weight:800;letter-spacing:-.02em;line-height:1}
 .act-card ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
 .act-card li{display:flex;gap:12px;align-items:center;padding:12px 0;border-top:1px solid #EAE3D6;font-size:15px;color:#111;font-weight:600}
 .act-card li:last-child{border-bottom:1px solid #EAE3D6}
 .act-card li .ic-c{width:38px;height:38px;flex:none;margin:0}
 .act-card .btn{width:100%;justify-content:center}
 .act-card .links{display:flex;flex-direction:column;gap:6px;font-size:14px}
 .act-card .links a{color:#0A2740;font-weight:700;text-decoration:underline;text-decoration-color:#FF6A00;text-underline-offset:3px}
 /* F5 texto das cidades */
 .local-txt details{margin-top:6px}
 .local-txt summary{font-weight:700;color:#0A2740;cursor:pointer;text-decoration:underline;text-decoration-color:#FF6A00;text-underline-offset:3px;list-style:none}
 .local-txt summary::-webkit-details-marker{display:none}
 /* F6 topo das páginas internas: subtítulo perto dos botões; bairros em texto corrido */
 .hero:not(.hero-water) .sub+.hero-ctas{margin-top:28px}
 .bairros{display:block;font-size:15px;line-height:1.7;font-weight:600;color:var(--mar)}
}

/* F1b telas médias: 4 cards em 2x2 e 5 cards em 3+2 (sem card sozinho) */
@media (min-width:701px) and (max-width:1180px){
 .signs:has(>:nth-child(4):last-child),.os-grid:has(>:nth-child(4):last-child){grid-template-columns:repeat(2,minmax(0,1fr))!important}
 .os-grid:has(>:nth-child(5):last-child){grid-template-columns:repeat(6,minmax(0,1fr))!important}
 .os-grid:has(>:nth-child(5):last-child)>*{grid-column:span 2}
 .os-grid:has(>:nth-child(5):last-child)>:nth-child(4),.os-grid:has(>:nth-child(5):last-child)>:nth-child(5){grid-column:span 3}
}
@media (max-width:700px){
 .os-grid>:nth-child(odd):last-child{grid-column:1/-1}
}

/* Celular: o cartão de ação vira bloco embaixo do texto */
@media (max-width:700px){
 .sec-split .act-card{margin-top:20px;background:#fff;border:1px solid #E3DCCD;border-radius:18px;padding:20px;display:flex;flex-direction:column;gap:14px}
 .act-card .k{font-size:11px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:#0A2740}
 .act-card .price b{font-size:32px;font-weight:800;color:#0A2740}
 .act-card ul{list-style:none;margin:0;padding:0}
 .act-card li{display:flex;gap:12px;align-items:center;padding:10px 0;border-top:1px solid #EAE3D6;font-size:14.5px;font-weight:600}
 .act-card li .ic-c{width:36px;height:36px;flex:none;margin:0}
 .act-card .btn{width:100%;justify-content:center}
 .act-card .links{display:flex;flex-direction:column;gap:6px;font-size:14px}
}
'''
if MARCA in css: css = css[:css.index(MARCA)].rstrip('\n') + '\n'
css = css.rstrip('\n') + '\n\n' + BLOCO
wr('assets/fluxa.css', css)

# 2 e 3. páginas de cidade: sem .hero-pills, bairros em texto corrido, texto longo recolhido
for c in CIDADES:
    p = c['slug'] + '/index.html'; s = rd(p)
    s = re.sub(r'\s*<div class="hero-pills">.*?</div>', '', s, count=1, flags=re.S)
    def bairros(m):
        nomes = re.findall(r'<span>([^<]*)</span>', m.group(1))
        return '<div class="bairros">' + (' · '.join(nomes) if nomes else m.group(1)) + '</div>'
    s, k = re.subn(r'<div class="bairros">(.*?)</div>', bairros, s, flags=re.S); assert k == 1, p
    m = re.search(r'<div class="local-txt">(.*?)</div>', s, re.S); assert m, p
    if '<details>' not in m.group(1):
        ps = re.findall(r'<p>.*?</p>', m.group(1), re.S)
        novo = ''.join(ps[:2]) + (f'<details><summary>Mais sobre {c["nome"]}</summary>' + ''.join(ps[2:]) + '</details>' if len(ps) > 2 else '')
        s = s[:m.start(1)] + novo + s[m.end(1):]
    wr(p, s)

# 4. seções só de texto viram texto + cartão de ação
def split(s, sid, card, onde):
    m = re.search(r'(<section[^>]*id="%s"[^>]*>)\s*<div class="wrap">(.*?)</div>\s*</section>' % sid, s, re.S); assert m, onde
    if 'act-card' in m.group(2): return s
    tag = m.group(1)
    tag = re.sub(r'class="sec"', 'class="sec sec-split"', tag); assert 'sec-split' in tag, onde
    corpo = m.group(2)
    eb = re.search(r'<p class="eyebrow">.*?</p>', corpo, re.S).group(0)
    h2 = re.search(r'<h2>.*?</h2>', corpo, re.S).group(0)
    lead = re.search(r'<p class="lead">.*?</p>', corpo, re.S).group(0)
    novo = f'{tag}\n  <div class="wrap">\n    <div class="txt">\n      {eb}\n      {h2}\n      {lead}\n    </div>\n    {card(corpo)}\n  </div>\n</section>'
    return s[:m.start()] + novo + s[m.end():]

def card_instalador(corpo):
    btn = re.search(r'<a class="btn btn-lar".*?</a>', corpo, re.S).group(0)
    btn = re.sub(r'(</svg>)[^<]*(</a>)$', r'\1Mandar link e fotos\2', btn)
    return ('<aside class="act-card">\n      <span class="k">O que mandar</span>\n      <ul>\n'
            f'        <li>{ic("i-chat")}Link do equipamento</li>\n'
            f'        <li>{ic("i-camera")}Foto da casa de máquinas</li>\n'
            f'        <li>{ic("i-raio")}Foto do quadro elétrico</li>\n      </ul>\n      {btn}\n    </aside>')
p = 'instalador-de-equipamentos-de-piscina/index.html'
wr(p, split(rd(p), 'antes', card_instalador, p))

PROB = {  # página: (rótulo, preço, [(ícone, item)])
    'bomba-de-calor-nao-esquenta': ('Manutenção de bomba de calor', '495', [('i-calor', 'Vazão, evaporador, sensores e gás')]),
    'bomba-de-calor-liga-e-desliga': ('Manutenção de bomba de calor', '495', [('i-power', 'Vazão, sensor, programação e elétrica')]),
    'codigo-de-erro-bomba-de-calor': ('Diagnóstico de bomba de calor', '495', [('i-painel', 'Código, vazão, sensores e gás')]),
    'motor-de-piscina-queimou': ('Instalação de motobomba', '265', [('i-motobomba', 'Vazão, tensão e conexões conferidas'), ('i-caixa', 'Material de instalação incluso')]),
    'troca-de-areia-do-filtro': ('Troca do filtro', '435', [('i-filtro', 'Tanque, válvula e motobomba conferidos'), ('i-caixa', 'Material de instalação incluso')]),
}
for slug, (k, preco, itens) in PROB.items():
    p = slug + '/index.html'; s = rd(p)
    hero = re.search(r'<div class="hero-ctas">\s*<a class="btn btn-lar" href="([^"]*)" data-wa="hero" data-msg="([^"]*)"', s)
    href, msg = hero.group(1), hero.group(2)
    def card(corpo, k=k, preco=preco, itens=itens, href=href, msg=msg):
        vt = re.search(r'<p class="lead" style="font-size:15px">Veja também: (.*?)</p>', corpo, re.S).group(1)
        links = ''.join(re.findall(r'<a [^>]*>.*?</a>', vt))
        lis = [f'<li>{ic(i)}{t}</li>' for i, t in itens] + [f'<li>{ic("i-relatorio")}Relatório com fotos</li>', f'<li>{ic("i-escudo")}90 dias de garantia na mão de obra</li>']
        return (f'<aside class="act-card">\n      <span class="k">{k}</span>\n'
                f'      <div class="price"><small>a partir de</small><b>R$ {preco}</b></div>\n      <ul>\n'
                + ''.join(f'        {l}\n' for l in lis) +
                f'      </ul>\n      <a class="btn btn-lar" href="{href}" data-wa="cartao_servico" data-msg="{msg}">{WA_CHAT}Mandar foto no WhatsApp</a>\n'
                f'      <div class="links">{links}</div>\n    </aside>')
    wr(p, split(s, 'o-que-a-gente-faz', card, p))
print('ok')
