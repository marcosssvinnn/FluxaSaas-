"""Rodada de 05/12/2026: descrições até 155 caracteres, páginas curtas ampliadas (o que a gente costuma
encontrar / quando resolver sozinho / FAQ novo), dois-pontos fora do <b> nos H1 e FAQ da home.
Roda DEPOIS de toda a cadeia (gerar → nap → instalador → revisao4-design → revisao4-textos → brusque →
orcamento-sem-custo → comunicacao-nova → calculadora-pagina → calculadora-seo). Idempotente.
Uso: python3 conteudo-dez.py <site_dir>"""
import sys, os, re, json, html
SITE = sys.argv[1]
HOJE = '2026-12-05'
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def rep(s, a, b, n, onde=''):
    c = s.count(a); assert c == n, (onde, a[:80], c); return s.replace(a, b)
def ic(n): return f'<span class="ic-c"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#{n}"/></svg></span>'
def card(i, h, p): return f'<div class="sign">{ic(i)}<h3>{h}</h3><p>{p}</p></div>'
def achado(i, h, causa, fazer): return card(i, h, f'{causa} <b>O que fazer:</b> {fazer}')
def sec(attrs, sid, eyebrow, h2, lead, cards):
    l = f'\n    <p class="lead">{lead}</p>' if lead and 'dark' not in attrs else ''  # seção escura não tem estilo de lead
    return (f'<section {attrs} id="{sid}" data-sec="{sid.replace("-", "_")}">\n  <div class="wrap">\n'
            f'    <p class="eyebrow">{eyebrow}</p>\n    <h2>{h2}</h2>{l}\n'
            f'    <div class="signs">{"".join(cards)}</div>\n  </div>\n</section>\n')
alteradas = set()

# ======================= PARTE 1: descrições (meta e og) =======================
DESC = {
 'quanto-custa': 'Instalação de motobomba a partir de R$ 265, filtro R$ 435 e bomba de calor R$ 1.490, com material incluso. Itapema e região. Orçamento sem custo.',
 'itapema': 'Bomba de calor, motobomba, filtro e sauna em Itapema, base da Fluxa: Meia Praia, Centro e Morretes. Deslocamento incluso. Orçamento sem custo.',
 'balneario-camboriu': 'Bomba de calor, motobomba, filtro e sauna em Balneário Camboriú, da Barra Sul aos Pioneiros. Deslocamento incluso. Orçamento sem custo pelo WhatsApp.',
 'camboriu': 'Motobomba, bomba de calor, filtro e sauna em Camboriú, do Centro ao Tabuleiro e ao Rio Pequeno. Deslocamento incluso. Orçamento sem custo pelo WhatsApp.',
 'itajai': 'Bomba de calor, motobomba, filtro e sauna em Itajaí: Praia Brava, Cabeçudas, Fazenda e Centro. Deslocamento informado antes. Orçamento sem custo.',
 'navegantes': 'Bomba de calor, motobomba, filtro e sauna em Navegantes: Centro, Gravatá e São Domingos. Deslocamento informado antes. Orçamento sem custo pelo WhatsApp.',
 'porto-belo': 'Motobomba, bomba de calor, filtro e sauna em Porto Belo: Perequê, Centro e Araçá, em casa e pousada. Deslocamento incluso. Orçamento sem custo.',
 'bombinhas': 'Motobomba, bomba de calor, filtro e sauna em Bombinhas, de Mariscal e Zimbros a Bombas e Quatro Ilhas. Deslocamento incluso. Orçamento sem custo.',
 'tijucas': 'Motobomba, bomba de calor, filtro e sauna em Tijucas: Centro, Joaia e Universitário. Deslocamento informado antes. Orçamento sem custo pelo WhatsApp.',
 'governador-celso-ramos': 'Motobomba, bomba de calor, filtro e sauna em Governador Celso Ramos: Palmas, Ganchos, Armação da Piedade e Calheiros. Orçamento sem custo.',
 'penha': 'Motobomba, bomba de calor, filtro e sauna em Penha: Armação, Praia Grande, Praia Alegre e São Miguel. Deslocamento informado antes. Orçamento sem custo.',
 'balneario-picarras': 'Bomba de calor, motobomba, filtro e sauna em Balneário Piçarras: Centro, Itacolomi e Santo Antônio. Deslocamento informado antes. Orçamento sem custo.',
 'brusque': 'Bomba de calor, motobomba, filtro, gerador de cloro e sauna em Brusque, em dia de rota com data marcada. Orçamento sem custo pelo WhatsApp.',
 'motor-de-piscina-queimou': 'Motor da piscina queimou ou desarma o disjuntor? Veja quando vale consertar ou trocar a motobomba. Instalação a partir de R$ 265 em Itapema e região.',
 'codigo-de-erro-bomba-de-calor': 'Código de erro na bomba de calor da piscina? Veja o que os avisos mais comuns costumam indicar. Manutenção a partir de R$ 495, de qualquer marca.',
 'troca-de-areia-do-filtro': 'Troca de areia do filtro da piscina: os sinais de que a carga venceu e como a troca é feita. Itapema e região. Orçamento sem custo pelo WhatsApp.',
 'bomba-de-calor-nao-esquenta': 'Bomba de calor ligada e a piscina não esquenta? Veja as causas mais comuns e o que conferir. Manutenção a partir de R$ 495 em Itapema e região.',
}
for pg, d in DESC.items():
    assert len(d) <= 155, (pg, len(d))
    p = f'{pg}/index.html'; s = rd(p); s0 = s
    s, k1 = re.subn(r'(<meta name="description" content=")[^"]*(">)', lambda m: m.group(1) + d + m.group(2), s)
    s, k2 = re.subn(r'(<meta property="og:description" content=")[^"]*(">)', lambda m: m.group(1) + d + m.group(2), s)
    assert k1 == 1 and k2 == 1, pg
    if s != s0: wr(p, s); alteradas.add(pg)

