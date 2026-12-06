/* Calculadora de bomba de calor (/trocador-de-calor/#simulador) — 29/11/2026
   Método: potência pra subir 1 °C em 4 h + perdas pela superfície no dia mais frio de uso (padrão Komeco/Fromtherm).
   Números ajustáveis em assets/calculadora-config.json; modelos em assets/catalogo-bombas.json
   (gerado da planilha por docs/site-cidades/catalogo.py). Nenhum preço no site: o preço é visto no Mercado Livre. */
(function (root) {
  'use strict';
  var BTU = 3.412, WH_LITRO = 1.163;

  /* ---------- cálculo ---------- */
  function calcular(e, cfg) {
    var area, vol;
    if (e.sabeVolume) { area = e.area > 0 ? e.area : areaPorVolume(e.litros); vol = e.litros; }
    else {
      area = e.formato === 'redonda' ? Math.PI * e.comprimento * e.largura / 4 : e.comprimento * e.largura;
      vol = area * e.profundidade * 1000;
    }
    var reg = (e.cidade !== undefined && cfg.cidades && cfg.cidades[e.cidade])
      ? { id: 'cidade', nome: cfg.cidades[e.cidade].nome, curto: cfg.cidades[e.cidade].nome, tar: cfg.cidades[e.cidade].tar }   // calculadora de SC: por cidade
      : cfg.regioes.filter(function (r) { return r.id === e.regiao; })[0];                                                      // códigos antigos e testes do briefing
    var coberta = e.ambiente === 'coberta';
    var tar = reg.tar + cfg.epoca[e.epoca].ajuste + (coberta ? cfg.cobertaAjuste : 0);
    var dT = Math.max(cfg.deltaTMin, e.tDesejada - tar);
    var U = coberta ? cfg.U.coberta : cfg.U[e.vento];
    var fCapa = e.capa ? (coberta ? cfg.fCapa.coberta : cfg.fCapa.aberta) : cfg.fCapa.sem;
    var pAquec = vol * WH_LITRO / cfg.horasPorGrau;
    var pPerdas = area * U * dT * fCapa;
    var ex = extrasW(e, cfg, coberta);
    var btu = Math.ceil(Math.round((pAquec + pPerdas + ex.total) * BTU * 1000) / 1000 / 100) * 100;
    var temBorda = (e.extras || []).indexOf('borda') >= 0;
    return { area: area, volume: vol, tar: tar, pPerdas: pPerdas, btu: btu, regiao: reg, extras: ex,
      volAquec: vol * (temBorda && cfg.extras ? 1 + cfg.extras.tanquePct / 100 : 1) };   // tanque de compensação entra no 1º aquecimento
  }

  /* borda/cascata por metro e hidro por bocal (padrão Komeco/Fromtherm): somados ao total, sem vento nem capa */
  function medidasExtras(e, cfg) {
    var x = cfg.extras || {}, tem = function (k) { return (e.extras || []).indexOf(k) >= 0; };
    return { borda: tem('borda') ? (e.bordaM > 0 ? e.bordaM : Math.max(e.comprimento || 0, Math.sqrt(e.area || 0))) : 0,
      cascata: tem('cascata') ? (e.cascataM > 0 ? e.cascataM : x.cascataPadraoM || 1) : 0,
      hidro: tem('hidro') ? (e.hidroN > 0 ? e.hidroN : x.hidroBocaisPadrao || 4) : 0 };
  }
  function extrasW(e, cfg, coberta) {
    var x = cfg.extras || {}, m = medidasExtras(e, cfg), f = coberta ? (x.fatorCoberta || 1) : 1;
    var borda = m.borda * (x.bordaBtuM || 0) / BTU * f, cascata = m.cascata * (x.cascataBtuM || 0) / BTU * f;
    var hidro = m.hidro * Math.max(0, (x.hidroKcal27 || 0) + (x.hidroKcalPorGrau || 0) * (e.tDesejada - 27)) * WH_LITRO * f;
    return { m: m, borda: borda, cascata: cascata, hidro: hidro, total: borda + cascata + hidro };
  }

  /* só os litros: área estimada = volume ÷ 1,4 m de profundidade média */
  function areaPorVolume(litros) { return Math.round(litros / 1000 / 1.4 * 10) / 10; }
  function areaEstimada(e) { return !!e.sabeVolume && e.litros > 0 && Math.abs(e.area - areaPorVolume(e.litros)) < 0.06; }
  /* fora de SC: região escolhida em vez de cidade; a Fluxa não instala lá */
  function foraSC(e) { return e.cidade === undefined && !!e.regiao; }

  /* horas do primeiro aquecimento com a capacidade usada na escolha (BTU/h); null = não aquece */
  function primeiroAquecimento(r, capBtu, e) {
    var capW = capBtu / BTU;
    if (capW <= r.pPerdas) return null;   // borda/cascata/hidro desligadas no 1º aquecimento
    return (r.volAquec || r.volume) * WH_LITRO * Math.max(0, e.tDesejada - e.tAtual) / (capW - r.pPerdas);
  }

  /* ---------- escolha dos modelos ---------- */
  function escolher(r, e, catalogo, cfg) {
    var col = (cfg.epoca[e.epoca] || {}).capacidade === 'cap15' ? 'cap15' : 'nominal';   // por época (como o simulador Komeco): ano inteiro = ar a 15 °C; fora do inverno/verão = nominal, ar a 26 °C
    var comLink = cfg.soComLink ? catalogo.filter(function (m) { return m.link; }) : catalogo;   // soComLink: só indica modelo com link de afiliado (config)
    var marcas = [];
    comLink.forEach(function (m) { if (marcas.indexOf(m.marca) < 0) marcas.push(m.marca); });
    var item = function (m, n) {
      var cap = m[col] * n, h = primeiroAquecimento(r, cap, e);
      return h === null ? null : { modelo: m, n: n, cap: cap, capUnit: m[col], col: col, horas: h };
    };
    // só máquina única (regra de 06/12/2026): por marca, a de menor capacidade que atende sozinha (>= tolerância);
    // até 3 cards, uma por marca, melhor encaixe primeiro. Sem combinação de 2 ou 3 máquinas.
    // Nenhuma marca com máquina única → caso grande (bloco + formulário, sem cards).
    var porMarca = {};
    marcas.forEach(function (mc) {
      porMarca[mc] = comLink.filter(function (m) { return m.marca === mc; }).sort(function (a, b) { return a[col] - b[col]; });
    });
    var menorQueAtende = function (mc, n) {
      var l = porMarca[mc];
      for (var i = 0; i < l.length; i++) if (l[i][col] * n >= cfg.tolerancia * r.btu) return item(l[i], n);
      return null;
    };
    var perto = function (a, b) {
      if (a.modelo.destaque !== b.modelo.destaque) return a.modelo.destaque ? -1 : 1;
      return Math.abs(a.cap - r.btu) - Math.abs(b.cap - r.btu);
    };
    var unicas = [];
    marcas.forEach(function (mc) { var u = menorQueAtende(mc, 1); if (u) unicas.push(u); });
    unicas.sort(perto);
    var cards = unicas.slice(0, 3);
    var sobMedida = !cards.length && comLink.length > 0;
    var temUnica = unicas.length > 0;
    return { cards: cards, sobMedida: sobMedida, semCatalogo: !comLink.length, temUnica: temUnica, ate2: temUnica };
  }

  /* caso especial: 'grande' esconde as máquinas; os outros motivos só põem o aviso acima delas */
  function casoEspecial(r, e, esc, cfg) {
    var tem = function (k) { return (e.extras || []).indexOf(k) >= 0; };
    var grande = r.btu > (cfg.casoGrandeBtu || 150000) || !esc.temUnica || (!e.sabeVolume && Math.max(e.comprimento || 0, e.largura || 0) > cfg.comprimentoMax);
    var m = [];
    if (grande) m.push('grande');
    if (tem('borda') || tem('cascata')) m.push('borda');
    if (e.tDesejada > 33) m.push('hidro');   // hidro marcada sozinha não conta: já soma na conta
    if (e.ambiente === 'coberta') m.push('coberta');
    if (e.especial) m.push('comercial');
    return { grande: grande, motivos: m };
  }

  function avisoEletrico(m, cfg) {
    return /tri/i.test(m.tensao || '') || (m.corrente || 0) > cfg.avisoEletricoAmperes;
  }

  /* ---------- código do cálculo (vai na mensagem do WhatsApp; a página /indicacao/?c= refaz a conta) ----------
     Ex.: R80.40.140-6AF10-20.28  = retangular 8 x 4 x 1,4 m · região 6 · aberta · vento fraco · com capa · ano inteiro · 20 → 28 °C */
  var REG_ORD = ['norte', 'nordeste', 'centro-oeste', 'sudeste-litoral', 'sudeste-interior', 'sul-litoral', 'serras'];
  var VENTO = ['sem', 'fraco', 'moderado', 'forte'], EPOCA = ['ano', 'fora-inverno', 'verao'];
  var EXTRAS = ['hidro', 'cascata', 'borda'];   // no código: -XB40C10H4 (borda 4,0 m · cascata 1,0 m · 4 bocais); -X<soma> antigo ainda vale
  function codificar(e) {
    var r10 = function (x) { return Math.round(x * 10); };
    var med = e.sabeVolume ? 'V' + Math.round(e.litros) + '.' + r10(e.area) : (e.formato === 'redonda' ? 'O' : 'R') + r10(e.comprimento) + '.' + r10(e.largura) + '.' + Math.round(e.profundidade * 100);
    var lugar = e.cidade !== undefined ? 'S' + (e.cidade < 10 ? '0' : '') + e.cidade : String(REG_ORD.indexOf(e.regiao) + 1);
    return med + '-' + lugar + (e.ambiente === 'coberta' ? 'C' : 'A') + VENTO.indexOf(e.vento) + (e.capa ? 1 : 0) + EPOCA.indexOf(e.epoca) +
      '-' + Math.round(e.tAtual) + '.' + Math.round(e.tDesejada) +
      ((e.extras || []).length ? '-X' + (function (m) {
        return (m.borda ? 'B' + r10(m.borda) : '') + (m.cascata ? 'C' + r10(m.cascata) : '') + (m.hidro ? 'H' + Math.round(m.hidro) : '');
      })(medidasExtras(e, { extras: { cascataPadraoM: 1, hidroBocaisPadrao: 4 } })) : '');
  }
  function decodificar(c) {
    var m = /^([ROV])(\d+)\.(\d+)(?:\.(\d+))?-(\d|S\d\d)([AC])(\d)([01])(\d)-(\d+)\.(\d+)(?:-X([1-7]|(?:[BCH]\d+)+))?$/.exec(String(c || '').trim().toUpperCase());
    var porCidade = m && m[5].charAt(0) === 'S';
    if (!m || (!porCidade && !REG_ORD[+m[5] - 1]) || !VENTO[+m[7]] || !EPOCA[+m[9]]) return null;
    var e = { formato: m[1] === 'O' ? 'redonda' : 'retangular', sabeVolume: m[1] === 'V', ambiente: m[6] === 'C' ? 'coberta' : 'aberta',
      vento: VENTO[+m[7]], capa: m[8] === '1', epoca: EPOCA[+m[9]], tAtual: +m[10], tDesejada: +m[11], especial: false,
      extras: [] };
    var xs = m[12] || '';
    if (/^[1-7]$/.test(xs)) e.extras = EXTRAS.filter(function (k, i) { return +xs & (1 << i); });
    else xs.replace(/([BCH])(\d+)/g, function (_, l, n) {
      var k = { B: 'borda', C: 'cascata', H: 'hidro' }[l]; e.extras.push(k);
      if (l === 'H') e.hidroN = +n; else e[k + 'M'] = +n / 10;
    });
    e.extras.sort(function (a, b) { return EXTRAS.indexOf(a) - EXTRAS.indexOf(b); });
    if (porCidade) e.cidade = +m[5].slice(1); else e.regiao = REG_ORD[+m[5] - 1];
    if (e.sabeVolume) { e.litros = +m[2]; e.area = +m[3] / 10; }
    else { if (m[4] === undefined) return null; e.comprimento = +m[2] / 10; e.largura = +m[3] / 10; e.profundidade = +m[4] / 100; }
    return e;
  }

  var api = { areaPorVolume: areaPorVolume, areaEstimada: areaEstimada, foraSC: foraSC, medidasExtras: medidasExtras, calcular: calcular, escolher: escolher, primeiroAquecimento: primeiroAquecimento, avisoEletrico: avisoEletrico, casoEspecial: casoEspecial, codificar: codificar, decodificar: decodificar };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
  root.FluxaCalc = api;

  /* ---------- tela ---------- */
  var D = document, form = D.getElementById('calc'), pagInd = D.getElementById('indicacao'), minis = [].slice.call(D.querySelectorAll('.calc-mini'));
  if (!form && !pagInd && !minis.length) return;
  var $ = function (id) { return D.getElementById(id); };
  var fmt = function (x, d) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: d || 0, minimumFractionDigits: d || 0 }); };
  var dec = function (x) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: 1 }); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var track = function (n, p) { if (root.fluxaTrack) root.fluxaTrack(n, p); };
  var waUrl = function (msg, local) { return root.fluxaWa ? root.fluxaWa(msg, local) : 'https://wa.me/5547999235475?text=' + encodeURIComponent(msg); };
  var store = function (k, val) { try { if (val === undefined) return JSON.parse(localStorage.getItem(k) || 'null'); localStorage.setItem(k, JSON.stringify(val)); } catch (x) { return null; } };
  var CFG = null, CAT = [], usada = false, ultimo = null;
  var st = { extras: [], formato: 'retangular', ambiente: 'aberta', capa: true, vento: 'fraco', epoca: 'ano', abriuForm: false };
  var v = (D.currentScript && D.currentScript.src.split('?v=')[1]) || '';
  var EQUIPE = /[?&]equipe\b/.test(location.search);   // ?equipe mostra os modelos direto (uso interno da Fluxa)
  var LEAD_KEY = 'fluxa_calc_lead';                       // depois do formulário, a pessoa não preenche de novo

  Promise.all([
    fetch('/assets/calculadora-config.json?v=' + v).then(function (r) { return r.json(); }),
    fetch('/assets/catalogo-bombas.json?v=' + v).then(function (r) { return r.json(); }).catch(function () { return { modelos: [] }; })
  ]).then(function (res) {
    CFG = res[0]; CAT = res[1].modelos || [];
    if (pagInd) return indicacao();
    minis.forEach(miniIniciar);
    if (!form) return;
    $('c-cidade').innerHTML = '<option value="">Escolha a cidade</option>' +
      CFG.cidades.map(function (c, i) { return '<option value="' + i + '">' + esc(c.nome) + '</option>'; }).join('') +
      '<option value="fora">Fora de SC</option>';
    var cx = $('c-cidade').parentNode, rb = D.createElement('div');   // região (só fora de SC)
    rb.className = 'cw-in cw-cid'; rb.id = 'c-regiao-box'; rb.hidden = true;
    rb.innerHTML = '<label for="c-regiao">Região</label><select id="c-regiao"><option value="">Escolha a região</option>' +
      CFG.regioes.map(function (r) { return '<option value="' + esc(r.id) + '">' + esc(r.nome) + '</option>'; }).join('') + '</select>';
    cx.parentNode.insertBefore(rb, cx.nextSibling);
    var lt = parseFloat(new URLSearchParams(location.search).get('litros'));   // vindo do modo compacto: ?litros=40000
    if (lt > 0) { $('c-sabe').checked = true; $('c-litros').value = String(Math.round(lt)); $('c-medidas').hidden = true; $('c-volume').hidden = false; }
  }).catch(function () {
    var alvo = pagInd || $('calc-res') || minis[0];
    if (alvo) alvo.innerHTML = '<p class="calc-msg">Não deu pra carregar agora. Chama a gente no WhatsApp que a gente te ajuda.</p>';
  });

  function num(id) { var x = parseFloat(String($(id).value).replace(',', '.')); return isNaN(x) ? 0 : x; }
  function entrada() {
    return entradaFinal({ formato: st.formato, sabeVolume: $('c-sabe').checked, comprimento: num('c-comp'), largura: num('c-larg'), profundidade: num('c-prof'),
      litros: num('c-litros'), area: num('c-area'), especial: $('c-comercial').checked, extras: st.extras.slice(), bordaM: num('c-borda-m'), cascataM: num('c-cascata-m'), hidroN: num('c-hidro-n'), cidade: /^\d+$/.test($('c-cidade').value) ? +$('c-cidade').value : undefined, regiao: $('c-cidade').value === 'fora' && $('c-regiao') ? $('c-regiao').value || undefined : undefined,
      ambiente: st.ambiente, vento: st.vento, capa: st.capa, epoca: st.epoca, tAtual: CFG ? CFG.tAguaInicial : 20, tDesejada: num('c-tdes') });
  }
  function medidas(e) {
    var dim = function (x) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: 2 }); };
    return e.sabeVolume ? dim(e.area) + ' m²' + (areaEstimada(e) ? ' (estimada)' : '') : dim(e.comprimento) + ' x ' + dim(e.largura) + ' x ' + dim(e.profundidade) + ' m' + (e.formato === 'redonda' ? ', redonda/oval' : '');
  }
  function extrasTxt(e) {
    var dm = function (x) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: 1 }); };
    var mx = FluxaCalc.medidasExtras(e, CFG);
    var n = (e.extras || []).map(function (k) { return k === 'hidro' ? 'hidro de ' + mx.hidro + ' bocais' : CFG.extras[k].nome + ' de ' + dm(mx[k]) + ' m'; });
    return n.length ? 'com ' + (n.length > 1 ? n.slice(0, -1).join(', ') + ' e ' + n[n.length - 1] : n[0]) : '';
  }
  function msgBase(e, r) {
    return 'Olá! Usei a calculadora do site.\nPiscina: ' + medidas(e) + ' (' + fmt(Math.round(r.volume)) + ' L), ' + r.regiao.curto + ', ' +
      (e.ambiente === 'coberta' ? 'coberta' : 'aberta') + ', ' + (e.capa ? 'com capa' : 'sem capa') + (extrasTxt(e) ? ', ' + extrasTxt(e) : '') + '.\nQuero ' + fmt(e.tDesejada) + ' °C, ' +
      CFG.epoca[e.epoca].msg + '.\nNecessidade: ' + fmt(r.btu) + ' BTU/h.\nCódigo do cálculo: ' + codificar(e) + '.';
  }
  function entradaFinal(e) { if (e.sabeVolume && !(e.area > 0) && e.litros > 0) e.area = areaPorVolume(e.litros); return e; }
  function nomeMaq(c) { return (c.n > 1 ? c.n + ' × ' : '') + c.modelo.marca + ' ' + c.modelo.modelo; }

  function resumoHtml(e, r) {
    return '<div class="cw-btu"><p class="calc-tit">Sua piscina precisa de</p>' +
      '<div class="big"><span>' + fmt(r.btu) + '</span><small>BTU/h</small></div>' +
      '<p class="calc-resumo">' + esc(r.regiao.nome) + ' · ' + esc(medidas(e)) + ' · ' + (e.ambiente === 'coberta' ? 'coberta' : 'aberta') + ' · ' + (e.capa ? 'com capa' : 'sem capa') + (extrasTxt(e) ? ' · ' + esc(extrasTxt(e)) + ' (+' + fmt(Math.round(r.extras.total * BTU / 100) * 100) + ' BTU/h)' : '') + ' · ' + esc(CFG.epoca[e.epoca].nome.toLowerCase()) + '</p></div>' +
      '<div class="kpis"><div><span>' + (areaEstimada(e) ? 'ÁREA ESTIMADA' : 'ÁREA') + '</span><b>' + dec(r.area) + ' m²</b></div><div><span>VOLUME</span><b>' + dec(r.volume / 1000) + ' mil L</b></div>' +
      '<div><span>TEMPERATURA</span><b>' + fmt(e.tDesejada) + ' °C</b></div></div>';
  }

  /* as máquinas sugeridas (depois do formulário, na página de indicação e no modo equipe) */
  function maquinasHtml(cs, e, r, local) {
    var base = msgBase(e, r), temLink = cs.some(function (c) { return c.modelo.link; }), fora = foraSC(e);
    return '<div class="calc-sug"><p class="calc-lead-t">' + (cs.length > 1 ? 'As ' + cs.length + ' máquinas' : 'A máquina') + ' que sugerimos pra sua piscina</p>' +
      '<p>Pelo que você informou, ' + (cs.length > 1 ? 'estas são as opções que melhor atendem' : 'esta é a opção que melhor atende') + ' os ' + fmt(r.btu) + ' BTU/h da sua piscina.' + (temLink ? ' Clica pra ver o preço e escolher a que cabe no seu bolso.' : fora ? '' : ' Escolhe a que faz mais sentido pra você, e a gente instala.') + '</p></div>' +
      '<div class="maq-grid">' + cs.map(function (c, i) { return cardHtml(c, i, base, local, e); }).join('') + '</div>' +
      (temLink ? '<p class="calc-afil">Alguns links são de afiliado: podemos receber comissão, sem custo extra para você.</p>' : '') +
      (fora ? foraHtml() : '<div class="calc-pers"><p class="calc-lead-t">Quer uma indicação feita pra sua casa?</p>' +
      '<p>A sugestão parte do que você informou. Vento, sombra, a distância até a casa de máquinas e a elétrica da casa podem mudar a escolha. A gente confere isso e passa o orçamento da instalação, sem custo.</p>' +
      botaoWa(base + '\nQuero uma indicação personalizada e o orçamento da instalação.', local + '_personalizada', 'Quero ajuda personalizada', null) + '</div>');
  }
  var FORA_TXT = 'A Fluxa instala no litoral norte de SC. Para outras regiões, mostre este resultado ao instalador da sua cidade.';
  function foraHtml() { return '<div class="calc-pers calc-fora"><p>' + esc(FORA_TXT) + '</p></div>'; }

  function cardHtml(c, i, base, local, e0) {
    var m = c.modelo, nome = nomeMaq(c);
    var cap = (c.n > 1 ? c.n + ' × ' + fmt(c.capUnit) : fmt(c.capUnit)) + ' BTU/h' + (c.col === 'cap15' ? ' com ar a 15 °C' : ' com ar a 26 °C');
    var horas = c.horas > 0 ? 'Primeiro aquecimento: cerca de ' + fmt(Math.round(c.horas)) + ' h (água partindo de ' + fmt(e0.tAtual) + ' °C)' : 'A água já está na temperatura desejada';
    return '<article class="maq">' + (i === 0 ? '<span class="maq-selo"' + (m.foto ? '' : ' style="position:static;align-self:flex-start"') + '>Mais indicada</span>' : '') +   // sem foto: selo acima do nome, não por cima
      (m.foto ? '<img src="' + esc(m.foto) + '" alt="' + esc(m.marca + ' ' + m.modelo) + '" loading="lazy" decoding="async" referrerpolicy="no-referrer" width="400" height="300">' +
        '<div class="maq-foto-vazia" hidden aria-hidden="true"><svg class="fx-ic"><use href="/assets/icones-fluxa.svg#i-calor"/></svg></div>' : '') +   // sem foto: card sem imagem; o ícone só cobre foto que não carregou
      '<h3>' + esc(nome) + '</h3><p class="maq-cap">' + esc(cap) + ' · ' + esc(/^n[ãa]o /i.test(m.tensao || '') ? 'tensão ' + m.tensao : m.tensao) + '</p><p class="maq-h">' + esc(horas) + '</p>' +
      (FluxaCalc.avisoEletrico(m, CFG) ? '<p class="maq-aviso">Exige instalação elétrica dedicada; confira com o instalador.</p>' : '') +
      (m.link ? '<a class="btn btn-ghost maq-ml" href="' + esc(m.link) + '" target="_blank" rel="sponsored nofollow noopener" data-modelo="' + esc(nome) + '">Ver preço no Mercado Livre</a>' : '') +
      (foraSC(e0) ? '' : botaoWa(base + '\nModelo de interesse: ' + nome + '.\nQuero orçamento de instalação.', local + '_modelo', 'Quero que instale pra mim', nome)) + '</article>';
  }

  function botaoWa(msg, local, texto, modelo, n) {
    return '<a class="btn btn-lar" href="' + esc(waUrl(msg, local)) + '" target="_blank" rel="noopener" data-calc-wa="' + local + '"' + (n ? ' data-n="' + n + '"' : '') +
      (modelo ? ' data-modelo="' + esc(modelo) + '"' : '') + '><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-chat"/></svg>' + esc(texto) + '</a>';
  }

  /* bloco do caso especial (acima das máquinas, ou no lugar delas no caso grande) */
  var ESP_TXT = {
    grande: function (r) { return 'Pelo tamanho, a sua piscina pede ' + fmt(r.btu) + ' BTU/h. Nesse porte, normalmente se usa mais de uma máquina, e a combinação certa depende da elétrica e da casa de máquinas. A gente dimensiona isso com você.'; },
    borda: function () { return 'Borda infinita e cascata perdem calor de um jeito que a conta padrão só estima. Vale um olhar de quem instala.'; },
    hidro: function () { return 'Acima de 33 °C, como em spa e hidro aquecida, a máquina trabalha em outra faixa. A gente confere o modelo certo com você.'; },
    coberta: function () { return 'Piscina coberta muda a conta e o ambiente em volta: umidade, ventilação e onde a máquina vai ficar.'; },
    comercial: function () { return 'Em uso comercial, o ritmo de uso e de troca de água é outro, e isso muda a máquina.'; }
  };
  var ESP_NOME = { grande: 'piscina grande', borda: 'borda infinita/cascata', hidro: 'hidro/temperatura alta', coberta: 'piscina coberta', comercial: 'uso comercial' };
  function espMotivo(ce) { return ce.motivos.slice(0, 2).map(function (k) { return ESP_NOME[k]; }).join(', '); }
  function especialHtml(ce, e, r, local) {
    var mot = espMotivo(ce);
    var msg = 'Olá! Fiz a calculadora no site: ' + medidas(e) + ', ' + r.regiao.nome + ', deu ' + fmt(r.btu) + ' BTU/h e apareceu como caso específico (' + mot + '). Pode me ajudar a escolher? Código: ' + codificar(e);
    return '<div class="calc-lead calc-esp"><p class="calc-lead-t">Sua piscina tem um detalhe que pesa na escolha.</p>' +
      ce.motivos.slice(0, 2).map(function (k) { return '<p>' + esc(ESP_TXT[k](r)) + '</p>'; }).join('') +
      (foraSC(e) ? '<p>' + esc(FORA_TXT) + '</p></div>' :
      botaoWa(msg, local, 'Ver meu caso com a Fluxa no WhatsApp', null).replace('<a ', '<a data-esp="' + esc(mot) + '" ') +
      '<p class="fine">Sem custo. A gente responde com as opções e o que muda na instalação.</p></div>');
  }
  function formGrandeHtml() {
    if (store(LEAD_KEY) && !st.leadEsp) return '';
    if (st.leadEsp) return '<div class="calc-lead"><p class="calc-lead-t">Recebemos seu contato.</p><p>A gente te chama no WhatsApp com as opções pra sua piscina.</p></div>';
    return '<div class="calc-lead"><p class="calc-lead-t">Prefere que a gente te chame?</p>' +
      '<p>Deixa seu nome e WhatsApp que a gente olha o seu caso e te chama com as opções e o orçamento da instalação.</p>' +
      '<form class="lead-form" id="lead-form" novalidate>' +
      '<div class="lf"><label for="lf-nome">Seu nome</label><input id="lf-nome" autocomplete="name" maxlength="80" required></div>' +
      '<div class="lf"><label for="lf-tel">WhatsApp com DDD</label><input id="lf-tel" type="tel" inputmode="tel" autocomplete="tel-national" placeholder="(47) 99999-9999" maxlength="20" required></div>' +
      '<input type="text" id="lf-site" name="site" tabindex="-1" autocomplete="off" class="lf-hp" aria-hidden="true">' +
      '<label class="calc-chk lf-ok"><input type="checkbox" id="lf-ok" required><span>Aceito que a Fluxa fale comigo pelo WhatsApp sobre a bomba de calor da minha piscina. <a href="/privacidade" target="_blank" rel="noopener">Privacidade</a></span></label>' +
      '<p class="lf-erro" id="lf-erro" role="alert" hidden></p>' +
      '<button class="btn btn-lar" type="submit" id="lf-env">Quero que a Fluxa me chame</button></form></div>';
  }

  /* prévia desfocada: só a foto (borrada) e placeholders. Nome, marca, modelo e link NÃO entram aqui. */
  // modelo sem foto (ou foto que não carregou): foto genérica de bomba de calor do próprio site, desfocada
  var PREV_GEN = '<img class="maq-prev-gen" src="/assets/fotos/svc_trocador_700.webp" alt="" aria-hidden="true" loading="lazy" decoding="async" width="700" height="461">';
  function previaHtml(cs) {
    return '<button type="button" class="maq-prev" data-ver-maq aria-label="Ver as máquinas sugeridas"><span class="maq-prev-selo">Toque para ver as máquinas</span><span class="maq-prev-grid">' +
      cs.map(function (c) {
        return '<span class="maq-prev-c"><span class="maq-prev-img">' + (c.modelo.foto ? '<img src="' + esc(c.modelo.foto) + '" alt="" aria-hidden="true" loading="lazy" decoding="async" referrerpolicy="no-referrer" width="400" height="300">' : PREV_GEN) + '</span>' +
          '<span class="maq-prev-txt"><span class="maq-prev-sk"></span><span class="maq-prev-sk curto"></span><span class="maq-prev-cap">•••• BTU/h</span></span></span>';
      }).join('') + '</span></button>';
  }

  /* convite + formulário que libera as máquinas */
  function conviteHtml(cs, e, r) {
    var n = cs.length, multi = n && cs[0].n > 1;
    var titulo = multi ? 'Achamos uma combinação de ' + cs[0].n + ' máquinas iguais pra sua piscina'
      : 'Achamos ' + (n === 1 ? '1 máquina que dá conta' : n + ' máquinas que dão conta') + ' da sua piscina';
    var alt = '<a class="lf-alt" href="' + esc(waUrl(msgBase(e, r) + '\nQuero receber as máquinas indicadas e o orçamento da instalação.', 'calculadora_maquinas')) + '" target="_blank" rel="noopener" data-calc-wa="calculadora_maquinas" data-n="' + n + '">Prefiro falar direto no WhatsApp →</a>';
    if (!st.abriuForm) {
      return '<div class="calc-lead cw-cta"><p class="calc-lead-t">' + titulo + '</p>' +
        '<p>Veja os modelos que podemos sugerir pra você, com a capacidade de cada um e quanto tempo leva o primeiro aquecimento.</p>' +
        previaHtml(cs) +
        '<button type="button" class="btn btn-lar" id="cw-ver">Veja as máquinas que sugerimos pra você →</button></div>';
    }
    return '<div class="calc-lead"><p class="calc-lead-t">Quase lá: pra onde a gente manda?</p>' +
      '<p>Coloca seu nome e WhatsApp pra ver as máquinas. Se quiser, a gente também te ajuda a escolher e passa o orçamento da instalação.</p>' +
      '<form class="lead-form" id="lead-form" novalidate>' +
      '<div class="lf"><label for="lf-nome">Seu nome</label><input id="lf-nome" autocomplete="name" maxlength="80" required></div>' +
      '<div class="lf"><label for="lf-tel">WhatsApp com DDD</label><input id="lf-tel" type="tel" inputmode="tel" autocomplete="tel-national" placeholder="(47) 99999-9999" maxlength="20" required></div>' +
      '<input type="text" id="lf-site" name="site" tabindex="-1" autocomplete="off" class="lf-hp" aria-hidden="true">' +
      '<label class="calc-chk lf-ok"><input type="checkbox" id="lf-ok" required><span>Aceito que a Fluxa fale comigo pelo WhatsApp sobre a bomba de calor da minha piscina. <a href="/privacidade" target="_blank" rel="noopener">Privacidade</a></span></label>' +
      '<p class="lf-erro" id="lf-erro" role="alert" hidden></p>' +
      '<button class="btn btn-lar" type="submit" id="lf-env">Ver as máquinas sugeridas</button></form>' + alt + '</div>';
  }

  function enviarLead(ev) {
    ev.preventDefault();
    var erro = $('lf-erro'), bt = $('lf-env');
    var nome = $('lf-nome').value.trim(), tel = $('lf-tel').value.replace(/\D/g, '');
    if (tel.length > 11 && tel.indexOf('55') === 0) tel = tel.slice(2);
    var msg = nome.length < 2 ? 'Escreve o seu nome.' : (tel.length < 10 || tel.length > 11) ? 'Confere o WhatsApp com DDD, por exemplo (47) 99999-9999.'
      : !$('lf-ok').checked ? 'Marca o aceite pra gente poder falar com você.' : '';
    if (msg) { erro.textContent = msg; erro.hidden = false; return; }
    erro.hidden = true;
    if ($('lf-site').value) { if (ultimo.ce && ultimo.ce.grande) { st.leadEsp = true; mostrarMaquinas(); } else liberar(); return; }   // robô: libera a tela e não grava
    var e = ultimo.e, r = ultimo.r, cs = ultimo.cards, grande = ultimo.ce && ultimo.ce.grande, txtBt = bt.textContent;
    var src = {}; try { src = JSON.parse(sessionStorage.getItem('fluxa_src') || '{}'); } catch (x) {}
    if (D.referrer && D.referrer.indexOf(location.host) < 0) src.referrer = D.referrer.slice(0, 200);
    src.pagina = location.pathname;
    var corpo = { p_empresa: CFG.leads.empresa, p_nome: nome, p_whatsapp: tel, p_cidade: r.regiao.nome, p_consentimento: true, p_origem: grande ? 'calculadora_caso_especial' : 'calculadora', p_utm: src,
      p_dados: { codigo: codificar(e), btu: r.btu, medidas: medidas(e), litros: Math.round(r.volume), area: Math.round(r.area * 10) / 10, cidade: r.regiao.nome,
        ambiente: e.ambiente, vento: e.vento, capa: e.capa, caso_especial: ultimo.ce ? ultimo.ce.motivos : [], comercial: !!e.especial, epoca: e.epoca, t_atual: e.tAtual, t_desejada: e.tDesejada, extras: e.extras, extras_m: FluxaCalc.medidasExtras(e, CFG) },
      p_maquinas: cs.map(function (c) { return { marca: c.modelo.marca, modelo: c.modelo.modelo, n: c.n, cap: c.capUnit }; }) };
    bt.disabled = true; bt.textContent = 'Enviando…';
    var tentar = function (k) {
      return fetch(CFG.leads.url + '/rest/v1/rpc/registrar_lead_site', { method: 'POST',
        headers: { 'Content-Type': 'application/json', apikey: CFG.leads.anonKey, Authorization: 'Bearer ' + CFG.leads.anonKey }, body: JSON.stringify(corpo) })
        .then(function (x) { if (!x.ok) throw new Error('http ' + x.status); return x.json(); })
        .catch(function (x) { if (k > 0) return new Promise(function (ok) { setTimeout(ok, 800); }).then(function () { return tentar(k - 1); }); throw x; });
    };
    tentar(1).then(function (res) {
      if (res && res.ok === false) {
        bt.disabled = false; bt.textContent = txtBt;
        erro.textContent = res.erro === 'whatsapp' ? 'Confere o WhatsApp com DDD.' : res.erro === 'nome' ? 'Escreve o seu nome.' : 'Não deu pra enviar agora. Tenta de novo ou chama a gente no WhatsApp.';
        erro.hidden = false; return;
      }
      store(LEAD_KEY, { nome: nome, ts: Date.now() });
      track('calculadora_lead', { btu: r.btu, maquinas: cs.length, cidade: r.regiao.nome, origem: corpo.p_origem });
      if (grande) { st.leadEsp = true; mostrarMaquinas(); return; }
      liberar();
    }).catch(function () {
      bt.disabled = false; bt.textContent = txtBt;
      erro.innerHTML = 'Não deu pra enviar agora. Tenta de novo ou <a href="' + esc(waUrl(msgBase(e, r) + '\nQuero receber as máquinas indicadas.', 'calculadora_falha')) + '" target="_blank" rel="noopener">chama a gente no WhatsApp</a>.';
      erro.hidden = false; track('calculadora_lead_falhou');
    });
  }
  function liberar() { st.liberado = true; mostrarMaquinas(); var g = D.querySelector('#calc-maq .calc-sug'); if (g) rolarPara(g); }

  /* ---------- passo a passo ---------- */
  var wiz = $('calc-wiz');
  function rolarPara(el) { var t = el.getBoundingClientRect().top; if (t < 70 || t > innerHeight * 0.6) root.scrollTo({ top: root.scrollY + t - 90, behavior: 'smooth' }); }
  function irPara(n) {
    wiz.querySelectorAll('.cw-step').forEach(function (s) { s.hidden = +s.dataset.step !== n; });
    wiz.querySelectorAll('.cw-prog li').forEach(function (li) { var p = +li.dataset.p; li.classList.toggle('on', p === n); li.classList.toggle('ok', p < n); });
    rolarPara(wiz);
    var alvo = wiz.querySelector('.cw-step[data-step="' + n + '"] input:not([type=checkbox]):not([type=range]), .cw-step[data-step="' + n + '"] select');
    if (alvo && n < 3 && matchMedia('(min-width: 901px)').matches) alvo.focus({ preventScroll: true });
  }
  function erroEtapa(n, msg) { var el = $('cw-err-' + n); el.textContent = msg || ''; el.hidden = !msg; return !msg; }
  function validar1() {
    var e = entrada();
    if (e.sabeVolume) return erroEtapa(1, e.litros > 0 ? '' : 'Coloca o volume em litros.');
    return erroEtapa(1, e.comprimento > 0 && e.largura > 0 && e.profundidade > 0 ? '' : 'Coloca o comprimento, a largura e a profundidade média.');
  }
  function validar2() {
    var c = $('c-cidade').value;
    return erroEtapa(2, c === '' ? 'Escolhe a cidade da piscina.' : c === 'fora' && !$('c-regiao').value ? 'Escolhe a região da piscina.' : '');
  }

  function calcularTudo() {
    if (!CFG) return;
    var e = entrada(), res = $('calc-res'), maq = $('calc-maq');
    var r = FluxaCalc.calcular(e, CFG), esc_ = FluxaCalc.escolher(r, e, CAT, CFG), ce = FluxaCalc.casoEspecial(r, e, esc_, CFG);
    ultimo = { btu: r.btu, e: e, r: r, cards: ce.grande ? [] : esc_.cards, sobMedida: esc_.sobMedida, ce: ce };
    st.leadEsp = false;
    res.innerHTML = resumoHtml(e, r);
    mostrarMaquinas();
    track('calculadora_calculou', { btu: r.btu, cidade: r.regiao.nome, fora_sc: foraSC(e) });
    if (ce.motivos.length) track('calculadora_caso_especial', { motivo: espMotivo(ce), grande: ce.grande, btu: r.btu });
  }
  function mostrarMaquinas() {
    if (!ultimo) return;
    var e = ultimo.e, r = ultimo.r, cs = ultimo.cards, h = '', maq = $('calc-maq'), ce = ultimo.ce;
    var fora = foraSC(e), liberado = EQUIPE || st.liberado || !!store(LEAD_KEY) || fora;   // fora de SC: sem formulário, máquinas direto
    var esp = ce && ce.motivos.length ? especialHtml(ce, e, r, 'calculadora_caso_especial') : '';
    if (ce && ce.grande) {
      h += esp + (fora ? '' : formGrandeHtml()); esp = '';
    } else if (cs.length && liberado) {
      h += (EQUIPE ? '<p class="calc-equipe">Modo equipe: modelos que a calculadora indica pra esse caso. Código: ' + esc(codificar(e)) + '</p>' : '') + maquinasHtml(cs, e, r, 'calculadora');
    } else if (cs.length) {
      h += conviteHtml(cs, e, r);
    } else if (fora) {
      h += '<div class="calc-lead"><p class="calc-lead-t">Pra essa piscina, o projeto é sob medida</p><p>' + esc(FORA_TXT) + '</p></div>';
    } else {
      h += '<div class="calc-lead"><p class="calc-lead-t">' + (ultimo.sobMedida ? 'Pra essa piscina, o projeto é sob medida' : 'Quer saber quais máquinas atendem?') + '</p>' +
        '<p>' + (ultimo.sobMedida ? 'Nenhuma combinação de até ' + CFG.maxUnidades + ' máquinas iguais atende. ' : '') + 'A gente dimensiona com você e passa o orçamento da instalação, sem custo.</p>' +
        botaoWa(msgBase(e, r) + '\nQuero ajuda pra escolher a bomba de calor.', 'calculadora_sob_medida', 'Falar com a gente no WhatsApp', null) + '</div>';
    }
    h += esp;   // caso com detalhe: o bloco vem depois das máquinas
    if ((e.extras || []).some(function (k) { return k !== 'hidro'; })) h += '<p class="fine calc-nota">Dica: deixe a borda e a cascata desligadas durante o primeiro aquecimento (o tempo mostrado já conta assim). Depois, ligue quando for usar.</p>';
    if (e.tDesejada >= 35) h += '<p class="fine calc-nota">Perto de 38 °C a bomba de calor rende menos; a gente confere isso na visita.</p>';
    h += '<p class="fine calc-nota">Estimativa orientativa. O dimensionamento final é confirmado na visita técnica.</p>';
    maq.innerHTML = h;
    var lf = $('lead-form'); if (lf) lf.addEventListener('submit', enviarLead);
  }

  /* página secreta /indicacao/?c=CÓDIGO: a Fluxa manda esse link no WhatsApp */
  function indicacao() {
    var cod = new URLSearchParams(location.search).get('c'), e = FluxaCalc.decodificar(cod);
    if (!e) { pagInd.innerHTML = '<p class="calc-msg">Esse link não está completo. Chama a gente no WhatsApp que a gente te manda de novo.</p>'; return; }
    var r = FluxaCalc.calcular(e, CFG), esc_ = FluxaCalc.escolher(r, e, CAT, CFG), ce = FluxaCalc.casoEspecial(r, e, esc_, CFG);
    ultimo = { btu: r.btu, e: e, r: r, cards: esc_.cards, ce: ce };
    var cab = '<div class="out ind-res">' + resumoHtml(e, r) + '</div>';
    pagInd.innerHTML = cab + '<div class="calc-maq">' + (ce.motivos.length ? especialHtml(ce, e, r, 'indicacao_caso_especial') : '') + (ce.grande ? '' : esc_.cards.length ? maquinasHtml(esc_.cards, e, r, 'indicacao')
      : '<div class="calc-lead"><p class="calc-lead-t">Pra essa piscina, o projeto é sob medida</p><p>A gente dimensiona com você.</p>' + botaoWa(msgBase(e, r) + '\nQuero ajuda pra escolher a bomba de calor.', 'indicacao_sob_medida', 'Falar com a gente no WhatsApp', null) + '</div>') +
      '<p class="fine calc-nota">Estimativa orientativa. O dimensionamento final é confirmado na visita técnica.</p></div>';
    track('indicacao_vista', { codigo: cod, btu: r.btu });
    if (ce.motivos.length) track('calculadora_caso_especial', { motivo: espMotivo(ce), grande: ce.grande, btu: r.btu, pagina: 'indicacao' });
    pagInd.addEventListener('click', cliques);
  }

  /* ---------- modo compacto (3 campos: litros, região e capa; ano inteiro, 28 °C) ----------
     <div class="calc-mini" data-litros="40000"></div> em qualquer página que carregue este script */
  var MINI_N = 0;
  function miniEntrada(lit, reg, capa) {
    var e = { formato: 'retangular', sabeVolume: true, litros: lit, area: areaPorVolume(lit), ambiente: 'aberta', vento: 'fraco', capa: capa,
      epoca: 'ano', tAtual: CFG.tAguaInicial, tDesejada: 28, extras: [], especial: false };
    if (reg === 'sc') e.cidade = 0; else e.regiao = reg;
    return e;
  }
  function miniIniciar(box) {
    var k = 'cm' + (++MINI_N), lit = parseFloat(box.dataset.litros) || '';
    box.innerHTML = '<form class="cm-form" novalidate>' +
      '<div class="cw-in"><label for="' + k + '-l">Volume da piscina</label><div class="cw-u"><input id="' + k + '-l" type="text" inputmode="numeric" autocomplete="off" placeholder="40000" value="' + (lit ? Math.round(lit) : '') + '"><span>litros</span></div></div>' +
      '<div class="cw-in cw-cid"><label for="' + k + '-r">Região</label><select id="' + k + '-r"><option value="sc">Santa Catarina</option>' +
        CFG.regioes.map(function (r) { return '<option value="' + esc(r.id) + '">' + esc(r.nome) + '</option>'; }).join('') + '</select></div>' +
      '<div class="cw-in"><span class="cm-lbl" id="' + k + '-cl">Capa térmica</span><div class="cw-tiles cw-2" role="group" aria-labelledby="' + k + '-cl">' +
        '<button type="button" class="cw-tile" data-capa="1" aria-pressed="true"><b>Com capa</b></button><button type="button" class="cw-tile" data-capa="0" aria-pressed="false"><b>Sem capa</b></button></div></div>' +
      '<button type="submit" class="btn btn-lar cm-go">Ver as máquinas</button></form>' +
      '<p class="cm-pad">Conta pra piscina aberta, uso o ano inteiro e água a 28 °C.</p>' +
      '<div class="cm-res" aria-live="polite"></div>';
    var f = box.querySelector('form'), capa = true;
    var rodar = function (origem) {
      var l = parseFloat(String(D.getElementById(k + '-l').value).replace(/\./g, '').replace(',', '.'));
      var res = box.querySelector('.cm-res');
      if (!(l >= 1000)) { if (origem === 'clique') res.innerHTML = '<p class="cw-err">Coloca o volume da piscina em litros, por exemplo 40000.</p>'; else res.innerHTML = ''; return; }
      var e = miniEntrada(l, D.getElementById(k + '-r').value, capa);
      var r = FluxaCalc.calcular(e, CFG), es = FluxaCalc.escolher(r, e, CAT, CFG), ce = FluxaCalc.casoEspecial(r, e, es, CFG);
      res.innerHTML = miniHtml(e, r, es, ce, l);
      if (origem === 'clique') track('calculadora_compacta', { btu: r.btu, litros: Math.round(l), fora_sc: foraSC(e), pagina: location.pathname });
    };
    f.addEventListener('submit', function (ev) { ev.preventDefault(); rodar('clique'); });
    f.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-capa]'); if (!b) return;
      capa = b.dataset.capa === '1';
      f.querySelectorAll('[data-capa]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
      rodar('troca');
    });
    D.getElementById(k + '-r').addEventListener('change', function () { rodar('troca'); });
    box.addEventListener('click', function (ev) {
      var a = ev.target.closest('a'); if (!a) return;
      if (a.classList.contains('maq-ml')) track('calculadora_mercadolivre', { modelo: a.dataset.modelo || '', local: 'compacta' });
      else if (a.dataset.calcWa) track('calculadora_whatsapp', { modelo: a.dataset.modelo || '', local: a.dataset.calcWa });
    });
    if (lit) rodar('inicio');
  }
  function miniHtml(e, r, es, ce, l) {
    var fora = foraSC(e), ajustar = '/calculadora-bomba-de-calor/?litros=' + Math.round(l) + '#calculadora';
    var h = '<div class="cm-btu"><p class="calc-tit">Sua piscina precisa de</p><div class="big"><span>' + fmt(r.btu) + '</span><small>BTU/h</small></div>' +
      '<p class="calc-resumo">' + fmt(Math.round(l)) + ' litros · área estimada ' + dec(r.area) + ' m² · ' + esc(r.regiao.nome) + ' · ' + (e.capa ? 'com capa' : 'sem capa') + ' · ano inteiro</p></div>';
    if (ce.grande || !es.cards.length) {
      h += '<div class="calc-lead calc-esp"><p>' + esc(ESP_TXT.grande(r)) + '</p>' + (fora ? '<p>' + esc(FORA_TXT) + '</p>' :
        botaoWa(msgBase(e, r) + '\nQuero ajuda pra escolher a bomba de calor.', 'compacta_grande', 'Ver meu caso com a Fluxa no WhatsApp', null)) + '</div>';
    } else {
      var base = msgBase(e, r);
      h += '<div class="maq-grid">' + es.cards.map(function (c, i) { return cardHtml(c, i, base, 'compacta', e); }).join('') + '</div>' +
        (es.cards.some(function (c) { return c.modelo.link; }) ? '<p class="calc-afil">Alguns links são de afiliado: podemos receber comissão, sem custo extra para você.</p>' : '') +
        (fora ? '<p class="cm-fora">' + esc(FORA_TXT) + '</p>' : '');
    }
    return h + '<p class="cm-aj"><a href="' + ajustar + '">Ajustar os detalhes →</a> <span>(medidas, vento, época de uso e temperatura)</span></p>';
  }

  D.addEventListener('error', function (ev) {
    var im = ev.target;
    if (im.tagName === 'IMG' && im.parentNode && im.parentNode.classList.contains('maq-prev-img')) { if (im.classList.contains('maq-prev-gen')) return; im.parentNode.innerHTML = PREV_GEN; return; }
    if (im.tagName === 'IMG' && im.parentNode && im.parentNode.classList.contains('maq')) { var v = im.nextElementSibling; im.remove(); if (v) v.hidden = false; }
  }, true);
  function cliques(ev) {
    var a = ev.target.closest('a'); if (!a) return;
    var p = { modelo: a.dataset.modelo || '', btu: ultimo ? ultimo.btu : 0, maquinas: +(a.dataset.n || 0) };
    if (a.classList.contains('maq-ml')) track('calculadora_mercadolivre', p);
    else if (a.dataset.calcWa) {
      p.local = a.dataset.calcWa;
      if (a.dataset.esp) track('calculadora_caso_especial_whatsapp', { motivo: a.dataset.esp, btu: p.btu, local: p.local });
      track('calculadora_whatsapp', p);   // continua contando como Lead no Meta
    }
  }
  if (!form) return;

  form.addEventListener('input', function () {
    var e = entrada();
    $('c-medidas').hidden = e.sabeVolume; $('c-volume').hidden = !e.sabeVolume;
    if ($('c-regiao-box')) $('c-regiao-box').hidden = $('c-cidade').value !== 'fora';
    $('c-tdes-v').textContent = fmt(e.tDesejada) + ' °C';
    if (!usada) { usada = true; track('calculadora_usada'); }
  });
  form.addEventListener('submit', function (ev) { ev.preventDefault(); if (validar2()) { calcularTudo(); irPara(3); } });
  form.addEventListener('keydown', function (ev) {   // Enter na etapa 1 avança, em vez de enviar
    if (ev.key === 'Enter' && ev.target.closest('.cw-step[data-step="1"]')) { ev.preventDefault(); if (validar1()) irPara(2); }
  });
  wiz.addEventListener('click', function (ev) {
    var x0 = ev.target.closest('[data-extra]');
    if (x0) {
      var ke = x0.dataset.extra, on = st.extras.indexOf(ke) < 0;
      st.extras = on ? st.extras.concat(ke) : st.extras.filter(function (k) { return k !== ke; });
      st.extras.sort(function (a, b) { return EXTRAS.indexOf(a) - EXTRAS.indexOf(b); });
      x0.setAttribute('aria-pressed', on);
      var bx = $('c-' + ke + '-box'); if (bx) bx.hidden = !on;
      if (on && ke === 'borda' && !$('c-borda-m').value && num('c-comp')) $('c-borda-m').value = String(num('c-comp')).replace('.', ',');
      return;
    }
    var b = ev.target.closest('[data-set]');
    if (b) {
      var k = b.dataset.set, val = b.dataset.val;
      st[k] = k === 'capa' ? val === '1' : val;
      wiz.querySelectorAll('[data-set="' + k + '"]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
      if (k === 'ambiente') $('c-vento-box').hidden = val === 'coberta';
      return;
    }
    var g = ev.target.closest('[data-go]');
    if (g) { var n = +g.dataset.go; if (n === 2 && !validar1()) return; irPara(n); return; }
    if (ev.target.closest('#cw-ver, [data-ver-maq]')) { st.abriuForm = true; mostrarMaquinas(); track('calculadora_ver_maquinas', { btu: ultimo ? ultimo.btu : 0 }); var n0 = $('lf-nome'); if (n0) n0.focus(); return; }
  });
  $('calc-maq').addEventListener('click', cliques);
})(this);
