"""Comunicação nova da Fluxa (29/11/2026): topo pelas dores do cliente, orçamento sem custo (foto só como ajuda
técnica), relatório com fotos fora da posição de diferencial (vira "Não vai estar em casa? A gente manda foto de
tudo."), sem apelo de verão/temporada (revisão anual), preço sempre "a partir de" + serviço, "motobomba" pro motor.
Idempotente. Rodar DEPOIS de orcamento-sem-custo.py. Atualiza o lastmod do sitemap das páginas que mudaram.
Uso: python3 comunicacao-nova.py <site_dir>"""
import sys, os, re, json, html, hashlib
from urllib.parse import quote
SITE = sys.argv[1]
ALL = sorted(os.path.relpath(os.path.join(r, f), SITE) for r, _, fs in os.walk(SITE) for f in fs if f.endswith(('.html', '.txt')))
cache = {p: open(os.path.join(SITE, p), encoding='utf-8').read() for p in ALL}
antes = dict(cache)
log, problemas = [], []
NAO_DIFERENCIAL = ['parceiros/index.html']  # B2B: pra loja o relatório é diferencial real

def pg(x):
    if x == '*': return ALL
    return [y if y.endswith(('.html', '.txt')) else y + '/index.html' for y in (x if isinstance(x, list) else [x])]

def R(ponto, onde, velho, novo, excl=()):
    tot, paginas = 0, []
    for p in pg(onde):
        if p in excl: continue
        s = cache[p]
        partes = re.split(r'(<script.*?</script>)', s, flags=re.S)
        fora = [x for i, x in enumerate(partes) if i % 2 == 0]
        if any(novo in x for x in fora) and not any(velho in x for x in fora): tot += 1; continue
        k = sum(x.count(velho) for x in fora)
        if k:
            cache[p] = ''.join(x.replace(velho, novo) if i % 2 == 0 else x for i, x in enumerate(partes))
            tot += k; paginas.append(p.replace('/index.html', '') or '/')
    if not tot: problemas.append((ponto, onde, velho[:90]))
    elif paginas: log.append((ponto, velho, novo, paginas))

def WA(msg): return 'https://wa.me/5547999235475?text=' + quote(msg, safe='')

# =============== 1. ORÇAMENTO SEM CUSTO (o que sobrou) ===============
# ilustração da home (conversa de WhatsApp)
R(1, 'index.html', '<rect x="46" y="158" width="206" height="26" rx="10" fill="#EEF1F4"/><text x="58" y="175" class="hw-t">Já vi pela foto. Amanhã, 9h?</text>',
     '<rect x="46" y="158" width="236" height="26" rx="10" fill="#EEF1F4"/><text x="58" y="175" class="hw-t">Te mando o orçamento sem custo.</text>')
R(1, 'index.html', '>01 · foto no WhatsApp<', '>01 · orçamento no WhatsApp<')
R(1, 'index.html', '>Pelo WhatsApp. Manda a foto da plaqueta (ou da nota do equipamento), uma foto da casa de máquinas e as medidas da piscina. Com isso a gente já consegue te passar o valor.<',
     '>Pelo WhatsApp, sem custo. Manda a foto da plaqueta (ou da nota do equipamento), uma foto da casa de máquinas e as medidas da piscina, que ajudam a gente a identificar o modelo. Quando a foto não basta, a gente combina uma visita.<')
R(1, 'index.html', '<span>Começa por uma foto.</span></h2>', '<span>Pede o orçamento sem custo.</span></h2>')
R(1, 'trocador-de-calor', '<span class="m-only">Parou de esquentar?</span> <span>Começa por uma foto.</span>', '<span class="m-only">Parou de esquentar?</span> <span>Pede o orçamento sem custo.</span>')
R(1, 'troca-de-areia-do-filtro', 'A troca de areia sai sob orçamento, pela foto do filtro e da plaqueta.<',
     'A troca de areia é sob orçamento, sem custo, pedido pelo WhatsApp; a foto do filtro e da plaqueta ajuda a identificar o modelo.<')
# botão principal = "Pedir orçamento sem custo" (o de WhatsApp do topo, inclusive onde ele é o 2º botão)
for p in ALL:
    if not p.endswith('.html') or p.startswith('parceiros/'): continue
    s = cache[p]
    def bt(m):
        if m.group(2) != 'Pedir orçamento sem custo':
            log.append((1, m.group(2), 'Pedir orçamento sem custo', [p.replace('/index.html', '') or '/']))
        return m.group(1) + 'Pedir orçamento sem custo</a>'
    cache[p] = re.sub(r'(<a class="btn btn-(?:lar|ghost)"\s+href="https://wa\.me/[^"]*" data-wa="hero"[^>]*>(?:<svg.*?</svg>)?)([^<]*)</a>', bt, s, flags=re.S)
