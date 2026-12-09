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
          'KOBC 100QC G1': 70000, 'KOBC 120QC G1': 80000, 'KOBC 17QC 5 em 1': 11945,
          'KOBC-L 040QC G1': 28640}
NOVOS = [('Nautilus', 'Terma Titanium 1', 30496, 'https://meli.la/1z4ijnf'),
         ('Nautilus', 'Terma Titanium 5', 77412, 'https://meli.la/2SbqzFd'),
         ('Nautilus', 'Terma Titanium 6', 107141, 'https://meli.la/2yt25Jw'),
         ('Nautilus', 'Terma Titanium 7', 138831, 'https://meli.la/125qE49'),
         ('Sodramar', 'TIV 15', 17000, 'https://meli.la/14X1Ha7'),
         ('Sodramar', 'TIV 75', 75000, 'https://meli.la/11xNX9n')]

# Brustec Full Inverter (06/12/2026): nominal e cap15 (ar a 15 °C) do folder da fábrica → "fabricante".
# BR-110 só tinha anúncio usado: fica sem link (não aparece). Fora de propósito: Viniltec VP, PRO BR-175/225, Mini BR-03/05.
BRUSTEC_FOTO = '/assets/fotos/bomba-brustec-br.webp'   # baixada do site da Brustec, webp 600 px
BRUSTEC = [('BR-30', 24567, 18425, '220 V mono', 'https://meli.la/2EyStmZ'),
           ('BR-40', 32415, 22861, '220 V mono', 'https://meli.la/2Wrb3nF'),
           ('BR-50', 44357, 29686, '220 V mono', 'https://meli.la/2JQr8Wc'),
           ('BR-60', 50158, 36851, '220 V mono', 'https://meli.la/2JrEn5u'),
           ('BR-80', 67600, 50158, '220 V mono', 'https://meli.la/1uLbgaG'),
           ('BR-110', 81243, 60122, '220–380 V', ''),
           ('BR-140', 104172, 81891, '220–380 V', 'https://meli.la/2KWE9Y5')]
for modelo, nominal, cap15, tensao, link in BRUSTEC:
    m = next((m for m in L if (m['marca'], m['modelo']) == ('Brustec', modelo)), None)
    if m is None:
        m = {'marca': 'Brustec', 'modelo': modelo, 'destaque': False, 'corrente': None, 'link': '', 'foto': ''}
        L.append(m)
    m.update(nominal=float(nominal), cap15=float(cap15), tensao=tensao, cap15Fonte='fabricante')
    if link and not m.get('link'): m['link'] = link
    m['foto'] = BRUSTEC_FOTO

# Catálogo completo (06/12/2026): modelos novos ou completados com link, tensão e foto local (assets/fotos/, webp ~600 px;
# Nautilus no tamanho original, 300 px). cap15: Komeco pelo KOMECO acima (fabricante); Fromtherm e Sodramar estimado.
# Fora de propósito: Sodramar New SD 105 e SD 130 (on/off), FTi-15 Mini e Brustec BR-110 (sem link de produto novo).
F = '/assets/fotos/'
COMPLETAR = [('Komeco', 'KOBC-L 040QC G1', 38900, '220 V', 'https://meli.la/2u1QCaB', F + 'bomba-komeco-kobc-l.webp'),
             ('Fromtherm', 'FTi-115 BR', 115008, '220 V mono / 380 V tri', 'https://meli.la/1QHsoto', F + 'bomba-fromtherm-fti-br.webp'),
             ('Fromtherm', 'FTi-145 BR', 144992, '220 V mono / 380 V tri', 'https://meli.la/1wuLKkg', F + 'bomba-fromtherm-fti-br.webp'),
             ('Fromtherm', 'FTi-165 BR', 164855, '220 / 380 V tri', 'https://meli.la/1dA1N8g', F + 'bomba-fromtherm-fti-br.webp'),
             ('Fromtherm', 'FTi-185 BR', 184139, '220 / 380 V tri', 'https://meli.la/1EwN6M2', F + 'bomba-fromtherm-fti-br.webp'),
             ('Fromtherm', 'FTi-20 Mini', 19756, '220 V mono', 'https://meli.la/2PEFYjm', F + 'bomba-fromtherm-fti-mini.webp'),
             ('Sodramar', 'New SDI 120', 120000, '220 V', 'https://meli.la/2Mo7a5o', F + 'bomba-sodramar-sdi.webp'),
             ('Sodramar', 'TFI PRO-70', 70000, '220 V bifásica', 'https://meli.la/2w8n3sU', F + 'bomba-sodramar-tfi-pro.webp'),
             ('Sodramar', 'TFI PRO-90', 90000, '220 V bifásica', 'https://meli.la/1YcN3Pj', F + 'bomba-sodramar-tfi-pro.webp'),
             ('Sodramar', 'TFI PRO-110', 110100, '220 V bifásica', 'https://meli.la/1NYr8RU', F + 'bomba-sodramar-tfi-pro.webp')]
for marca, modelo, nominal, tensao, link, foto in COMPLETAR:
    m = next((m for m in L if (m['marca'], m['modelo']) == (marca, modelo)), None)
    if m is None:
        m = {'marca': marca, 'modelo': modelo, 'cap15': 0.0, 'destaque': False, 'corrente': None, 'link': '', 'foto': ''}
        L.append(m)
    m.update(nominal=float(nominal), tensao=tensao, foto=foto)
    if not m.get('link'): m['link'] = link
