"""Revisão 4 · parte 2 (textos em tom de conversa). Cada troca é texto antigo exato -> texto novo.
Idempotente (se o novo já está lá, pula). Rodar DEPOIS de revisao4-design.py. No fim, sincroniza as
respostas do FAQPage (JSON-LD) com o HTML. Uso: python3 revisao4-textos.py <site_dir>  (29/11/2026)"""
import sys, os, re, json, html
SITE = sys.argv[1]
ALL = sorted(os.path.relpath(os.path.join(r, f), SITE) for r, _, fs in os.walk(SITE) for f in fs if f.endswith('.html'))
CID = ['itapema', 'balneario-camboriu', 'camboriu', 'itajai', 'navegantes', 'porto-belo', 'bombinhas', 'tijucas',
       'governador-celso-ramos', 'penha', 'balneario-picarras']
cache = {p: open(os.path.join(SITE, p), encoding='utf-8').read() for p in ALL}
feitos, problemas = set(), []

def pg(x):
    if x == '*': return ALL
    return [y if y.endswith('.html') else y + '/index.html' for y in (x if isinstance(x, list) else [x])]

def R(n, onde, velho, novo):
    """troca fora dos <script>; n = número do item na lista do Marcos (0 = fora da lista, 'jeito de escrever')."""
    total = 0
    for p in pg(onde):
        s = cache[p]
        partes = re.split(r'(<script.*?</script>)', s, flags=re.S)
        if any(novo in x for i, x in enumerate(partes) if i % 2 == 0): total += 1; continue  # já aplicado
        k = sum(x.count(velho) for i, x in enumerate(partes) if i % 2 == 0)
        if k:
            partes = [x.replace(velho, novo) if i % 2 == 0 else x for i, x in enumerate(partes)]
            cache[p] = ''.join(partes); total += k
    if total: feitos.add(n)
    else: problemas.append((n, onde, velho[:70]))

# ---------------- BLOCOS QUE SE REPETEM ----------------
R(1, '*', '<h2>Antes de chamar.</h2>', '<h2>O que mais perguntam pra gente.</h2>')
R(2, '*', '>Não achou a sua? Pergunta direto.<', '>Não achou a sua dúvida? Pergunta no WhatsApp que a gente responde.<')
R(3, '*', '>As perguntas que mais chegam no WhatsApp. Não achou a sua?<', '>São as perguntas que mais chegam no WhatsApp. Se a sua não estiver aqui, é só perguntar.<')
R(4, '*', '>Sim. 90 dias de garantia na mão de obra, contados da data do serviço. Defeito do equipamento segue a garantia do fabricante.<',
  '>Tem. A mão de obra tem 90 dias de garantia, contados a partir do dia do serviço. Se o problema for defeito do próprio equipamento, quem cobre é a garantia do fabricante, e o nosso relatório com fotos ajuda você a acionar.<')
R(5, '*', '>Itapema, Balneário Camboriú, Camboriú, Porto Belo e Bombinhas com a ida inclusa. Itajaí e Navegantes com o deslocamento informado antes, no orçamento.<',
  '>A base é em Itapema. Em Itapema, Balneário Camboriú, Camboriú, Porto Belo e Bombinhas a ida já está no valor. Em Itajaí e Navegantes o deslocamento entra no orçamento, e você fica sabendo antes de fechar.<')
R(6, '*', '>A partir de R$ 265, com material de instalação · valor fechado pela foto · <a',
  '>Instalação a partir de R$ 265, já com o material. Pela foto, o valor sai fechado antes de a gente ir. · <a')
R(7, '*', '>Do equipamento, da plaqueta ou da casa de máquinas, com o bairro.<',
  '>Manda uma foto do equipamento ou da casa de máquinas e diz em que bairro fica. Com isso a gente já te responde com o próximo passo.<')
R(8, '*', '>Do painel, da plaqueta e da casa de máquinas, com o bairro e a cidade.<',
  '>Uma foto do painel, da plaqueta e da casa de máquinas, e o bairro. Com isso a gente já começa o diagnóstico antes de ir.<')
R(9, '*', '>Ou escolha o seu caso<', '>Ou escolha o que está acontecendo:<')
R(10, '*', '<h3>Manda a foto</h3>', '<h3>Você manda a foto</h3>')
R(11, '*', '<h3>Valor antes de ir</h3>', '<h3>A gente passa o valor antes</h3>')
R(12, '*', '<h3>Feito e explicado</h3>', '<h3>A gente faz e te explica</h3>')

# ---------------- HOME ----------------
H = 'index.html'
R(13, H, '>Bomba de calor, motobomba, filtro, iluminação, painéis e comandos. Atendimento técnico em Itapema e região.<',
  '>Bomba de calor, motobomba, filtro, iluminação e comandos: a gente instala o que é novo, conserta o que parou e revisa o que está funcionando. Atendimento técnico em Itapema e região.<')
R(14, H, '<span class="hp-d">Manda a foto da plaqueta: a gente diz se tem conserto.</span>', '<span class="hp-d">Manda a foto da plaqueta que a gente te diz se vale consertar ou trocar.</span>')
R(15, H, '<span class="hp-d">A gente confere no local, instala, testa e explica.</span>', '<span class="hp-d">Já comprou? A gente instala, testa tudo e te mostra como usar.</span>')
R(16, H, '<span class="hp-d">Qualquer marca, mesmo que a instalação não tenha sido nossa.</span>', '<span class="hp-d">A gente revisa qualquer marca, mesmo que outra empresa tenha instalado.</span>')
R(17, H, '>Qualquer marca, mesmo que a instalação não tenha sido nossa. Pequenos reparos e rearranjos de hidráulica entram junto quando o equipamento precisa.<',
  '>Pode ser de qualquer marca e pode ter sido instalado por outra empresa. Se o equipamento precisar de um ajuste na hidráulica pra funcionar bem, a gente já resolve no mesmo serviço.<')
R(18, H, '>Aquecimento de piscina com bomba de calor (trocador de calor) inverter e on/off: dimensionamento, instalação e manutenção.<',
  '>A gente te ajuda a escolher a potência, instala e cuida da manutenção, seja inverter ou on/off. É ela que deixa a piscina boa de usar fora do verão.<')
R(19, H, '>Troca de motobomba queimada, instalação de bomba e filtro novos, troca de carga e conserto, com a vazão certa pro tamanho da piscina.<',
  '>Motobomba queimou? A gente vê se compensa consertar ou trocar. Também instala bomba e filtro novos e troca a carga, sempre com a vazão certa pro tamanho da sua piscina.<')
R(20, H, '>Instalação e manutenção de sauna a vapor e sauna seca residencial. No spa, a gente instala os equipamentos (motobomba, aquecedor, filtro) e retira pra manutenção.<',
  '>Sauna a vapor ou seca, em casa: a gente instala o gerador ou o aquecedor e faz a manutenção. No spa, cuida dos equipamentos: motobomba, aquecedor e filtro.<')
R(21, H, '>Instalação de gerador de cloro (sal), iluminação LED, quadro de comando, timer e controle pelo celular.<',
  '>Gerador de cloro, LED e o quadro que liga cada coisa na hora certa. Quando o equipamento permite, dá pra controlar tudo pelo celular.<')