# ======================= PARTE 2: páginas curtas =======================
CHAMAR = 'Hora de chamar'
PAG = {}

PAG['bomba-de-calor-nao-esquenta'] = dict(
  encontrar=[
    achado('i-gota', 'Evaporador castigado pela maresia',
           'Perto do mar, o sal do ar costuma se acumular nas aletas de trás e a corrosão avança mais rápido. Com as aletas tomadas, a troca de calor cai e a água demora mais para esquentar.',
           'com o equipamento desligado, um jato de água doce nas aletas de tempos em tempos ajuda. Se a corrosão já avançou, a gente avalia o evaporador na manutenção.'),
    achado('i-calor', 'Casa de máquinas pequena em cobertura',
           'Em cobertura, a bomba de calor muitas vezes fica num espaço fechado ou colada na parede. O ar frio que sai volta para a entrada e o rendimento cai bastante.',
           'conferir os afastamentos que o manual pede. Em muitos casos, mudar a posição ou a saída de ar resolve sem trocar o equipamento.'),
    achado('i-agenda', 'Casa de temporada parada por meses',
           'Depois de meses fechada, é comum encontrar registro fechado, filtro saturado ou programação perdida numa queda de energia. Aí a bomba de calor liga, mas não esquenta.',
           'fazer a retrolavagem, abrir os registros, ligar a motobomba primeiro e conferir a programação antes de ligar a bomba de calor.'),
    achado('i-filtro', 'Filtro ou motobomba pequenos para o conjunto',
           'Quando o filtro ou a motobomba não combinam com a bomba de calor, a vazão fica baixa e o equipamento entra em proteção.',
           'olhar o manômetro do filtro e a plaqueta da motobomba. Pela foto, a gente diz se o conjunto combina.'),
  ],
  extra_conferir=[
    card('i-power', 'Registros e disjuntor', 'Confere se os registros de entrada e saída da bomba de calor estão abertos e se o disjuntor dela está ligado.'),
    card('i-alerta', CHAMAR, 'Gelo que não some, código de erro que volta, disjuntor desarmando, barulho novo ou água fria depois de um dia inteiro ligada. Nesses casos, não vale insistir: manda a foto no WhatsApp.'),
  ],
  faq=[
    ('Vale a pena consertar ou trocar a bomba de calor?', 'Depende do que falhou e da idade do equipamento. Vazão, sensor e programação costumam se resolver com manutenção. Quando o compressor ou o evaporador estão comprometidos, às vezes a troca compensa mais. A gente explica as duas opções no orçamento.'),
    ('Quanto tempo leva a manutenção?', 'Na maioria dos casos, a visita leva algumas horas. Se precisar de peça ou de serviço no gás, pode levar mais de uma visita, e a gente avisa antes.'),
    ('Precisa esvaziar a piscina?', 'Não. A manutenção é feita no equipamento, na casa de máquinas, e a piscina continua cheia.'),
  ])

