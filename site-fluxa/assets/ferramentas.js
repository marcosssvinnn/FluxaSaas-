/* Fluxa · ferramentas das páginas (plaqueta da motobomba e potência da sauna). Usa window.fluxaWa e window.fluxaTrack do fluxa.js. */
(function(){
  var D=document,W=window;
  function $(id){return D.getElementById(id);}
  function num(v){v=String(v||'').replace(',','.');var n=parseFloat(v);return isNaN(n)?0:n;}
  function fmt(n,d){return n.toLocaleString('pt-BR',{minimumFractionDigits:d||0,maximumFractionDigits:d||0});}
  function segs(root,cb){
    root.querySelectorAll('.seg').forEach(function(g){
      g.addEventListener('click',function(e){
        var b=e.target.closest('button');if(!b)return;
        g.querySelectorAll('button').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
        cb();
      });
    });
  }
  function segVal(g){var b=g&&g.querySelector('[aria-pressed=true]');return b?b.dataset.v:'';}
  function send(btn,msg,local){
    btn.onclick=function(e){
      e.preventDefault();
      if(W.fluxaTrack)W.fluxaTrack('whatsapp_click',{local:local});
      var url=W.fluxaWa?W.fluxaWa(msg,local):'https://wa.me/5547999235475?text='+encodeURIComponent(msg);
      W.open(url,'_blank','noopener');
    };
  }

  /* Qual motobomba é a minha */
  var P=$('plaqueta');
  if(P){
    var up=function(){
      var cv=$('pl-cv').value,v=segVal($('pl-tensao')),f=segVal($('pl-fase')),vz=num($('pl-vazao').value),mc=$('pl-marca').value.trim(),sit=$('pl-sit').value;
      var c=num($('pl-c').value),l=num($('pl-l').value),p=num($('pl-p').value);
      var vol=c*l*p;
      var desc='Motobomba'+(cv?' de '+cv+' CV':'')+(v?', '+v+' V':'')+(f?', '+f:'')+(mc?', marca '+mc:'');
      $('pl-desc').textContent=desc;
      var ul=$('pl-check');ul.innerHTML='';
      var items=[];
      if(vol>0){
        items.push('Piscina de cerca de '+fmt(vol)+' mil litros ('+fmt(vol,1)+' m³).');
        items.push('Vazão de referência pra girar toda a água em 6 a 8 horas: '+fmt(vol/8,1)+' a '+fmt(vol/6,1)+' m³/h.');
        if(vz>0)items.push(vz<vol/8?'A vazão da plaqueta ('+fmt(vz,1)+' m³/h) parece baixa pra esse volume. Vale conferir.':(vz>vol/3?'A vazão da plaqueta ('+fmt(vz,1)+' m³/h) parece alta pra esse volume. Vale conferir com o filtro.':'A vazão da plaqueta ('+fmt(vz,1)+' m³/h) está na faixa.'));
      }
      if(!v)items.push('Confere a tensão na plaqueta (127, 220 ou 380 V).');
      items.push('A gente confere se combina com o filtro e com as conexões que já estão aí.');
      items.forEach(function(t){var li=D.createElement('li');li.textContent=t;ul.appendChild(li);});
      var msg='Olá! Preciso de ajuda com a motobomba da piscina.\n'+desc+(vz?'\nVazão na plaqueta: '+fmt(vz,1)+' m³/h':'')+(vol?'\nPiscina: '+fmt(c,1)+' x '+fmt(l,1)+' x '+fmt(p,1)+' m (cerca de '+fmt(vol,1)+' m³)':'')+(sit?'\nSituação: '+sit:'')+'\nVou mandar a foto da plaqueta.';
      send($('pl-send'),msg,'plaqueta');
    };
    P.addEventListener('input',up);P.addEventListener('change',up);segs(P,up);up();
  }

  /* Potência da sauna */
  var S=$('sim-sauna');
  if(S){
    var up2=function(){
      var c=num($('sa-c').value),l=num($('sa-l').value),h=num($('sa-h').value)||2.2,t=segVal($('sa-tipo')),pa=segVal($('sa-parede'));
      var vol=c*l*h,out=$('sa-kw'),note=$('sa-note');
      var f=t==='seca'?[0.9,1.2]:(pa==='alvenaria'?[1.3,1.8]:[0.9,1.2]);
      if(vol<=0){out.textContent='—';note.textContent='Coloca as medidas da sala da sauna.';}
      else{
        var a=Math.max(3,Math.round(vol*f[0]*2)/2),b=Math.max(a,Math.max(3,Math.round(vol*f[1]*2)/2));
        out.textContent=(a===b?fmt(a,1):fmt(a,1)+' a '+fmt(b,1))+' kW';
        note.textContent='Sala de '+fmt(vol,1)+' m³. Estimativa inicial: vidro, porta, isolamento e uso mudam o número. A gente confirma antes de indicar o modelo.';
      }
      var msg='Olá! Quero ajuda com a potência da sauna.\nTipo: sauna '+(t||'a vapor')+(t==='seca'?'':' ('+(pa||'madeira')+')')+'\nMedidas: '+fmt(c,1)+' x '+fmt(l,1)+' x '+fmt(h,1)+' m'+(vol?'\nEstimativa da página: '+out.textContent:'');
      send($('sa-send'),msg,'potencia_sauna');
    };
    S.addEventListener('input',up2);segs(S,function(){
      var t=segVal($('sa-tipo'));$('sa-parede-w').style.display=t==='seca'?'none':'';up2();
    });up2();
  }
})();