R(22, H, '>Bomba de calor, motobomba, filtro, gerador de cloro e LED de qualquer marca, comprados onde você preferir. Com material de hidráulica e elétrica incluso.<',
  '>Já comprou o seu equipamento? Não tem problema: pode ser de qualquer marca e de qualquer loja. A gente instala com o material de hidráulica e elétrica incluso, testa tudo e te explica como funciona.<')
R(23, H, '>Da plaqueta, da casa de máquinas ou do equipamento que vai ser instalado.<',
  '>Pode ser da plaqueta, da casa de máquinas ou do equipamento novo. Muitas vezes a foto já mostra boa parte do que a gente precisa saber.<')
R(24, H, '<h3>Orçamento antes de tudo</h3>', '<h3>A gente passa o valor antes</h3>')
R(24, H, '>A gente avalia e manda o orçamento pelo WhatsApp. Se precisar ver no local, combina a visita.<',
  '>Com a foto, a gente avalia e manda o orçamento pelo WhatsApp. Se precisar ver de perto, combina uma visita com você.<')
R(25, H, '<h3>Instalado e testado</h3>', '<h3>Instalado, testado e explicado</h3>')
R(25, H, '>Funcionando, organizado e explicado. Você recebe o relatório com fotos, e a mão de obra tem 90 dias de garantia.<',
  '>A gente só vai embora com tudo funcionando e com você sabendo usar. Depois chega o relatório com fotos, e a mão de obra tem 90 dias de garantia.<')
R(0, H, '<b>1. Manda a foto</b><small>Da plaqueta, da casa de máquinas ou do equipamento.</small>',
  '<b>1. Você manda a foto</b><small>Pode ser da plaqueta, da casa de máquinas ou do equipamento novo.</small>')
R(26, H, '<b>2. Recebe o orçamento</b><small>A gente avalia e manda pelo WhatsApp, antes de qualquer visita.</small>',
  '<b>2. A gente passa o valor antes</b><small>Pela foto, a gente avalia e manda o orçamento no WhatsApp, antes de qualquer visita.</small>')
R(27, H, '<b>3. Instalado e testado</b><small>Relatório com fotos e 90 dias de garantia na mão de obra.</small>',
  '<b>3. Instalado e explicado</b><small>Você recebe o relatório com fotos, e a mão de obra tem 90 dias de garantia.</small>')
R(28, H, '>Base em Itapema. Quanto mais longe, mais a gente concentra em instalação e troca de equipamento, organizando por dia de rota.<',
  '>A base é em Itapema. Nas cidades mais distantes, a gente organiza os atendimentos por dia de rota e foca em instalação e troca de equipamento.<')
R(29, H, '>Sim. Manda a foto do equipamento ou da plaqueta no WhatsApp: a gente confere se ele serve pra sua piscina e agenda a instalação.<',
  '>Sim, é um dos pedidos mais comuns. Manda a foto do equipamento ou da plaqueta no WhatsApp: a gente confere se ele serve pra sua piscina e já combina a instalação.<')
R(30, H, '>Manda a foto da plaqueta: a gente diz se compensa consertar ou trocar. Se for trocar, passa a especificação do equivalente e instala.<',
  '>Muitas vezes tem. Pela foto da plaqueta a gente já consegue dizer se vale mais a pena consertar ou trocar. Se for trocar, a gente te passa qual modelo equivalente comprar e faz a instalação.<')
R(31, H, '>Sim. Bomba de calor, motobomba, filtro, sauna, gerador de cloro, LED e painéis e comandos, mesmo que a instalação não tenha sido nossa.<',
  '>Sim. Não importa quem instalou: a gente olha como está, resolve o que precisa e registra tudo no relatório com fotos.<')
R(32, H, '>Quando a foto não basta, a gente combina a visita e passa as condições antes, pelo WhatsApp.<',
  '>Quando só a foto não dá pra entender o problema, a gente combina uma visita. Antes de ir, você já fica sabendo pelo WhatsApp como funciona e quanto custa.<')
R(33, '*', '>Sim. O serviço tem 90 dias de garantia, contados da data do serviço, e cobre a mão de obra executada pela Fluxa. Defeito do equipamento segue a garantia do fabricante. Mau uso e intervenção de terceiros ficam fora.<',
  '>Sim. A mão de obra tem 90 dias de garantia, contados do dia do serviço. Se o defeito for do próprio equipamento, vale a garantia do fabricante, e o relatório com fotos ajuda você a acionar. Mau uso e conserto feito por outra pessoa depois do nosso ficam de fora.<')
R(34, '*', '>Pix, cartão de débito e cartão de crédito, com opção de parcelar no cartão.<', '>Pix, débito ou crédito. No crédito dá pra parcelar.<')
R(35, '*', '>Sim. A Fluxa emite nota fiscal de serviço.<', '>Sim, todo serviço sai com nota fiscal.<')
R(36, H, '>A data é combinada pelo WhatsApp, logo depois que o valor estiver fechado.<',
  '>Assim que o valor estiver fechado, a gente combina a data com você pelo WhatsApp, conforme a agenda e o dia de rota da sua cidade.<')
R(37, H, '>Por isso a gente confere antes, pela foto. Se não servir, a gente avisa antes de ir e passa a especificação do equivalente.<',
  '>Por isso a gente confere antes, pela foto. Se não servir, você fica sabendo antes da visita e já recebe a indicação de um modelo que serve.<')
R(38, H, '>Sim. A revisão confere elétrica, hidráulica, vazão e funcionamento do equipamento, e você recebe o relatório com fotos.<',
  '>Sim. Na revisão a gente olha a parte elétrica, a hidráulica, a vazão e o funcionamento do equipamento, e você recebe tudo num relatório com fotos. Vale fazer antes da temporada, quando a piscina mais trabalha.<')
R(39, H, '>Sim. Sauna a vapor e sauna seca residencial: gerador de vapor, aquecedor e comando.<',
  '>Sim, de sauna a vapor e de sauna seca em casa. A gente instala e faz a manutenção do gerador de vapor, do aquecedor e do comando.<')
R(40, H, '>Manda no WhatsApp a foto da plaqueta ou da nota do equipamento, uma foto da casa de máquinas e as medidas da piscina.<',
  '>Pelo WhatsApp. Manda a foto da plaqueta (ou da nota do equipamento), uma foto da casa de máquinas e as medidas da piscina. Com isso a gente já consegue te passar o valor.<')
R(41, H, '<span class="d-only">Parou, chegou equipamento novo ou é hora da revisão? </span><span>Manda a foto.</span>',
  '<span class="d-only">Parou, chegou equipamento novo ou é hora de revisar? </span><span>Começa por uma foto.</span>')
R(42, H, '<span class="d-only">Da plaqueta, da casa de máquinas ou do equipamento. </span>A gente responde com o próximo passo.',
  '<span class="d-only">Uma foto da plaqueta, do equipamento ou da casa de máquinas já basta pra começar. </span>A gente olha e te responde com o que fazer.')
# jeito de escrever (FAQ da home fora da lista)
R(0, H, '>Sim. Bomba de calor, motobomba, filtro, sauna, equipamentos de spa, gerador de cloro, LED e painéis e comandos, de qualquer marca.<',
  '>Sim. Bomba de calor, motobomba, filtro, sauna, equipamento de spa, gerador de cloro, LED, painéis e comandos: a gente atende qualquer marca.<')
