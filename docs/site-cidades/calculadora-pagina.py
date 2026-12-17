"""Calculadora nova de bomba de calor em /trocador-de-calor/#simulador (briefing de 29/11/2026): troca a seção do
simulador antigo (faixa em kW), carrega assets/calculadora.js, tira o código antigo do fluxa.js, põe o CSS e ajusta
os textos que falavam do simulador. Idempotente. Rodar DEPOIS de comunicacao-nova.py.
Uso: python3 -I calculadora-pagina.py <site_dir> <versao ?v=>"""
import sys, os, re
SITE, VER = sys.argv[1], sys.argv[2]
def rd(p): return open(os.path.join(SITE, p), encoding='utf-8').read()
def wr(p, s): open(os.path.join(SITE, p), 'w', encoding='utf-8').write(s)
def rep(s, a, b, onde):
    if b in s and a not in s: return s
    assert a in s, (onde, a[:80]); return s.replace(a, b)

def seg(chave, opcoes, padrao):
    return '<div class="seg">' + ''.join(f'<button type="button" data-set="{chave}" data-val="{v}" aria-pressed="{"true" if v == padrao else "false"}">{t}</button>' for v, t in opcoes) + '</div>'
def sel(id_, opcoes, padrao):
    return f'<select id="{id_}">' + ''.join(f'<option value="{v}"{" selected" if v == padrao else ""}>{t}</option>' for v, t in opcoes) + '</select>'

def tiles(chave, opcoes, padrao, cls=''):
    """cartões grandes de escolha (toque fácil no celular): opcoes = [(valor, título, dica)]"""
    return f'<div class="cw-tiles {cls}" role="group">' + ''.join(
        f'<button type="button" class="cw-tile" data-set="{chave}" data-val="{v}" aria-pressed="{"true" if v == padrao else "false"}"><b>{t}</b>{f"<small>{d}</small>" if d else ""}</button>'
        for v, t, d in opcoes) + '</div>'