/* v4: menu, triagem e número do simulador */
(function(){
  var D=document,W=window;
  var reduce=W.matchMedia&&W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  /* menu do celular */
  var mb=D.querySelector('.menu-btn'),mn=D.getElementById('menu');
  if(mb&&mn){
    var set=function(o){mb.setAttribute('aria-expanded',o?'true':'false');mb.setAttribute('aria-label',o?'Fechar menu':'Abrir menu');mn.hidden=!o;D.body.classList.toggle('menu-open',o);};
    mb.addEventListener('click',function(){set(mn.hidden);});
    mn.addEventListener('click',function(e){if(e.target.closest('a'))set(false);});
    D.addEventListener('keydown',function(e){if(e.key==='Escape'&&!mn.hidden){set(false);mb.focus();}});
  }
  /* triagem: equipamento, situação e cidade viram mensagem pronta */
  var T=D.getElementById('tri');
  if(T){
    var G={'bomba de calor':'f','motobomba':'f','sauna':'f','filtro':'m','spa':'m','gerador de cloro':'m','LED':'m','painel de comando':'m'};
    var val=function(id){var b=D.querySelector('#'+id+' [aria-pressed=true]');return b?b.dataset.v:'';};
    var up=function(){
      var eq=val('tri-eq'),st=val('tri-sit'),ci=D.getElementById('tri-city').value,f=G[eq]==='f';
      var m;
      if(!eq) m='Olá! Preciso de ajuda com um equipamento da piscina.';
      else if(st==='parou') m='Olá! '+(f?'Minha ':'Meu ')+eq+' parou.';
      else if(st==='comprar') m='Olá! Vou instalar '+(f?'uma ':'um ')+eq+(f?' nova':' novo')+' e quero conferir antes.';
      else if(st==='tenho') m='Olá! Já tenho '+(f?'a ':'o ')+eq+' e preciso instalar.';
      else m='Olá! Quero fazer a manutenção '+(f?'da ':'do ')+eq+'.';
      if(ci&&ci!=='Outra cidade') m+=' Sou de '+ci+'.';
      m+=' Vou mandar a foto.';
      D.getElementById('tri-msg').textContent=m;
      var a=D.getElementById('tri-send');
      a.href=W.fluxaWa?W.fluxaWa(m,'triagem'):'https://wa.me/5547999235475?text='+encodeURIComponent(m);
      a.onclick=function(){ if(W.fluxaTrack)W.fluxaTrack('whatsapp_click',{local:'triagem',equipamento:eq,situacao:st,cidade:ci}); };
      a.target='_blank';a.rel='noopener';
    };
    T.querySelectorAll('.seg').forEach(function(g){g.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
      var on=b.getAttribute('aria-pressed')==='true'&&g.id==='tri-eq';
      g.querySelectorAll('button').forEach(function(x){x.setAttribute('aria-pressed',x===b&&!on?'true':'false');});up();});});
    D.getElementById('tri-city').addEventListener('change',up);
    up();
  }
  /* número do simulador anima ao mudar */
  ['r-lo','r-hi'].forEach(function(id){
    var el=D.getElementById(id); if(!el||reduce||!('MutationObserver' in W)) return;
    var shown=parseFloat(el.textContent)||0,wrote=null,raf=0;
    new MutationObserver(function(){
      var txt=el.textContent; if(txt===wrote) return;
      var to=parseFloat(txt); if(isNaN(to)) return;
      var from=shown,t0=performance.now(); cancelAnimationFrame(raf);
      (function step(now){var k=Math.min(1,(now-t0)/300),v=Math.round(from+(to-from)*k);shown=v;wrote=String(v);el.textContent=wrote;
        if(k<1)raf=requestAnimationFrame(step);})(t0);
    }).observe(el,{childList:true,characterData:true,subtree:true});
  });
})();

/* Revisão 21 nov · Etapa 1: barra fixa de contato no celular.
   Aparece depois que o topo (#inicio) sai da tela e depois que o aviso de cookies foi respondido. */
(function(){
  var D=document,W=window,bar=D.getElementById('cbar'); if(!bar) return;
  var hero=D.getElementById('inicio'), past=!hero;
  function upd(){
    var c=D.getElementById('consent'), open=!!(c&&c.classList.contains('show'));
    bar.classList.toggle('on', past && !open);
  }
  if(hero && 'IntersectionObserver' in W){
    new IntersectionObserver(function(es){ past=!es[0].isIntersecting; upd(); }).observe(hero);
  } else {
    W.addEventListener('scroll', function(){ past=W.scrollY>400; upd(); }, {passive:true});
  }
  D.addEventListener('click', function(e){ if(e.target.closest && e.target.closest('#c-ok,#c-no')) setTimeout(upd,0); });
  upd();
})();