PAG['codigo-de-erro-bomba-de-calor'] = dict(
  encontrar=[
    achado('i-agenda', 'Erro de fluxo depois de meses parada',
           'Em casa de temporada, o aviso de fluxo costuma aparecer na primeira vez que a bomba de calor liga depois de meses: filtro saturado, registro fechado ou motobomba desligada no timer.',
           'retrolavagem, registros abertos e motobomba ligada antes da bomba de calor. Se o código continuar, manda a foto do painel.'),
    achado('i-calor', 'Aviso de pressão em casa de máquinas abafada',
           'Em cobertura ou casa de máquinas fechada, o ar quente não tem para onde ir e a pressão do gás pode subir até o equipamento desligar.',
           'liberar a entrada e a saída de ar e conferir os afastamentos do manual. Se o aviso voltar com tudo livre, é caso de diagnóstico no gás.'),
    achado('i-raio', 'Avisos que vão e voltam com quadro elétrico antigo',
           'Queda de tensão quando outro equipamento liga, ou mau contato num quadro antigo, costuma gerar avisos de alimentação que somem sozinhos e voltam.',
           'medir a tensão e revisar o circuito. Na maioria dos casos, um circuito próprio com disjuntor resolve.'),
    achado('i-gota', 'Sensores e conectores com maresia',
           'Perto do mar, os conectores costumam oxidar e o sensor passa a ler errado. O painel mostra erro de sensor mesmo com o sensor inteiro.',
           'conferir conectores e sensores na manutenção, e trocar o sensor só quando a leitura não bate.'),
  ],
  extra_conferir=[
    card('i-filtro', 'Registros, filtro e timer', 'Confere se os registros estão abertos, faz a retrolavagem e veja se a motobomba está ligada no mesmo horário da bomba de calor.'),
    card('i-alerta', CHAMAR, 'O código volta depois de religar, aparece aviso de pressão do gás, o disjuntor desarma, tem cheiro de queimado ou a bomba de calor nem liga. Aí não adianta resetar de novo: manda a foto do painel.'),
  ],
  faq=[
    ('O código sumiu sozinho. Preciso chamar mesmo assim?', 'Se apareceu uma vez e não voltou, costuma bastar observar. Se volta com frequência, o equipamento está se protegendo de alguma coisa, e vale olhar antes que vire um problema maior.'),
    ('Vale a pena consertar ou trocar a bomba de calor?', 'Depende do que o código aponta. Sensor, vazão e parte elétrica costumam se resolver com manutenção. Quando o problema está no compressor, às vezes a troca compensa mais, e a gente mostra as duas opções.'),
    ('Quanto tempo leva o diagnóstico?', 'Na maioria dos casos, o diagnóstico sai na primeira visita. Se precisar de peça, a gente passa o prazo antes de pedir.'),
  ])

