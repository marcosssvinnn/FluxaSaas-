"""Troca a promessa de "valor fechado pela foto" por "orçamento sem custo, pedido pelo WhatsApp".
A foto continua sendo pedida, mas só para identificar o modelo/equivalente. Preços sempre "a partir de".
Botão principal do topo de cada página = "Pedir orçamento sem custo". Reorganiza a seção #orcamento-sem-custo
de /quanto-custa/. Sincroniza o FAQPage (JSON-LD) com o HTML. Idempotente.
Rodar DEPOIS de revisao4-*.py e brusque.py. Uso: python3 orcamento-sem-custo.py <site_dir>  (29/11/2026)"""
import sys, os, re, json, html
from urllib.parse import quote
SITE = sys.argv[1]
ALL = sorted(os.path.relpath(os.path.join(r, f), SITE) for r, _, fs in os.walk(SITE) for f in fs if f.endswith(('.html', '.txt')))
cache = {p: open(os.path.join(SITE, p), encoding='utf-8').read() for p in ALL}
log, problemas = [], []

def pg(x):
    if x == '*': return ALL
    return [y if y.endswith(('.html', '.txt')) else y + '/index.html' for y in (x if isinstance(x, list) else [x])]

def R(onde, velho, novo, meta=False):
    """troca fora dos <script> (meta=True: também dentro de tags/atributos — a troca é exata do mesmo jeito)."""
    tot, paginas = 0, []
    for p in pg(onde):
        s = cache[p]
        partes = re.split(r'(<script.*?</script>)', s, flags=re.S)
        if any(novo in x for i, x in enumerate(partes) if i % 2 == 0) and not any(velho in x for i, x in enumerate(partes) if i % 2 == 0):
            tot += 1; continue
        k = sum(x.count(velho) for i, x in enumerate(partes) if i % 2 == 0)
        if k:
            cache[p] = ''.join(x.replace(velho, novo) if i % 2 == 0 else x for i, x in enumerate(partes))
            tot += k; paginas.append(p.replace('/index.html', '') or '/')
    if tot: log.append((velho, novo, paginas))
    else: problemas.append((onde, velho[:80]))

# ---------------- linhas de preço e selos (todas as páginas) ----------------
R('*', 'Instalação a partir de R$ 265, já com o material. Pela foto, o valor sai fechado antes de a gente ir. · <a',
       'Instalação a partir de R$ 265, já com o material. Orçamento sem custo, pedido pelo WhatsApp. · <a')
R('*', 'Valor fechado antes de ir · relatório com fotos', 'Orçamento sem custo pelo WhatsApp · relatório com fotos')
R('*', '<span>✓ Valor fechado antes</span>', '<span>✓ Orçamento sem custo</span>')
R('*', 'Valor fechado antes de ir</li>', 'Orçamento sem custo pelo WhatsApp</li>')
R(['gerador-de-cloro-e-led', 'sauna-e-spa'], '<p class="hero-price">Valor fechado pela foto, antes de agendar · <a',
  '<p class="hero-price">Orçamento sem custo, pedido pelo WhatsApp · <a')
R('bomba-e-filtro', 'Instalação de motobomba a partir de R$ 265, com material de instalação incluso · valor fechado pela foto · <a',
  'Instalação de motobomba a partir de R$ 265, com material de instalação incluso · orçamento sem custo pelo WhatsApp · <a')
R('trocador-de-calor', 'Instalação de bomba de calor a partir de R$ 1.490 · valor fechado pela foto · <a',
  'Instalação de bomba de calor a partir de R$ 1.490, com material de instalação incluso · orçamento sem custo pelo WhatsApp · <a')
R('*', 'A partir de quanto, com material de instalação incluso, e como fechar o valor.',
       'A partir de quanto, com material de instalação incluso, e como pedir o orçamento sem custo.')

