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
    if (e.sabeVolume) { area = e.area; vol = e.litros; }
    else {
      area = e.formato === 'redonda' ? Math.PI * e.comprimento * e.largura / 4 : e.comprimento * e.largura;
      vol = area * e.profundidade * 1000;
    }
    var reg = cfg.regioes.filter(function (r) { return r.id === e.regiao; })[0];
    var coberta = e.ambiente === 'coberta';
    var tar = reg.tar + cfg.epoca[e.epoca].ajuste + (coberta ? cfg.cobertaAjuste : 0);
    var dT = Math.max(cfg.deltaTMin, e.tDesejada - tar);
    var U = coberta ? cfg.U.coberta : cfg.U[e.vento];
    var fCapa = e.capa ? (coberta ? cfg.fCapa.coberta : cfg.fCapa.aberta) : cfg.fCapa.sem;
    var pAquec = vol * WH_LITRO / cfg.horasPorGrau;
    var pPerdas = area * U * dT * fCapa;
    var btu = Math.ceil(Math.round((pAquec + pPerdas) * BTU * 1000) / 1000 / 100) * 100;
    return { area: area, volume: vol, tar: tar, pPerdas: pPerdas, btu: btu, regiao: reg };
  }

  /* horas do primeiro aquecimento com a capacidade usada na escolha (BTU/h); null = não aquece */
  function primeiroAquecimento(r, capBtu, e) {
    var capW = capBtu / BTU;
    if (capW <= r.pPerdas) return null;
    return r.volume * WH_LITRO * Math.max(0, e.tDesejada - e.tAtual) / (capW - r.pPerdas);
  }

  /* ---------- escolha dos modelos ---------- */
  function escolher(r, e, catalogo, cfg) {
    var col = r.tar < cfg.tarCapacidade15 ? 'cap15' : 'nominal';
    var comLink = catalogo;   // o link de afiliado não é mais exigido: os modelos vão pelo WhatsApp
    var marcas = [];
    comLink.forEach(function (m) { if (marcas.indexOf(m.marca) < 0) marcas.push(m.marca); });
    var item = function (m, n) {
      var cap = m[col] * n, h = primeiroAquecimento(r, cap, e);
      return h === null ? null : { modelo: m, n: n, cap: cap, capUnit: m[col], col: col, horas: h };
    };
    var cards = [];
    marcas.forEach(function (mc) {
      var serve = comLink.filter(function (m) { return m.marca === mc && m[col] >= cfg.tolerancia * r.btu; })
        .sort(function (a, b) { return a[col] - b[col]; });
      for (var i = 0; i < serve.length; i++) { var it = item(serve[i], 1); if (it) { cards.push(it); break; } }
    });
    var sobMedida = false;
    if (!cards.length) {                       // nenhum modelo sozinho serve: N unidades do maior de cada marca
      marcas.forEach(function (mc) {
        var maior = comLink.filter(function (m) { return m.marca === mc; }).sort(function (a, b) { return b[col] - a[col]; })[0];
        var n = Math.ceil(r.btu / maior[col]);
        if (n <= cfg.maxUnidades) { var it = item(maior, n); if (it) cards.push(it); }
      });
      sobMedida = !cards.length && comLink.length > 0;
    }
    cards.sort(function (a, b) {
      if (a.modelo.destaque !== b.modelo.destaque) return a.modelo.destaque ? -1 : 1;
      return Math.abs(a.cap - r.btu) - Math.abs(b.cap - r.btu);
    });
    return { cards: cards.slice(0, 3), sobMedida: sobMedida, semCatalogo: !comLink.length };
  }

  function avisoEletrico(m, cfg) {
    return /tri/i.test(m.tensao || '') || (m.corrente || 0) > cfg.avisoEletricoAmperes;
  }

  var api = { calcular: calcular, escolher: escolher, primeiroAquecimento: primeiroAquecimento, avisoEletrico: avisoEletrico };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
  root.FluxaCalc = api;

  /* ---------- tela ---------- */
  var D = document, form = D.getElementById('calc');
  if (!form) return;
  var $ = function (id) { return D.getElementById(id); };
  var fmt = function (x, d) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: d || 0, minimumFractionDigits: d || 0 }); };
  var dec = function (x) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: 1 }); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var track = function (n, p) { if (root.fluxaTrack) root.fluxaTrack(n, p); };
  var waUrl = function (msg, local) { return root.fluxaWa ? root.fluxaWa(msg, local) : 'https://wa.me/5547999235475?text=' + encodeURIComponent(msg); };
  var CFG = null, CAT = [], usada = false, ultimo = null;
  var st = { formato: 'retangular', ambiente: 'aberta', capa: true };
  var v = (D.currentScript && D.currentScript.src.split('?v=')[1]) || '';
  var EQUIPE = /[?&]equipe\b/.test(location.search);   // /trocador-de-calor/?equipe#simulador mostra os modelos pra equipe da Fluxa

  Promise.all([
    fetch('/assets/calculadora-config.json?v=' + v).then(function (r) { return r.json(); }),
    fetch('/assets/catalogo-bombas.json?v=' + v).then(function (r) { return r.json(); }).catch(function () { return { modelos: [] }; })
  ]).then(function (res) {
    CFG = res[0]; CAT = res[1].modelos || [];
    $('c-regiao').innerHTML = '<option value="">Escolha a região</option>' +
      CFG.regioes.map(function (r) { return '<option value="' + r.id + '">' + esc(r.nome) + '</option>'; }).join('');
    atualizar();
  }).catch(function () { $('calc-res').innerHTML = '<p class="calc-msg">Não deu pra carregar a calculadora agora. Chama a gente no WhatsApp que a gente calcula pra você.</p>'; });

  function num(id) { var x = parseFloat(String($(id).value).replace(',', '.')); return isNaN(x) ? 0 : x; }
  function entrada() {
    return { formato: st.formato, sabeVolume: $('c-sabe').checked, comprimento: num('c-comp'), largura: num('c-larg'), profundidade: num('c-prof'),
      litros: num('c-litros'), area: num('c-area'), especial: $('c-especial').checked, regiao: $('c-regiao').value,
      ambiente: st.ambiente, vento: $('c-vento').value, capa: st.capa, epoca: $('c-epoca').value, tAtual: num('c-tatual'), tDesejada: num('c-tdes') };
  }

  function msgBase(e, r) {
    var dim = function (x) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: 2 }); };
    var med = e.sabeVolume ? dim(e.area) + ' m²' : dim(e.comprimento) + ' x ' + dim(e.largura) + ' x ' + dim(e.profundidade) + ' m' + (e.formato === 'redonda' ? ', redonda/oval' : '');
    return 'Olá! Usei a calculadora do site.\nPiscina: ' + med + ' (' + fmt(Math.round(r.volume)) + ' L), ' + r.regiao.curto + ', ' +
      (e.ambiente === 'coberta' ? 'coberta' : 'aberta') + ', ' + (e.capa ? 'com capa' : 'sem capa') + '.\nQuero ' + fmt(e.tDesejada) + ' °C, ' +
      CFG.epoca[e.epoca].msg + '.\nNecessidade: ' + fmt(r.btu) + ' BTU/h.';
  }

  function atualizar() {
    if (!CFG) return;
    var e = entrada();
    $('c-medidas').hidden = e.sabeVolume; $('c-volume').hidden = !e.sabeVolume;
    $('c-tdes-v').textContent = fmt(e.tDesejada) + ' °C';
    $('c-vento-box').hidden = e.ambiente === 'coberta';
    var falta = e.sabeVolume ? !(e.litros > 0 && e.area > 0) : !(e.comprimento > 0 && e.largura > 0 && e.profundidade > 0);
    var res = $('calc-res'), maq = $('calc-maq');
    if (falta || !e.regiao) {
      res.innerHTML = '<p class="calc-msg">Preencha as medidas da piscina e a região pra ver quantos BTU/h ela precisa.</p>';
      maq.innerHTML = ''; ultimo = null; barraVis(); return;
    }
    if (e.especial || (!e.sabeVolume && Math.max(e.comprimento, e.largura) > CFG.comprimentoMax)) {
      res.innerHTML = '<p class="calc-msg"><b>Para esse caso, fale com a gente.</b> Piscina grande, borda infinita, cascata, hidromassagem ou uso comercial pede um cálculo feito no local.</p>';
      var mEsp = 'Olá! Usei a calculadora do site. Minha piscina ' + (e.especial ? 'tem borda infinita, cascata ou hidromassagem, ou é de uso comercial' : 'tem mais de ' + CFG.comprimentoMax + ' m') + '. Quero ajuda pra escolher a bomba de calor.';
      maq.innerHTML = botaoWa(mEsp, 'calculadora_especial', 'Falar com a gente no WhatsApp', null);
      ultimo = null; barraVis(); return;
    }
    var r = FluxaCalc.calcular(e, CFG), esc_ = FluxaCalc.escolher(r, e, CAT, CFG);
    res.innerHTML = '<p class="calc-tit">Sua piscina precisa de</p>' +
      '<div class="big"><span>' + fmt(r.btu) + '</span><small>BTU/h</small></div>' +
      '<div class="kpis"><div><span>ÁREA</span><b>' + dec(r.area) + ' m²</b></div><div><span>VOLUME</span><b>' + dec(r.volume / 1000) + ' mil L</b></div>' +
      '<div><span>ÁGUA</span><b>' + fmt(e.tAtual) + ' → ' + fmt(e.tDesejada) + ' °C</b></div></div>' +
      '<p class="calc-resumo">' + esc(r.regiao.nome) + ' · ' + (e.ambiente === 'coberta' ? 'coberta' : 'aberta') + ' · ' + (e.capa ? 'com capa' : 'sem capa') + ' · ' + esc(CFG.epoca[e.epoca].nome.toLowerCase()) + '</p>';
    var base = msgBase(e, r), h = '', cs = esc_.cards;
    var msgMaq = base + '\nQuero receber as máquinas indicadas e o orçamento da instalação.';
    if (EQUIPE && cs.length) {
      h += '<p class="calc-equipe">Modo equipe: modelos que a calculadora indica pra esse caso.</p><div class="maq-grid">' + cs.map(function (c, i) { return cardHtml(c, i, base); }).join('') + '</div>';
    } else if (cs.length) {
      var titulo = cs[0].n > 1 ? 'Encontramos uma combinação de ' + cs[0].n + ' máquinas iguais que atende a sua piscina'
        : 'Encontramos ' + (cs.length === 1 ? '1 máquina que atende' : cs.length + ' máquinas que atendem') + ' a sua piscina';
      h += '<div class="calc-lead"><p class="calc-lead-t">' + titulo + '</p>' +
        '<p>A gente te manda os modelos indicados, onde comprar e o orçamento da instalação, sem custo.</p>' +
        botaoWa(msgMaq, 'calculadora_maquinas', 'Receber as máquinas no WhatsApp', null, cs.length) + '</div>';
    } else if (esc_.sobMedida) {
      h += '<div class="calc-lead"><p class="calc-lead-t">Pra essa piscina, o projeto é sob medida</p><p>Nenhuma combinação de até ' + CFG.maxUnidades + ' máquinas iguais atende. A gente dimensiona com você, sem custo.</p>' +
        botaoWa(base + '\nQuero ajuda pra dimensionar o aquecimento.', 'calculadora_sob_medida', 'Falar com a gente no WhatsApp', null) + '</div>';
    } else {
      h += '<div class="calc-lead"><p class="calc-lead-t">Quer saber quais máquinas atendem?</p><p>A gente te manda os modelos indicados, onde comprar e o orçamento da instalação, sem custo.</p>' +
        botaoWa(msgMaq, 'calculadora_maquinas', 'Receber as máquinas no WhatsApp', null) + '</div>';
    }
    h += '<p class="fine calc-nota">Estimativa orientativa. O dimensionamento final é confirmado na visita técnica.</p>';
    maq.innerHTML = h;
    ultimo = { btu: r.btu };
    barra.innerHTML = fmt(r.btu) + ' BTU/h <small>Ver resultado ↓</small>'; barraVis();
  }

  function botaoWa(msg, local, texto, modelo, n) {
    return '<a class="btn btn-lar" href="' + esc(waUrl(msg, local)) + '" target="_blank" rel="noopener" data-calc-wa="' + local + '"' + (n ? ' data-n="' + n + '"' : '') +
      (modelo ? ' data-modelo="' + esc(modelo) + '"' : '') + '><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-chat"/></svg>' + esc(texto) + '</a>';
  }

  function cardHtml(c, i, base) {
    var m = c.modelo, nome = (c.n > 1 ? c.n + ' × ' : '') + m.marca + ' ' + m.modelo;
    var cap = (c.n > 1 ? c.n + ' × ' + fmt(c.capUnit) : fmt(c.capUnit)) + ' BTU/h' + (c.col === 'cap15' ? ' com ar a 15 °C' : '');
    var horas = c.horas > 0 ? 'Primeiro aquecimento: cerca de ' + fmt(Math.round(c.horas)) + ' h' : 'A água já está na temperatura desejada';
    return '<article class="maq">' + (i === 0 ? '<span class="maq-selo">Mais indicada</span>' : '') +
      (m.foto ? '<img src="' + esc(m.foto) + '" alt="' + esc(m.marca + ' ' + m.modelo) + '" loading="lazy" width="400" height="300">' : '<div class="maq-foto-vazia" aria-hidden="true"><svg class="fx-ic"><use href="/assets/icones-fluxa.svg#i-calor"/></svg></div>') +
      '<h3>' + esc(nome) + '</h3><p class="maq-cap">' + esc(cap) + ' · ' + esc(m.tensao) + '</p><p class="maq-h">' + esc(horas) + '</p>' +
      (FluxaCalc.avisoEletrico(m, CFG) ? '<p class="maq-aviso">Exige instalação elétrica dedicada; confira com o instalador.</p>' : '') +
      (m.link ? '<a class="btn btn-ghost maq-ml" href="' + esc(m.link) + '" target="_blank" rel="sponsored nofollow noopener" data-modelo="' + esc(nome) + '">Ver no Mercado Livre</a>' : '<p class="maq-cap">Sem link de afiliado na planilha.</p>') +
      botaoWa(base + '\nModelo de interesse: ' + nome + '.\nQuero orçamento de instalação.', 'calculadora_modelo', 'Quero que instale pra mim', nome) + '</article>';
  }

  /* celular: barra com o BTU/h enquanto a pessoa preenche (o resultado fica embaixo do formulário) */
  var barra = D.createElement('button'); barra.type = 'button'; barra.className = 'calc-barra'; barra.hidden = true;
  D.body.appendChild(barra);
  var vendoForm = false, vendoRes = false;
  function barraVis() { barra.hidden = !(ultimo && vendoForm && !vendoRes); }
  if ('IntersectionObserver' in root) {
    new IntersectionObserver(function (es) { es.forEach(function (x) { if (x.target === form) vendoForm = x.isIntersecting; else vendoRes = x.isIntersecting; }); barraVis(); })
      .observe(form);
    new IntersectionObserver(function (es) { vendoRes = es[0].isIntersecting; barraVis(); }, { threshold: 0.35 }).observe($('calc-res'));
  }
  barra.addEventListener('click', function () { $('calc-res').scrollIntoView({ behavior: 'smooth', block: 'center' }); track('calculadora_ver_resultado'); });

  form.addEventListener('input', function () { atualizar(); if (!usada) { usada = true; track('calculadora_usada'); } });
  form.addEventListener('submit', function (ev) { ev.preventDefault(); });
  form.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-set]'); if (!b) return;
    var k = b.dataset.set, val = b.dataset.val;
    st[k] = k === 'capa' ? val === '1' : val;
    form.querySelectorAll('[data-set="' + k + '"]').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
    atualizar();
  });
  $('calc-maq').addEventListener('click', function (ev) {
    var a = ev.target.closest('a'); if (!a) return;
    var p = { modelo: a.dataset.modelo || '', btu: ultimo ? ultimo.btu : 0, maquinas: +(a.dataset.n || 0) };
    if (a.classList.contains('maq-ml')) track('calculadora_mercadolivre', p);
    else if (a.dataset.calcWa) { p.local = a.dataset.calcWa; track('calculadora_whatsapp', p); }
  });
})(this);
