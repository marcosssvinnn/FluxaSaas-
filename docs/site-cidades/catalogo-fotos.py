"""Junta fotos (e, quando houver, links de afiliado) de um catalogo.json no formato da pesquisa de preços
(lista "modelos" com marca, modelo, foto_url, link_afiliado_avista/parcelado) ao catálogo da calculadora,
casando por marca + modelo. Não apaga nada que já esteja preenchido se o arquivo novo vier vazio.
Uso: python3 -I catalogo-fotos.py <catalogo.json> <site_dir>   (29/11/2026)"""
import sys, os, json, re
ARQ, SITE = sys.argv[1], sys.argv[2]
P = os.path.join(SITE, 'assets', 'catalogo-bombas.json')
cat = json.load(open(P, encoding='utf-8'))
novo = json.load(open(ARQ, encoding='utf-8'))['modelos']
chave = lambda m: (m['marca'].strip().lower(), re.sub(r'\s+', ' ', m['modelo'].strip().lower()))
idx = {chave(m): m for m in novo}
ok_url = lambda u: isinstance(u, str) and u.startswith('https://')
fotos = links = 0
for m in cat['modelos']:
    n = idx.get(chave(m))
    if not n: continue
    if ok_url(n.get('foto_url')) and m.get('foto') != n['foto_url']: m['foto'] = n['foto_url']; fotos += 1
    link = n.get('link_afiliado_avista') or n.get('link_afiliado_parcelado')
    if ok_url(link) and m.get('link') != link: m['link'] = link; links += 1
sem = [m['marca'] + ' ' + m['modelo'] for m in cat['modelos'] if not m.get('foto')]
fora = [m['marca'] + ' ' + m['modelo'] for m in novo if chave(m) not in {chave(x) for x in cat['modelos']}]
json.dump(cat, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('fotos novas:', fotos, '| links novos:', links)
print('sem foto (%d):' % len(sem), ', '.join(sem))
print('no arquivo mas fora do catálogo:', ', '.join(fora) or '-')
