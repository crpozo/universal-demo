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
 music.volume=.91;
 music.play().catch(e=>{if(e.name!=='AbortError')play(false)})
}
function start(withSound){
 if(entered||!ready)return;
 unlock();
 entered=true;started=performance.now();dirty=true;
 play(withSound);
 $('start').inert=true;
 main.hidden=false;route();
 body.classList.remove('waiting');layout();
 window.scrollTo({top:0,behavior:'instant'});
 $('sound').focus({preventScroll:true});
 $('sound').blur();
 setTimeout(()=>$('start').remove(),700)
}
$('enter').onclick=()=>start(true);
$('silent').onclick=()=>start(false);
$('sound').onclick=()=>{unlock();play(!enabled)};
function menu(open){
 $('links').hidden=!open;main.inert=open;$('menu').setAttribute('aria-expanded',open)
}
$('menu').onclick=()=>menu($('links').hidden);
document.addEventListener('click',e=>{if(!e.target.closest('#menu,#links'))menu(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!page.open){menu(false);$('menu').focus()}});
document.addEventListener('visibilitychange',()=>{
 if(document.hidden)music.pause();else if(enabled)play(true);
 dirty=true
});
addEventListener('pointermove',e=>{
 if(e.pointerType==='mouse'&&!reduced.matches){px=e.clientX/innerWidth*2-1;py=e.clientY/innerHeight*2-1}
},{passive:true});
import {makeRobot} from './robot.js?v=bot2';
import {swarm} from './particulas.js?v=bot1';
const titles=['MindfulTech','Proyectos seleccionados','La próxima pregunta','Tecnología y personas','En movimiento','Qué conectamos'];
const chapters=[...main.querySelectorAll('section')];
let timeline=0,chapter=-1,renderCloud,force=0,pressed=false,phase=0;
const page=$('page');
function go(i){
 menu(false);
 const top=innerHeight*(chapterUnit*i+(i>1?trackLength:0));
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
function route(){
 const name=location.hash.slice(1);
 if(['nosotros','contacto'].includes(name)){
  menu(false);
  $('nosotros').hidden=name!=='nosotros';$('contacto').hidden=name!=='contacto';
  if(!page.open)page.showModal();
  page.scrollTop=0
 }else if(page.open)page.close();

}
page.querySelector('.close').onclick=()=>page.close();
page.onclick=e=>{if(e.target===page)page.close()};
page.onclose=()=>{
 if(location.hash)history.replaceState(null,'',location.pathname+location.search);

};
$('copy').onclick=async()=>{
 try{await navigator.clipboard.writeText('info@mindfultech.ec');$('copy').textContent='Copiado'}
 catch{const r=document.createRange();r.selectNodeContents(document.querySelector('.address a'));getSelection().removeAllRanges();getSelection().addRange(r);$('copy').textContent='Correo seleccionado'}
 setTimeout(()=>$('copy').textContent='Copiar correo',2000)
};
addEventListener('hashchange',route);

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
 if(!entered||page.open||!$('links').hidden)return;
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
// One continuous vertical track. Reserve scroll space for every frame.
const frames=[...$('works').querySelectorAll('figure')];
let track=0,trackTarget=0,trackLength=0,step=0,first=0,frameHeight=0;
const narrow=matchMedia('(max-width:760px),(max-aspect-ratio:4/5)');
function layout(){
 const h=innerHeight,w=innerWidth;
 const single=narrow.matches;
 const width=single?Math.min(.81*w,.68*h):Math.min(.341*w,.85*h);
 frameHeight=width*9/16;
 first=single?.32*h:.238*h;
 step=single?frameHeight+Math.max(78,h*.12):Math.max(frameHeight*.94,h*.36);
 trackLength=(first+step*(frames.length-1)+frameHeight-h*.72)/h;
 body.style.setProperty('--frame',width+'px');
 if(entered)body.style.height=(8.8+trackLength)*h+'px';
 scroll()
}
const chapterUnit=1.56;
function gallery(){
 const scrollY=(track-chapterUnit)*innerHeight;
 $('worksTitle').style.transform='translateY('+(-scrollY*.94)+'px)';
 frames.forEach((el,i)=>{
  const y=first+step*i-scrollY;
  const depth=(y+frameHeight*.5)/innerHeight-.48;
  const twist=reduced.matches?0:Math.min(1.35,Math.max(-1.35,depth*2));
  const sign=i%2?1:-1;
  el.style.transform='translate3d(0,'+y+'px,0) perspective(1250px) rotateY('+sign*twist*16+'deg) rotateX('+(-twist*6)+'deg) rotateZ('+(-sign*twist*2.6)+'deg)';
  el.style.opacity=reduced.matches?1:ease((innerHeight-y)/(.26*innerHeight))*ease((y+frameHeight+60)/(.32*innerHeight));
 })
}
function scroll(){
 trackTarget=(5*chapterUnit+trackLength)*clamp(scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight));
 dirty=true
}
addEventListener('resize',layout);
addEventListener('scroll',scroll,{passive:true});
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
const canvas=$('neural');
let ready=false,robot;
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
  renderCloud=swarm(gl,createProgram);
  robot=makeRobot(gl,createProgram);
  report(88);
  draw(0,0);renderCloud(0,2,0,0,0,0);robot(0,0,1,0,0,0,true);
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
 draw=null;robot=null;renderCloud=null;interact.hidden=true;$('poster').hidden=false;dirty=true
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
 if(!entered||document.hidden||page.open||!$('links').hidden||(!dirty&&reduced.matches))return;
 const dt=Math.max(0,Math.min(.06,(ms-previous)/1000));previous=ms;dirty=false;
 const still=reduced.matches,age=Math.max(0,(ms-started)/1000);
 const zoom=still||!robot?1:ease(age/1.85);
 const last=track;
 track=still?trackTarget:track+(trackTarget-track)*(1-Math.exp(-dt*10));
 if(Math.abs(trackTarget-track)<.0002)track=trackTarget;
 const u=track<chapterUnit?track/chapterUnit:Math.max(1,(track-trackLength)/chapterUnit);
 timeline=still?Math.round(u):u;
 if(last!==track||chapter<0){compose(timeline);if(Math.abs(timeline-1)<.7)gallery()}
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
 if(timeline>2.2&&timeline<4.9)renderCloud?.(still?0:t,timeline,x,y,force,phase);
 robot?.(still?0:t,timeline,zoom,x,y,force,still);
}
layout();requestAnimationFrame(frame);
