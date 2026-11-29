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

FORM = f'''<form class="card calc-form" id="calc" novalidate>
        <fieldset class="calc-step"><legend><span class="calc-n">1</span>A piscina</legend>
          <div class="range" style="margin-top:4px"><div class="range-h"><span>Formato</span></div>{seg('formato', [('retangular', 'Retangular'), ('redonda', 'Redonda ou oval')], 'retangular')}</div>
          <div class="fields" id="c-medidas">
            <div class="f"><label for="c-comp">Compr. (m)</label><input id="c-comp" type="text" inputmode="decimal" autocomplete="off" placeholder="8"></div>
            <div class="f"><label for="c-larg">Largura (m)</label><input id="c-larg" type="text" inputmode="decimal" autocomplete="off" placeholder="4"></div>
            <div class="f"><label for="c-prof">Prof. média (m)</label><input id="c-prof" type="text" inputmode="decimal" autocomplete="off" value="1.4"></div>
          </div>
          <div class="fields calc-2" id="c-volume" hidden>
            <div class="f"><label for="c-litros">Volume (litros)</label><input id="c-litros" type="text" inputmode="numeric" autocomplete="off" placeholder="44800"></div>
            <div class="f"><label for="c-area">Área da superfície (m²)</label><input id="c-area" type="text" inputmode="decimal" autocomplete="off" placeholder="32"></div>
          </div>
          <label class="calc-chk"><input type="checkbox" id="c-sabe"> Já sei o volume em litros</label>
          <label class="calc-chk"><input type="checkbox" id="c-especial"> Tem borda infinita, cascata ou hidromassagem, ou é de uso comercial</label>
        </fieldset>
        <fieldset class="calc-step"><legend><span class="calc-n">2</span>Onde e como usa</legend>
          <div class="f calc-f"><label for="c-regiao">Região</label><select id="c-regiao"><option value="">Escolha a região</option></select></div>
          <div class="range"><div class="range-h"><span>Ambiente</span></div>{seg('ambiente', [('aberta', 'Aberta'), ('coberta', 'Coberta ou fechada')], 'aberta')}</div>
          <div class="f calc-f" id="c-vento-box"><label for="c-vento">Vento</label>{sel('c-vento', [('sem', 'Sem vento (muros ao redor)'), ('fraco', 'Fraco'), ('moderado', 'Moderado'), ('forte', 'Forte (litoral, morro, cobertura)')], 'fraco')}</div>
          <div class="range"><div class="range-h"><span>Capa térmica todo dia?</span></div>{seg('capa', [('1', 'Sim'), ('0', 'Não')], '1')}</div>
          <div class="f calc-f"><label for="c-epoca">Época de uso</label>{sel('c-epoca', [('ano', 'Ano inteiro'), ('fora-inverno', 'Fora do inverno'), ('verao', 'Só no verão')], 'ano')}</div>
        </fieldset>
        <fieldset class="calc-step"><legend><span class="calc-n">3</span>Temperatura</legend>
          <div class="f calc-f"><label for="c-tatual">Temperatura atual da água (°C)</label><input id="c-tatual" type="text" inputmode="decimal" autocomplete="off" value="20"></div>
          <div class="range"><div class="range-h"><label for="c-tdes">Temperatura desejada</label><b id="c-tdes-v">28 °C</b></div><input id="c-tdes" type="range" min="26" max="32" value="28">
            <p class="calc-dica">27 a 29 °C pra lazer · 29 a 32 °C pra crianças e hidro</p></div>
        </fieldset>
      </form>'''

SECAO = f'''<section data-bg="a" data-dbg="a" data-o="1" class="sec" id="simulador" data-sec="simulador">
  <div class="wrap">
    <p class="eyebrow">Calculadora de bomba de calor</p>
    <h2>Quantos BTU/h a sua piscina precisa?</h2>
    <p class="lead">Piscina aquecida não é luxo de verão. Coloca as medidas, a região e como você usa a piscina: a calculadora mostra quantos BTU/h ela precisa, e a gente te indica as máquinas que atendem. Antes de instalar, a gente confirma tudo no local.</p>
    <div class="sim-grid">
      {FORM}
      <div class="out" id="calc-res" aria-live="polite"><p class="calc-msg">Preencha as medidas da piscina e a região pra ver quantos BTU/h ela precisa.</p></div>
    </div>
    <div class="calc-maq" id="calc-maq" aria-live="polite"></div>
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
s = s.replace('calculadora de potência em BTU/h com indicação de modelos', 'calculadora de potência em BTU/h (a Fluxa indica os modelos pelo WhatsApp)')
s = rep(s, 'aquecimento de piscina, simulador de potência, inverter x on/off', 'aquecimento de piscina, calculadora de potência em BTU/h (a Fluxa indica os modelos pelo WhatsApp), inverter x on/off', P); wr(P, s)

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
.calc-tab-wrap{margin-top:28px;overflow-x:auto;-webkit-overflow-scrolling:touch}
.calc-tab{width:100%;min-width:480px;border-collapse:collapse;background:#fff;border:1px solid #E3DCCD;border-radius:16px;overflow:hidden;font-size:15px}
.calc-tab th{background:var(--mar);color:#fff;text-align:left;font-size:12px;letter-spacing:.08em;text-transform:uppercase;padding:12px 16px}
.calc-tab td{padding:12px 16px;border-top:1px solid #EAE3D6;color:#111}
.calc-tab td.v{font-weight:800;color:var(--mar);white-space:nowrap}
.calc-tab-nota{font-size:13px;color:#5A6470;margin:12px 0 0}
@media(max-width:520px){.calc-tab{min-width:0;font-size:13.5px}.calc-tab th,.calc-tab td{padding:10px 8px}.calc-tab th{font-size:10.5px;letter-spacing:.04em}}
.calc-barra{display:none}
@media(max-width:900px){.calc-barra{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(86px + env(safe-area-inset-bottom));z-index:46;display:flex;align-items:center;gap:10px;background:var(--mar);color:#fff;border:0;border-radius:999px;padding:11px 18px;font:800 15px Montserrat,sans-serif;box-shadow:0 12px 28px -12px rgba(10,39,64,.6);cursor:pointer;white-space:nowrap}
 .calc-barra[hidden]{display:none}
 .calc-barra small{font-weight:700;color:var(--lar);font-size:13px}}
@media(max-width:520px){#calc-res .kpis b{font-size:13px}#calc-res .kpis div{padding:12px 10px}.maq .btn{font-size:14px}}
'''
if MARCA in css:
    i = css.index(MARCA); j = css.find('\n/*', i + len(MARCA)); css = css[:i] + (css[j + 1:] if j >= 0 else '')
css = css.rstrip('\n') + '\n\n' + BLOCO
wr(P, css)
print('ok')
