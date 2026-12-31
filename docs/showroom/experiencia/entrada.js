const $=id=>document.getElementById(id);
const body=document.body,music=$('music'),main=document.querySelector('main');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const clamp=x=>Math.min(1,Math.max(0,x));
const ease=x=>clamp(x)**2*(3-2*clamp(x));
let entered=false,started=0,draw,dirty=true,x=0,y=0,px=0,py=0;
let enabled=false,context;
function unlock(){
 const Audio=window.AudioContext||window.webkitAudioContext;
 if(!Audio)return;
 try{
  if(!context){
   context=new Audio({latencyHint:'interactive'});
   context.createMediaElementSource(music).connect(context.destination)
  }
  if(context.state!=='running')context.resume().catch(()=>play(false))
 }catch(error){console.warn(error)}
}
function play(on){
 enabled=on;
 $('sound').setAttribute('aria-pressed',on);
 if(!on){music.pause();return}
 music.volume=.54;
 music.play().catch(e=>{if(e.name!=='AbortError')play(false)})
}
function start(withSound){
 if(entered||!ready)return;
 unlock();
 entered=true;started=performance.now();dirty=true;
 play(withSound);
 $('start').inert=true;
 main.hidden=false;route();
 body.classList.remove('waiting');
 window.scrollTo({top:0,behavior:'instant'});
 $('sound').focus({preventScroll:true});
 $('sound').blur();
 setTimeout(()=>$('start').remove(),700)
}
$('enter').onclick=()=>start(true);
$('silent').onclick=()=>start(false);
$('sound').onclick=()=>{unlock();play(!enabled)};
function menu(open){
 $('links').hidden=!open;main.inert=open;playback();$('menu').setAttribute('aria-expanded',open)
}
$('menu').onclick=()=>menu($('links').hidden);
document.addEventListener('click',e=>{if(!e.target.closest('#menu,#links'))menu(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!page.open&&!viewer.open){menu(false);$('menu').focus()}});
document.addEventListener('visibilitychange',()=>{
 if(document.hidden)music.pause();else if(enabled)play(true);
 dirty=true
});
addEventListener('pointermove',e=>{
 if(e.pointerType==='mouse'&&!reduced.matches){px=e.clientX/innerWidth*2-1;py=e.clientY/innerHeight*2-1}
},{passive:true});
import {swarm} from './particulas.js?v=mente3';
const titles=['Dentro del cerebro','Selección de demos','La próxima pregunta','Tecnología y personas','En movimiento','Qué conectamos'];
const chapters=[...main.querySelectorAll('section')];
// Título, categoría y huellas del póster, video ligero y video completo del museo.
const demos=[
 ['Conectada','Integración de sistemas','7a1f4c7e','8692b9be','1e4159f0'],
 ['Ve','Visión artificial','f97a717f','042a78cc','b2de13b6'],
 ['Habla','Agentes de voz','5b3182ca','0a0e8c5c','3f2e1ff0'],
 ['Propone','Generación de ideas','80601f03','74b5f23c','1f90bae7'],
 ['Toda la empresa','Automatización','c9fb3d38','626eed99','4cd8bea1']
];
let timeline=0,target=0,chapter=-1,work=-1,renderCloud,force=0,pressed=false,phase=0;
const film=$('film'),full=$('full'),viewer=$('viewer'),page=$('page');
const media='../../museo/media/obra-0';
const fine=matchMedia('(hover:hover) and (pointer:fine)');
function go(i){
 menu(false);
 const top=(document.documentElement.scrollHeight-innerHeight)*i/5;
 window.scrollTo({top,behavior:reduced.matches?'instant':'smooth'})
}
function control(parent,label,fn){
 const button=document.createElement('button');button.textContent=label;
 button.onclick=fn;$(parent).append(button);return button
}
titles.forEach((title,i)=>{
 const dot=control('dots','',()=>go(i));dot.setAttribute('aria-label',title);
 control('chapters',title,()=>go(i))
});
document.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>go(+b.dataset.go));
function playback(){
 const visible=entered&&!document.hidden&&$('links').hidden&&!page.open;
 if(visible&&chapter===1&&!viewer.open&&!reduced.matches)film.play().catch(()=>{});
 else film.pause();
 if(document.hidden)full.pause()
}
function choose(i){
 if(work===i)return;
 work=i;
 const [label,,image,small]=demos[i],prefix=media+(i+2);
 film.poster=prefix+'-'+image+'.webp';film.src=prefix+'-s-'+small+'.mp4';
 $('preview').setAttribute('aria-label','Ver video de '+label);
 [...$('choices').children].forEach((b,j)=>b.setAttribute('aria-pressed',i===j));
 playback()
}
demos.forEach(([title,type],i)=>{
 const b=control('choices',title,()=>{if(i===work)view();else choose(i)});
 const caption=document.createElement('small');caption.textContent=type;b.append(caption);
 b.onpointerenter=()=>{if(fine.matches)choose(i)};
 b.onfocus=()=>{if(fine.matches)choose(i)}
});
function view(){
 if(work<0)return;
 full.poster=film.poster;full.src=media+(work+2)+'-'+demos[work][4]+'.mp4';
 $('filmTitle').textContent=demos[work][0];
 $('visit').href='../../museo/?obra='+(work+2)+'&ver';
 viewer.showModal();playback();full.play().catch(()=>{})
}
$('preview').onclick=view;
viewer.onclose=()=>{full.pause();full.removeAttribute('src');full.load();playback()};
function route(){
 const name=location.hash.slice(1);
 if(['nosotros','contacto'].includes(name)){
  menu(false);
  $('nosotros').hidden=name!=='nosotros';$('contacto').hidden=name!=='contacto';
  if(!page.open)page.showModal();
  page.scrollTop=0
 }else if(page.open)page.close();
 playback()
}
for(const d of [viewer,page]){
 d.querySelector('.close').onclick=()=>d.close();
 d.onclick=e=>{if(e.target===d)d.close()}
}
page.onclose=()=>{
 if(location.hash)history.replaceState(null,'',location.pathname+location.search);
 playback()
};
$('copy').onclick=async()=>{
 try{await navigator.clipboard.writeText('info@mindfultech.ec');$('copy').textContent='Copiado'}
 catch{const r=document.createRange();r.selectNodeContents(document.querySelector('.address a'));getSelection().removeAllRanges();getSelection().addRange(r);$('copy').textContent='Correo seleccionado'}
 setTimeout(()=>$('copy').textContent='Copiar correo',2000)
};
addEventListener('hashchange',route);
document.addEventListener('visibilitychange',playback);
const interact=$('interact');
function hold(v){
 pressed=v;dirty=true;interact.setAttribute('aria-pressed',v);
 interact.textContent=v?'Soltar para volver':'Mantén pulsado para interactuar'
}
interact.onpointerdown=e=>{interact.setPointerCapture(e.pointerId);hold(true)};
interact.onpointerup=interact.onlostpointercapture=interact.onpointercancel=()=>hold(false);
interact.onclick=e=>{if(e.detail===0)hold(!pressed)};
interact.onblur=()=>hold(false);
window.addEventListener('blur',()=>hold(false));
window.addEventListener('pointerdown',e=>{
 if(chapter>=2&&chapter<=4&&!page.open&&$('links').hidden&&!e.target.closest('a,button,header,dialog'))hold(true)
});
for(const type of ['pointerup','pointercancel'])window.addEventListener(type,()=>{if(pressed)hold(false)});