PAG['bomba-de-calor-liga-e-desliga'] = dict(
  encontrar=[
    achado('i-termo', 'Temperatura programada da estação passada',
           'Em casa de temporada, a programação muitas vezes ficou de outra época, ou a piscina já chegou na temperatura. A bomba de calor desliga e religa quando a água esfria um pouco, e isso é normal.',
           'conferir a temperatura programada e a diferença para religar que o manual indica.'),
    achado('i-filtro', 'Filtro pequeno ou saturado',
           'Com o filtro pequeno para o conjunto, ou saturado, a vazão oscila e a bomba de calor desliga por falta de fluxo.',
           'fazer a retrolavagem e conferir se o filtro e a motobomba combinam com a bomba de calor.'),
    achado('i-agenda', 'Timer da motobomba desencontrado',
           'Se a motobomba desliga antes, a bomba de calor perde a água passando e para. É uma das causas mais comuns.',
           'alinhar os horários, para a bomba de calor só funcionar com a motobomba ligada.'),
    achado('i-raio', 'Quadro elétrico antigo',
           'Queda de tensão quando outro aparelho da casa liga costuma fazer a bomba de calor desligar e tentar partir de novo.',
           'medir a tensão e revisar o circuito. Circuito próprio, com o disjuntor certo, costuma resolver.'),
  ],
  extra_conferir=[
    card('i-power', 'Disjuntor e timer', 'Veja se o disjuntor da bomba de calor não está desarmando e se o timer da motobomba cobre todo o horário de aquecimento.'),
    card('i-alerta', CHAMAR, 'Liga e desliga em poucos minutos o dia inteiro, mostra código de erro, o disjuntor desarma ou há estalo na partida. Ciclo curto assim cansa o compressor: vale chamar.'),
  ],
  faq=[
    ('Vale a pena consertar ou trocar a bomba de calor?', 'Na maioria dos casos de liga e desliga, a causa está em vazão, programação ou elétrica, e a manutenção resolve. A troca só costuma fazer sentido quando o compressor já foi comprometido.'),
    ('Quanto tempo leva para resolver?', 'Quando é vazão, timer ou programação, costuma se resolver na mesma visita. Se for elétrica ou gás, pode levar mais, e a gente avisa antes.'),
    ('Precisa esvaziar a piscina?', 'Não. O trabalho é feito no equipamento e na casa de máquinas.'),
  ])

PAG['motor-de-piscina-queimou'] = dict(
  encontrar=[
    achado('i-gota', 'Selo vazando e motor oxidado pela maresia',
           'Perto do mar, o selo mecânico costuma gastar e a água começa a pingar no motor. Com o tempo, o rolamento e o enrolamento sofrem.',
           'trocar o selo assim que aparecer gotejamento. Se o motor já queimou, pela foto da plaqueta a gente diz se vale o conserto ou a troca.'),
    achado('i-calor', 'Casa de máquinas abafada',
           'Em cobertura ou subsolo, a motobomba sem ventilação esquenta e desliga sozinha, e isso encurta a vida do motor.',
           'liberar a ventilação e conferir se a motobomba não está trabalhando forçada para o filtro e a tubulação.'),
    achado('i-agenda', 'Casa de temporada parada por meses',
           'Depois de muito tempo parada, a motobomba pode travar: o selo cola, o rolamento oxida ou o capacitor falha. Ao ligar, ela só zumbe e não gira.',
           'não insistir ligando, porque o motor esquenta parado. Desliga e chama para conferir o eixo e o capacitor.'),
    achado('i-raio', 'Quadro elétrico antigo',
           'Tensão diferente da plaqueta, disjuntor inadequado ou fio fino fazem o motor trabalhar quente e queimar antes do tempo.',
           'conferir se a tensão da plaqueta bate com o quadro e se a proteção está certa. Na troca, a gente instala com a ligação e a proteção corretas.'),
  ],
  sozinho=[
    card('i-power', 'Disjuntor', 'Se desarmou, religue uma vez. Se desarmar de novo, deixe desligado: insistir pode queimar o motor de vez.'),
    card('i-filtro', 'Registros e cesto do pré-filtro', 'Confere se os registros estão abertos e se o cesto do pré-filtro não está cheio de folhas, travando a passagem da água.'),
    card('i-agenda', 'Timer e programação', 'Depois de falta de energia, o timer pode ter perdido o horário e a motobomba só parece parada.'),
    card('i-camera', 'Foto da plaqueta', 'Potência, vazão e tensão estão ali. Com a foto, a gente já indica o equivalente certo.'),
    card('i-alerta', CHAMAR, 'Motor zumbe e não gira, cheiro de queimado, disjuntor que desarma de novo, água pingando embaixo do motor ou carcaça muito quente. Desliga e manda a foto da plaqueta.'),
  ],
  faq=[
    ('Quanto tempo leva a troca da motobomba?', 'Com a motobomba certa em mãos, a troca costuma ser feita na mesma visita, em poucas horas. Se a hidráulica pedir adaptação, pode levar mais, e isso aparece no orçamento.'),
    ('Precisa esvaziar a piscina para trocar a motobomba?', 'Na maioria dos casos, não. Com os registros fechados, a troca é feita na casa de máquinas. Só em instalação abaixo do nível da água e sem registro pode ser preciso baixar o nível.'),
    ('A piscina pode ficar uns dias sem motobomba?', 'Pode, mas a água para de circular e de passar pelo filtro, e o tratamento costuma render menos. Por isso vale resolver logo.'),
  ])