# /quanto-custa/: como pedir, o que mandar e quando precisa visita
Q = 'quanto-custa'
R(1, Q, '<h3>A foto ajuda a identificar</h3><p>A foto da plaqueta, do equipamento ou da casa de máquinas serve pra gente identificar o modelo ou o equivalente. O preço vem no orçamento.</p>',
     '<h3>O que mandar</h3><p>Se puder, a foto da plaqueta, do equipamento, da casa de máquinas e do quadro. A foto serve pra gente identificar o modelo ou o equivalente. Quando ela não basta, a gente combina uma visita.</p>')
R(1, Q, '<h3>Orçamento antes de agendar</h3><p>A gente manda o orçamento com a mão de obra e o deslocamento, quando houver. Se no dia aparecer algo diferente, a gente fala antes de fazer. Mão de obra com 90 dias de garantia.</p>',
     '<h3>Orçamento antes de agendar</h3><p>A gente manda o orçamento com o preço a partir de, o que entra e o deslocamento, quando houver. Se no dia aparecer algo diferente, a gente fala antes de fazer. Mão de obra com 90 dias de garantia.</p>')
R(1, Q, '<p class="eyebrow" style="color:var(--mar)">Orçamento sem custo</p>\n    <h2>Como funciona o orçamento.</h2>\n    <div class="steps flowing">',
     '<p class="eyebrow" style="color:var(--mar)">Orçamento sem custo</p>\n    <h2>Como funciona o orçamento.</h2>\n    <p class="lead">O orçamento não tem custo e é pedido pelo WhatsApp. A foto é só uma ajuda pra gente identificar o equipamento; o preço vem no orçamento. Quando a foto não basta, a gente combina uma visita.</p>\n    <div class="steps flowing">')

# =============== 2. TOPO PELAS DORES ===============
H = 'index.html'
R(2, H, '>Bomba de calor, motobomba, filtro, iluminação e comandos: a gente instala o que é novo, conserta o que parou e revisa o que está funcionando. Atendimento técnico em Itapema e região.<',
     '>Piscina fria, motor queimado ou equipamento comprado pela internet esperando instalação? A gente indica o modelo certo, instala e faz a manutenção, com 90 dias de garantia na mão de obra. Atendimento técnico em Itapema e região.<')
R(2, H, 'data-ev="cta_manutencao_trocador">Manutenção de bomba de calor →</a>', 'data-ev="cta_manutencao_trocador">Piscina fria? →</a>')
R(2, H, '<b>Parou ou queimou?</b><span class="hp-d">Manda a foto da plaqueta que a gente te diz se vale consertar ou trocar.</span>',
     '<b>Motor queimou? Piscina parada?</b><span class="hp-d">Manda a foto da plaqueta que a gente identifica a motobomba equivalente.</span>')
R(2, H, '<b>Equipamento novo?</b><span class="hp-d">Já comprou? A gente instala, testa tudo e te mostra como usar.</span>',
     '<b>Comprou pela internet e ninguém instala?</b><span class="hp-d">A gente instala, testa tudo e te mostra como usar.</span>')
MV = 'Olá! Quero fazer a revisão do equipamento da piscina. Vou mandar a foto.'
MN = 'Olá! Minha bomba de calor não está esquentando a piscina.'
R(2, H, f'href="{WA(MV)}" data-wa="caminho_comprou" data-msg="{MV}">', f'href="{WA(MN)}" data-wa="caminho_comprou" data-msg="{MN}">')
R(2, H, '<b>Hora da revisão?</b><span class="hp-d">A gente revisa qualquer marca, mesmo que outra empresa tenha instalado.</span>',
     '<b>Piscina fria?</b><span class="hp-d">Bomba de calor que não esquenta, de qualquer marca: a gente descobre o motivo e conserta.</span>')
