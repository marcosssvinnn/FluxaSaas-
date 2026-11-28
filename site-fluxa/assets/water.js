/* Água em movimento no topo: distorce a foto com WebGL (ondulação + brilho). Sem WebGL, fica a foto parada. */
(function(){
  var cv = document.getElementById('water'); if(!cv) return;
  if(window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var gl = cv.getContext('webgl', {alpha:false, antialias:false, premultipliedAlpha:false}); if(!gl) return;
  var mob = window.matchMedia('(max-width: 800px)').matches;
  var src = cv.dataset[mob ? 'srcM' : 'src'];
  var vs='attribute vec2 p;varying vec2 v;void main(){v=p*.5+.5;v.y=1.-v.y;gl_Position=vec4(p,0.,1.);}';
  var fs='precision mediump float;varying vec2 v;uniform sampler2D tx;uniform float t;uniform vec2 sc;uniform vec2 of;'+
    'void main(){vec2 uv=v*sc+of;'+
    'float w1=sin(uv.y*22.+t*1.15)*.0045+sin(uv.x*11.-t*.6)*.0035;'+
    'float w2=cos(uv.x*17.+t*.9)*.004+sin((uv.x+uv.y)*9.+t*.5)*.003;'+
    'vec2 d=vec2(w1,w2)*(.55+uv.y*.9);'+
    'vec3 c=texture2D(tx,clamp(uv+d,.001,.999)).rgb;'+
    'float s=sin(uv.x*40.+uv.y*25.+t*2.2)*sin(uv.y*31.-t*1.7);'+
    'c+=c*max(s,0.)*.18;'+
    'gl_FragColor=vec4(c,1.);}';
  function sh(type,s){var o=gl.createShader(type);gl.shaderSource(o,s);gl.compileShader(o);return o;}
  var pr=gl.createProgram(); gl.attachShader(pr,sh(gl.VERTEX_SHADER,vs)); gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,fs)); gl.linkProgram(pr);
  if(!gl.getProgramParameter(pr,gl.LINK_STATUS)) return;
  gl.useProgram(pr);
  var b=gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER,b); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
  var lp=gl.getAttribLocation(pr,'p'); gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp,2,gl.FLOAT,false,0,0);
  var ut=gl.getUniformLocation(pr,'t'), us=gl.getUniformLocation(pr,'sc'), uo=gl.getUniformLocation(pr,'of');
  var img=new Image(), iw=1, ih=1, on=true, run=false, t0=performance.now();
  var dpr=Math.min(window.devicePixelRatio||1, mob?1:1.5);
  function size(){
    var w=cv.clientWidth, h=cv.clientHeight; cv.width=Math.round(w*dpr); cv.height=Math.round(h*dpr); gl.viewport(0,0,cv.width,cv.height);
    var ca=w/h, ia=iw/ih, sx=1, sy=1; if(ca>ia){ sy=ia/ca; } else { sx=ca/ia; }
    gl.uniform2f(us,sx,sy); gl.uniform2f(uo,(1-sx)/2,(1-sy)/2);
  }
  function frame(now){ if(!on){ run=false; return; } gl.uniform1f(ut,(now-t0)/1000); gl.drawArrays(gl.TRIANGLE_STRIP,0,4); requestAnimationFrame(frame); }
  function start(){ if(!run){ run=true; requestAnimationFrame(frame); } }
  img.onload=function(){
    iw=img.width; ih=img.height;
    var tx=gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D,tx);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,img);
    size(); cv.classList.add('live'); start();
  };
  img.src=src;
  window.addEventListener('resize', size);
  if('IntersectionObserver' in window) new IntersectionObserver(function(es){ on=es[0].isIntersecting; if(on) start(); }).observe(cv);
  document.addEventListener('visibilitychange', function(){ on=!document.hidden; if(on) start(); });
})();