PAG['troca-de-areia-do-filtro'] = dict(
  encontrar=[
    achado('i-filtro', 'Filtro pequeno para a piscina',
           'Quando o filtro é pequeno para o volume e para a motobomba, a areia satura rápido e a retrolavagem vira rotina de quase todo dia.',
           'conferir se o filtro combina com a piscina e com a motobomba. Às vezes, trocar o filtro compensa mais do que trocar só a areia (troca de filtro a partir de R$ 435, com material de instalação incluso).'),
    achado('i-agenda', 'Casa de temporada parada por meses',
           'Com o filtro parado, a areia costuma empedrar e abrir caminhos por onde a água passa sem ser filtrada.',
           'fazer uma retrolavagem mais longa ao religar. Se a pressão não volta ao normal, é hora de abrir o filtro e olhar a carga.'),
    achado('i-alerta', 'Crepina quebrada',
           'Areia no fundo da piscina logo depois de ligar a motobomba costuma ser crepina quebrada dentro do filtro.',
           'trocar as crepinas junto com a carga, porque com o filtro aberto o serviço sai de uma vez.'),
    achado('i-gota', 'Válvula seletora gasta pelo sol e pela maresia',
           'Em casa de máquinas aberta, a vedação da válvula seletora resseca e a água passa a sair pelo dreno, mesmo na posição filtrar.',
           'trocar a vedação ou a válvula na mesma visita da troca de carga.'),
  ],
  sozinho=[
    card('i-filtro', 'Retrolavagem e enxágue', 'Siga a sequência da válvula seletora e troque de posição sempre com a motobomba desligada.'),
    card('i-pressao', 'Manômetro', 'Anote a pressão logo depois da retrolavagem. Se ela sobe rápido nos dias seguintes, a carga perdeu a capacidade.'),
    card('i-power', 'Registros e cesto do pré-filtro', 'Registro meio fechado ou cesto cheio de folhas também mexem na pressão e confundem o diagnóstico.'),
    card('i-alerta', CHAMAR, 'Pressão que sobe logo depois de lavar, areia no fundo da piscina, água saindo pelo dreno da válvula ou manômetro parado. Aí é hora de abrir o filtro.'),
  ],
  faq=[
    ('Quanto tempo leva a troca de areia?', 'Costuma ser feita numa visita, em poucas horas, com a carga nova já levada.'),
    ('Precisa esvaziar a piscina para trocar a areia?', 'Não. Com os registros fechados, a troca é feita só no filtro.'),
    ('Dá para trocar a areia sozinho?', 'Dá, mas exige abrir o filtro, retirar a carga antiga e mexer nas crepinas sem quebrar nenhuma. Se uma crepina quebrar na remontagem, a areia volta para a piscina.'),
  ])