R(0, H, '>Todos os serviços em Itapema, Balneário Camboriú, Camboriú, Itajaí, Navegantes, Porto Belo e Bombinhas. Instalação, troca e manutenção de equipamento também em Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque, por dia de rota.<',
  '>Em Itapema, Balneário Camboriú, Camboriú, Itajaí, Navegantes, Porto Belo e Bombinhas a gente faz todos os serviços. Em Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque, a gente instala, troca e faz manutenção de equipamento por dia de rota.<')

# ---------------- BOMBA DE CALOR ----------------
B = 'trocador-de-calor'
R(43, B, '>Parou de esquentar? A gente faz a manutenção. Vai instalar uma bomba de calor? Simula a potência e leva o resultado pra sua loja. A gente confere no local antes da instalação.<',
  '>Se a sua parou de esquentar, a gente descobre o motivo e conserta. Se ainda vai comprar, usa o simulador aqui embaixo pra saber a potência e leva o resultado pra loja. Antes de instalar, a gente confere tudo no local.<')
R(44, B, '>Piscina aquecida não é luxo de verão. Coloque as medidas e veja a faixa de potência. Leve essa faixa pro vendedor. Se quiser, a gente confirma no local o que a simulação não enxerga: vento, sombra, distância, rede elétrica e uso.<',
  '>Piscina aquecida não é luxo de verão. Coloca as medidas da sua piscina e veja a faixa de potência indicada, pra chegar na loja sabendo o que pedir. O simulador não enxerga vento, sombra, distância e a rede elétrica da casa: se quiser, a gente confirma isso no local.<')
R(45, B, '>De qualquer marca. A instalação é o que define se ela entrega o que promete.<',
  '>Pode ser de qualquer marca. Bomba de calor bem escolhida mas mal instalada costuma esquentar menos e gastar mais, por isso a instalação pesa tanto quanto o modelo.<')
R(46, B, '>Procurando instalador de bomba de calor? A Fluxa instala de qualquer marca, comprada onde você preferir. <a',
  '>Procurando quem instale a sua bomba de calor? A Fluxa instala de qualquer marca, comprada em qualquer loja. <a')
R(47, B, '>Manda a foto ou a plaqueta. A gente confere potência, vazão da bomba e o espaço na casa de máquinas.<',
  '>Pela foto ou pela plaqueta, a gente vê se a potência serve, se a motobomba dá a vazão que ela pede e se tem espaço na casa de máquinas.<')
R(48, B, '>Ligação em by-pass com registro, circuito elétrico próprio e posição com ventilação livre.<',
  '>Ela entra num by-pass com registro, ganha um circuito elétrico só dela e fica num lugar com ventilação livre, que é o que precisa pra render.<')
R(49, B, '>Temperatura, timer da bomba e capa térmica ajustados juntos. Você recebe o relatório com fotos.<',
  '>A gente ajusta a temperatura e o timer da motobomba pra trabalharem juntos, te mostra como usar e manda o relatório com fotos.<')
R(50, B, '>Manutenção de bomba de calor de qualquer marca, mesmo que a instalação não tenha sido nossa. Os sinais mais comuns:<',
  '>A gente faz manutenção de qualquer marca, mesmo que outra empresa tenha instalado. Estes são os sinais que mais aparecem:<')
R(51, B, '>Evaporador sujo, vazão baixa da bomba ou piscina sem capa térmica.<',
  '>Pode ser o evaporador sujo, pouca água passando pela bomba ou a piscina perdendo calor à noite por estar sem capa.<')
R(52, B, '>Pode ser fluxo de água, sensor ou programação.<', '>Costuma ser pouca água passando, um sensor com problema ou a programação. A foto do painel já ajuda a investigar.<')
R(53, B, '>Dreno entupido ou falha no degelo. Vale olhar antes de virar problema maior.<', '>Costuma ser o dreno entupido ou o degelo falhando. Vale olhar logo, antes que vire um problema maior.<')
R(54, B, '<span class="d-only">Parou de esquentar, é hora da revisão ou chegou equipamento novo?</span><span class="m-only">Parou de esquentar?</span> <span>Manda a foto.</span>',
  '<span class="d-only">Parou de esquentar ou vai instalar?</span><span class="m-only">Parou de esquentar?</span> <span>Começa por uma foto.</span>')
R(55, B, '>Do equipamento, do painel ou da casa de máquinas, com as medidas da piscina.<',
  '>Manda uma foto do painel ou da casa de máquinas e as medidas da piscina. A gente responde com o que fazer e quanto custa.<')

# ---------------- MOTOBOMBA E FILTRO ----------------
M = 'bomba-e-filtro'
R(56, M, '>Motobomba queimada, filtro saturado ou equipamento novo: a gente identifica o equivalente pela plaqueta, passa a especificação e instala. Conserto de motor de piscina quando compensa.<',
  '>Motobomba queimou, filtro cansou ou chegou equipamento novo? Pela foto da plaqueta a gente descobre o modelo equivalente, te diz o que comprar e instala. E, quando o conserto compensa, a gente conserta em vez de trocar.<')
R(57, M, '>Se aparecer algum desses sinais, manda a foto da plaqueta e um vídeo curto do barulho.<',
  '>Se aparecer algum desses sinais, manda a foto da plaqueta e um vídeo curto do barulho. Quanto antes a gente olhar, maior a chance de dar pra consertar.<')
R(58, M, '>Motor trabalhando no limite, ventilação ruim ou tensão errada.<', '>Costuma ser o motor trabalhando no limite, pouca ventilação ou tensão errada na ligação.<')
R(59, M, '>Selo mecânico gasto. Se a água chega no motor, ele queima.<', '>É sinal de selo mecânico gasto. Se a água chegar no motor, ele queima, então vale trocar o selo logo.<')
R(60, M, '>Comprada na loja de sua preferência. A gente confere antes se ela combina com o filtro e com a piscina.<',
  '>Pode ter comprado em qualquer loja. Antes de instalar, a gente confere se ela combina com o seu filtro e com o tamanho da piscina.<')
R(61, M, '>Pela foto ou pela plaqueta: vazão, tensão, conexões e o espaço na casa de máquinas.<',
  '>Pela foto ou pela plaqueta, a gente confere a vazão, a tensão, as conexões e se ela cabe na casa de máquinas.<')
R(62, M, '>Uniões e registros pra facilitar manutenção futura, e ligação elétrica com proteção.<',
  '>A gente coloca uniões e registros, que facilitam qualquer manutenção no futuro, e faz a ligação elétrica com proteção.<')
R(63, M, '>Escorva, conferência de vazamento e timer programado. Você recebe o relatório com fotos.<',
  '>A gente escorva a bomba, confere se não tem vazamento, programa o timer e te mostra como usar. Depois chega o relatório com fotos.<')
R(64, M, '>Troca de areia ou carga, troca de válvula seletora e filtro novo dimensionado pra sua piscina. Sinais de que está na hora de olhar:<',
  '>A gente troca a areia ou a carga, troca a válvula seletora e instala filtro novo do tamanho certo pra sua piscina. Estes sinais mostram que está na hora de dar uma olhada:<')
R(65, M, '<span class="d-only">Parou, chegou equipamento novo ou é hora da revisão?</span><span class="m-only">Parou ou queimou?</span> <span>Manda a plaqueta.</span>',
  '<span class="d-only">Motobomba ou filtro dando problema?</span><span class="m-only">Parou ou queimou?</span> <span>Começa pela plaqueta.</span>')
R(66, M, '>Foto da plaqueta da bomba ou do filtro, com uma foto da casa de máquinas.<',
  '>Manda a foto da plaqueta da bomba ou do filtro e uma da casa de máquinas. É o que a gente precisa pra te responder.<')