# ---------------- "Como funciona" (home e cidades) ----------------
R('*', '<h3>A gente passa o valor antes</h3>', '<h3>Orçamento sem custo</h3>')
R('index.html', '>Com a foto, a gente avalia e manda o orçamento pelo WhatsApp. Se precisar ver de perto, combina uma visita com você.<',
  '>O orçamento é sem custo e vai pelo WhatsApp. A foto ajuda a gente a identificar o modelo; se precisar ver de perto, combina uma visita com você.<')
R('index.html', '<b>2. A gente passa o valor antes</b><small>Pela foto, a gente avalia e manda o orçamento no WhatsApp, antes de qualquer visita.</small>',
  '<b>2. Orçamento sem custo</b><small>A gente manda o orçamento pelo WhatsApp, sem custo, antes de qualquer visita.</small>')

# ---------------- FAQ "quanto custa" das páginas de serviço ----------------
R('index.html', 'Com a foto da casa de máquinas e o modelo do equipamento, a Fluxa passa o valor fechado pelo WhatsApp antes de ir.<',
  'O orçamento é sem custo e é pedido pelo WhatsApp; a foto da casa de máquinas e do equipamento ajuda a identificar o modelo.<')
R('gerador-de-cloro-e-led', 'Com a foto da casa de máquinas e o modelo, a Fluxa passa o valor fechado pelo WhatsApp antes de ir.<',
  'O orçamento é sem custo e é pedido pelo WhatsApp; a foto da casa de máquinas ajuda a identificar o modelo.<')
R('sauna-e-spa', 'Com a foto do local e o modelo, a Fluxa passa o valor fechado pelo WhatsApp antes de ir.<',
  'O orçamento é sem custo e é pedido pelo WhatsApp; a foto do local ajuda a identificar o modelo.<')
R('trocador-de-calor', 'Manda a foto da casa de máquinas e o modelo: a Fluxa passa o valor fechado pelo WhatsApp antes da instalação.<',
  'O orçamento é sem custo e é pedido pelo WhatsApp; a foto da casa de máquinas e o modelo ajudam a identificar o que já está instalado.<')
R('bomba-e-filtro', 'Com a foto da plaqueta da bomba atual, a Fluxa indica o equivalente e passa o valor do equipamento e da instalação pelo WhatsApp.<',
  'Pela foto da plaqueta da bomba atual, a Fluxa identifica o equivalente, e o orçamento sem custo sai pelo WhatsApp.<')

# ---------------- instalador ----------------
I = 'instalador-de-equipamentos-de-piscina'
R(I, '<h3>Valor fechado</h3><p>A gente responde com o valor e o que entra, antes de agendar.</p>',
  '<h3>Orçamento sem custo</h3><p>A gente responde pelo WhatsApp com o orçamento e o que entra, antes de agendar.</p>')
R(I, '>Manda a foto do equipamento (ou o link da compra) e uma da casa de máquinas. A gente responde com o valor fechado.<',
  '>Pede o orçamento sem custo pelo WhatsApp. A foto do equipamento (ou o link da compra) e uma da casa de máquinas ajudam a gente a identificar o modelo.<')
R(I, 'Se a sua casa de máquinas pedir adaptação, isso aparece no valor fechado pela foto.<',
  'Se a sua casa de máquinas pedir adaptação, isso aparece no orçamento, que é sem custo.<')

# ---------------- cidades ----------------
R('bombinhas', 'Se você não está na cidade, o orçamento sai pelas fotos e o acesso no dia é combinado com quem cuida da casa.',
  'Se você não está na cidade, o orçamento sem custo é pedido pelo WhatsApp e o acesso no dia é combinado com quem cuida da casa.')
R('bombinhas', '>Dá. O orçamento sai pelas fotos que você ou o caseiro mandar, e o acesso no dia é combinado com quem cuida da casa.',
  '>Dá. O orçamento é sem custo e sai pelo WhatsApp, com as fotos que você ou o caseiro mandar pra gente identificar o equipamento, e o acesso no dia é combinado com quem cuida da casa.')
