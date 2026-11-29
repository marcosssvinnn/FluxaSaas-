"""Gera as 11 páginas de cidade a partir do modelo (bombinhas/index.html original)
e atualiza as listas de cidades no resto do site. Uso: python3 gerar.py <site_dir> <modelo.html>"""
import sys, re, json, html, os
from urllib.parse import quote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cidades import CIDADES, EXTRA, EXTRA2, VIZINHAS

SITE, MODELO = sys.argv[1], sys.argv[2]
BASE = 'https://www.fluxapiscinas.com.br'
WA = 'https://wa.me/5547999235475?text='
ORDEM = ['itapema','balneario-camboriu','camboriu','itajai','navegantes','porto-belo','bombinhas',
         'tijucas','governador-celso-ramos','penha','balneario-picarras']
POR = {c['slug']: c for c in CIDADES}
assert [c['slug'] for c in CIDADES] and set(ORDEM) == set(POR)
ICONES = ['i-caixa', 'i-escudo', 'i-agenda', 'i-pin']

def e(s): return html.escape(s, quote=True)
def sub1(pat, rep, s, flags=re.S):
    n = len(re.findall(pat, s, flags)); assert n == 1, (pat, n)
    return re.sub(pat, lambda m: rep, s, flags=flags)
def links(slugs, pre='../'):
    return ' · '.join(f'<a href="{pre}{x}/">{POR[x]["nome"]}</a>' for x in slugs)

def faq_de(c):
    n = c['nome']
    if c['incluso']:
        desl = ('O deslocamento até %s é cobrado?' % n,
                'Não à parte. Em %s, os valores de mão de obra já consideram a ida. O valor fechado sai pela foto, antes de agendar.' % n)
    else:
        desl = ('O deslocamento até %s é cobrado?' % n,
                'O deslocamento entra no orçamento e é informado antes, junto com o valor do serviço. Nada é cobrado sem você saber.')
    loc = c['faq_local']
    atende = loc[0] if loc[0][0].startswith('Vocês atendem') else (
        'Vocês atendem em %s?' % n,
        'Sim. %s está na área de atendimento completo da Fluxa: instalação, troca e manutenção de bomba de calor, motobomba, filtro, sauna, gerador de cloro, LED e painéis e comandos.' % n)
    proprias = [q for q in loc if q is not atende]
    bairros = ('Atendem em quais bairros de %s?' % n,
               'Em todos. Entre eles: %s e os outros bairros da cidade.' % ', '.join(c['bairros']))
    gerais = [
        ('Já tenho o equipamento. Vocês instalam em %s?' % n,
         'Sim. Manda a foto: a gente confere se serve pra sua piscina ou sauna e agenda a instalação.'),
        ('Quanto custa?',
         'Depende do equipamento e da casa de máquinas. A mão de obra começa em R$ 265 para instalar motobomba; a página Quanto custa mostra os outros valores. O valor fechado sai pela foto, antes de agendar.'),
        ('Como pedir orçamento em %s?' % n,
         'Pelo WhatsApp: manda a foto do equipamento, da plaqueta ou da casa de máquinas, com o bairro. A gente responde com o valor e a data.'),
    ]
    x2 = EXTRA2[c['slug']]
    atende = ('Vocês atendem em %s?' % n, x2['atende'])
    desl = (desl[0], x2['desl'])
    vis = [atende, desl] + proprias[:1]
    mais = proprias[1:]
    return vis, mais

def _sub(c):
    s = c['sub']
    for fim in ('Qualquer marca, mesmo que a instalação não tenha sido nossa.', 'Qualquer marca.'):
        if s.endswith(fim): return s[:-len(fim)] + EXTRA2[c['slug']]['sub_fim']
    raise SystemExit('sub sem final conhecido: ' + c['slug'])

def wa(msg): return WA + quote(msg, safe='')

