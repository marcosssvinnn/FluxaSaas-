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

  /* ---------- código do cálculo (vai na mensagem do WhatsApp; a página /indicacao/?c= refaz a conta) ----------
     Ex.: R80.40.140-6AF10-20.28  = retangular 8 x 4 x 1,4 m · região 6 · aberta · vento fraco · com capa · ano inteiro · 20 → 28 °C */
  var REG_ORD = ['norte', 'nordeste', 'centro-oeste', 'sudeste-litoral', 'sudeste-interior', 'sul-litoral', 'serras'];
  var VENTO = ['sem', 'fraco', 'moderado', 'forte'], EPOCA = ['ano', 'fora-inverno', 'verao'];
  function codificar(e) {
    var r10 = function (x) { return Math.round(x * 10); };
    var med = e.sabeVolume ? 'V' + Math.round(e.litros) + '.' + r10(e.area) : (e.formato === 'redonda' ? 'O' : 'R') + r10(e.comprimento) + '.' + r10(e.largura) + '.' + Math.round(e.profundidade * 100);
    var lugar = e.cidade !== undefined ? 'S' + (e.cidade < 10 ? '0' : '') + e.cidade : String(REG_ORD.indexOf(e.regiao) + 1);
    return med + '-' + lugar + (e.ambiente === 'coberta' ? 'C' : 'A') + VENTO.indexOf(e.vento) + (e.capa ? 1 : 0) + EPOCA.indexOf(e.epoca) +
      '-' + Math.round(e.tAtual) + '.' + Math.round(e.tDesejada);
  }
  function decodificar(c) {
    var m = /^([ROV])(\d+)\.(\d+)(?:\.(\d+))?-(\d|S\d\d)([AC])(\d)([01])(\d)-(\d+)\.(\d+)$/.exec(String(c || '').trim().toUpperCase());
    var porCidade = m && m[5].charAt(0) === 'S';
    if (!m || (!porCidade && !REG_ORD[+m[5] - 1]) || !VENTO[+m[7]] || !EPOCA[+m[9]]) return null;
    var e = { formato: m[1] === 'O' ? 'redonda' : 'retangular', sabeVolume: m[1] === 'V', ambiente: m[6] === 'C' ? 'coberta' : 'aberta',
      vento: VENTO[+m[7]], capa: m[8] === '1', epoca: EPOCA[+m[9]], tAtual: +m[10], tDesejada: +m[11], especial: false };
    if (porCidade) e.cidade = +m[5].slice(1); else e.regiao = REG_ORD[+m[5] - 1];
    if (e.sabeVolume) { e.litros = +m[2]; e.area = +m[3] / 10; }
    else { if (m[4] === undefined) return null; e.comprimento = +m[2] / 10; e.largura = +m[3] / 10; e.profundidade = +m[4] / 100; }
    return e;
  }

  var api = { calcular: calcular, escolher: escolher, primeiroAquecimento: primeiroAquecimento, avisoEletrico: avisoEletrico, codificar: codificar, decodificar: decodificar };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
  root.FluxaCalc = api;

  /* ---------- tela ---------- */
  var D = document, form = D.getElementById('calc'), pagInd = D.getElementById('indicacao');
  if (!form && !pagInd) return;
  var $ = function (id) { return D.getElementById(id); };
  var fmt = function (x, d) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: d || 0, minimumFractionDigits: d || 0 }); };
  var dec = function (x) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: 1 }); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var track = function (n, p) { if (root.fluxaTrack) root.fluxaTrack(n, p); };
  var waUrl = function (msg, local) { return root.fluxaWa ? root.fluxaWa(msg, local) : 'https://wa.me/5547999235475?text=' + encodeURIComponent(msg); };
  var store = function (k, val) { try { if (val === undefined) return JSON.parse(localStorage.getItem(k) || 'null'); localStorage.setItem(k, JSON.stringify(val)); } catch (x) { return null; } };
  var CFG = null, CAT = [], usada = false, ultimo = null;
  var st = { formato: 'retangular', ambiente: 'aberta', capa: true };
  var v = (D.currentScript && D.currentScript.src.split('?v=')[1]) || '';
  var EQUIPE = /[?&]equipe\b/.test(location.search);   // ?equipe mostra os modelos direto (uso interno da Fluxa)
  var LEAD_KEY = 'fluxa_calc_lead';                       // depois do formulário, a pessoa não preenche de novo

  Promise.all([
    fetch('/assets/calculadora-config.json?v=' + v).then(function (r) { return r.json(); }),
    fetch('/assets/catalogo-bombas.json?v=' + v).then(function (r) { return r.json(); }).catch(function () { return { modelos: [] }; })
  ]).then(function (res) {
    CFG = res[0]; CAT = res[1].modelos || [];
    if (pagInd) return indicacao();
    $('c-cidade').innerHTML = '<option value="">Escolha a cidade</option>' +
      CFG.cidades.map(function (c, i) { return '<option value="' + i + '">' + esc(c.nome) + '</option>'; }).join('');
    atualizar();
  }).catch(function () {
    var alvo = pagInd || $('calc-res');
    alvo.innerHTML = '<p class="calc-msg">Não deu pra carregar agora. Chama a gente no WhatsApp que a gente te ajuda.</p>';
  });

  function num(id) { var x = parseFloat(String($(id).value).replace(',', '.')); return isNaN(x) ? 0 : x; }
  function entrada() {
    return { formato: st.formato, sabeVolume: $('c-sabe').checked, comprimento: num('c-comp'), largura: num('c-larg'), profundidade: num('c-prof'),
      litros: num('c-litros'), area: num('c-area'), especial: $('c-especial').checked, cidade: $('c-cidade').value === '' ? undefined : +$('c-cidade').value,
      ambiente: st.ambiente, vento: $('c-vento').value, capa: st.capa, epoca: $('c-epoca').value, tAtual: CFG.tAguaInicial, tDesejada: num('c-tdes') };
  }
  function medidas(e) {
    var dim = function (x) { return Number(x).toLocaleString('pt-BR', { maximumFractionDigits: 2 }); };
    return e.sabeVolume ? dim(e.area) + ' m²' : dim(e.comprimento) + ' x ' + dim(e.largura) + ' x ' + dim(e.profundidade) + ' m' + (e.formato === 'redonda' ? ', redonda/oval' : '');
  }
  function msgBase(e, r) {
    return 'Olá! Usei a calculadora do site.\nPiscina: ' + medidas(e) + ' (' + fmt(Math.round(r.volume)) + ' L), ' + r.regiao.curto + ', ' +
      (e.ambiente === 'coberta' ? 'coberta' : 'aberta') + ', ' + (e.capa ? 'com capa' : 'sem capa') + '.\nQuero ' + fmt(e.tDesejada) + ' °C, ' +
      CFG.epoca[e.epoca].msg + '.\nNecessidade: ' + fmt(r.btu) + ' BTU/h.\nCódigo do cálculo: ' + codificar(e) + '.';
  }
  function nomeMaq(c) { return (c.n > 1 ? c.n + ' × ' : '') + c.modelo.marca + ' ' + c.modelo.modelo; }

  function resumoHtml(e, r) {
    return '<p class="calc-tit">Sua piscina precisa de</p>' +
      '<div class="big"><span>' + fmt(r.btu) + '</span><small>BTU/h</small></div>' +
      '<div class="kpis"><div><span>ÁREA</span><b>' + dec(r.area) + ' m²</b></div><div><span>VOLUME</span><b>' + dec(r.volume / 1000) + ' mil L</b></div>' +
      '<div><span>TEMPERATURA</span><b>' + fmt(e.tDesejada) + ' °C</b></div></div>' +
      '<p class="calc-resumo">' + esc(r.regiao.nome) + ' · ' + (e.ambiente === 'coberta' ? 'coberta' : 'aberta') + ' · ' + (e.capa ? 'com capa' : 'sem capa') + ' · ' + esc(CFG.epoca[e.epoca].nome.toLowerCase()) + '</p>';
  }

  /* as máquinas sugeridas (depois do formulário, na página de indicação e no modo equipe) */
  function maquinasHtml(cs, e, r, local) {
    var base = msgBase(e, r), temLink = cs.some(function (c) { return c.modelo.link; });
    return '<div class="calc-sug"><p class="calc-lead-t">' + (cs.length > 1 ? 'As ' + cs.length + ' máquinas' : 'A máquina') + ' que indicamos pra sua piscina</p>' +
      '<p>Pelo que você informou, ' + (cs.length > 1 ? 'estas são as opções que melhor atendem' : 'esta é a opção que melhor atende') + ' os ' + fmt(r.btu) + ' BTU/h da sua piscina.' + (temLink ? ' Clica pra ver o preço e escolher a que cabe no seu bolso.' : ' Escolhe a que faz mais sentido pra você, e a gente instala.') + '</p></div>' +
      '<div class="maq-grid">' + cs.map(function (c, i) { return cardHtml(c, i, base, local, e); }).join('') + '</div>' +
      (temLink ? '<p class="calc-afil">Alguns links são de afiliado: podemos receber comissão, sem custo extra para você.</p>' : '') +
      '<div class="calc-pers"><p class="calc-lead-t">Quer uma indicação feita pra sua casa?</p>' +
      '<p>A sugestão parte do que você informou. Vento, sombra, a distância até a casa de máquinas e a elétrica da casa podem mudar a escolha. A gente confere isso e passa o orçamento da instalação, sem custo.</p>' +
      botaoWa(base + '\nQuero uma indicação personalizada e o orçamento da instalação.', local + '_personalizada', 'Quero ajuda personalizada', null) + '</div>';
  }

  function cardHtml(c, i, base, local, e0) {
    var m = c.modelo, nome = nomeMaq(c);
    var cap = (c.n > 1 ? c.n + ' × ' + fmt(c.capUnit) : fmt(c.capUnit)) + ' BTU/h' + (c.col === 'cap15' ? ' com ar a 15 °C' : '');
    var horas = c.horas > 0 ? 'Primeiro aquecimento: cerca de ' + fmt(Math.round(c.horas)) + ' h (água partindo de ' + fmt(e0.tAtual) + ' °C)' : 'A água já está na temperatura desejada';
    return '<article class="maq">' + (i === 0 ? '<span class="maq-selo">Mais indicada</span>' : '') +
      (m.foto ? '<img src="' + esc(m.foto) + '" alt="' + esc(m.marca + ' ' + m.modelo) + '" loading="lazy" width="400" height="300">' : '<div class="maq-foto-vazia" aria-hidden="true"><svg class="fx-ic"><use href="/assets/icones-fluxa.svg#i-calor"/></svg></div>') +
      '<h3>' + esc(nome) + '</h3><p class="maq-cap">' + esc(cap) + ' · ' + esc(m.tensao) + '</p><p class="maq-h">' + esc(horas) + '</p>' +
      (FluxaCalc.avisoEletrico(m, CFG) ? '<p class="maq-aviso">Exige instalação elétrica dedicada; confira com o instalador.</p>' : '') +
      (m.link ? '<a class="btn btn-ghost maq-ml" href="' + esc(m.link) + '" target="_blank" rel="sponsored nofollow noopener" data-modelo="' + esc(nome) + '">Ver preço no Mercado Livre</a>' : '') +
      botaoWa(base + '\nModelo de interesse: ' + nome + '.\nQuero orçamento de instalação.', local + '_modelo', 'Quero que instale pra mim', nome) + '</article>';
  }

  function botaoWa(msg, local, texto, modelo, n) {
    return '<a class="btn btn-lar" href="' + esc(waUrl(msg, local)) + '" target="_blank" rel="noopener" data-calc-wa="' + local + '"' + (n ? ' data-n="' + n + '"' : '') +
      (modelo ? ' data-modelo="' + esc(modelo) + '"' : '') + '><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-chat"/></svg>' + esc(texto) + '</a>';
  }

  /* o formulário que libera as máquinas */
  function formHtml(cs, e, r) {
    var n = cs.length, multi = n && cs[0].n > 1;
    var titulo = multi ? 'Separamos uma combinação de ' + cs[0].n + ' máquinas iguais que atende a sua piscina'
      : 'Separamos ' + (n === 1 ? '1 máquina que costuma atender' : n + ' máquinas que costumam atender') + ' piscinas como a sua';
    return '<div class="calc-lead"><p class="calc-lead-t">' + titulo + '</p>' +
      '<p>Coloca seu nome e WhatsApp pra ver os modelos e quanto custam. Leva menos de um minuto.</p>' +
      '<form class="lead-form" id="lead-form" novalidate>' +
      '<div class="lf"><label for="lf-nome">Seu nome</label><input id="lf-nome" autocomplete="name" maxlength="80" required></div>' +
      '<div class="lf"><label for="lf-tel">WhatsApp com DDD</label><input id="lf-tel" type="tel" inputmode="tel" autocomplete="tel-national" placeholder="(47) 99999-9999" maxlength="20" required></div>' +
      '<input type="text" id="lf-site" name="site" tabindex="-1" autocomplete="off" class="lf-hp" aria-hidden="true">' +
      '<label class="calc-chk lf-ok"><input type="checkbox" id="lf-ok" required> Aceito que a Fluxa fale comigo pelo WhatsApp sobre a bomba de calor da minha piscina. <a href="/privacidade" target="_blank" rel="noopener">Privacidade</a></label>' +
      '<p class="lf-erro" id="lf-erro" role="alert" hidden></p>' +
      '<button class="btn btn-lar" type="submit" id="lf-env">Ver as máquinas indicadas</button></form>' +
      '<a class="lf-alt" href="' + esc(waUrl(msgBase(e, r) + '\nQuero receber as máquinas indicadas e o orçamento da instalação.', 'calculadora_maquinas')) + '" target="_blank" rel="noopener" data-calc-wa="calculadora_maquinas" data-n="' + n + '">Prefiro falar direto no WhatsApp →</a></div>';
  }

  function enviarLead(ev) {
    ev.preventDefault();
    var erro = $('lf-erro'), bt = $('lf-env');
    var nome = $('lf-nome').value.trim(), tel = $('lf-tel').value.replace(/\D/g, ''), cid = ultimo.r.regiao.nome;
    if (tel.length > 11 && tel.indexOf('55') === 0) tel = tel.slice(2);
    var msg = nome.length < 2 ? 'Escreve o seu nome.' : (tel.length < 10 || tel.length > 11) ? 'Confere o WhatsApp com DDD, por exemplo (47) 99999-9999.'
      : !$('lf-ok').checked ? 'Marca o aceite pra gente poder falar com você.' : '';
    if (msg) { erro.textContent = msg; erro.hidden = false; return; }
    erro.hidden = true;
    if ($('lf-site').value) { liberar(); return; }   // robô: libera a tela e não grava
    var e = ultimo.e, r = ultimo.r, cs = ultimo.cards;
    var src = {}; try { src = JSON.parse(sessionStorage.getItem('fluxa_src') || '{}'); } catch (x) {}
    if (D.referrer && D.referrer.indexOf(location.host) < 0) src.referrer = D.referrer.slice(0, 200);
    src.pagina = location.pathname;
    var corpo = { p_empresa: CFG.leads.empresa, p_nome: nome, p_whatsapp: tel, p_cidade: cid, p_consentimento: true, p_origem: 'calculadora', p_utm: src,
      p_dados: { codigo: codificar(e), btu: r.btu, medidas: medidas(e), litros: Math.round(r.volume), area: Math.round(r.area * 10) / 10, cidade: r.regiao.nome,
        ambiente: e.ambiente, vento: e.vento, capa: e.capa, epoca: e.epoca, t_atual: e.tAtual, t_desejada: e.tDesejada },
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
        bt.disabled = false; bt.textContent = 'Ver as máquinas indicadas';
        erro.textContent = res.erro === 'whatsapp' ? 'Confere o WhatsApp com DDD.' : res.erro === 'nome' ? 'Escreve o seu nome.' : 'Não deu pra enviar agora. Tenta de novo ou chama a gente no WhatsApp.';
        erro.hidden = false; return;
      }
      store(LEAD_KEY, { nome: nome, ts: Date.now() });
      track('calculadora_lead', { btu: r.btu, maquinas: cs.length, cidade: cid });
      liberar();
    }).catch(function () {
      bt.disabled = false; bt.textContent = 'Ver as máquinas indicadas';
      erro.innerHTML = 'Não deu pra enviar agora. Tenta de novo ou <a href="' + esc(waUrl(msgBase(e, r) + '\nQuero receber as máquinas indicadas.', 'calculadora_falha')) + '" target="_blank" rel="noopener">chama a gente no WhatsApp</a>.';
      erro.hidden = false; track('calculadora_lead_falhou');
    });
  }
  function liberar() { st.liberado = true; atualizar(); var g = D.querySelector('#calc-maq .calc-sug'); if (g) g.scrollIntoView({ behavior: 'smooth', block: 'start' }); }

  function atualizar() {
    if (!CFG) return;
    var e = entrada();
    $('c-medidas').hidden = e.sabeVolume; $('c-volume').hidden = !e.sabeVolume;
    $('c-tdes-v').textContent = fmt(e.tDesejada) + ' °C';
    $('c-vento-box').hidden = e.ambiente === 'coberta';
    var falta = e.sabeVolume ? !(e.litros > 0 && e.area > 0) : !(e.comprimento > 0 && e.largura > 0 && e.profundidade > 0);
    var res = $('calc-res'), maq = $('calc-maq');
    if (falta || e.cidade === undefined) {
      res.innerHTML = '<p class="calc-msg">Preencha as medidas da piscina e a cidade pra ver quantos BTU/h ela precisa.</p>';
      maq.innerHTML = ''; ultimo = null; barraVis(); return;
    }
    if (e.especial || (!e.sabeVolume && Math.max(e.comprimento, e.largura) > CFG.comprimentoMax)) {
      res.innerHTML = '<p class="calc-msg"><b>Para esse caso, fale com a gente.</b> Piscina grande, borda infinita, cascata, hidromassagem ou uso comercial pede um cálculo feito no local.</p>';
      var mEsp = 'Olá! Usei a calculadora do site. Minha piscina ' + (e.especial ? 'tem borda infinita, cascata ou hidromassagem, ou é de uso comercial' : 'tem mais de ' + CFG.comprimentoMax + ' m') + '. Quero ajuda pra escolher a bomba de calor.';
      maq.innerHTML = botaoWa(mEsp, 'calculadora_especial', 'Falar com a gente no WhatsApp', null);
      ultimo = null; barraVis(); return;
    }
    var r = FluxaCalc.calcular(e, CFG), esc_ = FluxaCalc.escolher(r, e, CAT, CFG), cs = esc_.cards, h = '';
    res.innerHTML = resumoHtml(e, r);
    var liberado = EQUIPE || st.liberado || !!store(LEAD_KEY);
    if (cs.length && liberado) {
      h += (EQUIPE ? '<p class="calc-equipe">Modo equipe: modelos que a calculadora indica pra esse caso. Código: ' + esc(codificar(e)) + '</p>' : '') + maquinasHtml(cs, e, r, 'calculadora');
    } else if (cs.length) {
      h += formHtml(cs, e, r);
    } else {
      h += '<div class="calc-lead"><p class="calc-lead-t">' + (esc_.sobMedida ? 'Pra essa piscina, o projeto é sob medida' : 'Quer saber quais máquinas atendem?') + '</p>' +
        '<p>' + (esc_.sobMedida ? 'Nenhuma combinação de até ' + CFG.maxUnidades + ' máquinas iguais atende. ' : '') + 'A gente dimensiona com você e passa o orçamento da instalação, sem custo.</p>' +
        botaoWa(msgBase(e, r) + '\nQuero ajuda pra escolher a bomba de calor.', 'calculadora_sob_medida', 'Falar com a gente no WhatsApp', null) + '</div>';
    }
    h += '<p class="fine calc-nota">Estimativa orientativa. O dimensionamento final é confirmado na visita técnica.</p>';
    var guarda = {}; ['lf-nome', 'lf-tel'].forEach(function (id) { if ($(id)) guarda[id] = $(id).value; });
    if ($('lf-ok')) guarda.ok = $('lf-ok').checked;
    maq.innerHTML = h;                                             // o que a pessoa já digitou no formulário volta logo abaixo
    Object.keys(guarda).forEach(function (id) { if (id === 'ok') { if ($('lf-ok')) $('lf-ok').checked = guarda.ok; } else if ($(id)) $(id).value = guarda[id]; });
    var lf = $('lead-form'); if (lf && !lf.dataset.ok) { lf.dataset.ok = 1; lf.addEventListener('submit', enviarLead); }
    ultimo = { btu: r.btu, e: e, r: r, cards: cs };
    barra.innerHTML = fmt(r.btu) + ' BTU/h <small>Ver resultado ↓</small>'; barraVis();
  }

  /* página secreta /indicacao/?c=CÓDIGO: a Fluxa manda esse link no WhatsApp */
  function indicacao() {
    var cod = new URLSearchParams(location.search).get('c'), e = FluxaCalc.decodificar(cod);
    if (!e) { pagInd.innerHTML = '<p class="calc-msg">Esse link não está completo. Chama a gente no WhatsApp que a gente te manda de novo.</p>'; return; }
    var r = FluxaCalc.calcular(e, CFG), esc_ = FluxaCalc.escolher(r, e, CAT, CFG);
    var cab = '<div class="out ind-res">' + resumoHtml(e, r) + '<p class="calc-resumo">Piscina de ' + esc(medidas(e)) + '</p></div>';
    pagInd.innerHTML = cab + '<div class="calc-maq">' + (esc_.cards.length ? maquinasHtml(esc_.cards, e, r, 'indicacao')
      : '<div class="calc-lead"><p class="calc-lead-t">Pra essa piscina, o projeto é sob medida</p><p>A gente dimensiona com você.</p>' + botaoWa(msgBase(e, r) + '\nQuero ajuda pra escolher a bomba de calor.', 'indicacao_sob_medida', 'Falar com a gente no WhatsApp', null) + '</div>') +
      '<p class="fine calc-nota">Estimativa orientativa. O dimensionamento final é confirmado na visita técnica.</p></div>';
    track('indicacao_vista', { codigo: cod, btu: r.btu });
    pagInd.addEventListener('click', cliques);
  }

  function cliques(ev) {
    var a = ev.target.closest('a'); if (!a) return;
    var p = { modelo: a.dataset.modelo || '', btu: ultimo ? ultimo.btu : 0, maquinas: +(a.dataset.n || 0) };
    if (a.classList.contains('maq-ml')) track('calculadora_mercadolivre', p);
    else if (a.dataset.calcWa) { p.local = a.dataset.calcWa; track('calculadora_whatsapp', p); }
  }
  if (!form) return;

  /* celular: barra com o BTU/h enquanto a pessoa preenche (o resultado fica embaixo do formulário) */
  var barra = D.createElement('button'); barra.type = 'button'; barra.className = 'calc-barra'; barra.hidden = true;
  D.body.appendChild(barra);
  var vendoForm = false, vendoRes = false;
  function barraVis() { barra.hidden = !(ultimo && vendoForm && !vendoRes); }
  if ('IntersectionObserver' in root) {
    new IntersectionObserver(function (es) { vendoForm = es[0].isIntersecting; barraVis(); }).observe(form);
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
  $('calc-maq').addEventListener('click', cliques);
})(this);