WIZ = f"""<div class="cw" id="calc-wiz">
      <ol class="cw-prog" aria-label="Etapas da calculadora">
        <li class="on" data-p="1"><b>1</b><span>A piscina</span></li>
        <li data-p="2"><b>2</b><span>Como você usa</span></li>
        <li data-p="3"><b>3</b><span>Resultado</span></li>
      </ol>
      <form id="calc" class="cw-form" novalidate>
        <div class="cw-step" data-step="1">
          <h3 class="cw-q">Qual o tamanho da sua piscina?</h3>
          <p class="cw-lbl">Formato</p>
          {tiles('formato', [('retangular', 'Retangular', ''), ('redonda', 'Redonda ou oval', '')], 'retangular', 'cw-2')}
          <div class="cw-med" id="c-medidas">
            <div class="cw-in"><label for="c-comp">Comprimento</label><div class="cw-u"><input id="c-comp" type="text" inputmode="decimal" autocomplete="off" placeholder="8"><span>m</span></div></div>
            <div class="cw-in"><label for="c-larg">Largura</label><div class="cw-u"><input id="c-larg" type="text" inputmode="decimal" autocomplete="off" placeholder="4"><span>m</span></div></div>
            <div class="cw-in"><label for="c-prof">Profundidade média</label><div class="cw-u"><input id="c-prof" type="text" inputmode="decimal" autocomplete="off" value="1,4"><span>m</span></div></div>
          </div>
          <div class="cw-med cw-med2" id="c-volume" hidden>
            <div class="cw-in"><label for="c-litros">Volume</label><div class="cw-u"><input id="c-litros" type="text" inputmode="numeric" autocomplete="off" placeholder="44800"><span>litros</span></div></div>
            <div class="cw-in"><label for="c-area">Área da superfície <span class="cw-opc">(opcional)</span></label><div class="cw-u"><input id="c-area" type="text" inputmode="decimal" autocomplete="off" placeholder="32"><span>m²</span></div></div>
          </div>
          <label class="calc-chk"><input type="checkbox" id="c-sabe"> Já sei o volume em litros</label>
          <p class="cw-lbl">A piscina tem <span class="cw-opc">(opcional, pode marcar mais de um)</span></p>
          <div class="cw-tiles cw-3 cw-chips" role="group" aria-label="A piscina tem">
            <button type="button" class="cw-tile" data-extra="hidro" aria-pressed="false"><b>Hidromassagem</b></button>
            <button type="button" class="cw-tile" data-extra="cascata" aria-pressed="false"><b>Cascata</b></button>
            <button type="button" class="cw-tile" data-extra="borda" aria-pressed="false"><b>Borda infinita</b></button>
          </div>
          <div class="cw-med cw-ext">
            <div class="cw-in" id="c-borda-box" hidden><label for="c-borda-m">Comprimento da borda</label><div class="cw-u"><input id="c-borda-m" type="text" inputmode="decimal" autocomplete="off" placeholder="8"><span>m</span></div></div>
            <div class="cw-in" id="c-cascata-box" hidden><label for="c-cascata-m">Largura da cascata</label><div class="cw-u"><input id="c-cascata-m" type="text" inputmode="decimal" autocomplete="off" placeholder="1"><span>m</span></div></div>
            <div class="cw-in" id="c-hidro-box" hidden><label for="c-hidro-n">Bocais de hidro</label><div class="cw-u"><input id="c-hidro-n" type="text" inputmode="numeric" autocomplete="off" placeholder="4"><span>un.</span></div></div>
          </div>
          <p class="cw-err" id="cw-err-1" role="alert" hidden></p>
          <div class="cw-nav"><button type="button" class="btn btn-lar cw-next" data-go="2">Continuar →</button></div>
        </div>
        <div class="cw-step" data-step="2" hidden>
          <h3 class="cw-q">Onde fica e como você usa?</h3>
          <div class="cw-in cw-cid"><label for="c-cidade">Cidade</label><select id="c-cidade"><option value="">Escolha a cidade</option></select></div>
          <p class="cw-lbl">A piscina é</p>
          {tiles('ambiente', [('aberta', 'Aberta', 'ao ar livre'), ('coberta', 'Coberta ou fechada', 'dentro de casa ou com cobertura')], 'aberta', 'cw-2')}
          <div id="c-vento-box">
            <p class="cw-lbl">Vento no lugar</p>
            {tiles('vento', [('sem', 'Sem vento', 'muros ao redor'), ('fraco', 'Fraco', 'bairro com casas'), ('moderado', 'Moderado', 'área aberta'), ('forte', 'Forte', 'beira-mar, morro, cobertura')], 'fraco', 'cw-4')}
          </div>
          <p class="cw-lbl">Usa capa térmica todo dia?</p>
          {tiles('capa', [('1', 'Sim', 'cobre à noite'), ('0', 'Não', 'fica descoberta')], '1', 'cw-2')}
          <p class="cw-lbl">Quando você usa a piscina</p>
          {tiles('epoca', [('ano', 'O ano inteiro', ''), ('fora-inverno', 'Fora do inverno', ''), ('verao', 'Só no verão', '')], 'ano', 'cw-3')}
          <div class="cw-temp"><div class="cw-temp-h"><label for="c-tdes">Temperatura que você quer</label><b id="c-tdes-v">28 °C</b></div>
            <input id="c-tdes" type="range" min="26" max="38" value="28">
            <p class="calc-dica">27 a 29 °C pra lazer · 30 a 32 °C pra crianças · 34 a 38 °C pra hidro e spa</p></div>
          <label class="calc-chk"><input type="checkbox" id="c-comercial"> É de uso comercial (hotel, pousada, clube, academia)</label>
          <p class="cw-err" id="cw-err-2" role="alert" hidden></p>
          <div class="cw-nav"><button type="button" class="cw-back" data-go="1">← Voltar</button><button type="submit" class="btn btn-lar cw-next">Calcular</button></div>
        </div>
      </form>
      <div class="cw-step cw-res" data-step="3" hidden>
        <div class="out" id="calc-res" aria-live="polite"></div>
        <div class="calc-maq" id="calc-maq" aria-live="polite"></div>
        <div class="cw-nav cw-nav-fim"><button type="button" class="cw-back" data-go="1">← Refazer o cálculo</button></div>
      </div>
    </div>"""