R(2, H, '<span class="caso-t"><b>Parou ou queimou</b><small>Manda a foto da plaqueta</small></span>', '<span class="caso-t"><b>Motor queimou</b><small>A gente identifica o equivalente</small></span>')
R(2, H, '<span class="caso-t"><b>Chegou equipamento novo</b><small>A gente confere e instala</small></span>', '<span class="caso-t"><b>Comprou pela internet</b><small>A gente instala</small></span>')
MR = 'Oi! Quero agendar uma revisão.'
MF = 'Oi! Minha piscina está fria, a bomba de calor não esquenta.'
R(2, H, f'href="{WA(MR)}" data-wa="caso_revisao" data-msg="{MR}">', f'href="{WA(MF)}" data-wa="caso_revisao" data-msg="{MF}">')
R(2, H, '<span class="caso-t"><b>Hora da revisão</b><small>Qualquer marca</small></span>', '<span class="caso-t"><b>Piscina fria</b><small>Bomba de calor que não esquenta</small></span>')
R(2, H, '<p class="eyebrow">Serviços</p>\n    <h2>O que a Fluxa instala e mantém.</h2>\n    <p class="lead">Pode ser de qualquer marca e pode ter sido instalado por outra empresa.',
     '<p class="eyebrow">Serviços</p>\n    <h2>O que parou na sua piscina?</h2>\n    <p class="lead">Não sabe qual modelo comprar? A gente indica o certo. Pode ser de qualquer marca e pode ter sido instalado por outra empresa.')
R(2, H, '<h3>Bomba de calor</h3><p>A gente te ajuda a escolher a potência, instala e cuida da manutenção, seja inverter ou on/off. É ela que deixa a piscina boa de usar fora do verão.</p>',
     '<h3>Bomba de calor</h3><p>Piscina fria ou aquecedor que não esquenta? A gente descobre o motivo e conserta. Se vai comprar, ajuda a escolher a potência e instala, seja inverter ou on/off. É ela que deixa a piscina boa de usar fora do verão.</p>')
R(2, H, '<h3>Motobomba e filtro</h3><p>Motobomba queimou? A gente vê se compensa consertar ou trocar. Também instala bomba e filtro novos e troca a carga, sempre com a vazão certa pro tamanho da sua piscina.</p>',
     '<h3>Motobomba e filtro</h3><p>Motor queimou e a piscina parou? A gente vê se compensa consertar ou trocar e indica a motobomba equivalente. Filtro perdendo pressão ou pedindo retrolavagem toda hora? A gente troca a carga ou o filtro, sempre com a vazão certa pro tamanho da sua piscina.</p>')
R(2, H, '<b>Bomba de calor</b><small>Inverter e on/off: escolha, instalação e manutenção.</small>', '<b>Bomba de calor</b><small>Piscina fria? Manutenção, escolha e instalação.</small>')
R(2, H, '<b>Motobomba e filtro</b><small>Troca, instalação e conserto, na vazão certa.</small>', '<b>Motobomba e filtro</b><small>Motor queimou? Troca e conserto na vazão certa.</small>')
R(2, H, '<h3>Comprou o equipamento? A gente instala.</h3>', '<h3>Comprou pela internet e ninguém instala? A gente instala.</h3>')
# serviços
T = 'trocador-de-calor'
R(2, T, '<p class="hero-display sm">Água quente<br><span>o ano todo.</span></p>', '<p class="hero-display sm">Piscina fria?<br><span>A gente resolve.</span></p>')
R(2, T, '>Se a sua parou de esquentar, a gente descobre o motivo e conserta. Se ainda vai comprar, usa o simulador aqui embaixo pra saber a potência e leva o resultado pra loja. Antes de instalar, a gente confere tudo no local.<',
     '>Piscina fria ou bomba de calor que não esquenta? A gente descobre o motivo e conserta, de qualquer marca. Se ainda vai comprar, usa o simulador aqui embaixo pra saber a potência e a gente indica o modelo certo, pra você não errar na compra. Antes de instalar, a gente confere tudo no local.<')
R(5, T, '<p class="hero-price">Instalação de bomba de calor a partir de R$ 1.490, com material de instalação incluso · orçamento sem custo pelo WhatsApp · <a',
     '<p class="hero-price">Manutenção de bomba de calor a partir de R$ 495 · instalação de bomba de calor a partir de R$ 1.490, com material de instalação incluso · orçamento sem custo pelo WhatsApp · <a')
M = 'bomba-e-filtro'
R(2, M, '<p class="hero-display sm">Bomba parou?<br><span>Manda a plaqueta.</span></p>', '<p class="hero-display sm">Motor queimou?<br><span>Manda a plaqueta.</span></p>')
R(2, M, '>Motobomba queimou, filtro cansou ou chegou equipamento novo? Pela foto da plaqueta a gente descobre o modelo equivalente, te diz o que comprar e instala. E, quando o conserto compensa, a gente conserta em vez de trocar.<',
     '>Motor da piscina queimou e a piscina parou? Filtro perdendo pressão ou pedindo retrolavagem toda hora? Manda a foto da plaqueta que a gente identifica a motobomba equivalente, indica o modelo certo e instala. E, quando o conserto compensa, a gente conserta em vez de trocar.<')
