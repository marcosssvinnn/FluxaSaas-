"""Página /brusque/ (região ampliada: dia de rota, só equipamento, deslocamento no orçamento)
+ link de Brusque em todos os blocos de cidades + sitemap + llms.txt.
Modelo = tijucas/index.html (já com revisão 4). Texto próprio de Brusque, não é cópia trocando o nome.
Idempotente. Rodar DEPOIS de revisao4-*.py e ANTES de orcamento-sem-custo.py.
Uso: python3 brusque.py <site_dir>   (29/11/2026)"""
import sys, os, re, json, html
from urllib.parse import quote
SITE = sys.argv[1]
BASE = 'https://www.fluxapiscinas.com.br'
URL = BASE + '/brusque/'
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def e(s): return html.escape(s, quote=True)
def sub1(s, pat, novo, onde='brusque'):
    m = list(re.finditer(pat, s, re.S)); assert len(m) == 1, (onde, pat[:70], len(m))
    return s[:m[0].start()] + (novo(m[0]) if callable(novo) else novo) + s[m[0].end():]
def ic(n): return f'<span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#{n}"/></svg></span>'

MSG = 'Olá! Sou de Brusque e vim pela página da Fluxa.'
TITLE = 'Brusque: bomba de calor, motobomba e filtro | Fluxa'
DESC = ('Brusque: instalação, troca e manutenção de bomba de calor, motobomba, filtro, gerador de cloro e sauna, '
        'em dia de rota com data marcada. Deslocamento no orçamento.')
BAIRROS = ['Centro', 'Azambuja', 'Santa Terezinha', 'Jardim Maluche', 'Águas Claras', 'Souza Cruz', 'São Luiz', 'Guarani']
LOCAL = [
 'No Centro, no Azambuja, no Santa Terezinha, no Jardim Maluche, no Águas Claras e nos outros bairros, a piscina costuma ficar em casa de moradia, usada pela família o ano todo. Longe do mar, o equipamento não sofre com maresia, mas trabalha mais horas por causa do uso fora da temporada.',
 'O inverno no Vale do Itajaí costuma ser mais frio do que no litoral, e por isso a bomba de calor é um dos pedidos mais comuns em Brusque. Antes de instalar, a gente confere se a motobomba e o filtro dão a vazão que ela pede e se o quadro elétrico comporta mais um circuito.',
 'O atendimento em Brusque é organizado por dia de rota. A gente junta os serviços da cidade numa data marcada com antecedência, e você fica sabendo o dia antes de confirmar.',
 'Como Brusque fica fora da faixa com ida inclusa, o deslocamento entra no orçamento e aparece separado do serviço. O orçamento é sem custo e é pedido pelo WhatsApp.',
 'Pra agilizar, ajuda mandar a foto da plaqueta do equipamento e da casa de máquinas. A foto serve pra gente identificar o modelo ou o equivalente certo e levar a peça e o material no dia de rota.',
 'Em Brusque, o atendimento é só de instalação, troca e manutenção de equipamento: bomba de calor (o trocador de calor), motobomba, filtro, gerador de cloro e sauna.',
]
SVC = [  # (href, img, alt, título, texto, ícone)
 ('trocador-de-calor', 'svc_trocador_700', 'Bomba de calor de piscina', 'Bomba de calor', 'Pra aquecer a piscina no inverno do Vale, a gente confere a vazão e o quadro antes de instalar.', 'i-calor'),
 ('bomba-e-filtro', 'svc_bomba_700', 'Motobomba e filtro de piscina', 'Motobomba e filtro', 'A gente troca a motobomba que parou e o filtro cansado, levando o equivalente certo no dia de rota.', 'i-motobomba'),
 ('sauna-e-spa', 'svc_sauna_700', 'Sauna', 'Sauna', 'A gente instala e faz a manutenção do gerador de vapor ou do aquecedor da sauna seca.', 'i-sauna'),
 ('gerador-de-cloro-e-led', 'svc_led_700', 'Gerador de cloro de piscina', 'Gerador de cloro', 'A gente instala a célula e o painel do gerador de cloro e programa a produção junto com a motobomba.', 'i-gota'),
]
PRATICA = [
 ('i-agenda', 'Data marcada por rota', 'Os serviços de Brusque entram num dia de rota combinado com antecedência. Você aprova o orçamento e já sabe a data.'),
 ('i-pin', 'Deslocamento no orçamento', 'Brusque fica fora da faixa com ida inclusa. O deslocamento vem separado no orçamento, antes de você confirmar.'),
 ('i-termo', 'Inverno mais frio', 'Longe do mar, a água esfria mais no inverno. Quem quer usar a piscina o ano todo costuma pensar em bomba de calor, e a gente ajuda a escolher a potência.'),
 ('i-chave', 'Só equipamento', 'Em Brusque, a Fluxa cuida de bomba de calor, motobomba, filtro, gerador de cloro e sauna: instala, troca e faz a manutenção.'),
]
PASSOS = [
 ('Você chama no WhatsApp', 'Pede o orçamento sem custo e, se puder, manda a foto da plaqueta pra gente identificar o modelo. Diz o bairro em Brusque.'),
 ('A gente passa o orçamento', 'O orçamento vem com o deslocamento separado e a data do dia de rota. Você aprova antes de marcar.'),
 ('A gente faz e te explica', 'No dia de rota, a gente instala ou faz a manutenção, testa tudo e manda o relatório com fotos.'),
]
FAQ_VIS = [
 ('Vocês atendem em Brusque?', 'Sim. Brusque está na região ampliada da Fluxa, com atendimento em dia de rota e data marcada. Em Brusque, a gente instala, troca e faz a manutenção de bomba de calor, motobomba, filtro, gerador de cloro e sauna.'),
 ('O deslocamento até Brusque é cobrado?', 'Sim, à parte. O deslocamento entra no orçamento, separado do serviço, e você fica sabendo antes de confirmar.'),
 ('Como funciona o dia de rota?', 'A gente reúne os atendimentos de Brusque numa data marcada com antecedência. Depois que você aprova o orçamento, a gente combina o dia pelo WhatsApp.'),
]
FAQ_MAIS = [
 ('Vocês fazem LED e painel de comando em Brusque?', 'Não. Em Brusque o atendimento é só de equipamento: bomba de calor, motobomba, filtro, gerador de cloro e sauna.'),
 ('Vocês instalam bomba de calor em Brusque?', 'Sim. Antes, a gente confere a vazão da motobomba, o filtro e o quadro elétrico, e passa o orçamento sem custo com o deslocamento. A foto da casa de máquinas ajuda a identificar o que já está instalado.'),
]