def pagina(T, c):
    n, slug = c['nome'], c['slug']
    url = f'{BASE}/{slug}/'
    vis, mais = faq_de(c)
    # head
    T = sub1(r'<title>.*?</title>', f'<title>{e(c["title"])}</title>', T)
    T = sub1(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(c["desc"])}">', T)
    T = sub1(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', T)
    T = sub1(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{e(c["og_title"])}">', T)
    T = sub1(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{e(c["desc"])}">', T)
    T = sub1(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', T)
    T = sub1(r'(<meta property="og:image" content=")[^"]*(">)', None or f'<meta property="og:image" content="{BASE}/assets/og/cidade-{slug}.png">', T)
    ld = [
        {"@context": "https://schema.org", "@type": "Service",
         "name": f"Instalação e manutenção de equipamentos de piscina e sauna em {n}",
         "serviceType": "Instalação e manutenção de equipamentos de piscina",
         "provider": {"@id": f"{BASE}/#empresa"},
         "areaServed": {"@type": "City", "name": f"{n}, SC"}, "url": url},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in vis + mais]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Fluxa", "item": f"{BASE}/"},
            {"@type": "ListItem", "position": 2, "name": n, "item": url}]},
    ]
    T = sub1(r'<script type="application/ld\+json">.*?</script>',
             '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>', T)
    T = sub1(r'<body data-page="[^"]*">', f'<body data-page="{c["page"]}">', T)
    # links de WhatsApp com a cidade
    def fix_wa(m):
        msg = m.group(2).replace('Bombinhas', n)
        return f'href="{wa(msg)}" {m.group(1)} data-msg="{e(msg)}"'
    T, k = re.subn(r'href="https://wa\.me/[^"]*" (data-wa="[^"]*") data-msg="(Olá! Sou de Bombinhas[^"]*)"', fix_wa, T)
    assert k == 6, k
    # hero
    a, b = c['display']
    T = sub1(r'<p class="hero-display sm">.*?</p>', f'<p class="hero-display sm">{e(a)}<br><span>{e(b)}</span></p>', T)
    T = sub1(r'(<p class="pin-line m-only">.*?</svg>)<span>[^<]*</span>', None, T) if False else T
    T = re.sub(r'(<p class="pin-line m-only">(?:(?!</p>).)*?</svg>)<span>[^<]*</span>', lambda m: m.group(1) + f'<span>{e(c["pin"])}</span>', T, count=1, flags=re.S)
    T = sub1(r'(<h1>.*?</h1>\s*<p class="pin-line.*?</p>\s*)<p class="sub">.*?</p>', None, T) if False else T
    T = re.sub(r'(</h1>\s*<p class="pin-line m-only">.*?</p>\s*)<p class="sub">.*?</p>', lambda m: m.group(1) + f'<p class="sub">{e(_sub(c))}</p>', T, count=1, flags=re.S)
    # seção de serviços
    T = sub1(r'<h2>Casa de moradia ou de temporada\.</h2>', f'<h2>{e(c["h2"])}</h2>', T)
    T = sub1(r'(<p class="eyebrow">Em Bombinhas</p>\s*<h2>.*?</h2>\s*)<p class="lead">.*?</p>', None, T) if False else T
    T = re.sub(r'(<p class="eyebrow">Em Bombinhas</p>\s*<h2>.*?</h2>\s*)<p class="lead">.*?</p>', lambda m: m.group(1) + f'<p class="lead">{e(c["lead"])}</p>', T, count=1, flags=re.S)
    x2 = EXTRA2[slug]
    pars = c['local'][:3] + [x2['extra']] + c['local'][3:] + [x2['foto']]
    local = '<div class="local-txt">' + ''.join(f'<p>{e(p)}</p>' for p in pars) + '</div>'
    cards = (f'\n<section class="sec dark" id="na-pratica" data-sec="na_pratica">\n  <div class="wrap">\n    <p class="eyebrow">Na prática</p>\n    <h2>{e(c["cards_h2"])}</h2>\n    <div class="signs">\n' +
             '\n'.join(f'      <div class="sign"><span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#{ICONES[i]}"/></svg></span><h3>{e(h)}</h3><p>{e(p)}</p></div>'
                       for i, (h, p) in enumerate(c['cards'])) + '\n    </div>\n  </div>\n</section>\n')
    T = sub1(r'<div class="local-txt">.*?</div>', local, T)
    T = sub1(r'(</section>\s*)(<section data-bg="w" data-dbg="w" class="online sec" id="como-funciona")', None, T) if False else T
    T = re.sub(r'(<section data-bg="w" data-dbg="w" class="online sec" id="como-funciona")', lambda m: cards.lstrip('\n') + '\n' + m.group(1), T, count=1)
    x = EXTRA[slug]
    it = iter(x['svc'])
    T, k = re.subn(r'(<span class="sl-t"><b>[^<]*</b><small>)[^<]*(</small>)', lambda m: m.group(1) + e(next(it)) + m.group(2), T); assert k == 4
    it = iter(x['svc'])
    T, k = re.subn(r'(<a class="sign" href="\.\./[^"]*/" style="text-decoration:none"><span class="ic-c">.*?</span><h3>[^<]*</h3><p>)[^<]*(</p></a>)', lambda m: m.group(1) + e(next(it)) + m.group(2), T, flags=re.S); assert k == 4
    it = iter(x['passos'])
    T, k = re.subn(r'(<div class="n">0[123]</div><h3>[^<]*</h3><p>)[^<]*(</p>)', lambda m: m.group(1) + e(next(it)) + m.group(2), T); assert k == 3
    T = sub1(r'<div class="bairros">.*?</div>', '<div class="bairros">' + ''.join(f'<span>{e(x)}</span>' for x in c['bairros']) + '</div>', T)
    # FAQ
    outras = [x for x in ORDEM if x != slug]
    T = sub1(r'Outras cidades: .*?</p>', 'Cidades vizinhas: ' + links(VIZINHAS[slug]) + '</p>', T)
    det = lambda q, a: f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>'
    faq = ('<div class="faq">' + ''.join(det(q, a) for q, a in vis) +
           '<div class="faq-more" id="faq-more" hidden>' + ''.join(det(q, a) for q, a in mais) + '</div>' +
           f'<button type="button" class="faq-toggle" data-more="faq-more" aria-expanded="false">Ver mais {len(mais)} {"dúvida" if len(mais)==1 else "dúvidas"}</button></div>')
    T = sub1(r'<div class="faq">.*?</button></div>', faq, T)
    T = sub1(r'<h2 class="cta-h">.*?<span>', f'<h2 class="cta-h">{e(c["cta"])} <span>', T)
    T = foot(T, pre='../')
    # o resto (crumb, h1, pílula, eyebrows, passos) só troca o nome
    T = sub1(r'Bairros atendidos em Bombinhas', 'Bairros e praias atendidos em Bombinhas', T)
    T = T.replace('Bombinhas', n)
    T = T.replace(f'bombinhas/">{n}</a>', 'bombinhas/">Bombinhas</a>')  # o link continua sendo de Bombinhas
    return T

def foot(T, pre):
    return sub1(r'<p class="foot-cities"><span>Onde a Fluxa atende:</span> .*?</p>',
                f'<p class="foot-cities"><span>Onde a Fluxa atende:</span> {links(ORDEM, pre)} · <a href="{pre}brusque/">Brusque</a></p>', T)

modelo = open(MODELO, encoding='utf-8').read()
for c in CIDADES:
    d = os.path.join(SITE, c['slug']); os.makedirs(d, exist_ok=True)
    out = pagina(modelo, c)
    assert 'Bombinhas' not in out or c['slug'] == 'bombinhas' or ('bombinhas/' in out), c['slug']
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(out)
    print('ok', c['slug'])

# rodapé das demais páginas
city = set(ORDEM)
for root, _, fs in os.walk(SITE):
    for f in fs:
        if not f.endswith('.html'): continue
        p = os.path.join(root, f); rel = os.path.relpath(p, SITE)
        if rel.split(os.sep)[0] in city: continue
        s = open(p, encoding='utf-8').read()
        if 'class="foot-cities"' not in s: continue
        pre = '' if rel == 'index.html' else ('/' if '..' not in re.search(r'<p class="foot-cities">.*?</p>', s, re.S).group(0) else '../')
        s = foot(s, pre)  # a página /brusque/ vem do brusque.py (rodar depois)
        if rel == 'index.html':
            novas = ['tijucas', 'governador-celso-ramos', 'penha', 'balneario-picarras']
            s = sub1(r'<p class="cities-l">São José · Biguaçu · Tijucas · Gov\. Celso Ramos · Brusque · Penha · Piçarras</p>',
                     '<p class="cities-l">São José · Biguaçu · <a href="tijucas/">Tijucas</a> · <a href="governador-celso-ramos/">Gov. Celso Ramos</a> · Brusque · <a href="penha/">Penha</a> · <a href="balneario-picarras/">Piçarras</a></p>', s)
        open(p, 'w', encoding='utf-8').write(s)
        print('rodapé', rel, repr(pre))

# rodapé com nome/telefone/perfil do Google + LocalBusiness (Parte E, 28/11/2026)
import subprocess
subprocess.run([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nap.py'), SITE], check=True)