R(5, M, '<p class="hero-price">Instalação de motobomba a partir de R$ 265, com material de instalação incluso · orçamento sem custo pelo WhatsApp · <a',
     '<p class="hero-price">Instalação de motobomba a partir de R$ 265 e troca de filtro a partir de R$ 435, com material de instalação incluso · orçamento sem custo pelo WhatsApp · <a')
S = 'sauna-e-spa'
R(2, S, '>A gente instala e faz a manutenção do gerador de vapor, do aquecedor da sauna seca, do comando e dos equipamentos do spa. Pode ser equipamento novo, uma troca ou um que parou.<',
     '>Sauna que não esquenta, gerador de vapor parado ou equipamento novo esperando instalação? A gente instala e faz a manutenção do gerador de vapor, do aquecedor da sauna seca, do comando e dos equipamentos do spa, e indica o modelo certo pro tamanho da sala.<')
R(2, [S, 'gerador-de-cloro-e-led'], '<p class="hero-price">Orçamento sem custo, pedido pelo WhatsApp · <a', '<p class="hero-price">Orçamento sem custo, pedido pelo WhatsApp · 90 dias de garantia na mão de obra · <a')
C = 'gerador-de-cloro-e-led'
R(2, C, '>A gente instala e programa o gerador de cloro, troca ou instala o LED e monta o quadro que liga cada equipamento na hora certa.<',
     '>Gerador de cloro dando alerta, LED queimado ou motobomba que não liga na hora? A gente instala e programa o gerador de cloro, troca ou instala o LED e monta o quadro que liga cada equipamento na hora certa.<')
I = 'instalador-de-equipamentos-de-piscina'
R(2, I, '>Já comprou o equipamento? Não tem problema. Pode ser bomba de calor, motobomba, filtro, gerador de cloro ou LED, de qualquer marca e de qualquer loja.',
     '>Comprou o equipamento pela internet e ninguém quer instalar? Não tem problema. Pode ser bomba de calor, motobomba, filtro, gerador de cloro ou LED, de qualquer marca e de qualquer loja.')
F = 'troca-de-areia-do-filtro'
R(2, F, '<p class="hero-display sm">Areia<br><span>do filtro</span></p>', '<p class="hero-display sm">Retrolavagem<br><span>toda hora?</span></p>')

# =============== 3. RELATÓRIO COM FOTOS NO LUGAR CERTO ===============
R(3, '*', '<span>✓ Orçamento sem custo</span><span>✓ Relatório com fotos</span>', '<span>✓ Orçamento sem custo</span><span>✓ A gente indica o modelo certo</span>', excl=NAO_DIFERENCIAL)
R(3, I, '<span>✓ Relatório com fotos</span>', '<span>✓ Orçamento sem custo</span>')
for p in ALL:
    if p in NAO_DIFERENCIAL or not p.endswith('.html'): continue
    s = cache[p]
    s2 = re.sub(r'(<ul class="cta-sel">(?:(?!</ul>).)*?<li>(?:<svg.*?</svg>)?)Relatório com fotos</li>', r'\1A gente indica o modelo certo</li>', s, flags=re.S)
    if s2 != s: cache[p] = s2; log.append((3, 'Relatório com fotos (lista de ✓ do contato final, celular)', 'A gente indica o modelo certo', [p.replace('/index.html', '') or '/']))
R(3, '*', '<p class="hero-price">Orçamento sem custo pelo WhatsApp · relatório com fotos · 90 dias de garantia na mão de obra</p>',
     '<p class="hero-price">Orçamento sem custo pelo WhatsApp · qualquer marca · 90 dias de garantia na mão de obra</p>')
R(3, H, '<h3>Instalado, testado e explicado</h3><p>A gente só vai embora com tudo funcionando e com você sabendo usar. Depois chega o relatório com fotos, e a mão de obra tem 90 dias de garantia.</p>',
     '<h3>Instalado, testado e explicado</h3><p>A gente só vai embora com tudo funcionando e com você sabendo usar, e a mão de obra tem 90 dias de garantia. Não vai estar em casa? A gente manda foto de tudo.</p>')
R(3, H, '<b>3. Instalado e explicado</b><small>Você recebe o relatório com fotos, e a mão de obra tem 90 dias de garantia.</small>',
     '<b>3. Instalado e explicado</b><small>A mão de obra tem 90 dias de garantia. Não vai estar em casa? A gente manda foto de tudo.</small>')