R(0, M, '>127 V ou 220 V, monofásica ou trifásica: precisa bater com o quadro da sua casa de máquinas.<',
  '>Pode ser 127 V ou 220 V, monofásica ou trifásica, e precisa bater com o quadro da sua casa de máquinas.<')
R(0, M, '>Diâmetro de entrada e saída (por exemplo, 50 mm). Se for diferente da sua tubulação, a instalação precisa de adaptação.<',
  '>É o diâmetro de entrada e saída (por exemplo, 50 mm). Se for diferente da sua tubulação, a instalação precisa de adaptação.<')

# ---------------- SAUNA E SPA ----------------
S = 'sauna-e-spa'
R(67, S, '>Gerador de vapor, aquecedor de sauna seca, comando e os equipamentos do spa: motobomba, aquecedor e filtro. Equipamento novo, de troca ou parado.<',
  '>A gente instala e faz a manutenção do gerador de vapor, do aquecedor da sauna seca, do comando e dos equipamentos do spa. Pode ser equipamento novo, uma troca ou um que parou.<')
R(68, S, '>A Fluxa instala, troca e faz a manutenção dos equipamentos. A sala da sauna e o spa em si ficam com quem constrói.<',
  '>A Fluxa cuida dos equipamentos: instala, troca e faz a manutenção. A sala da sauna e o spa em si ficam com quem constrói.<')
R(69, S, '>Instalação e troca de gerador de vapor e do comando, com entrada de água, dreno e circuito elétrico próprio pra potência do aparelho.<',
  '>A gente instala ou troca o gerador de vapor e o comando, com entrada de água, dreno e um circuito elétrico pensado pra potência do aparelho.<')
R(70, S, '>Instalação e troca do aquecedor elétrico e do comando, com o circuito elétrico dimensionado pro aquecedor e pro tamanho da sauna.<',
  '>A gente instala ou troca o aquecedor elétrico e o comando, com o circuito pensado pro aquecedor e pro tamanho da sala.<')
R(71, S, '>Manutenção de qualquer marca, mesmo que a instalação não tenha sido nossa. Os problemas que mais aparecem:<',
  '>A gente faz manutenção de qualquer marca, mesmo que outra empresa tenha instalado. Estes são os problemas que mais aparecem:<')
R(72, S, '>Equipamento abaixo da potência pro tamanho da sauna ou resistência perdendo rendimento.<',
  '>Costuma ser equipamento com potência pequena pro tamanho da sala ou resistência perdendo rendimento.<')
R(73, S, '>Aquecedor, fluxo de água ou motobomba. A gente retira o equipamento, avalia e passa o orçamento.<',
  '>Pode ser o aquecedor, o fluxo de água ou a própria motobomba. A gente retira o equipamento, avalia com calma e te passa o orçamento.<')
R(74, S, '>Manda a foto ou a plaqueta. A gente confere potência, tensão e o espaço disponível.<',
  '>Pela foto ou pela plaqueta, a gente confere a potência, a tensão e se o equipamento cabe no espaço.<')
R(75, S, '>Circuito elétrico próprio, água e dreno no gerador de vapor e a ligação dos equipamentos do spa.<',
  '>O gerador de vapor ganha circuito elétrico próprio, entrada de água e dreno. No spa, a gente liga cada equipamento no lugar certo.<')
R(76, S, '>Temperatura e tempo programados no comando. Você recebe o relatório com fotos.<',
  '>A gente programa a temperatura e o tempo no comando, te mostra como usar e manda o relatório com fotos.<')
R(77, S, '>Do equipamento, da plaqueta ou do comando, com a medida da sauna.<',
  '>Manda uma foto do equipamento ou do comando e a medida da sala. A gente responde com o próximo passo.<')
R(0, S, '>Sim, sauna residencial. Na sauna a vapor, o gerador de vapor e o comando, com água, dreno e elétrica. Na sauna seca, o aquecedor elétrico e o comando.<',
  '>Sim, sauna de casa. Na sauna a vapor, a gente instala o gerador de vapor e o comando, com água, dreno e elétrica. Na sauna seca, instala o aquecedor elétrico e o comando.<')
R(0, S, '>Itapema, Balneário Camboriú, Camboriú, Porto Belo, Bombinhas, Itajaí e Navegantes. Também em Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque, por dia de rota.<',
  '>A gente atende Itapema, Balneário Camboriú, Camboriú, Porto Belo, Bombinhas, Itajaí e Navegantes. Em Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque, o atendimento é por dia de rota.<')

# ---------------- CLORO, LED E COMANDOS ----------------
C = 'gerador-de-cloro-e-led'
R(78, C, '<p class="hero-display sm">Gerador de cloro,<br><span>luz e comando.</span></p>', '<p class="hero-display sm">Tudo ligando<br><span>na hora certa.</span></p>')
R(79, C, '>Cloração salina instalada e programada, refletor LED novo ou de troca e o quadro que liga cada equipamento na hora certa.<',
  '>A gente instala e programa o gerador de cloro, troca ou instala o LED e monta o quadro que liga cada equipamento na hora certa.<')
R(80, C, '>Instalação, troca e manutenção, de qualquer marca.<', '>A gente instala, troca e faz a manutenção, de qualquer marca.<')
R(81, C, '>Cloração salina: instalação da célula na tubulação e do painel do gerador, ligação elétrica e programação da produção junto com o tempo da motobomba.<',
  '>A gente instala a célula na tubulação e o painel do gerador, faz a ligação elétrica e programa a produção de cloro junto com o horário da motobomba.<')
R(82, C, '>Troca de refletor queimado, instalação de LED novo, fonte e comando de cores, com atenção à vedação do nicho.<',
  '>Troca de refletor queimado ou instalação de LED novo, com fonte e comando de cores. A vedação do nicho a gente confere com cuidado, porque é por ali que a água entra.<')
R(83, C, '>Quadro de comando da casa de máquinas, timer da motobomba, acionamento do LED e do aquecimento e controle pelo celular quando o equipamento permite.<',
  '>A gente monta o quadro da casa de máquinas, com timer da motobomba e acionamento do LED e do aquecimento. Quando o equipamento permite, dá pra controlar tudo pelo celular.<')
R(84, C, '>Manutenção de qualquer marca, mesmo que a instalação não tenha sido nossa. Os problemas que mais aparecem:<',
  '>A gente faz manutenção de qualquer marca, mesmo que outra empresa tenha instalado. Estes são os problemas que mais aparecem:<')
R(85, C, '>Alerta de sal, de fluxo ou de célula. Manda a foto do painel com a mensagem e o modelo.<',
  '>Pode ser alerta de sal, de fluxo ou de célula. Manda a foto do painel mostrando a mensagem e o modelo, que a gente já te orienta.<')
R(86, C, '>Timer desprogramado, contator ou disjuntor. Vale olhar o quadro antes de trocar equipamento.<',
  '>Costuma ser timer desprogramado, contator ou disjuntor. Vale olhar o quadro antes de sair trocando equipamento.<')
R(87, C, '>Manda a foto ou a plaqueta. A gente confere o modelo, a tensão e o espaço na casa de máquinas.<',
  '>Pela foto ou pela plaqueta, a gente confere o modelo, a tensão e o espaço na casa de máquinas.<')
