"""Capacidade a 15 °C (cap15) da calculadora de bomba de calor — 05/12/2026. Idempotente.
Roda DEPOIS de catalogo.py e catalogo-fotos.py; mexe só em cap15/cap15Fonte e inclui modelos novos.
Nunca apaga link nem foto que já estejam no catálogo.
- Komeco G1 à venda (025/045/060/075/100/120 e 17QC): cap15 real do fabricante (simulador e datasheet Komeco) → "fabricante".
- Fromtherm, Nautilus e Sodramar: cap15 estimado = 75% do nominal até 80.000 BTU/h, 70% acima;
  arredondado na centena → cap15Fonte "estimado".
- Komeco KOBC-L: fica como veio da planilha (sem link, não aparece).
Partiu do catálogo da dev depois do commit 8aab092 (soComLink, Komeco G1 com link, Titanium 02/03/4, TIV 25/45/65).
Uso: python3 -I catalogo-dez.py <site_dir>"""
import sys, os, json
ARQ = os.path.join(sys.argv[1], 'assets', 'catalogo-bombas.json')
cat = json.load(open(ARQ, encoding='utf-8'))
L = cat['modelos']

# Komeco G1 à venda (com link): cap15 real do fabricante. Os G2 saíram do catálogo em 05/12 (commit 8aab092).
KOMECO = {'KOBC 025QC G1': 20000, 'KOBC 045QC': 33000, 'KOBC 060QC G1': 43000, 'KOBC 075QC G1': 54000,
          'KOBC 100QC G1': 70000, 'KOBC 120QC G1': 80000, 'KOBC 17QC 5 em 1': 11945}
NOVOS = [('Nautilus', 'Terma Titanium 1', 30496, 'https://meli.la/1z4ijnf'),
         ('Nautilus', 'Terma Titanium 5', 77412, 'https://meli.la/2SbqzFd'),
         ('Nautilus', 'Terma Titanium 6', 107141, 'https://meli.la/2yt25Jw'),
         ('Nautilus', 'Terma Titanium 7', 138831, 'https://meli.la/125qE49'),
         ('Sodramar', 'TIV 15', 17000, 'https://meli.la/14X1Ha7'),
         ('Sodramar', 'TIV 75', 75000, 'https://meli.la/11xNX9n')]

def estimado(nominal):
    return float(round(nominal * (0.75 if nominal <= 80000 else 0.70) / 100) * 100)

ja = {(m['marca'], m['modelo']) for m in L}
for marca, modelo, nominal, link in NOVOS:
    if (marca, modelo) not in ja:
        L.append({'marca': marca, 'modelo': modelo, 'nominal': float(nominal), 'cap15': 0.0, 'tensao': 'não informada',
                  'link': link, 'foto': '', 'destaque': False, 'corrente': None})
    else:   # já existe: só completa o link se estiver vazio
        m = next(m for m in L if (m['marca'], m['modelo']) == (marca, modelo))
        if not m.get('link'): m['link'] = link

faltou = set(KOMECO)
for m in L:
    if m['marca'] == 'Komeco' and m['modelo'] in KOMECO:
        m['cap15'] = float(KOMECO[m['modelo']]); m['cap15Fonte'] = 'fabricante'; faltou.discard(m['modelo'])
    elif m['marca'] in ('Fromtherm', 'Nautilus', 'Sodramar'):
        m['cap15'] = estimado(m['nominal']); m['cap15Fonte'] = 'estimado'
assert not faltou, faltou
cat['atualizado'] = '2026-12-05'
json.dump(cat, open(ARQ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(L), 'modelos ·', sum(1 for m in L if m.get('link')), 'com link ·', sum(1 for m in L if m.get('foto')), 'com foto')

# texto de "Como a conta é feita" (/calculadora-bomba-de-calor/) e versão dos arquivos da calculadora (cache)
SITE = sys.argv[1]
FRASE = ('É o mesmo método dos simuladores dos fabricantes: até 4 horas para subir 1 °C, somado ao que a piscina perde, '
         'com a capacidade da máquina no frio (ar a 15 °C).')
p = os.path.join(SITE, 'calculadora-bomba-de-calor', 'index.html'); h = open(p, encoding='utf-8').read()
A = 'A calculadora soma duas partes e mostra o total em BTU/h, a unidade que os fabricantes usam.</p>'
if FRASE not in h:
    assert h.count(A) == 1
    h = h.replace(A, A[:-4] + ' ' + FRASE + '</p>'); open(p, 'w', encoding='utf-8').write(h)
import re
VER = '1797033600'   # 05/12/2026, depois de juntar com a dev (8aab092)
for pg in ('calculadora-bomba-de-calor', 'indicacao', 'trocador-de-calor'):
    p = os.path.join(SITE, pg, 'index.html'); h = open(p, encoding='utf-8').read()
    h2 = re.sub(r'calculadora\.js\?v=\d+', 'calculadora.js?v=' + VER, h)
    if h2 != h: open(p, 'w', encoding='utf-8').write(h2)
p = os.path.join(SITE, 'sitemap.xml'); h = open(p, encoding='utf-8').read()
h2 = re.sub(r'(<loc>https://www\.fluxapiscinas\.com\.br/calculadora-bomba-de-calor/</loc>\s*<lastmod>)[^<]*', r'\g<1>2026-12-05', h)
if h2 != h: open(p, 'w', encoding='utf-8').write(h2)