# ---------------- 1. página ----------------
T = rd('tijucas/index.html')
T = sub1(T, r'<title>.*?</title>', f'<title>{e(TITLE)}</title>')
T = sub1(T, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(DESC)}">')
T = sub1(T, r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{URL}">')
T = sub1(T, r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="index,follow">')
T = sub1(T, r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="Brusque: equipamentos de piscina · Fluxa">')
T = sub1(T, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{e(DESC)}">')
T = sub1(T, r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{URL}">')
T = sub1(T, r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{BASE}/assets/og/cidade-brusque.png">')
T = sub1(T, r'<body data-page="[^"]*">', '<body data-page="brusque">')
# WhatsApp: mesma mensagem de cidade, com Brusque
def fix_wa(m):
    msg = m.group(2).replace('Tijucas', 'Brusque')
    return f'href="https://wa.me/5547999235475?text={quote(msg, safe="")}" {m.group(1)} data-msg="{e(msg)}"'
T, k = re.subn(r'href="https://wa\.me/[^"]*" (data-wa="[^"]*") data-msg="(Olá! Sou de Tijucas[^"]*)"', fix_wa, T); assert k == 6, k
# topo
T = sub1(T, r'<p class="crumb"><a href="\.\./">Fluxa</a> / Tijucas</p>', '<p class="crumb"><a href="../">Fluxa</a> / Brusque</p>')
T = sub1(T, r'<p class="hero-display sm">.*?</p>', '<p class="hero-display sm">Dia de rota<br><span>em Brusque.</span></p>')
T = sub1(T, r'<h1>.*?</h1>', '<h1>Instalação e manutenção de <b>equipamentos de piscina e sauna</b> em Brusque, SC.</h1>')
T = sub1(T, r'(<p class="pin-line m-only">.*?</svg>)<span>[^<]*</span>', lambda m: m.group(1) + '<span>Dia de rota com data marcada · deslocamento no orçamento</span>')
T = sub1(T, r'(</h1>\s*<p class="pin-line m-only">.*?</p>\s*)<p class="sub">.*?</p>', lambda m: m.group(1) +
         '<p class="sub">Em Brusque, a gente instala, troca e faz a manutenção de bomba de calor (o trocador de calor), motobomba, filtro, gerador de cloro e sauna. O atendimento é em dia de rota, com data marcada.</p>')
# serviços
T = sub1(T, r'<p class="eyebrow">Em Tijucas</p>\s*<h2>.*?</h2>\s*<p class="lead">.*?</p>', lambda m:
         '<p class="eyebrow">Em Brusque</p>\n    <h2>Equipamento de piscina no Vale, em dia de rota.</h2>\n    '
         '<p class="lead">Brusque fica fora do litoral, no Vale do Itajaí, e entra na região ampliada da Fluxa. Aqui o foco é equipamento: instalar o que é novo, trocar o que parou e fazer a manutenção da bomba de calor, da motobomba, do filtro, do gerador de cloro e da sauna.</p>')
T = sub1(T, r'<div class="local-txt">.*?</div>', '<div class="local-txt">' + ''.join(f'<p>{e(p)}</p>' for p in LOCAL[:2]) +
         '<details><summary>Mais sobre Brusque</summary>' + ''.join(f'<p>{e(p)}</p>' for p in LOCAL[2:]) + '</details></div>')
seta = re.search(r'<a class="sl" href="/trocador-de-calor/">.*?</span>(<svg.*?</svg>)</a>', T, re.S).group(1)
T = sub1(T, r'<div class="svc-list m-only">.*?</div>\s*(?=<div class="signs">)', lambda m: '<div class="svc-list m-only">' + ''.join(
    f'<a class="sl" href="/{h}/"><img src="/assets/fotos/{img}.webp" alt="{e(alt)}" width="72" height="72" loading="lazy"><span class="sl-t"><b>{e(t)}</b><small>{e(p)}</small></span>{seta}</a>'
    for h, img, alt, t, p, _ in SVC) + '</div>\n    ')
sec = re.search(r'<section[^>]*id="servicos".*?</section>', T, re.S)
S = sec.group(0)
S = sub1(S, r'<div class="signs">.*?</div>\s*(?=<p class="eyebrow")', lambda m: '<div class="signs">\n' + ''.join(
    f'      <a class="sign" href="../{h}/" style="text-decoration:none">{ic(i)}<h3>{e(t)}</h3><p>{e(p)}</p></a>\n' for h, _, _, t, p, i in SVC) + '    </div>\n    ')
S = sub1(S, r'<p class="eyebrow" style="margin-top:44px">[^<]*</p>', '<p class="eyebrow" style="margin-top:44px">Bairros atendidos em Brusque</p>')
S = sub1(S, r'<div class="bairros">.*?</div>', '<div class="bairros">' + ' · '.join(e(b) for b in BAIRROS) + '</div>')
T = T[:sec.start()] + S + T[sec.end():]
# na prática
T = sub1(T, r'(<section class="sec dark" id="na-pratica".*?<h2>).*?(</h2>\s*<div class="signs">).*?(</div>\s*</div>\s*</section>)', lambda m:
         m.group(1) + 'O que muda no serviço em Brusque.' + m.group(2) + '\n' +
         ''.join(f'      <div class="sign">{ic(i)}<h3>{e(t)}</h3><p>{e(p)}</p></div>\n' for i, t, p in PRATICA) + '    ' + m.group(3))
# como funciona
it = iter(PASSOS)
def passo(m):
    t, p = next(it); return f'{m.group(1)}<h3>{e(t)}</h3><p>{e(p)}</p>'
T, k = re.subn(r'(<div class="n">0[123]</div>)<h3>[^<]*</h3><p>[^<]*</p>', passo, T); assert k == 3, k
# dúvidas
T = sub1(T, r'<p class="eyebrow">Dúvidas em Tijucas</p>', '<p class="eyebrow">Dúvidas em Brusque</p>')
T = sub1(T, r'Cidades vizinhas: .*?</p>', 'Cidades vizinhas: <a href="../itajai/">Itajaí</a> · <a href="../camboriu/">Camboriú</a> · <a href="../tijucas/">Tijucas</a></p>')
det = lambda q, a: f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>'
T = sub1(T, r'<div class="faq">.*?</button></div>', '<div class="faq">' + ''.join(det(q, a) for q, a in FAQ_VIS) +
         '<div class="faq-more" id="faq-more" hidden>' + ''.join(det(q, a) for q, a in FAQ_MAIS) + '</div>' +
         f'<button type="button" class="faq-toggle" data-more="faq-more" aria-expanded="false">Ver mais {len(FAQ_MAIS)} dúvidas</button></div>')
# contato final
T = sub1(T, r'<h2 class="cta-h">.*?</h2>', '<h2 class="cta-h">Piscina ou sauna em Brusque? <span>Chama no WhatsApp.</span></h2>')
T = sub1(T, r'(<h2 class="cta-h">.*?</h2>\s*)<p class="sub">.*?</p>', lambda m: m.group(1) +
         '<p class="sub">Conta o que precisa e diz o bairro. Se puder, manda a foto da plaqueta pra gente identificar o modelo.</p>')
# JSON-LD
ld_m = re.search(r'<script type="application/ld\+json">(.*?)</script>', T, re.S)
ld = json.loads(ld_m.group(1))
for o in ld:
    if o['@type'] == 'Service':
        o.update(name='Instalação, troca e manutenção de equipamentos de piscina e sauna em Brusque', url=URL,
                 areaServed={'@type': 'City', 'name': 'Brusque, SC'})
    elif o['@type'] == 'FAQPage':
        o['mainEntity'] = [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ_VIS + FAQ_MAIS]
    elif o['@type'] == 'BreadcrumbList':
        o['itemListElement'][1].update(name='Brusque', item=URL)
T = T[:ld_m.start(1)] + json.dumps(ld, ensure_ascii=False) + T[ld_m.end(1):]
# nada de Tijucas fora do bloco de cidades/rodapé
corpo = re.sub(r'<p class="foot-cities">.*?</p>|Cidades vizinhas: .*?</p>|"name": "Tijucas, SC"', '', T, flags=re.S)
assert 'Tijucas' not in corpo, re.findall(r'.{60}Tijucas.{60}', corpo)[:3]
os.makedirs(os.path.join(SITE, 'brusque'), exist_ok=True)
wr('brusque/index.html', T)

# ---------------- 2. Brusque vira link em todos os blocos de cidades ----------------
n_rod = n_ring = 0
for r, _, fs in os.walk(SITE):
    for f in fs:
        if not f.endswith('.html'): continue
        p = os.path.relpath(os.path.join(r, f), SITE); s = rd(p)
        def pre_de(bloco):
            m = re.search(r'href="([./]*)tijucas/"', bloco); return m.group(1) if m else '../'
        def rod(m):
            global n_rod; n_rod += 1
            return m.group(1) + f' · <a href="{pre_de(m.group(1))}brusque/">Brusque</a></p>'
        s2 = re.sub(r'(<p class="foot-cities">(?:(?!</p>).)*?) · Brusque</p>', rod, s, flags=re.S)
        def ring(m):
            global n_ring; n_ring += 1
            return m.group(1) + f' · <a href="{pre_de(m.group(1))}brusque/">Brusque</a></p>'
        s2 = re.sub(r'(<p class="cities-l">(?:(?!</p>).)*?) · Brusque</p>', ring, s2, flags=re.S)
        if s2 != s: wr(p, s2)
# vizinhas geográficas de Brusque
for c in ['itajai', 'camboriu', 'tijucas']:
    p = c + '/index.html'; s = rd(p)
    if 'brusque/">Brusque</a></p>' in re.search(r'Cidades vizinhas: .*?</p>', s).group(0): continue
    s = sub1(s, r'(Cidades vizinhas: .*?)</p>', lambda m: m.group(1) + ' · <a href="../brusque/">Brusque</a></p>', p); wr(p, s)

# ---------------- 3. sitemap e llms.txt ----------------
sm = rd('sitemap.xml')
if '/brusque/' not in sm:
    linha = '  <url><loc>https://www.fluxapiscinas.com.br/balneario-picarras/</loc>'
    i = sm.index(linha); j = sm.index('\n', i) + 1
    sm = sm[:j] + '  <url><loc>https://www.fluxapiscinas.com.br/brusque/</loc><lastmod>2026-11-29</lastmod><priority>0.6</priority></url>\n' + sm[j:]
    wr('sitemap.xml', sm)
import xml.dom.minidom; xml.dom.minidom.parse(os.path.join(SITE, 'sitemap.xml'))
L = rd('llms.txt')
VELHO = '[Bombinhas](https://www.fluxapiscinas.com.br/bombinhas/).'
NOVO = ('[Bombinhas](https://www.fluxapiscinas.com.br/bombinhas/), [Tijucas](https://www.fluxapiscinas.com.br/tijucas/), '
        '[Governador Celso Ramos](https://www.fluxapiscinas.com.br/governador-celso-ramos/), [Penha](https://www.fluxapiscinas.com.br/penha/), '
        '[Balneário Piçarras](https://www.fluxapiscinas.com.br/balneario-picarras/), [Brusque](https://www.fluxapiscinas.com.br/brusque/).')
if NOVO not in L:
    assert L.count(VELHO) == 1; L = L.replace(VELHO, NOVO); wr('llms.txt', L)
print('brusque ok · rodapés:', n_rod, '· blocos de cidades:', n_ring)