R('bombinhas', '>O valor sai fechado, sem deslocamento à parte, e a data fica fora da alta temporada quando dá.<',
  '>O orçamento é sem custo, sem deslocamento à parte, e a data fica fora da alta temporada quando dá.<')
R('camboriu', '>Você recebe o valor fechado antes, com a ida já incluída, até no Rio Pequeno e no Cedro.<',
  '>Você recebe o orçamento sem custo, com a ida já incluída, até no Rio Pequeno e no Cedro.<')
R('governador-celso-ramos', '>Dá. O orçamento sai pelas fotos e o acesso é combinado com quem cuida da casa.',
  '>Dá. O orçamento sem custo sai pelo WhatsApp e o acesso é combinado com quem cuida da casa.')
R('itajai', 'o orçamento pela foto já define peça, cabo e conexões, que vão no carro no dia marcado.',
  'a foto da plaqueta ajuda a identificar peça, cabo e conexões, que vão no carro no dia marcado.')
R('itajai', 'Manda o bairro junto com a foto que o deslocamento já vem no valor.', 'Manda o bairro no WhatsApp que o deslocamento já vem no orçamento.')
R('itajai', 'boa parte do orçamento sai sem visita, e o dia do serviço', 'a gente identifica o modelo sem visita, e o dia do serviço')
R('itapema', 'Quando a foto não basta para fechar o orçamento, a visita é marcada pelo WhatsApp e o valor sai na hora, antes de qualquer serviço.',
  'O orçamento é sem custo e é pedido pelo WhatsApp; quando precisa ver de perto, a visita é marcada e o valor sai antes de qualquer serviço.')
R('itapema', 'Quando a foto não basta pra fechar o valor, a visita é combinada pelo WhatsApp e não tem custo de deslocamento.',
  'O orçamento é sem custo; quando precisa ver de perto, a visita é combinada pelo WhatsApp e não tem custo de deslocamento.')
R('navegantes', '>Na maior parte das vezes, sim. Com foto da plaqueta, da casa de máquinas e do quadro elétrico, o valor sai pelo WhatsApp.<',
  '>Na maior parte das vezes, sim. O orçamento é sem custo e sai pelo WhatsApp; a foto da plaqueta, da casa de máquinas e do quadro elétrico ajuda a identificar o equipamento.<')
R('navegantes', 'Assim a visita já sai com o valor fechado e o material certo.', 'Assim a visita já sai com o orçamento aprovado e o material certo.')
R('penha', 'Morando longe, você aprova o valor pelo WhatsApp com base nas fotos, e um vizinho',
  'Morando longe, você pede o orçamento sem custo e aprova pelo WhatsApp, e um vizinho')
R('tijucas', 'e passa o valor com o deslocamento antes de marcar.', 'e passa o orçamento sem custo, com o deslocamento, antes de marcar.')
R('tijucas', 'a gente responde com as duas opções e os valores.', 'a gente identifica o modelo e manda as duas opções no orçamento sem custo.')

# ---------------- quanto custa ----------------
Q = 'quanto-custa'
R(Q, 'Muda conforme cidade e atendimento. Fechado pela foto.">', 'Muda conforme cidade e atendimento. Orçamento sem custo pelo WhatsApp.">', meta=True)
R(Q, 'O valor muda conforme a cidade e o atendimento, e sai fechado pela foto, antes de agendar.',
  'O valor muda conforme a cidade e o atendimento. O orçamento é sem custo e é pedido pelo WhatsApp.')