R(88, C, '>Célula do gerador na tubulação, LED no nicho e cada equipamento ligado no quadro de comando.<',
  '>A célula do gerador vai na tubulação, o LED no nicho, e cada equipamento fica ligado no quadro de comando.<')
R(89, C, '>Produção de cloro, horário da motobomba e do LED ajustados juntos. Você recebe o relatório com fotos.<',
  '>A gente ajusta a produção de cloro e os horários da motobomba e do LED pra trabalharem juntos, te mostra como usar e manda o relatório com fotos.<')
R(90, C, '>Do equipamento, do painel ou do quadro, com o volume da piscina.<',
  '>Manda uma foto do equipamento ou do quadro e o tamanho da piscina. A gente responde com o próximo passo.<')
R(0, C, '>Sim. Gerador de cloro, LED e painéis de qualquer marca, mesmo que a instalação não tenha sido nossa.<',
  '>Sim. Não importa quem instalou: a gente cuida de gerador de cloro, LED e painéis de qualquer marca.<')
R(0, C, '>Itapema, Balneário Camboriú, Camboriú, Porto Belo, Bombinhas, Itajaí e Navegantes. Instalação e troca de equipamento também em Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque.<',
  '>A gente atende Itapema, Balneário Camboriú, Camboriú, Porto Belo, Bombinhas, Itajaí e Navegantes. Em Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque, a gente faz instalação e troca de equipamento.<')

# ---------------- INSTALADOR ----------------
I = 'instalador-de-equipamentos-de-piscina'
R(91, I, '>Bomba de calor, motobomba, filtro, gerador de cloro e LED de qualquer marca, comprados onde você preferir. A Fluxa faz a instalação com material de hidráulica e elétrica incluso, testa com a piscina funcionando e explica como usar.<',
  '>Já comprou o equipamento? Não tem problema. Pode ser bomba de calor, motobomba, filtro, gerador de cloro ou LED, de qualquer marca e de qualquer loja. A gente instala com o material de hidráulica e elétrica incluso, testa com a piscina funcionando e te explica como usar.<')
R(92, I, 'Evita comprar um modelo que depois não encaixa na hidráulica ou no quadro.</p>',
  'Assim você não corre o risco de comprar um modelo que depois não encaixa na hidráulica ou no quadro.</p>')
R(93, I, '>Do equipamento (ou do link da compra) e da casa de máquinas.<', '>Você manda uma foto do equipamento (ou o link da compra) e uma da casa de máquinas.<')
R(94, I, '>Hidráulica, elétrica, programação e teste com a piscina funcionando.<', '>A gente faz a hidráulica e a elétrica, programa e testa com a piscina funcionando.<')
R(95, I, '>E 90 dias de garantia na mão de obra.<', '>Você recebe o relatório com fotos, e a mão de obra tem 90 dias de garantia.<')
R(96, I, '>Foto do equipamento (ou o link da compra) e da casa de máquinas. A gente responde com o valor fechado.<',
  '>Manda a foto do equipamento (ou o link da compra) e uma da casa de máquinas. A gente responde com o valor fechado.<')
R(0, I, '>Itapema, Balneário Camboriú, Camboriú, Porto Belo, Bombinhas, Itajaí, Navegantes, Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque.<',
  '>A gente atende Itapema, Balneário Camboriú, Camboriú, Porto Belo, Bombinhas, Itajaí, Navegantes, Tijucas, Governador Celso Ramos, Penha, Balneário Piçarras e Brusque.<')

# ---------------- PARCEIROS ----------------
P = 'parceiros'
R(97, P, '>Conforme o manual do fabricante, de qualquer marca, com teste e relatório com fotos para a loja e para o cliente.<',
  '>A instalação segue o manual do fabricante, de qualquer marca, e termina com teste e relatório com fotos, que vai pra loja e pro cliente.<')
R(98, P, '>Equipamento e instalação na mesma venda, pelo valor da tabela de parceiro.<', '>O vendedor fecha o equipamento e a instalação na mesma venda, pelo valor da tabela de parceiro.<')
R(99, P, '>Agenda com o cliente, instala, testa e explica o funcionamento.<', '>A gente agenda com o cliente, instala, testa e explica como funciona, tudo em nome da loja.<')
R(100, P, '>Relatório com fotos do serviço, para a loja e para o cliente.<', '>A loja recebe o relatório com fotos do serviço, e o cliente também.<')

# ---------------- QUANTO CUSTA ----------------
Q = 'quanto-custa'
R(101, Q, '<h2>A partir de.</h2>', '<h2>Quanto custa a mão de obra.</h2>')
R(102, Q, '>Da casa de máquinas até a piscina e até o quadro elétrico, e como se chega até ela.<',
  '>Quanto mais longe a casa de máquinas fica da piscina e do quadro, e quanto mais difícil o acesso, mais cano, cabo e tempo o serviço leva.<')
R(103, Q, '>Do equipamento, da casa de máquinas e do quadro, com o bairro e a cidade.<', '>Você manda a foto do equipamento, da casa de máquinas e do quadro, e diz o bairro.<')
R(104, Q, '>A gente confere e passa o valor fechado da mão de obra, com o deslocamento.<', '>A gente confere e passa o valor fechado da mão de obra, já com o deslocamento.<')

# ---------------- PÁGINAS DE PROBLEMA (o preço ficou no cartão de ação) ----------------
R(105, 'bomba-de-calor-nao-esquenta', '>A gente confere vazão, evaporador, elétrica, sensores e pressão do gás, e entrega relatório com fotos. Manutenção de bomba de calor a partir de R$ 495, com 90 dias de garantia na mão de obra.<',
  '>Na manutenção, a gente olha a vazão, o evaporador, a parte elétrica, os sensores e a pressão do gás até achar o motivo. Você recebe tudo num relatório com fotos.<')
R(106, 'bomba-de-calor-liga-e-desliga', '>A gente confere vazão, sensor de fluxo, programação, circuito elétrico e pressão do gás. Manutenção de bomba de calor a partir de R$ 495, com relatório com fotos e 90 dias de garantia na mão de obra.<',
  '>Na manutenção, a gente investiga a vazão, o sensor de fluxo, a programação, o circuito elétrico e a pressão do gás até achar por que ela está desligando. Você recebe tudo num relatório com fotos.<')
R(107, 'codigo-de-erro-bomba-de-calor', '<h2>Diagnóstico de qualquer marca.</h2>', '<h2>A gente faz o diagnóstico em qualquer marca.</h2>')
R(108, 'codigo-de-erro-bomba-de-calor', '>A gente lê o código no manual da sua marca, confere vazão, sensores, elétrica e pressão do gás, e entrega relatório com fotos. Manutenção de bomba de calor a partir de R$ 495, com 90 dias de garantia na mão de obra.<',
  '>Cada marca usa um código diferente, então a gente começa pelo manual do seu modelo. Depois confere a vazão, os sensores, a elétrica e a pressão do gás, e você recebe tudo num relatório com fotos.<')
R(109, 'motor-de-piscina-queimou', '<h2>Troca e instalação de motobomba.</h2>', '<h2>Se for trocar, a gente instala.</h2>')
R(110, 'motor-de-piscina-queimou', '>A gente confere vazão, tensão e conexões, instala com uniões e registros para facilitar a manutenção futura e testa na hora. Instalação de motobomba a partir de R$ 265, com material de instalação incluso e 90 dias de garantia na mão de obra.<',
  '>Antes, a gente confere se a motobomba nova bate em vazão, tensão e conexões com o que você já tem. Na instalação, coloca uniões e registros pra facilitar qualquer manutenção depois e testa na hora, com você junto.<')