PAG['instalador-de-equipamentos-de-piscina'] = dict(
  confira=[
    card('i-calor', 'Potência para o volume da piscina', 'Bomba de calor pequena demais não dá conta nos dias frios, e motobomba grande demais força o filtro. Para bomba de calor, a <a href="/calculadora-bomba-de-calor/">calculadora de bomba de calor</a> dá o BTU/h pelas medidas, pela cidade e pela capa térmica.'),
    card('i-raio', 'Tensão: 220 V ou 380 V', 'A tensão do equipamento precisa bater com o quadro da casa de máquinas. Equipamento trifásico (380 V) numa casa só monofásica não liga sem adaptação.'),
    card('i-motobomba', 'Bitola das conexões', 'A entrada e a saída (por exemplo, 50 mm) precisam conversar com a tubulação que já existe. Bitola diferente pede adaptação, e isso entra no orçamento.'),
    card('i-pin', 'Espaço e ventilação', 'A bomba de calor precisa de ar circulando na frente e atrás, e a motobomba precisa de ventilação para não esquentar. Meça o espaço livre e compare com o manual.'),
  ],
  encontrar=[
    achado('i-raio', 'Tensão diferente do quadro',
           'É comum chegar um equipamento trifásico numa casa só monofásica, ou 127 V onde o quadro é 220 V. Aí ele não liga sem adaptação.',
           'mandar uma foto do quadro junto com o link, antes de comprar.'),
    achado('i-calor', 'Casa de máquinas pequena em cobertura',
           'Em cobertura, a bomba de calor muitas vezes não cabe com os afastamentos que o manual pede, e o rendimento cai.',
           'medir antes e, se precisar, pensar numa posição externa com o caminho da tubulação definido.'),
    achado('i-filtro', 'Motobomba nova maior que o filtro',
           'Trocar só a motobomba por uma mais forte costuma deixar o filtro trabalhando acima da medida, com pressão alta.',
           'conferir a vazão da motobomba com o filtro que já existe antes de fechar a compra.'),
    achado('i-power', 'Quadro elétrico antigo sem espaço',
           'Em casa mais antiga, o quadro muitas vezes não tem espaço para um circuito novo com disjuntor próprio.',
           'a foto do quadro mostra isso antes, e o ajuste aparece no orçamento, sem surpresa no dia.'),
  ],
  sozinho=[
    card('i-filtro', 'Registros', 'Depois da instalação, os registros ficam abertos. Se alguém mexer, a vazão cai e o equipamento pode entrar em proteção.'),
    card('i-power', 'Disjuntor', 'Cada equipamento fica com o seu disjuntor. Se desarmar, religue uma vez; se desarmar de novo, deixe desligado.'),
    card('i-agenda', 'Programação e timer', 'A gente deixa programado e explica. Depois de falta de energia, vale conferir se o horário continua certo.'),
    card('i-pressao', 'Retrolavagem', 'Com o filtro em dia, a vazão fica certa para a motobomba e para a bomba de calor.'),
    card('i-alerta', CHAMAR, 'Equipamento que não liga, disjuntor que desarma de novo, vazamento nas conexões ou barulho diferente. A mão de obra tem 90 dias de garantia.'),
  ],
  faq=[
    ('Quanto tempo leva a instalação?', 'Motobomba e filtro costumam ser instalados em poucas horas. Bomba de calor leva mais, porque envolve hidráulica, circuito elétrico próprio e programação, e na maioria dos casos fica pronta no mesmo dia.'),
    ('Precisa esvaziar a piscina para instalar?', 'Na maioria dos casos, não. A instalação é feita na casa de máquinas, com os registros fechados.'),
    ('Vale a pena comprar o equipamento pela internet?', 'Costuma valer pelo preço, desde que o modelo sirva na sua piscina. Por isso a gente confere o link antes. Se não servir, trocar com o vendedor é mais fácil antes de instalar.'),
  ])

TIT_ENC = ('Na região', 'O que a gente costuma encontrar.',
           'Situações comuns no litoral. Cada piscina é um caso, mas a causa costuma estar numa destas.')
TIT_SOZ = ('Antes de chamar', 'Quando dá para resolver sozinho e quando chamar.',
           'Estas conferências são simples e seguras, com o equipamento desligado. Se não resolver, ou se aparecer algum sinal do último quadro, é hora de chamar.')

def faq_add(s, faqs, pg):
    novos = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in faqs if f'<summary>{q}</summary>' not in s)
    if not novos: return s
    # entram antes de "Tem garantia?" (ou no fim da lista)
    m = re.search(r'<div class="faq">(.*?)</div>', s, re.S); assert m, pg
    corpo = m.group(1)
    k = corpo.find('<details><summary>Tem garantia?</summary>')
    corpo = corpo[:k] + novos + corpo[k:] if k >= 0 else corpo + novos
    return s[:m.start(1)] + corpo + s[m.end(1):]

