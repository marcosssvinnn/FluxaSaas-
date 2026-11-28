"""Preço da instalação de bomba de calor (1.265 -> 1.490), material de instalação incluso,
seção "O que está dentro do 'a partir de'" em /quanto-custa/ e resumo em /trocador-de-calor/.
Uso: python3 precos-material.py <site_dir> <metros>   (28/11/2026)"""
import sys, os, re, json, html
SITE = sys.argv[1]
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def rep(s, a, b, n, onde):
    c = s.count(a); assert c == n, (onde, a[:60], c); return s.replace(a, b)
MAT = 'O valor já inclui o material de instalação: hidráulica e elétrica. O equipamento você compra onde preferir, e a gente indica o modelo certo.'
FAQ_OLD = 'Não. São valores de mão de obra. O equipamento você escolhe na loja de sua preferência. O material de instalação vai no orçamento.'
FAQ_NEW = 'O equipamento não: você compra onde preferir, e a gente indica o modelo certo pra sua piscina. O material de instalação (canos, conexões, cabos e proteção elétrica) já está incluso no valor.'

BLOCOS = [
 ('Instalação de bomba de calor', 'R$ 1.490',
  ['Bomba de calor instalada perto da casa de máquinas, com um trajeto simples de cano e de cabo.', 'Ligação na tubulação existente, com registros.',
   'Circuito elétrico próprio a partir do quadro, com disjuntor.', 'Programação e teste com a piscina funcionando.',
   'Material de hidráulica e elétrica incluso.'],
  ['Distância ou trajeto mais complexo (mais cano, curvas, joelhos e cabo).', 'Quadro elétrico sem espaço ou sem proteção adequada.',
   'Base ou suporte para o equipamento.', 'Tubulação passando por parede, laje ou jardim.']),
 ('Instalação de motobomba', 'R$ 265',
  ['Troca por uma motobomba equivalente, no mesmo lugar, com a mesma bitola e a mesma tensão.',
   'Aproveita a hidráulica e a elétrica que já existem.', 'Conexões inclusas.'],
  ['Motobomba de potência ou bitola diferente.', 'Mudar a posição.', 'Adaptar a hidráulica.',
   'Trocar cabo ou proteção.', 'Instalar onde não tinha motobomba.']),
 ('Troca de filtro', 'R$ 435',
  ['Retirada do filtro antigo e instalação de um equivalente, com as mesmas conexões.',
   'Ligado na hidráulica existente.', 'Conexões inclusas.'],
  ['Filtro de tamanho ou modelo diferente, que pede adaptação na hidráulica.',
   'Troca da válvula seletora ou de outras peças.', 'Troca da carga do filtro.']),
 ('Manutenção de bomba de calor', 'R$ 495',
  ['Avaliação.', 'Revisão do evaporador e das conexões.', 'Conferência de elétrica, vazão e programação.',
   'Teste de funcionamento e relatório com fotos.'],
  ['Peça para trocar (sensor, placa, capacitor, ventilador).', 'Reparo de vazamento ou carga de gás.',
   'Adaptação na hidráulica ou na elétrica.']),
]
e = lambda t: html.escape(t, quote=False)
def ul(itens): return '<ul>' + ''.join(f'<li>{e(i)}</li>' for i in itens) + '</ul>'
SECAO = ('<section data-bg="w" data-dbg="w" class="sec" id="o-que-entra" data-sec="o_que_entra">\n  <div class="wrap">\n'
         '    <p class="eyebrow">Valor fechado</p>\n    <h2>O que está dentro do "a partir de".</h2>\n'
         '    <p class="lead">Cada valor é o de uma instalação padrão. Quando a casa de máquinas pede mais cano, mais curva, mais fio ou alguma adaptação, o valor muda. E você fica sabendo antes, no valor fechado pela foto.</p>\n'
         '    <div class="inc-list">\n' +
         ''.join(f'      <div class="inc"><h3>{e(t)} <span>a partir de {e(v)}</span></h3><div class="inc-cols">'
                 f'<div class="inc-sim"><p class="inc-t">Entra no valor</p>{ul(a)}</div>'
                 f'<div class="inc-nao"><p class="inc-t">Pode mudar o valor</p>{ul(b)}</div></div></div>\n' for t, v, a, b in BLOCOS) +
         '    </div>\n    <p class="inc-fecho">Mandou a foto da casa de máquinas e do quadro, a gente devolve o valor fechado, com o que entra e o que não entra, antes de agendar.</p>\n'
         '  </div>\n</section>\n\n')