R(3, H, '<h3>Você manda a foto</h3><p>Pode ser da plaqueta, da casa de máquinas ou do equipamento novo. Muitas vezes a foto já mostra boa parte do que a gente precisa saber.</p>',
     '<h3>Você chama no WhatsApp</h3><p>Conta o que está acontecendo. A foto da plaqueta, da casa de máquinas ou do equipamento novo ajuda a gente a identificar o modelo.</p>')
R(3, H, '<b>1. Você manda a foto</b><small>Pode ser da plaqueta, da casa de máquinas ou do equipamento novo.</small>',
     '<b>1. Você chama no WhatsApp</b><small>A foto da plaqueta ajuda a gente a identificar o modelo.</small>')
R(3, 'bombinhas', '>Você recebe o relatório com fotos, para acompanhar mesmo sem estar na cidade.<', '>Não vai estar em casa? A gente manda foto de tudo, pra você acompanhar de longe.<')
R(3, 'governador-celso-ramos', '>A data fica marcada com antecedência, e quem está longe recebe o relatório com fotos.<', '>A data fica marcada com antecedência. Não vai estar em casa? A gente manda foto de tudo.<')
R(3, 'porto-belo', '>A gente testa o serviço e manda o relatório com fotos, que serve também para o dono que está fora.<', '>A gente testa o serviço. Não vai estar em casa? A gente manda foto de tudo.<')
R(3, 'penha', '>A gente resolve na visita, testa e manda o relatório com fotos.<', '>A gente resolve na visita e testa. Não vai estar em casa? A gente manda foto de tudo.<')
R(3, 'navegantes', '>A gente vai uma vez só, com o material certo, testa e manda o relatório com fotos.<', '>A gente vai uma vez só, com o material certo, e testa. Não vai estar em casa? A gente manda foto de tudo.<')

# =============== 4. SEM APELO DE TEMPORADA ===============
R(4, H, ' Vale fazer antes da temporada, quando a piscina mais trabalha.<', ' Vale fazer uma vez por ano, pra pegar o desgaste antes de virar parada.<')
B = 'bombinhas'
R(4, B, 'muita pousada depende da piscina funcionando no verão. Os dois casos pedem a mesma coisa: equipamento revisado antes da temporada.',
     'muita pousada depende da piscina funcionando. Os dois casos pedem a mesma coisa: uma revisão por ano e o equipamento conferido antes de voltar a usar.')
R(4, B, 'para a rotina da temporada, e conferir', 'para a rotina de uso, e conferir')
R(4, B, '>A gente confere antes da temporada, para a água estar quente quando a casa abrir.<', '>A gente confere antes de a casa voltar a ser usada, pra água estar quente quando você chegar.<')
R(4, B, '>A gente revisa a sauna da casa de veraneio ou da pousada antes do verão.<', '>A gente revisa a sauna da casa de veraneio ou da pousada uma vez por ano.<')
R(4, B, '<h3>Fora da alta temporada</h3><p>Troca e revisão marcadas antes do verão, quando o trânsito da península ainda permite agenda folgada.</p>',
     '<h3>Hora combinada</h3><p>Na península, troca e revisão são marcadas com hora combinada, no dia que encaixa na sua agenda.</p>')
R(4, B, 'volta para a rotina da temporada, conferido na revisão.', 'volta para a rotina de uso, conferido na revisão.')
R(4, B, '>O orçamento é sem custo, sem deslocamento à parte, e a data fica fora da alta temporada quando dá.<', '>O orçamento é sem custo, sem deslocamento à parte, e a data é combinada com você.<')
R(4, B, '>Sim. O serviço é marcado num dia sem hóspede usando a piscina, de preferência antes da alta temporada.<', '>Sim. O serviço é marcado num dia sem hóspede usando a piscina, combinado com você.<')
R(4, B, 'e deixar o verão para o que é urgente.', 'e deixar os dias mais cheios para o que é urgente.')
R(4, B, 'No verão, as ruas da península enchem e o trânsito pesa. Sempre que dá, a gente prefere marcar revisão e troca de equipamento fora da alta temporada, com hora combinada,',
     'Na península, o trânsito pesa nos dias mais cheios. Sempre que dá, a gente prefere marcar revisão e troca de equipamento com hora combinada,')