R(0, 'troca-de-areia-do-filtro', '>Se o tanque estiver trincado, a válvula sem conserto ou o filtro não combinar com a motobomba, a troca do filtro sai a partir de R$ 435, com material de instalação incluso. A troca de areia é sob orçamento, pela foto do filtro e da plaqueta.<',
  '>Se o tanque estiver trincado, a válvula não tiver conserto ou o filtro não combinar com a motobomba, a gente troca o filtro inteiro, já com o material de instalação. A troca de areia sai sob orçamento, pela foto do filtro e da plaqueta.<')

# ---------------- CIDADES ----------------
DISPLAY = {111: ('balneario-camboriu', 'Balneário<br><span>Camboriú.</span>', 'Piscina na<br><span>cobertura também.</span>'),
           112: ('camboriu', 'Camboriú<br><span>atendido.</span>', 'Casa com piscina<br><span>em Camboriú.</span>'),
           113: ('itajai', 'Itajaí<br><span>atendido.</span>', 'Da Praia Brava<br><span>à Fazenda.</span>'),
           114: ('navegantes', 'Navegantes<br><span>atendido.</span>', 'Piscina pra usar<br><span>o ano todo.</span>'),
           115: ('porto-belo', 'Porto Belo<br><span>atendido.</span>', 'Casa, temporada<br><span>e pousada.</span>'),
           116: ('bombinhas', 'Bombinhas<br><span>atendido.</span>', 'A casa abre,<br><span>a piscina funciona.</span>'),
           117: ('tijucas', 'Tijucas<br><span>atendido.</span>', 'Piscina de quem<br><span>mora o ano todo.</span>'),
           118: ('governador-celso-ramos', 'Gov. Celso<br><span>Ramos.</span>', 'Casa de praia<br><span>pronta pro verão.</span>'),
           119: ('penha', 'Penha<br><span>atendido.</span>', 'Pousada pronta<br><span>pra temporada.</span>'),
           120: ('balneario-picarras', 'Balneário<br><span>Piçarras.</span>', 'Prédio novo,<br><span>equipamento novo.</span>')}
for n, (c, a, b) in DISPLAY.items():
    R(n, c, f'<p class="hero-display sm">{a}</p>', f'<p class="hero-display sm">{b}</p>')
R(121, 'tijucas', '>Timer, comando e LED para a piscina que funciona o ano todo.<', '>Piscina que funciona o ano todo pede timer, comando e LED bem ajustados. A gente instala e revisa.<')
R(122, 'penha', '>Painel, LED e comandos conferidos antes da temporada.<', '>A gente confere o painel, o LED e os comandos antes da temporada, pra nada falhar com a casa cheia.<')
R(123, 'balneario-camboriu', '>LED da piscina da cobertura, comandos e timer, mesmo instalados por outra empresa.<', '>LED, comandos e timer da piscina da cobertura: a gente cuida mesmo que outra empresa tenha instalado.<')
R(124, 'navegantes', '>LED, timer e comando revisados antes da temporada.<', '>A gente revisa o LED, o timer e o comando antes da temporada, pra piscina estar pronta quando o calor chegar.<')
R(125, 'tijucas', '>Mais horas de motobomba e de filtro. A revisão antes do verão evita parada quando a piscina é mais usada.<',
  '>Piscina usada o ano todo faz a motobomba e o filtro trabalharem mais horas. Uma revisão antes do verão ajuda a evitar parada justo quando a piscina é mais usada.<')

# Regra pras cidades: subtítulo do topo
NOVO_SUB = 'A gente instala, troca e faz a manutenção de motobomba, bomba de calor (o aquecedor ou trocador de calor), filtro, sauna, gerador de cloro e LED.'
for c in CID:
    p = c + '/index.html'
    m = re.search(r'(<p class="sub">)([^<]*?)(</p>)', cache[p])
    txt = m.group(2)
    if txt.startswith(NOVO_SUB): feitos.add('sub-' + c); continue
    resto = txt[txt.index('. ') + 2:]
    cache[p] = cache[p][:m.start(2)] + NOVO_SUB + ' ' + resto + cache[p][m.end(2):]
    feitos.add('sub-' + c)