SECAO = f'''<section data-bg="a" data-dbg="a" data-o="1" class="sec" id="simulador" data-sec="simulador">
  <div class="wrap">
    <p class="eyebrow">Calculadora de bomba de calor</p>
    <h2>Quantos BTU/h a sua piscina precisa?</h2>
    <p class="lead">Piscina aquecida não é luxo de verão. Em duas etapas rápidas você descobre a potência que a sua piscina precisa, e a gente te mostra as máquinas que podemos sugerir. Antes de instalar, a gente confirma tudo no local.</p>
    {WIZ}
    __PRECO__
  </div>
</section>'''

# 1. página
P = 'trocador-de-calor/index.html'; s = rd(P)
m = re.search(r'<section[^>]*id="simulador".*?</section>', s, re.S); assert m
preco = re.search(r'<p class="sim-preco">.*?</p>', m.group(0), re.S).group(0)
s = s[:m.start()] + SECAO.replace('__PRECO__', preco) + s[m.end():]
s = re.sub(r'<script src="\.\./assets/calculadora\.js[^"]*" defer></script>\n?', '', s)
# versão intermediária (1ª calculadora) -> texto final
s = s.replace('quantos BTU/h a piscina precisa e quais máquinas atendem, e a gente indica o modelo certo', 'quantos BTU/h a piscina precisa, e a gente indica o modelo certo')
s = s.replace('A calculadora mostra quantos BTU/h ela precisa e quais máquinas atendem, e a gente confere no local se a potência atende a sua piscina.', 'A calculadora mostra quantos BTU/h ela precisa, a gente indica as máquinas que atendem e confere no local se a potência serve pra sua piscina.')
s = rep(s, '<script src="../assets/ferramentas.js', f'<script src="../assets/calculadora.js?v={VER}" defer></script>\n<script src="../assets/ferramentas.js', P)
s = rep(s, 'Se ainda vai comprar, usa o simulador aqui embaixo pra saber a potência e a gente indica o modelo certo, pra você não errar na compra.',
        'Se ainda vai comprar, usa a calculadora aqui embaixo pra saber quantos BTU/h a piscina precisa, e a gente indica o modelo certo, pra você não errar na compra.', P)
s = rep(s, 'O simulador dá uma faixa, e a gente confere no local se a potência atende a sua piscina.',
        'A calculadora mostra quantos BTU/h ela precisa, a gente indica as máquinas que atendem e confere no local se a potência serve pra sua piscina.', P)
s = rep(s, 'Por isso o simulador pergunta se a piscina tem capa.', 'Por isso a calculadora pergunta se a piscina tem capa.', P)
s = rep(s, 'data-ev="cta_simulador">Simular potência →', 'data-ev="cta_simulador">Calcular a potência →', P)
s = rep(s, '<a href="#simulador">Simulador</a>', '<a href="#simulador">Calculadora</a>', P)
wr(P, s)
P = 'bomba-de-calor-nao-esquenta/index.html'; s = rd(P)
s = s.replace('O simulador do site dá uma estimativa para a sua piscina.', 'A calculadora do site dá uma estimativa para a sua piscina.'); wr(P, s)  # calculadora-seo.py troca depois por um link
P = 'index.html'; s = rd(P)
s = rep(s, 'data-ev="cta_simulador_card">Simular potência</a>', 'data-ev="cta_simulador_card">Calcular a potência</a>', P); wr(P, s)
P = 'llms.txt'; s = rd(P)
s = s.replace('calculadora de potência em BTU/h com indicação de modelos', 'calculadora de potência em BTU/h (mostra na hora os modelos que atendem, de 5 marcas, com link para ver o preço)')
s = rep(s, 'aquecimento de piscina, simulador de potência, inverter x on/off', 'aquecimento de piscina, calculadora de potência em BTU/h (mostra na hora os modelos que atendem, de 5 marcas, com link para ver o preço), inverter x on/off', P); wr(P, s)