R(4, 'brusque', 'mas trabalha mais horas por causa do uso fora da temporada.', 'mas trabalha mais horas por causa do uso o ano inteiro.')
R(4, 'camboriu', 'a revisão anual evita parada no verão.', 'a revisão anual ajuda a evitar parada.')
G = 'governador-celso-ramos'
R(4, G, '<p class="hero-display sm">Casa de praia<br><span>pronta pro verão.</span></p>', '<p class="hero-display sm">Casa de praia<br><span>com a piscina em dia.</span></p>')
R(4, G, 'com o equipamento que fica parado fora da temporada.', 'com o equipamento que fica parado por semanas.')
R(4, G, '>A gente revisa antes do verão, para a casa de praia abrir com a água no ponto.<', '>A gente revisa antes de a casa voltar a ser usada, pra água estar no ponto quando você chegar.<')
R(4, G, '>A gente revisa a sauna da casa de veraneio antes da temporada.<', '>A gente revisa a sauna da casa de veraneio uma vez por ano.<')
R(4, G, 'Uma revisão por ano, antes da temporada, pega isso cedo.', 'Uma revisão por ano pega isso cedo.')
R(4, 'itapema', 'porque é por ali que costuma começar a falha que aparece no verão.', 'porque é por ali que costuma começar a falha.')
R(4, 'itapema', 'Vale incluir na revisão, antes de virar motobomba parada no meio da temporada.', 'Vale incluir na revisão anual, antes de virar motobomba parada.')
N = 'navegantes'
R(4, N, 'Uma revisão antes da temporada, com teste de vazão e conferência do filtro, evita descobrir isso no primeiro fim de semana de sol.',
     'Uma revisão antes de voltar a usar, com teste de vazão e conferência do filtro, evita descobrir isso no dia em que você chega.')
R(4, N, 'Quem passa o inverno sem usar a piscina e quer tê-la pronta no verão pode combinar a revisão com antecedência.', 'Quem passa meses sem usar a piscina pode combinar a revisão com antecedência.')
R(4, N, '>A gente revisa o LED, o timer e o comando antes da temporada, pra piscina estar pronta quando o calor chegar.<', '>A gente revisa o LED, o timer e o comando uma vez por ano, pra piscina estar pronta quando você quiser usar.<')
R(4, N, 'A gente revisa motobomba e filtro antes do verão, com data combinada.', 'A gente revisa motobomba e filtro antes de voltar a usar, com data combinada.')
R(4, N, '<summary>Minha casa no Gravatá fica fechada. Vocês revisam antes do verão?</summary>', '<summary>Minha casa no Gravatá fica fechada. Vocês revisam antes de voltar a usar?</summary>')
R(4, N, ' Vale marcar antes da alta temporada.<', ' Vale marcar com antecedência.<')
P = 'penha'
R(4, P, '<p class="hero-display sm">Pousada pronta<br><span>pra temporada.</span></p>', '<p class="hero-display sm">Pousada com a<br><span>piscina em dia.</span></p>')
R(4, P, 'Penha recebe muita gente no verão e nas férias. A piscina está', 'Penha tem muita casa de veraneio e pousada. A piscina está')
R(4, P, 'é ter o equipamento funcionando justo quando a cidade enche.', 'é ter o equipamento funcionando quando a casa está cheia.')
R(4, P, 'Uma revisão antes da temporada confere os dois de uma vez.', 'Uma revisão por ano confere os dois de uma vez.')
R(4, P, 'Nas férias, a piscina de pousada funciona quase o dia inteiro, e o filtro satura mais rápido. Uma revisão da carga do filtro antes de dezembro e outra depois do pico costuma bastar para atravessar a temporada sem parada.',
     'Com a pousada cheia, a piscina funciona quase o dia inteiro, e o filtro satura mais rápido. Conferir a carga do filtro nos períodos de mais uso ajuda a evitar parada.')
R(4, P, '>A gente faz a manutenção da sauna da pousada ou da casa antes das férias.<', '>A gente faz a manutenção da sauna da pousada ou da casa uma vez por ano.<')
R(4, P, '>A gente confere o painel, o LED e os comandos antes da temporada, pra nada falhar com a casa cheia.<', '>A gente confere o painel, o LED e os comandos na revisão anual, pra nada falhar com a casa cheia.<')
R(4, P, '<h3>Pousada na temporada</h3>', '<h3>Pousada com hóspede</h3>')
R(4, P, 'a revisão antes do verão confere os dois.', 'a revisão anual confere os dois.')
R(4, P, '<h3>Filtro na alta temporada</h3><p>Com a piscina ligada o dia inteiro nas férias, a carga do filtro satura antes. Uma revisão antes e outra depois do pico costuma bastar.</p>',
     '<h3>Filtro com a casa cheia</h3><p>Com a piscina ligada o dia inteiro, a carga do filtro satura antes. Conferir a carga nos períodos de mais uso ajuda a evitar parada.</p>')
