"""Tira do site as cidades que a Fluxa deixou de atender (São José, Biguaçu,
Blumenau, Gaspar, Joinville; Brusque continua) — decisão do Marcos em 28/11/2026. Uso: python3 tirar-cidades.py <site_dir>"""
import sys, os, re, json

SITE = sys.argv[1]
FORA = ['São José', 'Biguaçu', 'Blumenau', 'Gaspar', 'Joinville']  # Brusque continua (Marcos, 28/11)
SERVICOS = ['bomba-e-filtro', 'gerador-de-cloro-e-led', 'trocador-de-calor', 'sauna-e-spa']

def rep(s, a, b, n=None, onde=''):
    c = s.count(a)
    assert c and (n is None or c == n), (onde, a[:70], c)
    return s.replace(a, b)

def r2(pre):
    return ('<p class="cities-l">' + ' · '.join(f'<a href="{pre}{u}/">{t}</a>' for u, t in
            [('tijucas', 'Tijucas'), ('governador-celso-ramos', 'Gov. Celso Ramos'), ('penha', 'Penha'), ('balneario-picarras', 'Piçarras')]) + ' · Brusque</p>')

NOTA_OLD = 'Fora do litoral norte, o deslocamento entra no orçamento e a data é combinada com antecedência.'
NOTA_NEW = 'Em Itajaí, Navegantes e nas cidades do segundo grupo, o deslocamento entra no orçamento e a data é combinada com antecedência.'
RINGS_LINHA = '<p class="cities-l">São José · Biguaçu · Tijucas · Gov. Celso Ramos · Brusque · Penha · Piçarras</p>'

def limpar_ld_area(s):
    def fix(m):
        d = json.loads(m.group(1))
        def walk(x):
            if isinstance(x, dict):
                if isinstance(x.get('areaServed'), list):
                    x['areaServed'] = [c for c in x['areaServed'] if not any(c.get('name', '').startswith(f + ',') for f in FORA)]
                for v in x.values(): walk(v)
            elif isinstance(x, list):
                for v in x: walk(v)
        walk(d)
        return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + '</script>'
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, s, flags=re.S)

def tirar_r3(s):
    return re.sub(r'\s*<div class="ring r3">(?:(?!<div).)*?</div>', '', s, flags=re.S)