# 2. JS antigo do simulador sai do fluxa.js; evento novo conta como Lead no Meta
P = 'assets/fluxa.js'; s = rd(P)
s = re.sub(r"\n  /\* simulador de aquecimento: mostra uma FAIXA de potência.*?\n    calc\(\);\n  \}\n", '\n', s, flags=re.S)
assert 'simulador de aquecimento' not in s and "getElementById('s-c')" not in s
s = rep(s, "simulador_whatsapp:'Lead', teste_whatsapp:'Lead' }", "simulador_whatsapp:'Lead', teste_whatsapp:'Lead', calculadora_whatsapp:'Lead' }", P); wr(P, s)

# 3. CSS
P = 'assets/fluxa.css'; css = rd(P)
MARCA = '/* Calculadora de bomba de calor (29/11/2026) */'
BLOCO = MARCA + '''
.calc-form{display:flex;flex-direction:column;gap:22px}
.calc-step{border:0;margin:0;padding:0;min-width:0}
.calc-step legend{display:flex;align-items:center;gap:10px;font-weight:800;font-size:17px;color:var(--mar);margin-bottom:12px;padding:0}
.calc-n{display:inline-grid;place-items:center;width:26px;height:26px;border-radius:50%;background:var(--lar);color:#fff;font-size:13px;font-weight:800}
.calc-form .fields{margin-top:14px}
.calc-form .fields.calc-2{grid-template-columns:repeat(2,minmax(0,1fr))!important}
.calc-f{display:flex;flex-direction:column;gap:6px;margin-top:16px}
.calc-f label{font-size:13px;font-weight:700;color:var(--mar)}
.calc-form select,.calc-f input{font:inherit;font-size:16px;padding:12px;border:1.5px solid var(--line);border-radius:12px;background:#fff;color:#111;width:100%;box-sizing:border-box}
.calc-chk{display:flex;gap:10px;align-items:flex-start;margin-top:12px;font-size:14px;color:#2E3135;cursor:pointer}
.calc-chk input{width:18px;height:18px;margin-top:1px;flex:none;accent-color:var(--mar)}
.calc-dica{font-size:12.5px;color:#5A6470;margin:8px 0 0}
.calc-msg{margin:0;font-size:17px;line-height:1.5}
.calc-resumo{margin:0;font-size:13px;opacity:.75}
.out .big small{font-size:22px}
.calc-maq:empty{display:none}
.calc-maq{margin-top:22px}
.maq-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px}
.maq{position:relative;background:#fff;border:1px solid #E3DCCD;border-radius:18px;padding:18px;display:flex;flex-direction:column;gap:10px}
.maq img,.maq-foto-vazia{width:100%;aspect-ratio:4/3;object-fit:contain;border-radius:12px;background:#F4F1EA}
.maq-foto-vazia{display:grid;place-items:center;color:var(--mar)}
.maq img{height:auto;background:#fff;border:1px solid #EFEAE0;box-sizing:border-box}
.maq-foto-vazia[hidden]{display:none!important}
.maq-foto-vazia svg{width:44px;height:44px;opacity:.5}
.maq h3{margin:0;font-size:18px;color:var(--mar)}
.maq-cap,.maq-h{margin:0;font-size:14px;color:#2E3135}
.maq-h{font-weight:700}
.maq-selo{position:absolute;top:12px;left:12px;background:var(--lar);color:#fff;font-size:11px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;padding:5px 10px;border-radius:999px}
.maq-aviso{margin:0;font-size:13px;color:#8A4B00;background:#FFF3E2;border-radius:10px;padding:8px 10px}
.maq .btn{width:100%;justify-content:center;white-space:normal;text-align:center}
.maq-sob{background:#fff;border:1px solid #E3DCCD;border-radius:18px;padding:20px;font-size:16px}
.calc-afil{font-size:12.5px;color:#5A6470;margin:12px 0 0}
.calc-geral{margin-top:18px;display:flex;flex-direction:column;align-items:flex-start;gap:10px}
.calc-geral .fine{opacity:1;color:#5A6470}
.calc-maq > .btn{margin-top:4px}
@media(max-width:520px){.calc-geral .btn{width:100%;justify-content:center}}
.calc-form [hidden]{display:none!important}
.calc-form .range:has(.seg){display:block!important}
.calc-form .seg{margin-top:8px;flex-direction:row;flex-wrap:wrap}
.maq .maq-ml{background:#fff;color:var(--mar);box-shadow:inset 0 0 0 1.5px var(--mar)}
.maq .btn{font-size:15px;padding-left:12px;padding-right:12px}
#calc-res .kpis b{white-space:nowrap}
.calc-tit{margin:0;font-size:12px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:var(--lar)}
@media(min-width:901px){.sim-grid > #calc-res{align-self:start;position:sticky;top:84px}}
.calc-lead{background:#fff;border:1px solid #E3DCCD;border-radius:18px;padding:22px;display:flex;flex-direction:column;gap:10px;align-items:flex-start}
.calc-lead p{margin:0;font-size:15.5px;color:#2E3135}
.calc-lead .calc-lead-t{font-size:20px;font-weight:800;color:var(--mar);line-height:1.25}
.calc-lead .btn{margin-top:6px}
.calc-lead.calc-esp{margin-top:18px;border-color:#E9B98A;background:#FFF8F0}
.maq-prev{position:relative;display:block;width:100%;margin:6px 0 2px;padding:0;border:0;background:none;font:inherit;cursor:pointer;text-align:left}
.maq-prev-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.maq-prev-c{display:flex;flex-direction:column;gap:8px;background:#fff;border:1px solid #E3DCCD;border-radius:14px;padding:10px}
.maq-prev-img{display:grid;place-items:center;aspect-ratio:4/3;border-radius:10px;background:#F4F1EA;overflow:hidden;color:var(--mar)}
.maq-prev-img img{width:100%;height:100%;object-fit:contain;filter:blur(10px);transform:scale(1.15)}
.maq-prev-img img.maq-prev-gen{object-fit:cover}
.maq-prev-img svg{width:44px;height:44px;opacity:.5;filter:blur(4px)}
.maq-prev-txt{display:flex;flex-direction:column;gap:8px;min-width:0;flex:1}
.maq-prev-sk{height:12px;border-radius:6px;background:#E6E1D6}
.maq-prev-sk.curto{width:60%}
.maq-prev-cap{font-size:13px;font-weight:800;color:#9A958A;letter-spacing:.04em}
.maq-prev-selo{position:absolute;z-index:1;top:50%;left:50%;transform:translate(-50%,-50%);background:var(--mar);color:#fff;font-size:13.5px;font-weight:800;padding:8px 14px;border-radius:999px;white-space:nowrap;box-shadow:0 6px 18px rgba(0,0,0,.18)}
.maq-prev:hover .maq-prev-selo,.maq-prev:focus-visible .maq-prev-selo{background:var(--lar)}
@media(max-width:520px){.maq-prev-grid{grid-template-columns:1fr}.maq-prev-c{flex-direction:row;align-items:center}.maq-prev-img{width:96px;flex:none}.maq-prev-c .maq-prev-txt{flex:1}}
.calc-esp .fine{font-size:13.5px;color:#5B6066}
@media(max-width:520px){.calc-lead.calc-esp .btn{white-space:normal;text-align:center;line-height:1.25;padding-top:12px;padding-bottom:12px}}
.calc-nota{margin:12px 0 0;opacity:1!important;color:#5A6470}
.calc-equipe{margin:0 0 10px;font-size:13px;font-weight:700;color:#8A4B00}
@media(max-width:520px){.calc-lead .btn{width:100%;justify-content:center;font-size:14px;white-space:nowrap;padding-left:10px;padding-right:10px}}
@media(max-width:380px){.calc-lead .btn{font-size:13px;gap:6px}.calc-lead .btn svg{width:16px;height:16px}}
.lead-form{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;width:100%;margin-top:6px}
.lf{display:flex;flex-direction:column;gap:6px;min-width:0}
.lf label{font-size:12px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:#2E3135}
.lf input,.lf select{font:inherit;font-size:16px;padding:12px;border:1.5px solid var(--line);border-radius:12px;background:#fff;color:#111;width:100%;box-sizing:border-box}
.lf input:focus,.lf select:focus{outline:2px solid var(--lar);outline-offset:1px}
.lf-hp{position:absolute!important;left:-9999px!important;width:1px!important;height:1px!important;opacity:0}
.lead-form .lf-ok,.lead-form .lf-erro,.lead-form .btn{grid-column:1/-1}
.lead-form .lf-ok{margin-top:2px;font-size:13.5px}
.lead-form .lf-ok a{color:var(--mar)}
.lf-erro{margin:0;font-size:14px;font-weight:700;color:#B3261E}
.lf-erro a{color:#B3261E}
.lead-form .btn{justify-self:start}
.lead-form .btn[disabled]{opacity:.6;cursor:wait}
.lf-alt{font-size:14px;font-weight:700;color:var(--mar);text-decoration:underline;text-decoration-color:var(--lar);text-underline-offset:3px;margin-top:4px}
.calc-sug{margin-bottom:16px}
.calc-sug p,.calc-pers p{margin:0;font-size:15.5px;color:#2E3135}
.calc-sug .calc-lead-t,.calc-pers .calc-lead-t{font-size:20px;font-weight:800;color:var(--mar);line-height:1.25;margin-bottom:6px}
.calc-pers{margin-top:18px;background:#fff;border:1px solid #E3DCCD;border-radius:18px;padding:22px;display:flex;flex-direction:column;gap:10px;align-items:flex-start}
.calc-pers .btn{margin-top:6px}
.ind-res{margin-bottom:20px}
@media(max-width:700px){.lead-form{grid-template-columns:1fr}.lead-form .btn{justify-self:stretch;justify-content:center}.calc-pers .btn{width:100%;justify-content:center;white-space:nowrap;font-size:14px}}
.maq-foto-vazia{aspect-ratio:16/5!important}
.maq-grid:has(.maq img) .maq-foto-vazia{aspect-ratio:4/3!important}
.calc-tab-wrap{margin-top:28px;overflow-x:auto;-webkit-overflow-scrolling:touch}
.calc-tab{width:100%;min-width:480px;border-collapse:collapse;background:#fff;border:1px solid #E3DCCD;border-radius:16px;overflow:hidden;font-size:15px}
.calc-tab th{background:var(--mar);color:#fff;text-align:left;font-size:12px;letter-spacing:.08em;text-transform:uppercase;padding:12px 16px}
.calc-tab td{padding:12px 16px;border-top:1px solid #EAE3D6;color:#111}
.calc-tab td.v{font-weight:800;color:var(--mar);white-space:nowrap}
.calc-tab-nota{font-size:13px;color:#5A6470;margin:12px 0 0}
@media(max-width:520px){.calc-tab{min-width:0;font-size:13.5px}.calc-tab th,.calc-tab td{padding:10px 8px}.calc-tab th{font-size:10.5px;letter-spacing:.04em}}
/* passo a passo (29/11/2026) */
.cw{max-width:980px;margin:36px auto 0;background:#fff;border:1px solid #E3DCCD;border-radius:26px;box-shadow:0 34px 70px -46px rgba(10,39,64,.5);overflow:hidden}
.cw-prog{list-style:none;margin:0;padding:18px 32px;display:flex;gap:10px;background:#F7F4EE;border-bottom:1px solid #EAE3D6}
.cw-prog li{flex:1;display:flex;align-items:center;gap:10px;font-weight:800;font-size:14px;color:#8A8F96;min-width:0}
.cw-prog li b{display:grid;place-items:center;width:30px;height:30px;border-radius:50%;background:#E6E0D4;color:#5A6470;font-size:14px;flex:none;transition:background .2s}
.cw-prog li span{white-space:nowrap}
.cw-prog li:not(:last-child)::after{content:"";flex:1;height:2px;background:#E6E0D4;border-radius:2px;min-width:12px}
.cw-prog li.on{color:var(--mar)} .cw-prog li.on b{background:var(--lar);color:#fff}
.cw-prog li.ok{color:var(--mar)} .cw-prog li.ok b{background:var(--mar);color:#fff} .cw-prog li.ok::after{background:var(--mar)}
.cw-step{padding:30px 34px 30px;animation:cwIn .25s ease-out}
@keyframes cwIn{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){.cw-step{animation:none}}
.cw-q{margin:0 0 6px;font-size:clamp(22px,2.6vw,28px);color:var(--mar);line-height:1.2}
.cw-lbl{margin:22px 0 9px;font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#5A6470}
.cw-tiles{display:grid;gap:10px}
.cw-2{grid-template-columns:repeat(2,minmax(0,1fr))}.cw-3{grid-template-columns:repeat(3,minmax(0,1fr))}.cw-4{grid-template-columns:repeat(4,minmax(0,1fr))}
.cw-tile{display:flex;flex-direction:column;align-items:flex-start;justify-content:center;gap:3px;text-align:left;padding:13px 16px;border-radius:14px;border:1.5px solid #E3DCCD;background:#fff;cursor:pointer;font:inherit;color:#111;min-height:58px;transition:border-color .15s,background .15s,box-shadow .15s}
.cw-tile b{font-size:15.5px;font-weight:800;color:var(--mar)}
.cw-tile small{font-size:12.5px;color:#5A6470;line-height:1.3}
.cw-tile:hover{border-color:#C9BFAE}
.cw-tile:focus-visible{outline:2px solid var(--lar);outline-offset:2px}
.cw-tile[aria-pressed=true]{border-color:var(--mar);background:#F2F6F9;box-shadow:inset 0 0 0 1px var(--mar)}
.cw-tile[aria-pressed=true] b::after{content:" ✓";color:var(--lar)}
.cw-med{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:22px}
.cw-med2{grid-template-columns:repeat(2,minmax(0,1fr))}
.cw [hidden]{display:none!important}
.cw-in{display:flex;flex-direction:column;gap:7px;min-width:0}
.cw-in label{font-size:13px;font-weight:700;color:#2E3135}
.cw-u{position:relative}
.cw-u input{width:100%;box-sizing:border-box;font:inherit;font-size:20px;font-weight:700;padding:14px 58px 14px 16px;border:1.5px solid #E3DCCD;border-radius:14px;color:#111;background:#fff}
.cw-u span{position:absolute;right:14px;top:50%;transform:translateY(-50%);font-size:14px;color:#8A8F96;font-weight:700;pointer-events:none}
.cw-u input:focus,.cw-cid select:focus{outline:2px solid var(--lar);outline-offset:1px;border-color:transparent}
.cw .calc-chk{margin-top:14px}
.cw-cid{margin-top:16px}
.cw-cid select{font:inherit;font-size:17px;font-weight:600;padding:14px;border:1.5px solid #E3DCCD;border-radius:14px;background:#fff;color:#111;width:100%}
.cw-temp{margin-top:24px}
.cw-temp-h{display:flex;justify-content:space-between;align-items:baseline}
.cw-temp-h label{font-size:12px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#5A6470}
.cw-temp-h b{font-size:26px;color:var(--lar);white-space:nowrap;margin-left:12px}
.cw-temp input[type=range]{width:100%;margin-top:8px;accent-color:var(--lar)}
.cw-ext{margin-top:12px}.cw-ext:not(:has(.cw-in:not([hidden]))){display:none}
.cw-opc{text-transform:none;letter-spacing:0;font-weight:600;color:#8A8F96}
.cw-err{margin:16px 0 0;font-weight:700;color:#B3261E;font-size:14.5px}
.cw-nav{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:28px}
.cw-nav .cw-next{margin-left:auto;min-width:200px;justify-content:center}
.cw-back{background:none;border:0;font:inherit;font-weight:800;color:var(--mar);cursor:pointer;padding:12px 4px;text-decoration:underline;text-decoration-color:var(--lar);text-underline-offset:4px}
.cw-res{padding:0 0 28px}
.cw-res .out{border-radius:0;display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);align-items:center;gap:28px;padding:32px 34px}
.cw-res .out .calc-resumo{margin-top:10px}
.cw-res .calc-maq{padding:24px 34px 0;margin:0}
.cw-res .cw-nav-fim{padding:0 34px;margin-top:20px}
.cw-cta{background:linear-gradient(135deg,#FFF4E8,#fff 70%);border-color:#F3CFA8}
.cw-cta .btn{margin-top:8px}
.ind-res{border-radius:22px;display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);align-items:center;gap:28px;padding:30px 32px}
@media(max-width:900px){.cw-res .out,.ind-res{grid-template-columns:1fr;gap:18px}}
@media(max-width:700px){
 .cw{margin:24px 0 0;border-radius:22px}
 .cw-prog{padding:14px 18px;gap:6px}
 .cw-prog li{gap:6px;font-size:13px}
 .cw-prog li{flex:1 1 0}
 .cw-prog li.on{flex-grow:2.4}
 .cw-prog li span{display:none}
 .cw-prog li.on span{display:inline;overflow:hidden;text-overflow:ellipsis}
 .cw-step{padding:22px 18px 24px}
 .cw-med{gap:8px}
 .cw-med .cw-in label{font-size:12px;line-height:1.2;min-height:2.4em;display:flex;align-items:flex-end}
 .cw-u input{font-size:18px;padding:13px 28px 13px 12px}
 .cw-u span{right:10px;font-size:13px}
 .cw-med2 .cw-u input{padding-right:58px}
 .cw-4{grid-template-columns:repeat(2,minmax(0,1fr))}
 .cw-3{grid-template-columns:1fr}
 .cw-chips{display:flex;flex-wrap:wrap;gap:8px}
 .cw-ext{grid-template-columns:repeat(2,minmax(0,1fr))}
 .cw-chips .cw-tile{min-height:0;padding:11px 14px;border-radius:999px}
 .cw-chips .cw-tile b{font-size:14.5px}
 .cw-tile{padding:12px 14px;min-height:54px}
 .cw-nav .cw-next{flex:1;min-width:0}
 .cw-res .out,.ind-res{padding:24px 18px}
 .cw-res .calc-maq{padding:18px 18px 0}
 .cw-res .cw-nav-fim{padding:0 18px}
 .cw-cta .btn,.cw .calc-pers .btn{width:100%;justify-content:center;white-space:normal;text-align:center;line-height:1.25}
 .cw-res .out .big{font-size:clamp(44px,14vw,60px)}
 .cw-res .out .big small{font-size:17px;margin-left:4px}
 .cw-res .kpis{grid-template-columns:minmax(0,.9fr) minmax(0,1.05fr) minmax(0,1.2fr)}
 .cw-res .kpis div{padding:11px 7px}
 .cw-res .kpis span{font-size:8.5px;letter-spacing:.2px}
 .cw-res .kpis b{font-size:14px;white-space:nowrap}
}
.calc-barra{display:none}
@media(max-width:900px){.calc-barra{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(86px + env(safe-area-inset-bottom));z-index:46;display:flex;align-items:center;gap:10px;background:var(--mar);color:#fff;border:0;border-radius:999px;padding:11px 18px;font:800 15px Montserrat,sans-serif;box-shadow:0 12px 28px -12px rgba(10,39,64,.6);cursor:pointer;white-space:nowrap}
 .calc-barra[hidden]{display:none}
 .calc-barra small{font-weight:700;color:var(--lar);font-size:13px}}
@media(max-width:520px){#calc-res .kpis b{font-size:13px}#calc-res .kpis div{padding:12px 10px}.maq .btn{font-size:14px}}
'''
# o bloco fica sempre no fim do arquivo: corta da 1ª marca até o fim (inclui sobras de versões antigas que duplicavam)
cortes = [css.find(x) for x in (MARCA, '/* passo a passo (29/11/2026) */') if x in css]
if cortes:
    css = css[:min(cortes)]
css = css.rstrip('\n') + '\n\n' + BLOCO
wr(P, css)
print('ok')