R(4, P, '>Fora da ocupação alta, de preferência antes do verão. A gente combina', '>Fora da ocupação alta. A gente combina')
R(4, 'tijucas', 'Uma revisão antes do verão ajuda a evitar parada justo quando a piscina é mais usada.', 'Uma revisão por ano ajuda a evitar parada.')

# =============== 5. PREÇOS ===============
R(5, '*', '<p class="hero-price">Instalação a partir de R$ 265, já com o material.', '<p class="hero-price">Instalação de motobomba a partir de R$ 265, já com o material.')
R(5, 'codigo-de-erro-bomba-de-calor', '<span class="k">Diagnóstico de bomba de calor</span>', '<span class="k">Manutenção de bomba de calor</span>')
R(5, 'llms.txt', '(motobomba a partir de R$ 265, filtro R$ 435, manutenção de bomba de calor R$ 495, instalação de bomba de calor R$ 1.490;',
     '(instalação de motobomba a partir de R$ 265, troca de filtro a partir de R$ 435, manutenção de bomba de calor a partir de R$ 495, instalação de bomba de calor a partir de R$ 1.490;')

# =============== regras: "motobomba" pro motor, nada de limpeza/obra ===============
for velho, novo in [('Fluxa</a> / Bomba e filtro</p>', 'Fluxa</a> / Motobomba e filtro</p>'), ('>Bomba queimou</a>', '>Motobomba queimou</a>'),
                    ('<b>bomba e filtro de piscina</b>', '<b>motobomba e filtro de piscina</b>'),
                    ('<p class="eyebrow">Bomba queimou ou tá falhando</p>', '<p class="eyebrow">Motobomba queimou ou tá falhando</p>'),
                    ('Duas bombas com o mesmo CV', 'Duas motobombas com o mesmo CV'), ('Bomba de piscina tem cesto', 'Motobomba de piscina tem cesto'),
                    ('Bomba sem pré-filtro', 'Motobomba sem pré-filtro'), ('Bomba e filtro fora de proporção', 'Motobomba e filtro fora de proporção'),
                    ('<summary>Minha bomba queimou.', '<summary>Minha motobomba queimou.'), ('Como sei qual bomba é equivalente', 'Como sei qual motobomba é equivalente'),
                    ('Quanto tempo a bomba deve ficar ligada', 'Quanto tempo a motobomba deve ficar ligada'), ('Quanto custa trocar a bomba da piscina?', 'Quanto custa trocar a motobomba da piscina?'),
                    ('da marca da bomba nova', 'da marca da motobomba nova'), ('da plaqueta da bomba atual', 'da plaqueta da motobomba atual'),
                    ('Fazem manutenção em bomba e filtro', 'Fazem manutenção em motobomba e filtro'), ('Dúvidas sobre bomba e filtro', 'Dúvidas sobre motobomba e filtro'),
                    ('A gente escorva a bomba,', 'A gente escorva a motobomba,'), ('da plaqueta da bomba ou do filtro', 'da plaqueta da motobomba ou do filtro'),
                    ('<b>Troca e instalação de bomba e filtro</b>', '<b>Troca e instalação de motobomba e filtro</b>'), ('<h2>Bomba e filtro de ', '<h2>Motobomba e filtro de '),
                    ('ou bomba fora da medida.', 'ou motobomba fora da medida.'), ('instalação de bomba e filtro, troca de carga', 'instalação de motobomba e filtro, troca de carga'),
                    ('content="Bomba parou? Manda', 'content="Motobomba parou? Manda')]:
    R('motobomba', M, velho, novo)
R('motobomba', 'trocador-de-calor', 'pouca água passando pela bomba ou', 'pouca água passando pela motobomba ou')
R('motobomba', 'llms.txt', '[Bomba e filtro](', '[Motobomba e filtro](')
R('motobomba', 'llms.txt', '): bomba queimada, o que conferir', '): motobomba queimada, o que conferir')
R('motobomba', 'llms.txt', 'troca de bomba queimada', 'troca de motobomba queimada')
R('motobomba', 'llms.txt', 'instalação de bomba e filtro novos', 'instalação de motobomba e filtro novos')
# llms.txt: a regra de não falar de limpeza/obra vale pra texto de venda; aqui fica uma linha neutra (pedido do Marcos)
NEUTRO = '## O que a Fluxa não faz\nA Fluxa atende só instalação, troca e manutenção de equipamentos de piscina, spa e sauna. Não faz limpeza nem construção de piscina.\n\n'
R('regras', 'llms.txt', '## O que a Fluxa não faz\n- Limpeza de piscina.\n- Construção ou reforma de piscina.\n\n', NEUTRO)
if NEUTRO not in cache['llms.txt']:  # versão em que a seção já tinha sido removida
    cache['llms.txt'] = cache['llms.txt'].replace('## Onde atende\n', NEUTRO + '## Onde atende\n', 1)