NAUT_FOTO = {'Terma Titanium 1': 'bomba-nautilus-titanium-1.webp', 'Terma Titanium 02': 'bomba-nautilus-titanium-2.webp'}
for m in L:
    if m['marca'] == 'Nautilus' and m['modelo'] in ('Terma Titanium 1', 'Terma Titanium 02', 'Terma Titanium 03',
                                                    'Terma Titanium 4', 'Terma Titanium 5', 'Terma Titanium 6', 'Terma Titanium 7'):
        m['foto'] = F + NAUT_FOTO.get(m['modelo'], 'bomba-nautilus-titanium-3.webp')
# Sodramar TIV (06/12/2026): foto oficial da linha em sodramar.com.br (página lista TIV 25, 45, 65 e 75).
# TIV 15 não aparece no site da Sodramar, Nautilus Terma Inverter 02 não está em nautilusbr.com e a Komeco KOBC 17QC
# não tem página em komeco.com.br: ficam sem foto (a prévia usa a foto genérica).
for m in L:
    if m['marca'] == 'Sodramar' and m['modelo'] in ('TIV 25', 'TIV 45', 'TIV 65', 'TIV 75'):
        m['foto'] = F + 'bomba-sodramar-tiv.webp'
for marca, modelo in (('Fromtherm', 'FTi-15 Mini'), ('Brustec', 'BR-110'), ('Sodramar', 'New SD 105'), ('Sodramar', 'SD 130')):
    for m in L:
        if (m['marca'], m['modelo']) == (marca, modelo): m['link'] = ''

# Preço visto no Mercado Livre (06/12/2026, pelo link de afiliado de cada modelo: 1º anúncio da página, preço à vista).
# Só pra faixa de preço por potência na página /melhor-trocador-de-calor-para-piscina/ e nas de volume; o card não mostra preço.
PRECO_DATA = 'dez/2026'
PRECOS = {
    ('Komeco', 'KOBC 025QC G1'): 8009,
    ('Komeco', 'KOBC 045QC'): 10252,
    ('Komeco', 'KOBC 060QC G1'): 12001,
    ('Komeco', 'KOBC 075QC G1'): 13620,
    ('Komeco', 'KOBC 100QC G1'): 18494,
    ('Komeco', 'KOBC 120QC G1'): 20301,
    ('Komeco', 'KOBC 17QC 5 em 1'): 8718,
    ('Komeco', 'KOBC-L 040QC G1'): 10599,
    ('Fromtherm', 'FTi-25'): 8950,
    ('Fromtherm', 'FTi-35'): 10936,
    ('Fromtherm', 'FTi-45'): 12784,
    ('Fromtherm', 'FTi-55'): 13920,
    ('Fromtherm', 'FTi-75'): 15671,
    ('Fromtherm', 'FTi-105'): 20457,
    ('Fromtherm', 'FTi-125'): 25942,
    ('Fromtherm', 'FTi-115 BR'): 31307,
    ('Fromtherm', 'FTi-145 BR'): 34540,
    ('Fromtherm', 'FTi-165 BR'): 46410,
    ('Fromtherm', 'FTi-185 BR'): 46022,
    ('Fromtherm', 'FTi-20 Mini'): 6990,
    ('Nautilus', 'Terma Titanium 02'): 9976,
    ('Nautilus', 'Terma Titanium 03'): 10592,
    ('Nautilus', 'Terma Titanium 4'): 13000,
    ('Nautilus', 'Terma Inverter 02'): 12999,
    ('Sodramar', 'TIV 25'): 9139,
    ('Sodramar', 'TIV 45'): 10787,
    ('Sodramar', 'TIV 65'): 17360,
    ('Nautilus', 'Terma Titanium 1'): 7838,
    ('Nautilus', 'Terma Titanium 5'): 14927,
    ('Nautilus', 'Terma Titanium 6'): 20685,
    ('Nautilus', 'Terma Titanium 7'): 29840,
    ('Sodramar', 'TIV 15'): 6769,
    ('Sodramar', 'TIV 75'): 13600,
    ('Brustec', 'BR-30'): 7900,
    ('Brustec', 'BR-40'): 7992,
    ('Brustec', 'BR-50'): 9758,
    ('Brustec', 'BR-60'): 13349,
    ('Brustec', 'BR-80'): 16101,
    ('Brustec', 'BR-140'): 29991,
    ('Sodramar', 'New SDI 120'): 28341,
    ('Sodramar', 'TFI PRO-70'): 18900,
    ('Sodramar', 'TFI PRO-90'): 21000,
    ('Sodramar', 'TFI PRO-110'): 33200,
}
for m in L:
    p = PRECOS.get((m['marca'], m['modelo']))
    if p and m.get('link'): m['precoVisto'] = p; m['precoData'] = PRECO_DATA
    else: m.pop('precoVisto', None); m.pop('precoData', None)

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
cat['atualizado'] = '2026-12-06'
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
VER = '1797379200'   # 06/12/2026: calculadora pro Brasil + modo compacto + preços
import glob
for p in glob.glob(os.path.join(SITE, '*', 'index.html')):   # toda página que carrega a calculadora
    h = open(p, encoding='utf-8').read()
    h2 = re.sub(r'calculadora\.js\?v=\d+', 'calculadora.js?v=' + VER, h)
    if h2 != h: open(p, 'w', encoding='utf-8').write(h2)
p = os.path.join(SITE, 'sitemap.xml'); h = open(p, encoding='utf-8').read()
h2 = re.sub(r'(<loc>https://www\.fluxapiscinas\.com\.br/calculadora-bomba-de-calor/</loc>\s*<lastmod>)[^<]*', r'\g<1>2026-12-05', h)
if h2 != h: open(p, 'w', encoding='utf-8').write(h2)
