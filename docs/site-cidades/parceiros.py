"""Parte 1: metragem sem número em /quanto-custa/ e /trocador-de-calor/.
Parte 2: texto novo de /parceiros/ (tabela de parceiro, instalação em nome da loja).
Uso: python3 parceiros.py <site_dir>   (28/11/2026)"""
import sys, os, re, json
from urllib.parse import quote
SITE = sys.argv[1]
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def rep(s, a, b, n, onde):
    c = s.count(a); assert c == n, (onde, a[:70], c); return s.replace(a, b)
def sub1(s, pat, novo, onde):
    m = list(re.finditer(pat, s, re.S)); assert len(m) == 1, (onde, pat[:60], len(m))
    return s[:m[0].start()] + m[0].expand(novo.replace('\\', '\\\\') if '\\1' not in novo else novo) + s[m[0].end():]
def ic(n): return f'<span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#{n}"/></svg></span>'
def step(i, icone, h, p): return f'      <div class="step reveal">{ic(icone)}<div class="n">{i:02d}</div><h3>{h}</h3><p>{p}</p></div>'

# ---------- PARTE 1 ----------
p = 'quanto-custa/index.html'; s = rd(p)
if '[X]' in s:
    s = rep(s, '<li>Bomba de calor a até [X] metros da casa de máquinas.</li>',
            '<li>Bomba de calor instalada perto da casa de máquinas, com um trajeto simples de cano e de cabo.</li>', 1, p)
    s = rep(s, '<li>Distância maior (mais cano, curvas, joelhos e cabo).</li>',
            '<li>Distância ou trajeto mais complexo (mais cano, curvas, joelhos e cabo).</li>', 1, p)
    wr(p, s)
p = 'trocador-de-calor/index.html'; s = rd(p)
if 'Distância maior, quadro' in s:
    s = rep(s, 'Distância maior, quadro sem espaço ou base para o equipamento podem mudar o valor.',
            'Distância ou trajeto mais complexo, quadro sem espaço ou base para o equipamento podem mudar o valor.', 1, p)
    wr(p, s)

