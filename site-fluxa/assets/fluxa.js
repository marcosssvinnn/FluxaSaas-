/* ===== CONFIGURAÇÃO DE RASTREAMENTO =====
   Cole os IDs aqui. Campo vazio = ferramenta desligada.
   Recomendado: usar só o GTM e configurar GA4 e tag de conversão do Google Ads dentro dele.
   Google (GTM / GA4) com consentimento CONCEDIDO por padrão desde 14 nov 2026.
   "Só os necessários" revoga (consent update = denied) e a recusa vale nas próximas visitas.
   Meta Pixel e Clarity continuam só depois do "Aceitar". */
window.FLUXA = {
  GTM_ID: "GTM-WGD48LFL",            // ex.: "GTM-ABC1234"
  GA4_ID: "G-HDZHPWEKEK", // GA4 carregado direto; NÃO criar tag GA4 dentro do GTM (contaria em dobro)
  META_PIXEL_ID: "907877489078485",     // ex.: "123456789012345"
  CLARITY_ID: "z9wjeo4115",      // ex.: "abcd1234ef"
  WHATSAPP: "5547999235475"
};

(function(){
  var C = window.FLUXA, W = window, D = document;
  W.dataLayer = W.dataLayer || [];
  function gtag(){ dataLayer.push(arguments); } W.gtag = W.gtag || gtag;
  gtag('consent','default',{ad_storage:'granted',analytics_storage:'granted',ad_user_data:'granted',ad_personalization:'granted'});
  try{ if(localStorage.getItem('fluxa_consent')==='nao') gtag('consent','update',{ad_storage:'denied',analytics_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'}); }catch(e){}
  function store(k,v){ try{ if(v===undefined) return localStorage.getItem(k); localStorage.setItem(k,v); }catch(e){ return null; } }
  function sstore(k,v){ try{ if(v===undefined) return sessionStorage.getItem(k); sessionStorage.setItem(k,v); }catch(e){ return null; } }
  function load(src){ var s=D.createElement('script'); s.async=true; s.src=src; D.head.appendChild(s); }

  /* origem da visita (UTM, gclid, fbclid) guardada na sessão e anexada à mensagem do WhatsApp */
  var q = new URLSearchParams(location.search), src = {};
  ['utm_source','utm_medium','utm_campaign','utm_content','utm_term','gclid','fbclid'].forEach(function(k){ if(q.get(k)) src[k]=q.get(k); });
  if(Object.keys(src).length) sstore('fluxa_src', JSON.stringify(src));
  function origem(){
    var s={}; try{ s=JSON.parse(sstore('fluxa_src')||'{}'); }catch(e){}
    if(s.gclid) return 'google-ads'; if(s.fbclid) return 'meta-ads';
    if(s.utm_source) return s.utm_source + (s.utm_campaign?'-'+s.utm_campaign:'');
    var r = D.referrer; if(r && r.indexOf(location.host)<0){ try{ return new URL(r).hostname.replace('www.',''); }catch(e){} }
    return 'direto';
  }
  var pagina = D.body.dataset.page || 'home';

  /* eventos: dataLayer (GTM), GA4 e Meta Pixel quando ativos */
  var META = { whatsapp_click:'Contact', phone_click:'Contact', simulador_whatsapp:'Lead', teste_whatsapp:'Lead' };
  function track(name, p){
    p = p || {}; p.origem = origem(); p.pagina = pagina;
    dataLayer.push(Object.assign({event:name}, p));
    if(C.GA4_ID && !interno) gtag('event', name, p);
    if(W.clarity && !/^scroll_|secao_vista/.test(name)) clarity('event', name);
    if(C.META_PIXEL_ID && W.fbq){ META[name] ? fbq('track', META[name], p) : fbq('trackCustom', name, p); }
  }
  W.fluxaTrack = track;

  /* Google (GTM / GA4) carrega sempre, respeitando o consentimento */
  /* visita do próprio Marcos: abrir o site uma vez com ?interno=1 (ou ?interno=0 para desfazer) */
  if(q.get('interno')==='1') store('fluxa_interno','1'); if(q.get('interno')==='0') store('fluxa_interno','0');
  var interno = store('fluxa_interno')==='1';
  if(C.GTM_ID && !interno){ dataLayer.push({'gtm.start':Date.now(),event:'gtm.js'}); load('https://www.googletagmanager.com/gtm.js?id='+C.GTM_ID); }
  if(C.GA4_ID && !interno){ load('https://www.googletagmanager.com/gtag/js?id='+C.GA4_ID); gtag('js', new Date()); gtag('config', C.GA4_ID); }

  /* Clarity (mapa de calor e gravações) carrega sempre, SEM cookies até o "Aceitar" */
  if(C.CLARITY_ID && !interno){
    (function(c,l,a,r,i,t,y){c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);})(W,D,"clarity","script",C.CLARITY_ID);
    if(store('fluxa_consent')!=='sim') clarity('consentv2',{ad_Storage:'denied',analytics_Storage:'denied'});
    clarity('set','origem',origem()); clarity('set','pagina',pagina);
  }

  function grant(){
    gtag('consent','update',{ad_storage:'granted',analytics_storage:'granted',ad_user_data:'granted',ad_personalization:'granted'});
    if(C.META_PIXEL_ID && !interno){
      !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(W,D,'script','https://connect.facebook.net/en_US/fbevents.js');
      fbq('init', C.META_PIXEL_ID); fbq('track','PageView');
    }
    if(W.clarity) clarity('consentv2',{ad_Storage:'granted',analytics_Storage:'granted'});
  }
  function deny(){
    gtag('consent','update',{ad_storage:'denied',analytics_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
    if(W.clarity) clarity('consentv2',{ad_Storage:'denied',analytics_Storage:'denied'});
  }
  var cons = store('fluxa_consent'), box = D.getElementById('consent');
  var anyTag = C.GTM_ID || C.GA4_ID || C.META_PIXEL_ID || C.CLARITY_ID;
  if(cons==='sim') grant(); else if(cons!=='nao' && box && anyTag){ box.classList.add('show'); D.body.classList.add('has-consent'); }
  if(box){
    D.getElementById('c-ok').onclick=function(){ store('fluxa_consent','sim'); box.classList.remove('show'); D.body.classList.remove('has-consent'); grant(); track('consentimento',{valor:'aceito'}); };
    D.getElementById('c-no').onclick=function(){ store('fluxa_consent','nao'); box.classList.remove('show'); D.body.classList.remove('has-consent'); deny(); };
  }

  /* WhatsApp: mensagem pronta + origem discreta no fim */
  function wa(msg, local){ return 'https://wa.me/'+C.WHATSAPP+'?text='+encodeURIComponent(msg+'\n\n[site · '+pagina+(local?' · '+local:'')+' · '+origem()+']'); }
  W.fluxaWa = wa;
  D.querySelectorAll('[data-wa]').forEach(function(a){
    a.href = wa(a.dataset.msg || 'Olá! Vim pelo site da Fluxa.', a.dataset.wa); a.target = '_blank'; a.rel = 'noopener';
    a.addEventListener('click', function(){ track('whatsapp_click',{local:a.dataset.wa}); });
  });
  D.querySelectorAll('[data-ev]').forEach(function(a){ a.addEventListener('click', function(){ track(a.dataset.ev); }); });

  /* header sólido ao rolar + profundidade de rolagem */
  var top = D.getElementById('top'), marks = {25:0,50:0,75:0,90:0};
  function onScroll(){
    if(top) top.classList.toggle('solid', scrollY > 40);
    var pct = Math.round((scrollY + innerHeight) / D.documentElement.scrollHeight * 100);
    for(var m in marks) if(!marks[m] && pct >= +m){ marks[m]=1; track('scroll_'+m); }
  }
  addEventListener('scroll', onScroll, {passive:true}); onScroll();

  /* seções vistas + animação de entrada */
  var seen = {};
  if('IntersectionObserver' in W){
    var io = new IntersectionObserver(function(es){ es.forEach(function(en){
      if(!en.isIntersecting) return;
      if(en.target.classList.contains('reveal')) en.target.classList.add('in');
      var s = en.target.dataset.sec; if(s && !seen[s]){ seen[s]=1; track('secao_vista',{secao:s}); }
    }); }, {threshold:.2});
    D.querySelectorAll('[data-sec],.reveal').forEach(function(el){ io.observe(el); });
  } else D.querySelectorAll('.reveal').forEach(function(el){ el.classList.add('in'); });

  /* teste de 2 minutos */
  var boxes = D.querySelectorAll('#check input');
  if(boxes.length){
    var upd = function(){
      var n = [].filter.call(boxes, function(b){ return b.checked; }).length;
      D.getElementById('ck-n').textContent = n;
      D.getElementById('ck-msg').textContent = n===0 ? 'Tudo certo por enquanto.' : n<3 ? 'Vale uma olhada.' : 'Melhor chamar a gente pra revisar.';
      var ring = D.getElementById('ck-ring'); if(ring) ring.style.strokeDashoffset = 6 - n;
      var m = D.getElementById('meter'); if(m) m.dataset.level = n===0 ? 0 : n<3 ? 1 : 2;
    };
    boxes.forEach(function(b){ b.addEventListener('change', function(){ upd(); track('teste_marcou',{item:b.value, marcado:b.checked}); }); });
    D.getElementById('ck-send').addEventListener('click', function(e){
      e.preventDefault();
      var it = [].filter.call(boxes, function(b){ return b.checked; }).map(function(b){ return '• '+b.value; });
      track('teste_whatsapp',{itens:it.length});
      W.open(wa('Olá! Fiz o teste de 2 minutos no site da Fluxa.'+(it.length?'\nMarquei:\n'+it.join('\n'):'\nNão marquei nada, mas queria uma revisão.')+'\nVou mandar uma foto da casa de máquinas.'), '_blank', 'noopener');
    });
  }

  /* simulador de aquecimento: mostra uma FAIXA de potência, não um número exato */
  if(D.getElementById('s-c')){
    var st = {capa:true}, used = false;
    var n = function(id){ var v = parseFloat(String(D.getElementById(id).value).replace(',','.')); return isNaN(v)?0:v; };
    var fmt = function(x){ return x.toLocaleString('pt-BR'); };
    var calc = function(){
      var c=n('s-c'), l=n('s-l'), p=n('s-p'), t=n('s-t');
      var area=Math.max(1,c*l), vol=area*Math.max(.5,p);
      var kw=Math.max(5,area*(st.capa?.38:.55)*Math.max(.8,(t-20)/8));
      var lo=Math.max(4,Math.round(kw*.85)), hi=Math.round(kw*1.15);
      var h=Math.round(vol*1.163*Math.max(1,t-20)/kw*1.2);
      D.getElementById('s-tv').textContent=t+' °C';
      D.getElementById('r-lo').textContent=lo; D.getElementById('r-hi').textContent=hi;
      D.getElementById('r-a').textContent=fmt(+area.toFixed(1))+' m²'; D.getElementById('r-v').textContent=fmt(+vol.toFixed(1))+' mil L'; D.getElementById('r-h').textContent=Math.round(h*.8)+'–'+Math.round(h*1.25)+' h';
      st.msg='Olá! Fiz a simulação no site da Fluxa: piscina '+c+' x '+l+' m, profundidade '+p+' m, '+t+' °C, '+(st.capa?'com':'sem')+' capa térmica. Deu entre '+lo+' e '+hi+' kW. Podem confirmar no local antes da instalação?';
      st.kw=Math.round(kw);
    };
    ['s-c','s-l','s-p','s-t'].forEach(function(id){ D.getElementById(id).addEventListener('input', function(){ calc(); if(!used){ used=true; track('simulador_usado'); } }); });
    D.querySelectorAll('[data-capa]').forEach(function(b){ b.addEventListener('click', function(){
      st.capa = b.dataset.capa==='1'; D.querySelectorAll('[data-capa]').forEach(function(x){ x.setAttribute('aria-pressed', x===b); }); calc();
    }); });
    D.getElementById('sim-send').addEventListener('click', function(e){ e.preventDefault(); track('simulador_whatsapp',{kw:st.kw}); W.open(wa(st.msg, 'simulador'), '_blank', 'noopener'); });
    calc();
  }

  /* ver mais dúvidas */
  D.querySelectorAll('[data-more]').forEach(function(bt){ bt.addEventListener('click', function(){
    var box=D.getElementById(bt.dataset.more); if(!box) return; box.hidden=!box.hidden;
    bt.setAttribute('aria-expanded', !box.hidden); bt.textContent = box.hidden ? bt.dataset.label : 'Ver menos';
  }); bt.dataset.label = bt.textContent; });

  /* trabalhos realizados: foto que falta some; sem nenhuma, a seção some (a menos que data-hide-empty seja removido) */
  D.querySelectorAll('.works').forEach(function(g){
    var sec=g.closest('section'), figs=g.querySelectorAll('.work'), left=figs.length, ok=0;
    function done(){ if(--left) return; if(!ok && sec && sec.hasAttribute('data-hide-empty')) sec.hidden=true; }
    figs.forEach(function(f){ var im=f.querySelector('img');
      function bad(){ f.classList.add('empty'); if(sec && sec.hasAttribute('data-hide-empty')) f.hidden=true; done(); }
      var t=new Image(); t.onload=function(){ ok++; done(); }; t.onerror=bad; t.src=im.getAttribute('src');
    });
  });

  /* dúvidas abertas */
  D.querySelectorAll('details').forEach(function(d){ d.addEventListener('toggle', function(){ if(d.open) track('duvida_aberta',{pergunta:d.querySelector('summary').textContent}); }); });
})();