CSS = ('\n/* /quanto-custa/: o que entra no "a partir de" (28/11/2026) */\n'
       '.inc-list{display:grid;gap:16px;margin-top:28px}\n'
       '.inc{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 22px}\n'
       '.inc h3{margin:0 0 14px;font-size:18px;line-height:1.3;color:var(--mar);display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 12px}\n'
       '.inc h3 span{font-size:15px;font-weight:800;color:#B84A00;white-space:nowrap}\n'
       '.inc-cols{display:grid;grid-template-columns:1fr 1fr;gap:22px}\n'
       '.inc-t{margin:0 0 6px;font-size:12px;font-weight:800;letter-spacing:.12em;text-transform:uppercase}\n'
       '.inc-sim .inc-t{color:#1E7A4A}\n.inc-nao .inc-t{color:var(--mut)}\n'
       '.inc ul{margin:0;padding-left:18px;font-size:15px;line-height:1.55;color:var(--mar)}\n'
       '.inc li{margin:3px 0}\n'
       '.inc-fecho{margin:24px 0 0;font-weight:700;color:var(--mar);max-width:760px}\n'
       '@media(max-width:700px){.inc-cols{grid-template-columns:1fr;gap:14px}.inc{padding:18px}}\n'
       '.sim-preco{margin:22px 0 0;font-size:15px;line-height:1.6;color:var(--mut);max-width:860px}\n'
       '.sim-preco b{color:var(--mar)}\n.sim-preco a{color:#B84A00;font-weight:700;white-space:nowrap}\n')

# /quanto-custa/
p = 'quanto-custa/index.html'; s = rd(p)
if 'id="o-que-entra"' not in s:
    s = rep(s, 'R$ 1.265', 'R$ 1.490', 2, p)
    s = rep(s, 'O equipamento e o material entram à parte.', MAT, 1, p)
    s = rep(s, 'Mão de obra com 90 dias de garantia. Equipamento e material à parte.', 'Mão de obra com 90 dias de garantia. ' + MAT, 1, p)
    s = rep(s, FAQ_OLD, FAQ_NEW, 2, p)
    s = rep(s, '<section class="sec dark" id="o-que-muda"', SECAO + '<section class="sec dark" id="o-que-muda"', 1, p)
    wr(p, s)
# /trocador-de-calor/
p = 'trocador-de-calor/index.html'; s = rd(p)
if 'class="sim-preco"' not in s:
    s = rep(s, 'Instalação de bomba de calor a partir de R$ 1.265', 'Instalação de bomba de calor a partir de R$ 1.490', 1, p)
    resumo = ('<p class="sim-preco"><b>Instalação de bomba de calor a partir de R$&nbsp;1.490</b>, com o material de hidráulica e elétrica incluso: '
              'ligação na tubulação existente, circuito próprio com disjuntor, programação e teste. Distância ou trajeto mais complexo, quadro sem espaço '
              'ou base para o equipamento podem mudar o valor. <a href="../quanto-custa/#o-que-entra">O que entra no valor →</a></p>\n')
    m = re.search(r'(<section[^>]*id="simulador".*?)(  </div>\n</section>)', s, re.S); assert m
    s = s[:m.start(2)] + '    ' + resumo + s[m.start(2):]
    wr(p, s)
# llms.txt
p = 'llms.txt'; s = rd(p)
if '1.265' in s:
    s = rep(s, 'instalação de bomba de calor R$ 1.265) e como receber o valor fechado pela foto.',
            'instalação de bomba de calor R$ 1.490; o material de instalação, hidráulica e elétrica, já está incluso) e como receber o valor fechado pela foto.', 1, p)
    wr(p, s)
# CSS
p = 'assets/fluxa.css'; s = rd(p)
if '.inc-list' not in s: wr(p, s + CSS)
# sitemap
p = 'sitemap.xml'; s = rd(p)
for u in ['quanto-custa', 'trocador-de-calor']:
    s, k = re.subn(rf'(/{u}/</loc><lastmod>)[^<]*', r'\g<1>2026-11-28', s); assert k == 1, u
wr(p, s)
# conferência
for root, _, fs in os.walk(SITE):
    for f in fs:
        if f.endswith(('.html', '.txt', '.xml')):
            t = open(os.path.join(root, f), encoding='utf-8').read()
            assert '1.265' not in t and '1265' not in t, f
            for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S): json.loads(b)
print('ok')
