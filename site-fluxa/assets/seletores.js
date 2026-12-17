/* Seletores das páginas de produto (06/12/2026): gerador de cloro, gerador de ozônio, gerador de vapor e areia do filtro.
   <div class="sel" data-sel="cloro|ozonio|vapor|areia">. Catálogos em /assets/catalogo-*.json.
   As regras de escolha (escolherCloro, escolherOzonio, escolherVapor, areiaDoFiltro) também rodam no Node, pros testes. */
(function (root) {
  'use strict';
  var R = {};
  function num(v) {
    if (typeof v === 'number') return v;
    var s = String(v || '').trim().replace(/\s/g, '');
    if (!s) return NaN;
    if (/^\d{1,3}(\.\d{3})+(,\d+)?$/.test(s)) s = s.replace(/\./g, '');   // 40.000 / 1.500,5
    return parseFloat(s.replace(',', '.'));
  }
  R.num = num;
  /* litros digitados; até 300 entende como m³ */
  R.litros = function (v) { var n = num(v); if (!(n > 0)) return NaN; return n <= 300 ? Math.round(n * 1000) : Math.round(n); };
  function porGrupo(ms, cabe, tam) {   // menor modelo que atende em cada grupo, só com link; até 3, o menor primeiro
    var g = {};
    ms.forEach(function (m) {
      if (!m.link || !cabe(m)) return;
      if (!g[m.grupo] || tam(m) < tam(g[m.grupo])) g[m.grupo] = m;
    });
    return Object.keys(g).map(function (k) { return g[k]; }).sort(function (a, b) { return tam(a) - tam(b); }).slice(0, 3);
  }
  R.escolherCloro = function (cat, litros) {
    var m3 = litros / 1000;
    return porGrupo(cat.modelos, function (m) { return m.vmax && m3 <= 0.8 * m.vmax; }, function (m) { return m.vmax; });
  };
  R.limOzonio = function (m, aquecida) { return aquecida && m.vmaxAquecida ? m.vmaxAquecida : m.vmax; };
  R.escolherOzonio = function (cat, litros, aquecida) {
    return porGrupo(cat.modelos, function (m) { return m.vmax && litros <= R.limOzonio(m, aquecida); }, function (m) { return R.limOzonio(m, aquecida); });
  };
  R.volumeSauna = function (l, c, a, vidro, cat) {
    var v = l * c * a, aj = vidro ? cat.ajustes.vidro : 0;
    return { bruto: v, ajustado: v * (1 + aj), aj: aj };
  };
  R.escolherVapor = function (cat, volAjustado) {
    return porGrupo(cat.modelos, function (m) { return m.vmax >= volAjustado - 1e-9; }, function (m) { return m.kw; });
  };
  R.areiaDoFiltro = function (cat, marca, modelo) {
    var f = cat.filtros.filter(function (x) { return x.marca === marca && x.modelo === modelo; })[0];
    if (!f) return null;
    return { filtro: f, kg: f.areiaKg, sacos: Math.ceil(f.areiaKg / cat.saco.kg), tipo: cat.marcas[marca].tipo };
  };
  if (typeof module !== 'undefined' && module.exports) { module.exports = R; return; }

  /* ---------- tela ---------- */
  var D = document;
  var track = function (n, p) { if (root.fluxaTrack) root.fluxaTrack(n, p); };
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function br(x, d) { return Number(x).toLocaleString('pt-BR', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }); }
  function waUrl(msg, local) { return root.fluxaWa ? root.fluxaWa(msg, local) : 'https://wa.me/5547999235475?text=' + encodeURIComponent(msg); }
  var CIDADES = null;
  function cidades() {
    if (CIDADES) return Promise.resolve(CIDADES);
    return fetch('/assets/calculadora-config.json').then(function (r) { return r.json(); }).then(function (c) {
      CIDADES = c.cidades.map(function (x) { return x.nome; }).filter(function (n) { return !/^Outra/.test(n); }); return CIDADES;
    }).catch(function () { CIDADES = []; return CIDADES; });
  }
  function cidSel(id) {
    return '<div class="cw-in sel-cid"><label for="' + id + '">Sua cidade <span class="cw-opc">(opcional)</span></label><select id="' + id + '"><option value="">Escolha</option>' +
      CIDADES.map(function (n) { return '<option>' + esc(n) + '</option>'; }).join('') + '<option value="outra">Outra cidade de SC</option><option value="fora">Fora de SC</option></select></div>';
  }
  function local(box) { var s = box.querySelector('.sel-cid select'); return s && CIDADES.indexOf(s.value) >= 0 ? s.value : ''; }
  function tiles(name, opts, sel) {
    return '<div class="cw-tiles cw-' + opts.length + '" role="group">' + opts.map(function (o) {
      return '<button type="button" class="cw-tile" data-t="' + name + '" data-v="' + o[0] + '" aria-pressed="' + (o[0] === sel) + '"><b>' + esc(o[1]) + '</b>' + (o[2] ? '<small>' + esc(o[2]) + '</small>' : '') + '</button>';
    }).join('') + '</div>';
  }
  function tileVal(box, name) { var t = box.querySelector('[data-t="' + name + '"][aria-pressed=true]'); return t ? t.dataset.v : ''; }
  function campo(id, label, unid, ph, extra) {
    return '<div class="cw-in"><label for="' + id + '">' + label + '</label><div class="cw-u"><input id="' + id + '" type="text" inputmode="decimal" autocomplete="off" placeholder="' + ph + '"' + (extra || '') + '><span>' + unid + '</span></div></div>';
  }
  function card(m, i, info, tipo, cid) {
    var msg = 'Olá! Vim pela página de ' + tipo + ' da Fluxa.\nModelo de interesse: ' + m.marca + ' ' + m.modelo + '.\nMinha cidade: ' + cid + '.\nQuero orçamento de instalação.';
    return '<article class="maq">' + (i === 0 ? '<span class="maq-selo"' + (m.foto ? '' : ' style="position:static;align-self:flex-start"') + '>Mais indicado</span>' : '') +
      (m.foto ? '<img src="' + esc(m.foto) + '" alt="' + esc(m.marca + ' ' + m.modelo) + '" loading="lazy" decoding="async" width="400" height="300">' : '') +
      '<h3>' + esc(m.marca + ' ' + m.modelo) + '</h3><p class="maq-cap">' + esc(info) + '</p>' +
      '<a class="btn btn-ghost maq-ml" href="' + esc(m.link) + '" target="_blank" rel="sponsored nofollow noopener" data-modelo="' + esc(m.modelo) + '">Ver preço no Mercado Livre</a>' +
      (cid ? '<a class="btn btn-lar" href="' + esc(waUrl(msg, 'seletor_' + tipo)) + '" target="_blank" rel="noopener" data-sel-wa data-modelo="' + esc(m.modelo) + '"><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-chat"/></svg>Quero que instale</a>' : '') + '</article>';
  }
  var AFIL = '<p class="calc-afil">Alguns links são de afiliado: podemos receber comissão, sem custo extra para você.</p>';
  function grade(ms, infoFn, tipo, box) {
    var cid = local(box);
    return '<div class="maq-grid">' + ms.map(function (m, i) { return card(m, i, infoFn(m), tipo, cid); }).join('') + '</div>' + AFIL +
      (cid ? '' : '<p class="sel-inst">A Fluxa instala no litoral norte de SC. Escolha a sua cidade acima pra pedir o orçamento da instalação.</p>');
  }
  function falar(txt, msg, tipo) {
    return '<div class="maq-sob"><p style="margin:0 0 12px">' + esc(txt) + '</p><a class="btn btn-lar" href="' + esc(waUrl(msg, 'seletor_' + tipo)) + '" target="_blank" rel="noopener" data-sel-wa>Falar com a Fluxa no WhatsApp</a></div>';
  }
  function erro(box, t) { box.querySelector('.sel-res').innerHTML = '<p class="cw-err" role="alert">' + esc(t) + '</p>'; }

  var W = {
    cloro: {
      form: function () {
        return '<div class="sel-form">' + campo('s-litros', 'Litros da piscina', 'litros', 'Ex.: 40.000') +
          '<div class="cw-in"><span class="cm-lbl">Uso</span>' + tiles('uso', [['ano', 'O ano inteiro'], ['temp', 'Só na temporada']], 'ano') + '</div>' +
          cidSel('s-cid') + '<button type="button" class="btn btn-lar sel-go">Ver os geradores</button></div>';
      },
      calc: function (box, cat) {
        var l = R.litros(box.querySelector('#s-litros').value);
        if (!(l >= 1000 && l <= 500000)) return erro(box, 'Coloque os litros da piscina (ex.: 40.000).');
        var ms = R.escolherCloro(cat, l), uso = tileVal(box, 'uso');
        track('seletor_usado', { tipo: 'cloro', litros: l });
        var h = '<p class="sel-out"><b>' + br(l) + ' litros</b> (' + br(l / 1000, l % 1000 ? 1 : 0) + ' m³). ' +
          (uso === 'temp' ? 'Na temporada, com mais gente na água, o gerador costuma trabalhar mais horas por dia. Se a piscina fica cheia de gente, vale ir um modelo acima.' :
            'Usando o ano inteiro, o gerador trabalha todo dia e ajusta as horas conforme a época.') + '</p>';
        if (!ms.length) return (box.querySelector('.sel-res').innerHTML = h + falar('Pra esse volume, a gente indica o gerador vendo a piscina e o uso.', 'Olá! Tenho uma piscina de ' + br(l) + ' litros e quero ajuda pra escolher o gerador de cloro.', 'cloro'));
        box.querySelector('.sel-res').innerHTML = h + grade(ms, function (m) { return m.gh + ' g/h de cloro · ' + (m.vmin ? 'de ' + br(m.vmin) + ' a ' : 'até ') + br(m.vmax) + ' m³ pelo fabricante · ' + m.tensao; }, 'gerador de cloro', box);
      }
    },
    ozonio: {
      form: function () {
        return '<div class="sel-form">' + campo('s-litros', 'Litros da piscina', 'litros', 'Ex.: 40.000') +
          '<div class="cw-in"><span class="cm-lbl">A piscina é aquecida?</span>' + tiles('aq', [['nao', 'Não'], ['sim', 'Sim']], 'nao') + '</div>' +
          cidSel('s-cid') + '<button type="button" class="btn btn-lar sel-go">Ver os geradores</button></div>';
      },
      calc: function (box, cat) {
        var l = R.litros(box.querySelector('#s-litros').value);
        if (!(l >= 1000 && l <= 500000)) return erro(box, 'Coloque os litros da piscina (ex.: 40.000).');
        var aq = tileVal(box, 'aq') === 'sim', ms = R.escolherOzonio(cat, l, aq);
        track('seletor_usado', { tipo: 'ozonio', litros: l });
        var h = '<p class="sel-out"><b>' + br(l) + ' litros</b>' + (aq ? ', piscina aquecida. Água quente pede mais tratamento: no Panozon Dual, o fabricante dá um volume menor pra piscina aquecida.' : '.') + ' O ozônio trabalha junto com o cloro, não no lugar dele.</p>';
        if (!ms.length) return (box.querySelector('.sel-res').innerHTML = h + falar('Pra esse volume, a gente indica o equipamento vendo a piscina.', 'Olá! Tenho uma piscina de ' + br(l) + ' litros e quero ajuda pra escolher o gerador de ozônio.', 'ozonio'));
        box.querySelector('.sel-res').innerHTML = h + grade(ms, function (m) {
          return (m.cloroGh ? 'Ozônio + gerador de cloro de ' + m.cloroGh + ' g/h · ' : '') + 'até ' + br(R.limOzonio(m, aq)) + ' litros' + (aq && m.vmaxAquecida ? ' aquecida' : '') + ' pelo fabricante';
        }, 'gerador de ozônio', box);
      }
    },
    vapor: {
      form: function () {
        return '<div class="sel-form sel-vapor"><div class="sel-med">' + campo('s-l', 'Largura', 'm', '2,0') + campo('s-c', 'Comprimento', 'm', '2,5') + campo('s-a', 'Altura', 'm', '2,2') + '</div>' +
          '<div class="cw-in"><span class="cm-lbl">Material</span>' + tiles('mat', [['alv', 'Alvenaria'], ['vidro', 'Vidro']], 'alv') + '</div>' +
          cidSel('s-cid') + '<button type="button" class="btn btn-lar sel-go">Ver os geradores</button></div>';
      },
      calc: function (box, cat) {
        var l = num(box.querySelector('#s-l').value), c = num(box.querySelector('#s-c').value), a = num(box.querySelector('#s-a').value);
        if (!(l > 0.5 && l < 10 && c > 0.5 && c < 10 && a > 1.5 && a < 4)) return erro(box, 'Coloque as medidas da sauna em metros (ex.: 2,0 x 2,5 x 2,2).');
        var vidro = tileVal(box, 'mat') === 'vidro', v = R.volumeSauna(l, c, a, vidro, cat), ms = R.escolherVapor(cat, v.ajustado);
        track('seletor_usado', { tipo: 'vapor', m3: Math.round(v.bruto * 10) / 10 });
        var h = '<p class="sel-out"><b>' + br(v.bruto, 1) + ' m³</b> de sauna' + (vidro ? '. Vidro perde mais calor: a conta soma ' + br(v.aj * 100) + '% e usa <b>' + br(v.ajustado, 1) + ' m³</b>.' : '.') + '</p>';
        if (!ms.length) return (box.querySelector('.sel-res').innerHTML = h + falar('Sauna desse tamanho costuma pedir projeto: a gente indica o gerador vendo o espaço e a elétrica.', 'Olá! Tenho uma sauna de ' + br(v.bruto, 1) + ' m³ e quero ajuda pra escolher o gerador de vapor.', 'vapor'));
        box.querySelector('.sel-res').innerHTML = h + grade(ms, function (m) { return m.kw + ' kW · até ' + br(m.vmax, m.vmax % 1 ? 1 : 0) + ' m³ pelo fabricante · ' + m.tensao; }, 'gerador de vapor', box) +
          (ms.some(function (m) { return /trif/.test(m.tensao); }) ? '<p class="sel-inst">Modelo trifásico exige rede trifásica na casa; confira antes de comprar.</p>' : '');
      }
    },
    areia: {
      form: function (cat) {
        var marcas = Object.keys(cat.marcas);
        return '<div class="sel-form sel-areia"><div class="cw-in"><label for="s-marca">Marca do filtro</label><select id="s-marca" class="sel-select"><option value="">Escolha</option>' +
          marcas.map(function (m) { return '<option>' + esc(m) + '</option>'; }).join('') + '</select></div>' +
          '<div class="cw-in"><label for="s-mod">Modelo</label><select id="s-mod" class="sel-select" disabled><option value="">Escolha a marca primeiro</option></select></div>' +
          cidSel('s-cid') + '<button type="button" class="btn btn-lar sel-go">Ver a areia</button></div>';
      },
      init: function (box, cat) {
        var mk = box.querySelector('#s-marca'), md = box.querySelector('#s-mod');
        mk.addEventListener('change', function () {
          var fs = cat.filtros.filter(function (f) { return f.marca === mk.value; });
          md.innerHTML = fs.length ? '<option value="">Escolha</option>' + fs.map(function (f) { return '<option>' + esc(f.modelo) + '</option>'; }).join('') : '<option value="">Escolha a marca primeiro</option>';
          md.disabled = !fs.length;
        });
      },
      calc: function (box, cat) {
        var mk = box.querySelector('#s-marca').value, r = R.areiaDoFiltro(cat, mk, box.querySelector('#s-mod').value);
        if (!r) return erro(box, 'Escolha a marca e o modelo do filtro.');
        track('seletor_usado', { tipo: 'areia', modelo: r.filtro.modelo });
        var f = r.filtro, cid = local(box), saco = cat.saco.produtos.filter(function (p) { return p.link; });
        var h = '<div class="sel-areia-out"><p class="sel-kg"><b>' + br(r.kg) + ' kg</b> de areia<span>' + r.sacos + ' saco' + (r.sacos > 1 ? 's' : '') + ' de ' + cat.saco.kg + ' kg</span></p>' +
          '<p class="sel-out">' + esc(r.tipo) + (f.zeoliaKg ? ' No ' + esc(f.modelo) + ', o fabricante indica ' + br(f.zeoliaKg) + ' kg de zeólita no lugar da areia.' : '') + '</p>' +
          '<p class="sel-out">Vazão do ' + esc(f.marca + ' ' + f.modelo) + ': ' + br(f.vazao, 1) + ' m³/h' + (f.cap8 ? ' · filtra até ' + br(f.cap8, f.cap8 % 1 ? 1 : 0) + ' m³ em 8 horas' : '') + (f.piscinaL ? ' · piscina até ' + br(f.piscinaL) + ' litros' : '') + '.</p></div>';
        h += '<div class="maq-grid">' + saco.map(function (p, i) {
          return '<article class="maq"><h3>' + esc(p.marca + ' ' + p.modelo) + '</h3><p class="maq-cap">Pra esse filtro: ' + r.sacos + ' saco' + (r.sacos > 1 ? 's' : '') + '.</p><a class="btn btn-ghost maq-ml" href="' + esc(p.link) + '" target="_blank" rel="sponsored nofollow noopener" data-modelo="' + esc(p.modelo) + '">Ver preço no Mercado Livre</a></article>';
        }).join('') + (cid ? '<article class="maq"><h3>Troca de areia com a Fluxa</h3><p class="maq-cap">A gente leva a carga nova, troca e confere as crepinas. Sob orçamento.</p><a class="btn btn-lar" href="' + esc(waUrl('Olá! Vim pela página de areia para filtro da Fluxa.\nFiltro: ' + f.marca + ' ' + f.modelo + '.\nMinha cidade: ' + cid + '.\nQuero orçamento de troca de areia.', 'seletor_areia')) + '" target="_blank" rel="noopener" data-sel-wa><svg class="fx-ic" aria-hidden="true"><use href="/assets/icones-fluxa.svg#i-chat"/></svg>Quero que troque pra mim</a></article>' : '') + '</div>' + AFIL;
        box.querySelector('.sel-res').innerHTML = h;
      }
    }
  };

  function iniciar(box) {
    var tipo = box.dataset.sel, w = W[tipo]; if (!w) return;
    Promise.all([fetch('/assets/catalogo-' + tipo + '.json').then(function (r) { return r.json(); }), cidades()]).then(function (x) {
      var cat = x[0];
      box.innerHTML = w.form(cat) + '<div class="sel-res" aria-live="polite"></div>';
      if (w.init) w.init(box, cat);
      box.addEventListener('click', function (ev) {
        var t = ev.target.closest('.cw-tile');
        if (t) { box.querySelectorAll('[data-t="' + t.dataset.t + '"]').forEach(function (b) { b.setAttribute('aria-pressed', b === t); }); if (box.querySelector('.sel-res').innerHTML) w.calc(box, cat); return; }
        if (ev.target.closest('.sel-go')) { w.calc(box, cat); return; }
        var a = ev.target.closest('a');
        if (a && a.classList.contains('maq-ml')) track('seletor_mercadolivre', { tipo: tipo, modelo: a.dataset.modelo || '' });
        if (a && a.hasAttribute('data-sel-wa')) { track('seletor_whatsapp', { tipo: tipo, modelo: a.dataset.modelo || '' }); track('whatsapp_click', { local: 'seletor_' + tipo }); }
      });
      box.addEventListener('change', function (ev) { if (ev.target.id === 's-cid' && box.querySelector('.sel-res').innerHTML) w.calc(box, cat); });
      box.addEventListener('keydown', function (ev) { if (ev.key === 'Enter' && ev.target.tagName === 'INPUT') { ev.preventDefault(); w.calc(box, cat); } });
    }).catch(function () { box.innerHTML = '<p class="calc-msg">Não deu pra carregar agora. Fala com a gente no WhatsApp.</p>'; });
  }
  D.querySelectorAll('[data-sel]').forEach(iniciar);
})(this);