# Regra pras cidades: cards que são só lista (serviços, passos, "na prática" e FAQ "Vocês atendem")
CARDS = {
 'itapema': [
  ('Troca da motobomba parada e revisão do filtro, com o retorno rápido de quem está na cidade.', 'A gente troca a motobomba parada e revisa o filtro, com o retorno rápido de quem está na cidade.'),
  ('Gerador de vapor e aquecedor de sauna seca em apartamento e casa, com circuito próprio.', 'A gente instala o gerador de vapor ou o aquecedor da sauna seca, em apartamento ou casa, com circuito próprio.'),
  ('Painel e contator oxidados pela maresia da Meia Praia, refletor LED e timer.', 'A maresia da Meia Praia oxida painel e contator. A gente revisa esses pontos junto com o LED e o timer.'),
  ('Da casa de máquinas, da plaqueta ou do quadro, com o bairro e se é prédio ou casa.', 'Pode ser da casa de máquinas, da plaqueta ou do quadro. Diz o bairro e se é prédio ou casa.'),
  ('Testado na hora, com relatório com fotos. Se algo não ficar certo, a volta é rápida.', 'A gente testa na hora e manda o relatório com fotos. Se algo não ficar certo, a volta é rápida.'),
  ('Sim, e é onde a Fluxa está. Da Meia Praia ao Alto São Bento: instalação, troca e manutenção de bomba de calor, motobomba, filtro, sauna, gerador de cloro, LED e painéis e comandos.',
   'Sim, e é onde a Fluxa está. Da Meia Praia ao Alto São Bento, a gente instala, troca e faz a manutenção de bomba de calor, motobomba, filtro, sauna, gerador de cloro, LED e painéis e comandos.')],
 'balneario-camboriu': [
  ('Inverter ou on/off em cobertura, posicionada pensando no ar e no barulho para os vizinhos.', 'Inverter ou on/off, na cobertura a gente posiciona a bomba de calor pensando no ar e no barulho para os vizinhos.'),
  ('Motobomba e filtro em casa de máquinas apertada, com o acesso do prédio combinado antes.', 'A gente troca motobomba e filtro mesmo em casa de máquinas apertada, com o acesso do prédio combinado antes.'),
  ('Aquecedor de sauna e gerador de vapor de apartamento, no circuito certo do quadro.', 'A gente instala o aquecedor de sauna ou o gerador de vapor do apartamento no circuito certo do quadro.'),
  ('Da casa de máquinas e das medidas do elevador, com o bairro e o andar.', 'Pode ser da casa de máquinas e das medidas do elevador. Diz o bairro e o andar.'),
  ('Valor e regras do condomínio acertados antes. Sem custo de deslocamento.', 'A gente acerta o valor e as regras do condomínio antes. Sem custo de deslocamento.'),
  ('Equipamento instalado e testado, com relatório com fotos para você e o síndico.', 'A gente instala, testa e manda o relatório com fotos para você e para o síndico.'),
  ('Horário, elevador de serviço, cadastro na portaria e, às vezes, aviso ao síndico. Tudo combinado antes, para o serviço não parar na entrada do prédio.',
   'Horário, elevador de serviço, cadastro na portaria e, às vezes, aviso ao síndico: a gente combina tudo antes, para o serviço não parar na entrada do prédio.'),
  ('Sim, em todos os bairros, da Barra Sul à Praia dos Amores. Instalação, troca e manutenção de bomba de calor, motobomba, filtro, sauna, gerador de cloro, LED e painéis e comandos, em prédio ou casa.',
   'Sim, em todos os bairros, da Barra Sul à Praia dos Amores. A gente instala, troca e faz a manutenção de bomba de calor, motobomba, filtro, sauna, gerador de cloro, LED e painéis e comandos, em prédio ou casa.')],
 'camboriu': [
  ('Vazão escolhida para a distância até a piscina, com a carga do filtro conferida.', 'A gente escolhe a vazão pela distância até a piscina e confere a carga do filtro.'),
  ('Sauna junto da área de lazer, com o aquecedor ligado em circuito separado.', 'Na sauna junto da área de lazer, a gente liga o aquecedor num circuito separado.'),
  ('LED, timer e comando para a piscina que funciona o ano inteiro.', 'A gente ajusta LED, timer e comando para a piscina que funciona o ano inteiro.'),
  ('Da casa de máquinas e, se der, do caminho até a piscina, com o bairro.', 'Pode ser da casa de máquinas e, se der, do caminho até a piscina. Diz o bairro.'),
  ('Valor fechado antes, com a ida já incluída, até no Rio Pequeno e no Cedro.', 'Você recebe o valor fechado antes, com a ida já incluída, até no Rio Pequeno e no Cedro.'),
  ('Serviço feito, testado e explicado, com relatório com fotos.', 'A gente faz, testa e explica, e você recebe o relatório com fotos.'),
  ('Sim, do Centro ao Cedro, ao Monte Alegre e ao Rio Pequeno. Instalação, troca e manutenção da motobomba, do filtro, da bomba de calor, da sauna, do gerador de cloro, do LED e dos painéis e comandos.',
   'Sim, do Centro ao Cedro, ao Monte Alegre e ao Rio Pequeno. A gente instala, troca e faz a manutenção da motobomba, do filtro, da bomba de calor, da sauna, do gerador de cloro, do LED e dos painéis e comandos.'),
  ('Sim. Instalação, troca e manutenção dos equipamentos da piscina e da sauna, em qualquer bairro da cidade.', 'Sim. A gente instala, troca e faz a manutenção dos equipamentos da piscina e da sauna, em qualquer bairro da cidade.')],
 'itajai': [
  ('Para a piscina grande da Praia Brava ou a casa antiga de Cabeçudas, com a elétrica conferida.', 'Na piscina grande da Praia Brava ou na casa antiga de Cabeçudas, a gente confere a elétrica antes de instalar.'),
  ('Troca de motobomba e de filtro com o material levado já na primeira visita.', 'A gente troca motobomba e filtro levando o material já na primeira visita.'),
  ('Sauna a vapor ou seca em casa de alto padrão, com o quadro revisado antes.', 'Sauna a vapor ou seca em casa de alto padrão: a gente revisa o quadro antes de instalar.'),
  ('Painel, contator e LED que sofrem com a maresia perto do mar.', 'Perto do mar, a maresia castiga painel, contator e LED. A gente revisa e troca o que precisar.'),
  ('Da plaqueta, da casa de máquinas e do quadro, com o bairro em Itajaí.', 'Pode ser da plaqueta, da casa de máquinas e do quadro. Diz o bairro em Itajaí.'),
  ('Valor do serviço e do deslocamento juntos, antes de você confirmar.', 'Você recebe o valor do serviço e do deslocamento juntos, antes de confirmar.'),
  ('Feito na mesma visita sempre que possível, com relatório com fotos.', 'Sempre que dá, a gente resolve na mesma visita, e você recebe o relatório com fotos.'),
  ('Sim. Itajaí está na área de atendimento completo da Fluxa, da Praia Brava à Fazenda e ao São João: bomba de calor, motobomba, filtro, sauna, gerador de cloro, LED e painéis e comandos.',
   'Sim. Itajaí está na área de atendimento completo da Fluxa, da Praia Brava à Fazenda e ao São João. A gente cuida de bomba de calor, motobomba, filtro, sauna, gerador de cloro, LED e painéis e comandos.')],
 'navegantes': [
  ('Para quem mora e quer usar a piscina no inverno, dimensionada pelo volume.', 'Para quem mora e quer usar a piscina no inverno, a gente dimensiona pelo volume.'),
  ('Sauna de casa de moradia ou de veraneio, com o aquecedor conferido antes.', 'Sauna de casa de moradia ou de veraneio: a gente confere o aquecedor antes.'),
  ('Da plaqueta, do quadro e da casa de máquinas, com o bairro em Navegantes.', 'Pode ser da plaqueta, do quadro e da casa de máquinas. Diz o bairro em Navegantes.'),
  ('Visita única com o material certo, teste e relatório com fotos.', 'A gente vai uma vez só, com o material certo, testa e manda o relatório com fotos.'),
  ('Equipamento parado por meses falha na hora de ligar. Revisão de motobomba e filtro antes do verão, com data combinada.', 'Equipamento parado por meses costuma falhar na hora de ligar. A gente revisa motobomba e filtro antes do verão, com data combinada.'),
  ('Sim. Navegantes está na área de atendimento completo da Fluxa, do Centro ao Gravatá e ao São Domingos: motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.',
   'Sim. Navegantes está na área de atendimento completo da Fluxa, do Centro ao Gravatá e ao São Domingos. A gente cuida de motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.')],
 'porto-belo': [
  ('Revisão entre uma temporada e outra, para a pousada não parar com hóspede.', 'A gente revisa entre uma temporada e outra, para a pousada não parar com hóspede.'),
  ('Sauna de pousada e de casa, com manutenção marcada fora da ocupação.', 'A gente faz a manutenção da sauna da pousada ou da casa fora da ocupação.'),
  ('Painel e LED do Perequê, onde a maresia chega mais forte.', 'No Perequê a maresia chega mais forte, então painel e LED pedem revisão com mais frequência.'),
  ('Da casa de máquinas ou da plaqueta, com o bairro e se é casa, temporada ou pousada.', 'Pode ser da casa de máquinas ou da plaqueta. Diz o bairro e se é casa, temporada ou pousada.'),
  ('Mesmo valor de Itapema, sem deslocamento à parte. Data combinada com você.', 'É o mesmo valor de Itapema, sem deslocamento à parte, e a data a gente combina com você.'),
  ('Serviço testado e relatório com fotos, que serve também para o dono que está fora.', 'A gente testa o serviço e manda o relatório com fotos, que serve também para o dono que está fora.'),
  ('Sim, do Perequê ao Araçá e à Vila Nova. Instalação, troca e manutenção de motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.',
   'Sim, do Perequê ao Araçá e à Vila Nova. A gente instala, troca e faz a manutenção de motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.')],
 'bombinhas': [
  ('Conferida antes da temporada, para a água estar quente quando a casa abrir.', 'A gente confere antes da temporada, para a água estar quente quando a casa abrir.'),
  ('Sauna de casa de veraneio e de pousada, revisada antes do verão.', 'A gente revisa a sauna da casa de veraneio ou da pousada antes do verão.'),
  ('Valor fechado sem deslocamento à parte. Data fora da alta temporada quando dá.', 'O valor sai fechado, sem deslocamento à parte, e a data fica fora da alta temporada quando dá.'),
  ('Relatório com fotos para quem não está na cidade acompanhar.', 'Você recebe o relatório com fotos, para acompanhar mesmo sem estar na cidade.'),
  ('Revisão de motobomba, filtro, aquecimento e LED antes de voltar a usar, com a data combinada pelo WhatsApp.', 'Antes de voltar a usar, a gente revisa motobomba, filtro, aquecimento e LED, com a data combinada pelo WhatsApp.'),
  ('Sim, em toda a península: Bombas, Bombinhas, Zimbros, Mariscal, Canto Grande, Quatro Ilhas e José Amândio. Motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.',
   'Sim, em toda a península: Bombas, Bombinhas, Zimbros, Mariscal, Canto Grande, Quatro Ilhas e José Amândio. A gente cuida de motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.')],
 'tijucas': [
  ('Conserto ou troca da motobomba que parou, com a plaqueta dizendo o que compensa.', 'A motobomba parou? Pela plaqueta a gente vê se compensa consertar ou trocar.'),
  ('Sauna de casa de moradia, com aquecedor no circuito certo.', 'Na sauna de casa, a gente liga o aquecedor no circuito certo.'),
  ('Da plaqueta da motobomba ou da casa de máquinas, com o bairro em Tijucas.', 'Pode ser da plaqueta da motobomba ou da casa de máquinas. Diz o bairro em Tijucas.'),
  ('Atendimento no dia de rota para o sul, com teste e relatório com fotos.', 'A gente atende no dia de rota para o sul, testa tudo e manda o relatório com fotos.'),
  ('Sim. Tijucas entra na rota da Fluxa ao sul de Itapema: instalação, troca e manutenção de motobomba, bomba de calor, filtro, sauna, gerador de cloro, LED e painéis e comandos, do Centro ao Universitário.',
   'Sim. Tijucas entra na rota da Fluxa ao sul de Itapema. Do Centro ao Universitário, a gente instala, troca e faz a manutenção de motobomba, bomba de calor, filtro, sauna, gerador de cloro, LED e painéis e comandos.')],
 'governador-celso-ramos': [
  ('Revisada antes do verão, para a casa de praia abrir com a água no ponto.', 'A gente revisa antes do verão, para a casa de praia abrir com a água no ponto.'),
  ('Motobomba e filtro da casa que ficou fechada, com a corrosão conferida.', 'Na casa que ficou fechada, a gente revisa motobomba e filtro e confere a corrosão.'),
  ('Sauna de casa de veraneio, revisada antes da temporada.', 'A gente revisa a sauna da casa de veraneio antes da temporada.'),
  ('Painel, contator e LED atacados pela maresia, a poucos metros do mar.', 'A poucos metros do mar, a maresia ataca painel, contator e LED. A gente revisa antes que pare.'),
  ('Data marcada com antecedência e relatório com fotos para quem está longe.', 'A data fica marcada com antecedência, e quem está longe recebe o relatório com fotos.'),
  ('Equipamento parado por semanas: revisão antes de voltar a usar, com data combinada e sem pressa no dia.', 'Equipamento parado por semanas pede uma revisão antes de voltar a usar. A data é combinada e o serviço é feito sem pressa.'),
  ('com instalação, troca e manutenção de motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.', 'e a gente instala, troca e faz a manutenção de motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.')],
 'penha': [
  ('Motobomba e filtro revisados fora da ocupação alta, com material na primeira visita.', 'A gente revisa motobomba e filtro fora da ocupação alta, já levando o material na primeira visita.'),
  ('Sauna de pousada e de casa, mantida antes das férias.', 'A gente faz a manutenção da sauna da pousada ou da casa antes das férias.'),
  ('Da casa de máquinas, com a praia ou o bairro: Armação, Praia Grande, Praia Alegre...', 'Pode ser da casa de máquinas. Diz a praia ou o bairro: Armação, Praia Grande, Praia Alegre...'),
  ('Deslocamento somado no orçamento, informado antes. Data num dia sem hóspede.', 'O deslocamento vem somado no orçamento, informado antes, e a data cai num dia sem hóspede.'),
  ('Serviço resolvido na visita, com teste e relatório com fotos.', 'A gente resolve na visita, testa e manda o relatório com fotos.'),
  ('com instalação, troca e manutenção de motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.', 'e a gente instala, troca e faz a manutenção de motobomba, filtro, bomba de calor, sauna, gerador de cloro, LED e painéis e comandos.')],
 'balneario-picarras': [
  ('Em prédio novo ou casa, com a garantia do fabricante conferida antes de mexer.', 'Em prédio novo ou casa, a gente confere a garantia do fabricante antes de mexer.'),
  ('Motobomba e filtro instalados pela construtora: revisão e troca quando sai da garantia.', 'Motobomba e filtro que vieram da construtora: a gente revisa e troca quando saem da garantia.'),
  ('Sauna de apartamento e de casa, com a ligação elétrica existente conferida.', 'Na sauna do apartamento ou da casa, a gente confere a ligação elétrica que já existe.'),
  ('LED, timer e painel de prédio novo ou de casa perto da orla.', 'A gente cuida do LED, do timer e do painel, em prédio novo ou em casa perto da orla.'),
  ('Da casa de máquinas e, se for prédio novo, da nota ou do manual do equipamento.', 'Pode ser da casa de máquinas e, se for prédio novo, da nota ou do manual do equipamento.'),
  ('O valor traz o deslocamento junto. Regras do condomínio combinadas antes.', 'O valor já traz o deslocamento, e as regras do condomínio a gente combina antes.'),
  ('Teste na hora e relatório com fotos, útil também para o síndico.', 'A gente testa na hora e manda o relatório com fotos, que serve também para o síndico.'),
  ('Horário, elevador de serviço e cadastro na portaria, combinados antes do dia marcado.', 'Horário, elevador de serviço e cadastro na portaria: a gente combina tudo antes do dia marcado.'),
  ('do Centro e do Itacolomi ao Santo Antônio: instalação, troca e manutenção de', 'do Centro e do Itacolomi ao Santo Antônio, e a gente instala, troca e faz a manutenção de')],
}
for c, pares in CARDS.items():
    for a, b in pares:
        R('cid-' + c, c, a, b)

# ---------------- grava + FAQPage (JSON-LD) igual ao HTML ----------------
def txt(h): return html.unescape(re.sub(r'<[^>]+>', '', h)).strip()
for p in ALL:
    s = cache[p]
    vis = {txt(q): a for q, a in re.findall(r'<details><summary>(.*?)</summary>(.*?)</details>', s, re.S)}
    def fix(m):
        d = json.loads(m.group(1)); mud = False
        for o in (d if isinstance(d, list) else [d]):
            if o.get('@type') != 'FAQPage': continue
            for q in o['mainEntity']:
                a = vis.get(q['name'])
                if a is not None and txt(a) != q['acceptedAnswer']['text']:
                    q['acceptedAnswer']['text'] = txt(a); mud = True
        return m.group(0) if not mud else '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + '</script>'
    s = re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, s, flags=re.S)
    open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)

lista = sorted(x for x in feitos if isinstance(x, int) and x > 0)
print('itens da lista aplicados:', len(lista), 'de 125')
print('faltando:', sorted(set(range(1, 126)) - set(lista)))
for x in problemas: print('NÃO ACHEI', x)