addEventListener('keydown',e=>{
 if(!entered||viewer.open||page.open||!$('links').hidden)return;
 if(e.key==='ArrowRight'||e.key==='ArrowLeft')go(Math.max(0,Math.min(5,chapter+(e.key==='ArrowRight'?1:-1))))
});
function compose(value){
 const index=Math.round(value);
 if(index!==chapter){
  chapter=index;
  chapters.forEach((el,i)=>{
   el.inert=i!==index;
   $('dots').children[i].setAttribute('aria-current',index===i);
   $('chapters').children[i].setAttribute('aria-current',index===i)
  });
  hold(false);interact.hidden=index<2||index>4||!renderCloud||reduced.matches;
  body.dataset.chapter=index;
  if(index===1&&work<0)choose(0);
  playback()
 }
 chapters.forEach((el,i)=>{
  const delta=i-value;
  el.hidden=Math.abs(delta)>.66;
  if(!el.hidden){
   el.style.setProperty('--opacity',1-ease((Math.abs(delta)-.31)/.32));
   el.style.setProperty('--shift',reduced.matches?'0px':delta*32+'vh')
  }
 });
 body.style.setProperty('--progress',Math.min(1,value));
 body.style.setProperty('--mark',1-ease((value-.12)/.78)+ease((value-4.3)/.7))
}
function scroll(){
 target=5*clamp(scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight));dirty=true
}
addEventListener('scroll',scroll,{passive:true});addEventListener('resize',scroll);
reduced.onchange=()=>{chapter=-1;scroll()};
function createProgram(gl,vertex,fragment){
  const p=gl.createProgram();
  for(const [type,src] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
   const shader=gl.createShader(type);
   gl.shaderSource(shader,'#version 300 es\nprecision highp float;\n'+src);
   gl.compileShader(shader);
   if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
   gl.attachShader(p,shader);gl.deleteShader(shader)
  }
  gl.linkProgram(p);
  if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
  gl.useProgram(p);
  return p
 }