MSG_V, MSG_N = 'Olá! Vi os valores no site da Fluxa e quero o valor fechado. Vou mandar a foto.', 'Olá! Vi os valores no site da Fluxa e quero pedir um orçamento sem custo.'
R(Q, f'text={quote(MSG_V, safe="")}" ', f'text={quote(MSG_N, safe="")}" ', meta=True)
R(Q, f'data-msg="{MSG_V}"', f'data-msg="{MSG_N}"', meta=True)
R(Q, '</svg>Pedir valor fechado</a>', '</svg>Pedir orçamento sem custo</a>')
R(Q, '<a href="#valor-fechado">Valor fechado</a>', '<a href="#orcamento-sem-custo">Orçamento sem custo</a>')
R(Q, '<p class="eyebrow">Valor fechado</p>\n    <h2>O que está dentro do "a partir de".</h2>', '<p class="eyebrow">O que entra</p>\n    <h2>O que está dentro do "a partir de".</h2>')
R(Q, 'E você fica sabendo antes, no valor fechado pela foto.', 'E você fica sabendo antes, no orçamento sem custo.')
R(Q, '>Mandou a foto da casa de máquinas e do quadro, a gente devolve o valor fechado, com o que entra e o que não entra, antes de agendar.<',
  '>No orçamento sem custo, a gente mostra o que entra e o que não entra no valor, antes de agendar.<')
R(Q, 'O valor fechado sai pela foto, antes de agendar.<', 'O valor certo vem no orçamento sem custo, antes de agendar.<')
R(Q, 'Manda a foto e o modelo que a gente passa o valor.<', 'Pede o orçamento sem custo pelo WhatsApp, com o modelo do equipamento.<')
R(Q, '<summary>Como recebo o valor fechado?</summary><p>Pelo WhatsApp: manda a foto do equipamento, da casa de máquinas e do quadro, com o bairro e a cidade.</p>',
  '<summary>Como peço o orçamento?</summary><p>Pelo WhatsApp, sem custo. Conta o serviço e o bairro; se puder, manda a foto do equipamento, da casa de máquinas e do quadro pra gente identificar o modelo.</p>')
R(Q, '<h2 class="cta-h">Quer o valor fechado? <span>Manda a foto.</span></h2>\n    <p class="sub">Você manda a foto do equipamento, da casa de máquinas e do quadro, e diz o bairro.</p>',
  '<h2 class="cta-h">Quer saber quanto fica? <span>Pede o orçamento.</span></h2>\n    <p class="sub">O orçamento é sem custo e é pedido pelo WhatsApp. A foto do equipamento e da casa de máquinas ajuda a identificar o modelo.</p>')
# seção reorganizada: "Sem surpresa no dia" (valor fechado pela foto) -> como funciona o orçamento sem custo
s = cache[Q + '/index.html']
m = re.search(r'(<section[^>]*?class="online sec" id=")(valor-fechado|orcamento-sem-custo)(" data-sec="como_funciona">.*?</section>)', s, re.S)
assert m, 'seção do quanto custa'
sec = m.group(0)
if 'id="orcamento-sem-custo"' not in sec:
    sec = sec.replace('id="valor-fechado"', 'id="orcamento-sem-custo"')
    sec = sec.replace('<p class="eyebrow" style="color:var(--mar)">Valor fechado</p>\n    <h2>Sem surpresa no dia.</h2>',
                      '<p class="eyebrow" style="color:var(--mar)">Orçamento sem custo</p>\n    <h2>Como funciona o orçamento.</h2>')
    NOVOS = [('Você pede pelo WhatsApp', 'Conta o serviço, a cidade e o bairro. O orçamento não tem custo.'),
             ('A foto ajuda a identificar', 'A foto da plaqueta, do equipamento ou da casa de máquinas serve pra gente identificar o modelo ou o equivalente. O preço vem no orçamento.'),
             ('Orçamento antes de agendar', 'A gente manda o orçamento com a mão de obra e o deslocamento, quando houver. Se no dia aparecer algo diferente, a gente fala antes de fazer. Mão de obra com 90 dias de garantia.')]
    it = iter(NOVOS)
    sec, k = re.subn(r'(<div class="n">0[123]</div>)<h3>[^<]*</h3><p>[^<]*</p>', lambda mm: mm.group(1) + '<h3>%s</h3><p>%s</p>' % next(it), sec)
    assert k == 3 and 'Valor fechado' not in sec, k
    cache[Q + '/index.html'] = s[:m.start()] + sec + s[m.end():]
    log.append(('seção "Sem surpresa no dia" (#valor-fechado)', 'seção "Como funciona o orçamento." (#orcamento-sem-custo), 3 passos novos', ['quanto-custa']))