def faq_ld(s):
    """FAQPage do JSON-LD = perguntas do HTML, na mesma ordem."""
    vis = [(html.unescape(re.sub(r'<[^>]+>', '', q)).strip(), html.unescape(re.sub(r'<[^>]+>', '', a)).strip())
           for q, a in re.findall(r'<details><summary>(.*?)</summary>(.*?)</details>', s, re.S)]
    def fix(m):
        d = json.loads(m.group(1)); achou = False
        for o in (d if isinstance(d, list) else [d]):
            if o.get('@type') == 'FAQPage':
                achou = True
                o['mainEntity'] = [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in vis]
        return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + '</script>' if achou else m.group(0)
    return re.sub(r'<script type="application/ld\+json">(.*?)</script>', fix, s, flags=re.S)

for pg, c in PAG.items():
    p = f'{pg}/index.html'; s = rd(p); s0 = s
    if 'id="encontramos"' not in s:
        if pg == 'instalador-de-equipamentos-de-piscina':
            novo = sec('data-o="1" class="sec dark"', 'confira-antes', 'Antes de comprar', 'Antes de comprar, confira estas 4 coisas.',
                       'Com o link do equipamento e uma foto da casa de máquinas, a gente confere tudo isso pra você.', c['confira'])
            s = rep(s, '<section data-bg="w" data-dbg="w" data-o="2" class="sec os-sec" id="o-que-instala"',
                    novo + '\n<section data-bg="w" data-dbg="w" data-o="2" class="sec os-sec" id="o-que-instala"', 1, pg)
            novo = (sec('data-o="3" class="sec dark"', 'encontramos', *TIT_ENC, c['encontrar']) + '\n' +
                    sec('data-bg="a" data-dbg="a" data-o="3" class="sec"', 'sozinho-ou-chamar', 'Depois de instalado', TIT_SOZ[1],
                        'Com o equipamento funcionando, estas conferências são simples e seguras. Se não resolver, é hora de chamar.', c['sozinho']))
            s = rep(s, '<section data-bg="w" data-dbg="w" data-o="4" class="sec faq-sec" id="duvidas"',
                    novo + '\n<section data-bg="w" data-dbg="w" data-o="4" class="sec faq-sec" id="duvidas"', 1, pg)
        elif 'extra_conferir' in c:
            # a seção "O que dá para conferir antes" vira "Quando dá para resolver sozinho e quando chamar"
            m = re.search(r'(<section data-o="2" class="sec dark" id="conferir" data-sec="conferir">\s*<div class="wrap">\s*)'
                          r'<p class="eyebrow">Antes de chamar</p>\s*<h2>O que dá para conferir antes\.</h2>\s*<div class="signs">(.*?)</div>\s*</div>\s*</section>', s, re.S)
            assert m, pg
            antigos = m.group(2)
            conf = (m.group(1) + f'<p class="eyebrow">{TIT_SOZ[0]}</p>\n    <h2>{TIT_SOZ[1]}</h2>\n'
                    f'    <div class="signs">{antigos}{"".join(c["extra_conferir"])}</div>\n  </div>\n</section>')
            enc = sec('data-bg="w" data-dbg="w" data-o="1" class="sec"', 'encontramos', *TIT_ENC, c['encontrar'])
            s = s[:m.start()] + enc + '\n' + conf + s[m.end():]
        else:
            # motor e areia: a seção do meio continua; as duas novas entram depois dela
            fundo1, fundo2 = ('w', 'a') if pg == 'motor-de-piscina-queimou' else ('a', 'w')
            novo = (sec(f'data-bg="{fundo1}" data-dbg="{fundo1}" data-o="2" class="sec"', 'encontramos', *TIT_ENC, c['encontrar']) + '\n' +
                    sec(f'data-bg="{fundo2}" data-dbg="{fundo2}" data-o="2" class="sec"', 'sozinho-ou-chamar', *TIT_SOZ, c['sozinho']))
            m = re.search(r'<section [^>]*id="o-que-a-gente-faz"', s); assert m, pg
            s = s[:m.start()] + novo + '\n' + s[m.start():]
    s = faq_add(s, c['faq'], pg)
    s = faq_ld(s)
    if s != s0: wr(p, s); alteradas.add(pg)