// Low-cost moving background shared by all chapters.
function background(gl){
 const canvas=gl.canvas;
 const dust=createProgram(gl,`
 layout(location=0) in vec3 point;
 uniform float clock,zoom;
 uniform vec2 turn;
 out float alpha;
 void main(){
  float z=1.+point.z*3.;
  vec2 p=fract(point.xy+vec2(.01*sin(clock*.27+z),clock*.016)/z)*2.-1.;
  gl_Position=vec4((p+turn*.05/z)*zoom,0.,1.);
  gl_PointSize=8./z;
  alpha=(.25+.3*abs(sin(z*65.+clock)))*(1.-point.z*.75);
 }`,`
 in float alpha;
 out vec4 color;
 void main(){
  float r=length(gl_PointCoord-.5);
  color=vec4(.86,.88,.98,alpha*(1.-smoothstep(.05,.49,r)));
 }`);
 const cloud=gl.createVertexArray();gl.bindVertexArray(cloud);
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
 gl.bufferData(gl.ARRAY_BUFFER,Float32Array.from({length:3600},()=>Math.random()),gl.STATIC_DRAW);
 gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(0);
 gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
 const time=gl.getUniformLocation(dust,'clock'),turn=gl.getUniformLocation(dust,'turn'),zoom=gl.getUniformLocation(dust,'zoom');
 return (t,travel)=>{
  const ratio=Math.min(devicePixelRatio,1.8,Math.sqrt(1900000/(innerWidth*innerHeight)));
  const w=Math.round(innerWidth*ratio),h=Math.round(innerHeight*ratio);
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h)}
  gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  gl.useProgram(dust);gl.uniform1f(time,t);gl.uniform2f(turn,x,y);
  gl.uniform1f(zoom,1+.38*Math.sin(travel*Math.PI)**2);
  gl.disable(gl.DEPTH_TEST);gl.bindVertexArray(cloud);gl.drawArrays(gl.POINTS,0,1200)
 }
}
// The three branches and eight free nodes use the coordinates of the MindfulTech mark.
function makeBrain(gl,program){
 const branches=[
  [[141,136,0],[119,65,12],[165,22,-7],[114,18,2],[64,35,-5]],
  [[156,91,9],[192,55,-6],[218,96,3],[195,143,10],[168,196,-5]],
  [[84,95,3],[95,134,0],[46,133,-8],[33,58,7],[14,99,0]]
 ];
 const loose=[[113,113],[159,57],[187,101],[89,58],[60,70],[169,127],[19,129],[151,169]];
 const vertices=[],indices=[],tau=2*Math.PI;
 const xyz=([a,b,c=0])=>[(a-116)/46,(106-b)/46,c/32];
 function surface(rows,cols,sample){
  const base=vertices.length/6;
  for(let j=0;j<=rows;j++)for(let i=0;i<=cols;i++){
   sample(j/rows,tau*i/cols);
   if(i===cols||j===rows)continue;
   const a=base+j*(cols+1)+i,b=a+cols+1;
   indices.push(a,b,a+1,b,b+1,a+1)
  }
 }
 function node(center,r){
  surface(16,24,(f,t)=>{
   const a=f*Math.PI,n=[Math.sin(a)*Math.cos(t),Math.cos(a),Math.sin(a)*Math.sin(t)];
   vertices.push(...center.map((v,k)=>v+r*n[k]),...n)
  })
 }
 function pipe(a,b){
  const [dx,dy,dz]=b.map((v,k)=>v-a[k]);
  const ang=Math.atan2(dy,dx),s=Math.sin(ang),c=Math.cos(ang);
  const tilt=Math.atan2(dz,Math.hypot(dx,dy));
  surface(1,16,(f,t)=>{
   const u=Math.cos(t),v=Math.sin(t)*Math.sin(tilt);
   const n=[-s*u-c*v,c*u-s*v,Math.sin(t)*Math.cos(tilt)];
   vertices.push(...a.map((p,k)=>p+(b[k]-p)*f+.081*n[k]),...n)
  })
 }
 for(const branch of branches)branch.map(xyz).forEach((p,i,list)=>{
  node(p,.21);if(i)pipe(list[i-1],p)
 });
 loose.forEach(p=>node(xyz(p),.114));
 renderCloud=swarm(gl,createProgram,branches.map(path=>path.map(xyz)),loose.map(xyz));
 const shader=program(`
 layout(location=0) in vec3 position;
 layout(location=1) in vec3 normal;
 uniform vec2 lens;
 uniform float time;
 uniform vec4 pose;
 out vec3 N,V;
 void main(){
  float turn=pose.x;
  mat3 rot=mat3(cos(turn),0.,sin(turn),0.,1.,0.,-sin(turn),0.,cos(turn));
  vec3 p=rot*position;
  p.x+=pose.y;
  p.y+=.06*sin(time*1.25);
  p.z-=pose.z;
  N=rot*normal;V=-p;
  gl_Position=vec4(p.xy*lens+vec2(0.,pose.w)*(-p.z),-1.003*p.z-.16,-p.z);
 }`,`
 in vec3 N,V;
 uniform float time;
 uniform float opacity;
 out vec4 color;
 vec3 acesFilm(vec3 c){
  return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
 }
 void main(){
  float alpha=opacity;
  vec3 n=normalize(N),v=normalize(V),r=reflect(-v,n);
  float rim=pow(1.-clamp(dot(n,v),0.,1.),2.3);
  float shine=pow(max(dot(r,normalize(vec3(-.5,.72,.5))),0.),24.);
  vec3 c=vec3(.012,.125,.15)*(.3+smoothstep(-.8,1.,r.y));
  c+=vec3(.05,.46,.34)*pow(max(0.,dot(r,vec3(sin(time),cos(time),0.))),6.);
  c+=vec3(.18,.82,.76)*rim+vec3(1.6)*shine;
  c+=vec3(.18,.52,.55)*smoothstep(.76,.96,abs(r.y));
  color=vec4(pow(acesFilm(c),vec3(.4545)),alpha);
 }`);
 const vao=gl.createVertexArray();gl.bindVertexArray(vao);
 const buffer=gl.createBuffer(),elements=gl.createBuffer();
 gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.STATIC_DRAW);
 for(let i=0;i<2;i++){
  gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,3,gl.FLOAT,false,24,i*12)
 }
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,elements);
 gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(indices),gl.STATIC_DRAW);
 const lens=gl.getUniformLocation(shader,'lens'),time=gl.getUniformLocation(shader,'time');
 const pose=gl.getUniformLocation(shader,'pose'),opacity=gl.getUniformLocation(shader,'opacity');
 return (clock,u,arrival)=>{
  const close=ease((u-4.3)/.7),leave=ease((u-.08)/.69);
  const alpha=1-leave+close;
  if(alpha<=0)return;
  const w=gl.canvas.width,h=gl.canvas.height;
  const span=Math.min(w*.79,h*(innerHeight<=520?.42:.49));
  const focal=span*(3.93-.42*close);
  const distance=9.6-6.8*(1-arrival)-5.6*leave*(1-close);
  gl.useProgram(shader);gl.bindVertexArray(vao);
  gl.uniform2f(lens,focal/w,focal/h);
  gl.uniform1f(time,clock);gl.uniform1f(opacity,alpha);
  gl.uniform4f(pose,x*.21+.16*Math.sin(clock*.7)+.66*(1-arrival)+.48*(leave-close),
   .07*x,distance,.27+.055*close+.023*y);
  gl.enable(gl.DEPTH_TEST);gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_SHORT,0)
 }
}
const canvas=$('neural');
let ready=false,brain;
const nextFrame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
function report(value){
 $('percent').textContent=value+'%';
 $('percent').setAttribute('aria-valuenow',value)
}
async function waitForGPU(gl){
 // Wait for program linking and all warm-up draws, without blocking input.
 const sync=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);
 if(!sync)throw Error('GPU sync unavailable');
 gl.flush();
 try{
  while(true){
   await nextFrame();
   const state=gl.clientWaitSync(sync,0,0);
   if(state===gl.WAIT_FAILED||gl.isContextLost())throw Error('GPU sync failed');
   if(state!==gl.TIMEOUT_EXPIRED)break
  }
  if(gl.getError()!==gl.NO_ERROR)throw Error('GPU warm-up failed')
 }finally{gl.deleteSync(sync)}
}
async function load(){
 $('start').setAttribute('aria-busy','true');
 await nextFrame();await nextFrame();
 const gl=canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'high-performance'});
 if(gl){
  report(8);
  await document.querySelector('.mark img').decode();
  report(28);await nextFrame();
  draw=background(gl);
  report(74);
  await nextFrame();
  brain=makeBrain(gl,(vs,fs)=>createProgram(gl,vs,fs));
  report(88);
  draw(0,0);renderCloud(0,2,0,0,0,0);brain(0,0,1);
  await waitForGPU(gl);
  $('poster').hidden=true
 }else{
  $('notice').textContent='Tu navegador no admite WebGL2. Puedes continuar con la versión sin 3D.'
 }
 report(100);
 $('start').setAttribute('aria-busy','false');
 // Leave the completed number readable, without advancing the counter on a timer.
 await new Promise(resolve=>setTimeout(resolve,reduced.matches?0:320));
 $('loading').hidden=true;$('actions').hidden=false;ready=true
}
$('retry').onclick=()=>location.reload();
canvas.addEventListener('webglcontextlost',()=>{
 draw=null;brain=null;renderCloud=null;interact.hidden=true;$('poster').hidden=false;dirty=true
});
load().catch(error=>{
 console.error(error);
 $('loading').hidden=true;$('retry').hidden=false;
 $('start').setAttribute('aria-busy','false');
 $('notice').textContent='No se pudo completar la carga. Vuelve a intentarlo.'
});
let previous=0;
function frame(ms){
 requestAnimationFrame(frame);
 if(!entered||document.hidden||page.open||viewer.open||!$('links').hidden||(!dirty&&reduced.matches))return;
 const dt=Math.max(0,Math.min(.06,(ms-previous)/1000));previous=ms;dirty=false;
 const still=reduced.matches,age=Math.max(0,(ms-started)/1000);
 const zoom=still||!brain?1:ease(age/2.1);
 const last=timeline;
 timeline=still?Math.round(target):timeline+(target-timeline)*(1-Math.exp(-dt*10));
 if(Math.abs(target-timeline)<.0002)timeline=target;
 if(last!==timeline||chapter<0)compose(timeline);

 force+=(Number(pressed)-force)*(1-Math.exp(-dt*6));
 if(!still)phase+=dt*(6.2+force*7.5);

 const t=still?4:age;
 x=still?0:x+(px-x)*(1-Math.exp(-dt*4));
 y=still?0:y+(py-y)*(1-Math.exp(-dt*4));

 if(t<2.8||!body.hasAttribute('data-ready')){
  body.style.setProperty('--reveal',ease((t-1.02)/.92));
  if(t>=2.64)body.dataset.ready=''
 }
 draw?.(still?0:t,timeline);
 if(timeline>1.1&&timeline<4.9)renderCloud?.(still?0:t,timeline,x,y,force,phase);
 brain?.(still?0:t,timeline,zoom);
}
scroll();requestAnimationFrame(frame);