R('index.html', 'aria-label="Ilustração: o cliente manda a foto pelo WhatsApp e recebe o valor fechado,',
  'aria-label="Ilustração: o cliente pede o orçamento sem custo pelo WhatsApp,', meta=True)
R('index.html', '>Assim que o valor estiver fechado, a gente combina a data com você pelo WhatsApp,',
  '>Assim que você aprovar o orçamento, a gente combina a data com você pelo WhatsApp,')
# ícones dos 3 passos da seção (conversa, câmera, agenda) — vale em toda rodada
s = cache[Q + '/index.html']
m = re.search(r'<section[^>]*id="orcamento-sem-custo".*?</section>', s, re.S)
it = iter(['i-chat', 'i-camera', 'i-agenda'])
sec = re.sub(r'(<div class="step reveal"><span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa\.svg#)i-[a-z]+', lambda mm: mm.group(1) + next(it), m.group(0))
cache[Q + '/index.html'] = s[:m.start()] + sec + s[m.end():]
R('llms.txt', 'e como receber o valor fechado pela foto.', 'e como pedir o orçamento sem custo pelo WhatsApp.')

# ---------------- botão principal do topo = "Pedir orçamento sem custo" ----------------
botoes = []
for p in ALL:
    if not p.endswith('.html') or p.startswith('parceiros/'): continue  # parceiros é B2B (lojas): mantém "Falar sobre parceria"
    s = cache[p]
    def bt(m):
        if m.group(2) != 'Pedir orçamento sem custo': botoes.append((p.replace('/index.html', '') or '/', m.group(2)))
        return m.group(1) + 'Pedir orçamento sem custo</a>'
    cache[p] = re.sub(r'(<a class="btn btn-lar" href="https://wa\.me/[^"]*" data-wa="hero"[^>]*>(?:<svg.*?</svg>)?)([^<]*)</a>', bt, s, flags=re.S)

P = 'parceiros/index.html'
cache[P] = re.sub(r'(data-wa="hero" data-msg="Olá! Tenho uma loja[^"]*">(?:<svg.*?</svg>)?)Pedir orçamento sem custo</a>', r'\1Falar sobre parceria</a>', cache[P], flags=re.S)

# ---------------- grava + FAQPage (JSON-LD) igual ao HTML ----------------
def txt(h): return html.unescape(re.sub(r'<[^>]+>', '', h)).strip()
for p in ALL:
    s = cache[p]
    if p.endswith('.html'):
        vis = [(txt(q), txt(a)) for q, a in re.findall(r'<details><summary>(.*?)</summary>(.*?)</details>', s, re.S)]
        vis_d = dict(vis)
        def fix(m):
            d = json.loads(m.group(1)); mud = False
            for o in (d if isinstance(d, list) else [d]):
                if o.get('@type') != 'FAQPage': continue
                for q in o['mainEntity']:
                    a = vis_d.get(q['name'])
                    if a is None and q['name'] == 'Como recebo o valor fechado?':   # pergunta renomeada
                        q['name'] = 'Como peço o orçamento?'; a = vis_d.get(q['name']); mud = True
                    if a is not None and a != q['acceptedAnswer']['text']:
                        q['acceptedAnswer']['text'] = a; mud = True
            return m.group(0) if not mud else '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + '</script>'
        s = re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, s, flags=re.S)
    open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)

for v, n, ps in log: print(f'[{len(ps)}] {v.replace(chr(10)," ")}\n    -> {n.replace(chr(10)," ")}\n    {", ".join(ps)}')
print('BOTÕES DO TOPO:', botoes)
for x in problemas: print('NÃO ACHEI', x)
