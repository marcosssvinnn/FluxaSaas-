"""Nome/telefone/base + link do Perfil de Empresa no Google no rodapé de todas as
páginas, e o bloco LocalBusiness (JSON-LD) na home e nas páginas de cidade.
Idempotente: pode rodar de novo sem duplicar. Uso: python3 nap.py <site_dir>"""
import sys, os, re, json

SITE = sys.argv[1]
PERFIL = 'https://share.google/MQyUL50inHg0gmlef'
INSTA = 'https://www.instagram.com/fluxa.piscinas/'
BASE = 'https://www.fluxapiscinas.com.br/'
CIDADES = [('itapema', 'Itapema'), ('balneario-camboriu', 'Balneário Camboriú'), ('camboriu', 'Camboriú'),
           ('itajai', 'Itajaí'), ('navegantes', 'Navegantes'), ('porto-belo', 'Porto Belo'),
           ('bombinhas', 'Bombinhas'), ('tijucas', 'Tijucas'), ('governador-celso-ramos', 'Governador Celso Ramos'),
           ('penha', 'Penha'), ('balneario-picarras', 'Balneário Piçarras')]

NAP = ('<div class="foot-nap"><b>Fluxa Soluções para Piscinas</b>'
       '<a href="tel:+5547999235475" data-ev="phone_click">(47) 99923-5475</a>'
       '<span>Base em Itapema - SC · atendimento no local</span>'
       f'<a class="foot-gmb" href="{PERFIL}" target="_blank" rel="noopener" data-ev="avaliar_google_click">Avalie a Fluxa no Google</a></div>')

CSS = ('\n/* rodapé: nome, telefone, base e link do Perfil de Empresa no Google */\n'
       '.foot-nap{display:flex;flex-direction:column;gap:4px;margin:16px 0 0;font-size:14px;line-height:1.5;color:rgba(255,255,255,.75)}\n'
       '.foot-nap b{color:#fff;font-weight:800}\n'
       '.foot-nap a{color:rgba(255,255,255,.85);text-decoration:none;overflow-wrap:anywhere}\n'
       '.foot-nap a:hover{color:var(--lar)}\n'
       '.foot-nap .foot-gmb{color:var(--lar);font-weight:700;margin-top:2px}\n')

EMPRESA = {
    "@context": "https://schema.org",
    "@type": "HomeAndConstructionBusiness",
    "@id": BASE + "#empresa",
    "name": "Fluxa Soluções para Piscinas",
    "url": BASE,
    "telephone": "+55-47-99923-5475",
    "hasMap": PERFIL,
    "sameAs": [PERFIL, INSTA],
    "address": {"@type": "PostalAddress", "addressLocality": "Itapema", "addressRegion": "SC", "addressCountry": "BR"},
    "areaServed": [{"@type": "City", "name": f"{n}, SC"} for _, n in CIDADES] + [{"@type": "City", "name": "Brusque, SC"}],  # Brusque sem página própria
}

def ld_blocos(s):
    return list(re.finditer(r'<script type="application/ld\+json">(.*?)</script>', s, re.S))

def ajustar_ld(s, home):
    ms = ld_blocos(s); assert ms, 'sem JSON-LD'
    feito = False
    for m in ms:
        d = json.loads(m.group(1)); lista = d if isinstance(d, list) else [d]
        for i, x in enumerate(lista):
            if x.get('@id') == EMPRESA['@id']:
                x.update({k: v for k, v in EMPRESA.items() if k != '@context'})
                for k in ('aggregateRating', 'review'): x.pop(k, None)
                feito = True
        if not feito and m is ms[0] and not home:
            lista.append(dict(EMPRESA)); feito = True
        novo = json.dumps(lista if isinstance(d, list) else lista[0], ensure_ascii=False)
        s = s[:m.start(1)] + novo + s[m.end(1):]
        ms = ld_blocos(s)  # posições mudaram
        if feito: break
    if not feito:  # home sem bloco da empresa: cria um novo
        s = s.replace('</head>', '<script type="application/ld+json">' + json.dumps(EMPRESA, ensure_ascii=False) + '</script>\n</head>', 1)
    return s

# CSS (uma vez)
css = os.path.join(SITE, 'assets', 'fluxa.css')
c = open(css, encoding='utf-8').read()
if '.foot-nap' not in c:
    open(css, 'w', encoding='utf-8').write(c + CSS)

alteradas = []
for root, _, fs in os.walk(SITE):
    if '.netlify' in root: continue
    for f in fs:
        if not f.endswith('.html'): continue
        p = os.path.join(root, f); rel = os.path.relpath(p, SITE)
        s = open(p, encoding='utf-8').read(); s0 = s
        if '<footer>' in s and 'class="foot-nap"' not in s:
            # depois do texto descritivo da 1ª coluna (ou do logo, se não tiver texto)
            m = re.search(r'(<div class="foot">\s*<div>.*?)(</div>\s*<div><p class="fh">)', s, re.S)
            assert m, rel
            s = s[:m.end(1)] + NAP + s[m.end(1):]
        pasta = rel.split(os.sep)[0]
        if rel == 'index.html':
            s = ajustar_ld(s, home=True)
        elif pasta in dict(CIDADES) and rel.endswith('index.html'):
            s = ajustar_ld(s, home=False)
        if s != s0:
            open(p, 'w', encoding='utf-8').write(s); alteradas.append(rel)
print(len(alteradas), 'páginas alteradas')