def mapa(s):
    """Home: cidades que saíram viram território neutro (m0), sem marcador nem legenda 'por dia de rota'."""
    def polys(d):
        out = []
        for sub in [x for x in re.split(r'(?=M)', d) if x.strip()]:
            nums = list(map(float, re.findall(r'-?\d+(?:\.\d+)?', sub)))
            out.append((sub, list(zip(nums[0::2], nums[1::2]))))
        return out
    def inside(pt, poly):
        x, y = pt; c = False
        for i in range(len(poly)):
            x1, y1 = poly[i]; x2, y2 = poly[i - 1]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
        return c
    mk = {n: (float(cx), float(cy)) for cx, cy, n in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="[\d.]+"/><text[^>]*>([^<]+)</text>', s)}
    d = {c: dd for c, dd in re.findall(r'<path class="mun (\w+)" d="([^"]+)"', s)}
    if 'm3' not in d: return s  # já feito
    fica, sai = [], [d['m3']]
    for sub, pts in polys(d['m2']):
        dono = [n for n, pt in mk.items() if inside(pt, pts)]
        if not dono:  # pedaço sem marcador: dono = marcador mais próximo do centro
            cx = sum(x for x, _ in pts) / len(pts); cy = sum(y for _, y in pts) / len(pts)
            dono = [min(mk, key=lambda n: (mk[n][0] - cx) ** 2 + (mk[n][1] - cy) ** 2)]
        (sai if dono[0] in FORA else fica).append(sub)
    s = s.replace(f'<path class="mun m0" d="{d["m0"]}"/>', f'<path class="mun m0" d="{d["m0"]}{"".join(sai)}"/>')
    s = s.replace(f'<path class="mun m3" d="{d["m3"]}"/>', '')
    s = s.replace(f'<path class="mun m2" d="{d["m2"]}"/>', f'<path class="mun m2" d="{"".join(fica)}"/>')
    s = re.sub(r'<g class="mp m3">.*?</g>', '', s)
    for n in ['Biguaçu', 'São José']:
        s, k = re.subn(r'<g class="mp m2"><circle [^>]*/><text[^>]*>' + n + r'</text></g>', '', s); assert k == 1, n
    s = rep(s, '<rect class="d3" x="372" y="-5" width="14" height="14" rx="3"/><text x="394" y="7">Por dia de rota</text>', '', 1, 'legenda')
    s = rep(s, '<rect x="-10" y="-20" width="536" height="42" rx="12"/>', '<rect x="-10" y="-20" width="352" height="42" rx="12"/>', 1, 'legenda')
    return s

for pg in ['index.html'] + [f'{x}/index.html' for x in SERVICOS]:
    p = os.path.join(SITE, pg); s = open(p, encoding='utf-8').read(); s0 = s
    if not any(f in s for f in FORA): continue
    s = limpar_ld_area(s)
    s = tirar_r3(s)
    s = rep(s, NOTA_OLD, NOTA_NEW, onde=pg)
    if pg == 'index.html':
        s = rep(s, '<h2>Do litoral norte a Blumenau e Joinville.</h2>', '<h2>De Piçarras a Governador Celso Ramos.</h2>', 1, pg)
        s = rep(s, 'São José · Biguaçu · <a href="tijucas/">Tijucas</a> · <a href="governador-celso-ramos/">Gov. Celso Ramos</a> · Brusque · <a href="penha/">Penha</a> · <a href="balneario-picarras/">Piçarras</a>',
                '<a href="tijucas/">Tijucas</a> · <a href="governador-celso-ramos/">Gov. Celso Ramos</a> · <a href="penha/">Penha</a> · <a href="balneario-picarras/">Piçarras</a> · Brusque', 1, pg)
        s = rep(s, 'Instalação e troca de equipamento também em São José, Tijucas, Brusque e região. Bomba de calor, sauna e motobomba até Blumenau e Joinville, por dia de rota.',
                'Instalação, troca e manutenção de equipamento também em Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque, por dia de rota.', 2, pg)
        s = mapa(s)
    else:
        s = rep(s, 'Atende de Itapema a Blumenau e Joinville.', 'Atende de Balneário Piçarras a Governador Celso Ramos.', 1, pg)
        s = rep(s, RINGS_LINHA, r2('../'), 1, pg)
        h = {'bomba-e-filtro': ('Bomba e filtro do litoral norte a Blumenau e Joinville.', 'Bomba e filtro de Piçarras a Governador Celso Ramos.'),
             'gerador-de-cloro-e-led': ('Gerador de cloro, LED e comandos do litoral norte a São José.', 'Gerador de cloro, LED e comandos de Piçarras a Governador Celso Ramos.'),
             'trocador-de-calor': ('Instalação e manutenção de bomba de calor do litoral norte a Blumenau e Joinville.', 'Instalação e manutenção de bomba de calor de Piçarras a Governador Celso Ramos.'),
             'sauna-e-spa': ('Sauna e spa do litoral norte a Blumenau e Joinville.', 'Sauna e spa de Piçarras a Governador Celso Ramos.')}[pg.split('/')[0]]
        s = rep(s, f'<h2>{h[0]}</h2>', f'<h2>{h[1]}</h2>', 1, pg)
        if pg.startswith('gerador'):
            s = rep(s, 'Instalação e troca de equipamento também em São José, Tijucas, Brusque e região.',
                    'Instalação e troca de equipamento também em Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque.', 2, pg)
        if pg.startswith('sauna'):
            s = rep(s, 'Também São José, Tijucas, Brusque e região, e Blumenau e Joinville por dia de rota.',
                    'Também em Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque, por dia de rota.', 2, pg)
        if pg.startswith('trocador'):
            s = rep(s, 'Bombinhas e região, e também em Blumenau e Joinville por dia de rota.',
                    'Bombinhas e região, de Balneário Piçarras a Governador Celso Ramos e Brusque.', 2, pg)
            s = rep(s, '<details><summary>Atendem Blumenau e Joinville?</summary><p>Sim, para instalação e manutenção de bomba de calor, combinando o dia de rota com antecedência.</p></details>', '', 1, pg)
            s = rep(s, ', {"@type": "Question", "name": "Atendem Blumenau e Joinville?", "acceptedAnswer": {"@type": "Answer", "text": "Sim, para instalação e manutenção de bomba de calor, combinando o dia de rota com antecedência."}}', '', 1, pg)
            s = rep(s, 'Ver mais 4 dúvidas', 'Ver mais 3 dúvidas', 1, pg)
    sobra = [f for f in FORA if f in re.sub(r'<script.*?</script>', '', s, flags=re.S) or f in s]
    assert not sobra, (pg, sobra)
    open(p, 'w', encoding='utf-8').write(s); print('ok', pg)

p = os.path.join(SITE, 'llms.txt'); s = open(p, encoding='utf-8').read()
if 'Blumenau' in s:
    s = rep(s, '- Instalação e troca de equipamentos: São José, Biguaçu, Tijucas, Governador Celso Ramos, Brusque, Penha, Balneário Piçarras.\n- Trocador de calor, motobomba, gerador de cloro e sauna, por dia de rota: Blumenau, Gaspar, Joinville.',
            '- Instalação, troca e manutenção de equipamentos, por dia de rota: Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras, Brusque.', 1, 'llms')
    open(p, 'w', encoding='utf-8').write(s); print('ok llms.txt')