# ======================= PARTE 3: correções pequenas =======================
for pg, a, b in [
    ('motor-de-piscina-queimou', '<h1>Motor da piscina <b>queimou</b>: trocar ou consertar?</h1>', '<h1>Motor da piscina <b>queimou:</b> trocar ou consertar?</h1>'),
    ('bomba-de-calor-liga-e-desliga', 'Bomba de calor <b>liga e desliga sozinha</b>: o que pode ser.', 'Bomba de calor <b>liga e desliga sozinha:</b> o que pode ser.'),
    ('calculadora-bomba-de-calor', 'de <b>bomba de calor para piscina</b>: quantos', 'de <b>bomba de calor para piscina:</b> quantos'),
]:
    p = f'{pg}/index.html'; s = rd(p)
    if a in s: wr(p, rep(s, a, b, 1, pg)); alteradas.add(pg)

s = rd('index.html')
A = 'A página Quanto custa mostra os valores de mão de obra a partir de quanto.'
if A in s:
    wr('index.html', rep(s, A, 'A página Quanto custa mostra os valores a partir de cada serviço, com material de instalação incluso.', 2, 'home'))
    alteradas.add('index')

# title de /quanto-custa/ (pedido de 05/12; og:title e description ficam como estão)
s = rd('quanto-custa/index.html')
T0 = '<title>Quanto custa: instalação de motobomba a partir de R$ 265 | Fluxa</title>'
if T0 in s:
    wr('quanto-custa/index.html', rep(s, T0, '<title>Quanto custa instalar equipamento de piscina? | Fluxa</title>', 1, 'quanto-custa'))
    alteradas.add('quanto-custa')

OG0 = '<meta property="og:title" content="Quanto custa: instalação de motobomba a partir de R$ 265 · Fluxa">'
s = rd('quanto-custa/index.html')
if OG0 in s:
    wr('quanto-custa/index.html', rep(s, OG0, '<meta property="og:title" content="Quanto custa instalar equipamento de piscina? · Fluxa">', 1, 'quanto-custa og'))
    alteradas.add('quanto-custa')

# ======================= sitemap =======================
s = rd('sitemap.xml')
for pg in sorted(alteradas):
    loc = 'https://www.fluxapiscinas.com.br/' + ('' if pg == 'index' else pg + '/')
    s, k = re.subn(r'(<loc>' + re.escape(loc) + r'</loc>\s*)(?:<lastmod>[^<]*</lastmod>)?', lambda m: m.group(1) + f'<lastmod>{HOJE}</lastmod>', s)
    assert k == 1, ('sitemap', pg, k)
wr('sitemap.xml', s)

# ======================= conferência =======================
erros = []
for root, _, fs in os.walk(SITE):
    if '.netlify' in root: continue
    for f in fs:
        if not f.endswith('.html'): continue
        rel = os.path.relpath(os.path.join(root, f), SITE); t = open(os.path.join(root, f), encoding='utf-8').read()
        for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S): json.loads(b)
        for k in ('name="description"', 'property="og:description"'):
            m = re.search(r'<meta ' + k + r' content="([^"]*)"', t)
            if m and len(html.unescape(m.group(1))) > 155: erros.append((rel, k, len(html.unescape(m.group(1)))))
        vis = re.sub(r'<style.*?</style>|<script(?! type="application/ld\+json").*?</script>', '', t, flags=re.S)
        if re.search(r'</(?:b|a|span|strong|em)>:|[^\s>]\s+:(?![/\d])', html.unescape(re.sub(r'<(?!/?(?:b|a|span|strong|em)\b)[^>]+>', '', vis))):
            erros.append((rel, 'espaço/tag antes de :'))
        txt = html.unescape(re.sub(r'<[^>]+>', ' ', vis)).lower()
        for proib in [' limpeza', '20 anos']:
            if proib in txt and rel.split('/')[0] in PAG: erros.append((rel, proib))
assert not erros, erros
print('ok:', ', '.join(sorted(alteradas)))