R(5, Q, '<title>Quanto custa instalar equipamento de piscina: a partir de R$ 265 | Fluxa</title>', '<title>Quanto custa: instalação de motobomba a partir de R$ 265 | Fluxa</title>')
R(5, Q, '<meta property="og:title" content="Quanto custa: a partir de R$ 265 · Fluxa">', '<meta property="og:title" content="Quanto custa: instalação de motobomba a partir de R$ 265 · Fluxa">')

# =============== grava + FAQPage (JSON-LD) = HTML + lastmod ===============
def txt(h): return html.unescape(re.sub(r'<[^>]+>', '', h)).strip()
RENOMEADAS = {'Minha bomba queimou. Dá pra consertar ou tem que trocar?': 'Minha motobomba queimou. Dá pra consertar ou tem que trocar?',
              'Como sei qual bomba é equivalente à minha?': 'Como sei qual motobomba é equivalente à minha?',
              'Quanto tempo a bomba deve ficar ligada por dia?': 'Quanto tempo a motobomba deve ficar ligada por dia?',
              'Quanto custa trocar a bomba da piscina?': 'Quanto custa trocar a motobomba da piscina?',
              'Fazem manutenção em bomba e filtro que outra empresa instalou?': 'Fazem manutenção em motobomba e filtro que outra empresa instalou?',
              'Minha casa no Gravatá fica fechada. Vocês revisam antes do verão?': 'Minha casa no Gravatá fica fechada. Vocês revisam antes de voltar a usar?'}
mudou = []
for p in ALL:
    s = cache[p]
    if p.endswith('.html'):
        pares = [(txt(q), txt(a)) for q, a in re.findall(r'<details><summary>(.*?)</summary>(.*?)</details>', s, re.S)]
        vis = dict(pares)
        def fix(m):
            d = json.loads(m.group(1)); mud = False
            for o in (d if isinstance(d, list) else [d]):
                if o.get('@type') != 'FAQPage': continue
                for q in o['mainEntity']:
                    if q['name'] not in vis and q['name'] in RENOMEADAS and RENOMEADAS[q['name']] in vis:
                        q['name'] = RENOMEADAS[q['name']]; mud = True
                    if q['name'] not in vis:   # pergunta renomeada: casa pela resposta igual
                        for qq, aa in pares:
                            if aa == q['acceptedAnswer']['text'] or qq.split('?')[0][:25] == q['name'].split('?')[0][:25]:
                                q['name'] = qq; mud = True; break
                    a = vis.get(q['name'])
                    if a is not None and a != q['acceptedAnswer']['text']: q['acceptedAnswer']['text'] = a; mud = True
            return m.group(0) if not mud else '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + '</script>'
        s = re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, s, flags=re.S)
    if s != antes[p]: mudou.append(p)
    open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)

# lastmod: só das páginas cujo conteúdo mudou em relação à última versão publicada (lista em argv[2], opcional)
HOJE = '2026-11-29'
alteradas = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else set()
sm = open(os.path.join(SITE, 'sitemap.xml'), encoding='utf-8').read()
for p in alteradas:
    url = 'https://www.fluxapiscinas.com.br/' + ('' if p == 'index.html' else p.replace('index.html', ''))
    sm, k = re.subn(r'(<loc>%s</loc><lastmod>)[^<]*' % re.escape(url), r'\g<1>' + HOJE, sm)
open(os.path.join(SITE, 'sitemap.xml'), 'w', encoding='utf-8').write(sm)
import xml.dom.minidom; xml.dom.minidom.parse(os.path.join(SITE, 'sitemap.xml'))

for ponto, v, n, ps in log: print(f'[{ponto}] {", ".join(ps)}\n   ANTES: {v.replace(chr(10)," ")}\n   DEPOIS: {n.replace(chr(10)," ")}')
for x in problemas: print('NÃO ACHEI', x)
print('arquivos alterados nesta rodada:', len(mudou))