# ---------- PARTE 2 ----------
p = 'parceiros/index.html'; s = rd(p)
MSG_OLD = 'Olá! Sou de uma loja e quero conversar sobre parceria de instalação com a Fluxa.'
MSG_NEW = 'Olá! Tenho uma loja de piscinas e quero conversar sobre a parceria de instalação.'
if MSG_OLD in s:
    TITLE = 'Instalação para lojas de piscina | Fluxa'
    DESC = 'Sua loja vende o equipamento já com a instalação, com tabela de parceiro. A Fluxa instala como equipe técnica da loja. Itapema, BC e litoral norte.'
    s = sub1(s, r'<title>.*?</title>', f'<title>{TITLE}</title>', p)
    s = sub1(s, r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{DESC}">', p)
    s = sub1(s, r'<meta property="og:title" content="[^"]*">', '<meta property="og:title" content="Instalação para lojas de piscina · Fluxa">', p)
    s = sub1(s, r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{DESC}">', p)
    # WhatsApp: mensagem nova (topo, hero, como funciona, final)
    s, k = re.subn(r'href="https://wa\.me/5547999235475\?text=[^"]*"( data-wa="[^"]*") data-msg="' + re.escape(MSG_OLD) + '"',
                   lambda m: f'href="https://wa.me/5547999235475?text={quote(MSG_NEW, safe="")}"{m.group(1)} data-msg="{MSG_NEW}"', s)
    assert k == 5, k  # topo, hero, como funciona, final, barra fixa
    # hero
    s = rep(s, '<p class="hero-display sm">Sua loja<br><span>fornece.</span></p>', '<p class="hero-display sm">Sua loja<br><span>vende.</span></p>', 1, p)
    s = sub1(s, r'<h1>.*?</h1>', '<h1>A equipe de <b>instalação</b> da sua loja.</h1>', p)
    s = sub1(s, r'(</h1>\s*)<p class="sub">.*?</p>', r'\1<p class="sub">Sua loja vende o equipamento já com a instalação, com preço de tabela combinado. A Fluxa vai até o cliente como a equipe técnica da loja, instala, testa e devolve o cliente satisfeito para o seu balcão.</p>', p)
    # O que a loja ganha
    ganha = ('<section data-bg="a" data-dbg="a" class="sec" id="o-que-a-loja-recebe" data-sec="parceiros_beneficios">\n  <div class="wrap">\n'
             '    <p class="eyebrow">O que a loja ganha</p>\n    <h2>Venda fechada no balcão. Cliente que continua seu.</h2>\n    <div class="steps steps-5">\n' + '\n'.join([
        step(1, 'i-caixa', 'Venda com instalação inclusa', 'Seu vendedor fecha o equipamento já instalado, sem mandar o cliente procurar instalador.'),
        step(2, 'i-preco', 'Tabela de parceiro', 'Valores de instalação combinados com a sua loja, para você vender com previsibilidade e com a sua margem.'),
        step(3, 'i-chat', 'O cliente é da loja', 'A Fluxa vai como a equipe técnica da loja, com a identidade da loja quando você preferir. Peça, equipamento e reposição a gente sempre encaminha para você.'),
        step(4, 'i-relatorio', 'Instalação registrada', 'Conforme o manual do fabricante, de qualquer marca, com teste e relatório com fotos para a loja e para o cliente.'),
        step(5, 'i-escudo', 'Garantia sem empurra-empurra', 'Se aparecer defeito, o diagnóstico já vem registrado, e isso facilita acionar o fabricante pela loja.')]) +
             '\n    </div>\n  </div>\n</section>')
    s = sub1(s, r'<section data-bg="a" data-dbg="a" class="sec" id="o-que-a-loja-recebe".*?</section>', ganha, p)
    # Como funciona (mantém título e o botão)
    passos = '<div class="steps flowing">\n' + '\n'.join([
        step(1, 'i-caixa', 'A loja vende com instalação', 'Equipamento e instalação na mesma venda, pelo valor da tabela de parceiro.'),
        step(2, 'i-chat', 'A loja passa o serviço', 'Contato do cliente e, se tiver, foto da casa de máquinas. Se o caso fugir do padrão, a gente avisa a loja antes de agendar.'),
        step(3, 'i-motobomba', 'A Fluxa instala em nome da loja', 'Agenda com o cliente, instala, testa e explica o funcionamento.'),
        step(4, 'i-relatorio', 'A loja recebe o registro', 'Relatório com fotos do serviço, para a loja e para o cliente.')]) + '\n    </div>'
    m = re.search(r'(id="como-funciona".*?<h2>)[^<]*(</h2>\s*)(<div class="steps flowing">.*?</div>\n    </div>)', s, re.S); assert m
    s = s[:m.start()] + m.group(1) + 'Do balcão à piscina funcionando.' + m.group(2) + passos + s[m.end():]
    # CTA final
    s = sub1(s, r'<h2 class="cta-h">.*?</h2>', '<h2 class="cta-h">Sua loja vende. <span>A Fluxa instala como equipe sua.</span></h2>', p)
    s = sub1(s, r'(</h2>\s*)<p class="sub">Itapema, Balneário Camboriú.*?</p>',
             r'\1<p class="sub">Conta pra gente quais equipamentos a sua loja mais vende e a gente monta a tabela de parceiro.</p>\n    <p class="sub" style="font-size:14px;opacity:.85;margin-top:8px">Itapema, Balneário Camboriú, Camboriú, Porto Belo, Bombinhas, Itajaí, Navegantes, Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque.</p>', p)
    selos = ['Tabela de parceiro', 'Instalação em nome da loja', 'Qualquer marca', 'Relatório com fotos']
    s = sub1(s, r'<p class="cta-ok">.*?</p>', '<p class="cta-ok">' + ''.join(f'<span>✓ {x}</span>' for x in selos) + '</p>', p)
    chk = re.search(r'<ul class="cta-sel"><li>(<svg.*?</svg>)', s, re.S).group(1)
    s = sub1(s, r'<ul class="cta-sel">.*?</ul>', '<ul class="cta-sel">' + ''.join(f'<li>{chk}{x}</li>' for x in selos) + '</ul>', p)
    for proib in ['Orçamento separado', 'só a mão de obra', 'Orçamento só da mão de obra', 'Orçamento da mão de obra', 'Valor fechado antes de ir', MSG_OLD]:
        assert proib not in s, proib
    wr(p, s)

# CSS: 5 cartões numa linha no desktop
c = rd('assets/fluxa.css')
if 'steps-5' not in c:
    wr('assets/fluxa.css', c + '\n/* /parceiros/: 5 cartões numa linha no desktop, 3+2 em tela média */\n@media(min-width:1101px){.steps.steps-5{grid-template-columns:repeat(5,minmax(0,1fr))}}\n@media(min-width:701px) and (max-width:1100px){.steps.steps-5{grid-template-columns:repeat(3,minmax(0,1fr))}}\n')

# llms.txt: só descreve a parceria se tiver; conferir
l = rd('llms.txt'); assert 'só a mão de obra' not in l and 'só mão de obra' not in l

# sitemap
p = 'sitemap.xml'; s = rd(p)
s, k = re.subn(r'(/parceiros/</loc>)(<lastmod>[^<]*</lastmod>)?', r'\1<lastmod>2026-11-28</lastmod>', s); assert k == 1
wr(p, s)

# conferência geral
for root, _, fs in os.walk(SITE):
    if '.netlify' in root: continue
    for f in fs:
        if f.endswith(('.html', '.txt', '.xml')):
            t = open(os.path.join(root, f), encoding='utf-8').read()
            for x in ['[X]', '1.265', 'material à parte', 'Equipamento e material à parte', 'só a mão de obra', 'só da mão de obra']:
                assert x not in t, (f, x)
            for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S): json.loads(b)
print('ok')
