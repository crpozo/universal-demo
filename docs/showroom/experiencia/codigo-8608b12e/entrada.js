const $=id=>document.getElementById(id);
const body=document.body,main=document.querySelector('main');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const clamp=x=>Math.min(1,Math.max(0,x));
const ease=x=>clamp(x)**2*(3-2*clamp(x));
let entered=false,started=0,dirty=true,x=0,y=0,px=0,py=0;
import {crearSonido} from './sonido.js';
import {crearEscena} from './escena.js';
const sonido=crearSonido();
function play(on){$('sound').setAttribute('aria-pressed',on);sonido.enciende(on)}
function start(withSound){
 if(entered||!ready)return;
 sonido.abre();
 entered=true;started=performance.now();dirty=true;
 $('sound').setAttribute('aria-pressed',withSound);sonido.entra(withSound);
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
$('sound').onclick=()=>{sonido.abre();play(!sonido.activo)};
function menu(open){
 $('links').hidden=!open;main.inert=open;$('menu').setAttribute('aria-expanded',open)
}
$('menu').onclick=()=>menu($('links').hidden);
document.addEventListener('click',e=>{if(!e.target.closest('#menu,#links'))menu(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!page.open){menu(false);$('menu').focus()}});
document.addEventListener('visibilitychange',()=>{
 sonido.pausa(document.hidden);
 dirty=true
});
// El puntero mueve la mirada del robot, el agua y el humo, y el sonido del roce.
const cursor=$('cursor');let toque=null,sobreRobot=false;
function puntero(e){
 const cx=e.clientX/innerWidth,cy=1-e.clientY/innerHeight,ahora=performance.now();
 if(e.pointerType==='mouse'){px=cx*2-1;py=1-cy*2;cursor.style.transform='translate3d('+e.clientX+'px,'+e.clientY+'px,0)'}
 if(entered&&escena&&!page.open&&$('links').hidden){
  if(toque&&ahora-toque.t<140){
   const dt=Math.max(.004,(ahora-toque.t)/1000),d=Math.hypot((cx-toque.x)*innerWidth,(cy-toque.y)*innerHeight);
   if(d>.5){escena.agita(toque.x,toque.y,cx,cy,dt);sonido.roza(d/dt/2600)}
  }
  toque={x:cx,y:cy,t:ahora};
  const libre=!e.target.closest('a,button,header,dialog');
  sobreRobot=libre&&(chapter===0||chapter===5)&&escena.toca(cx,cy);
  body.classList.toggle('sobre-robot',sobreRobot);
  cursor.classList.toggle('ver',e.pointerType==='mouse'&&libre&&(sobreRobot||(chapter>=2&&chapter<=4&&!pressed)));
  const rotulo=sobreRobot?'Clic':'Mantén pulsado';if(cursor.firstChild.textContent!==rotulo)cursor.firstChild.textContent=rotulo
 }
}
addEventListener('pointermove',e=>{if(!reduced.matches)puntero(e)},{passive:true});
document.documentElement.addEventListener('pointerleave',()=>{cursor.classList.remove('ver');toque=null});
let bajada=null;
addEventListener('pointerdown',e=>{bajada=[e.clientX,e.clientY,scrollY];toque=null});
addEventListener('click',e=>{
 if(!entered||!escena||page.open||!$('links').hidden||e.target.closest('a,button,header,dialog')||!bajada)return;
 if(Math.hypot(e.clientX-bajada[0],e.clientY-bajada[1])>9||Math.abs(scrollY-bajada[2])>9)return;
 if((chapter===0||chapter===5)&&escena.toca(e.clientX/innerWidth,1-e.clientY/innerHeight))gag()
});
function gag(){dirty=true;if(escena?.hazGag())$('estado').textContent='El robot reacciona'}
const titles=['MindfulTech','Proyectos seleccionados','La próxima pregunta','Tecnología y personas','En movimiento','Qué conectamos'];
const chapters=[...main.querySelectorAll('section')];
let timeline=0,chapter=-1,force=0,pressed=false;
const page=$('page');
function go(i){
 menu(false);
 const top=innerHeight*lugar(i);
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
const rotulos={0:'Toca al robot',5:'Toca al robot'};
function rotula(){interact.textContent=rotulos[chapter]||(pressed?'Soltar para volver':'Mantén pulsado para interactuar')}
function hold(v){
 if(v&&rotulos[chapter])return;
 if(v!==pressed){sonido.sumerge(v);sonido.suena(v?'pulsa':'suelta');body.classList.toggle('pulsando',v)}
 pressed=v;dirty=true;interact.setAttribute('aria-pressed',v);rotula()
}
interact.onpointerdown=e=>{interact.setPointerCapture(e.pointerId);hold(true)};
interact.onpointerup=interact.onlostpointercapture=interact.onpointercancel=()=>hold(false);
interact.onclick=e=>{if(rotulos[chapter])gag();else if(e.detail===0)hold(!pressed)};
interact.onblur=()=>hold(false);
window.addEventListener('blur',()=>hold(false));
let espera=0;
window.addEventListener('pointerdown',e=>{
 if(chapter>=2&&chapter<=4&&!page.open&&$('links').hidden&&!e.target.closest('a,button,header,dialog')){
  // En táctil se espera un poco: deslizar no cuenta como mantener pulsado.
  clearTimeout(espera);if(e.pointerType==='mouse')hold(true);else espera=setTimeout(()=>hold(true),220)
 }
});
for(const type of ['pointerup','pointercancel'])window.addEventListener(type,()=>{clearTimeout(espera);if(pressed)hold(false)});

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
  hold(false);rotula();interact.hidden=index===1||!escena||reduced.matches;cursor.classList.remove('ver');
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
 body.style.setProperty('--mark',1-ease((value-.12)/.78)+ease((value-1.3)/.7))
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
 if(entered)body.style.height=(lugar(5)+1)*h+'px';
 titulo();
 scroll()
}
// Alto de pantalla que ocupa cada tramo entre capítulos. La galería añade su propio recorrido al llegar a 1.
const tramos=[1.56,1.7,2.2,2.1,2.4];
function lugar(i){let s=i>1?trackLength:0;for(let k=0;k<i;k++)s+=tramos[k];return s}
function capitulo(p){
 if(p<=tramos[0])return p/tramos[0];
 p-=tramos[0]+trackLength;if(p<=0)return 1;
 for(let k=1;k<5;k++){if(p<=tramos[k])return k+p/tramos[k];p-=tramos[k]}
 return 5
}
function gallery(){
 const scrollY=(track-tramos[0])*innerHeight;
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
 trackTarget=lugar(5)*clamp(scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight));
 dirty=true
}
addEventListener('resize',layout);
addEventListener('scroll',scroll,{passive:true});
reduced.onchange=()=>{chapter=-1;scroll()};
const canvas=$('neural');
let ready=false,escena=null;
const nextFrame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
let mostrado=0;
function report(value){
 value=Math.max(mostrado,Math.round(value*100));if(value===mostrado)return;mostrado=value;
 $('percent').textContent=value+'%';
 $('percent').setAttribute('aria-valuenow',value)
}
// El título del golpe se dibuja dentro de la escena para que las rocas pasen por delante.
function titulo(){if(escena&&entered){const s=$('fusion'),h=s.hidden;s.hidden=false;escena.escribe(s.querySelector('h2'));s.hidden=h}}
function sinEscena(){escena=null;body.classList.remove('con-escena');interact.hidden=true;$('poster').hidden=false;dirty=true}
async function load(){
 $('start').setAttribute('aria-busy','true');
 await nextFrame();await nextFrame();
 const audio=sonido.prepara().catch(error=>console.warn(error));
 if(document.createElement('canvas').getContext('webgl2')&&!new URLSearchParams(location.search).has('ligero')){
  try{
   escena=await crearEscena(canvas,{avisa:v=>report(v*.92),suena:(n,o)=>sonido.suena(n,o)});
   await nextFrame();await escena.calienta();report(.97);
   body.classList.add('con-escena');$('poster').hidden=true
  }catch(error){console.error(error);sinEscena();$('notice').textContent='No se pudo iniciar el 3D. Puedes continuar con la versión sin 3D.'}
 }else if(!new URLSearchParams(location.search).has('ligero'))$('notice').textContent='Tu navegador no admite WebGL2. Puedes continuar con la versión sin 3D.';
 await Promise.race([audio,new Promise(resolve=>setTimeout(resolve,6000))]);
 await document.fonts?.ready;
 report(1);
 $('start').setAttribute('aria-busy','false');
 // Leave the completed number readable, without advancing the counter on a timer.
 await new Promise(resolve=>setTimeout(resolve,reduced.matches?0:320));
 $('loading').hidden=true;$('actions').hidden=false;ready=true
}
$('retry').onclick=()=>location.reload();
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();sinEscena()});
load().catch(error=>{
 console.error(error);
 $('loading').hidden=true;$('retry').hidden=false;
 $('start').setAttribute('aria-busy','false');
 $('notice').textContent='No se pudo completar la carga. Vuelve a intentarlo.'
});
addEventListener('resize',()=>{escena?.mide(innerWidth,innerHeight,devicePixelRatio||1);dirty=true});
document.fonts?.ready.then(titulo);
let previous=0;
function frame(ms){
 requestAnimationFrame(frame);
 if(!entered||document.hidden||page.open||!$('links').hidden||(!dirty&&reduced.matches)){previous=ms;return}
 const paso=ms-previous,dt=Math.max(.001,Math.min(.06,paso/1000));previous=ms;dirty=false;
 const still=reduced.matches,age=Math.max(0,(ms-started)/1000);
 const last=track;
 track=still?trackTarget:track+(trackTarget-track)*(1-Math.exp(-dt*7));
 if(Math.abs(trackTarget-track)<.0002)track=trackTarget;
 const u=capitulo(track);
 timeline=still?Math.round(u):u;
 if(last!==track||chapter<0){compose(timeline);if(Math.abs(timeline-1)<.7)gallery()}
 force+=(Number(pressed)-force)*(1-Math.exp(-dt*6));
 const t=still?4:age;
 x=still?0:x+(px-x)*(1-Math.exp(-dt*4));
 y=still?0:y+(py-y)*(1-Math.exp(-dt*4));
 if(t<4||!body.hasAttribute('data-ready')){
  body.style.setProperty('--reveal',ease((t-1.5)/1.1));
  if(t>=3)body.dataset.ready=''
 }
 escena?.dibuja({t,dt,u:timeline,x,y,fuerza:force,quieto:still,llega:still?1:clamp(age/2.4)});
 if(escena&&!still&&paso<250)escena.ritmo(paso);
 // Cada escena tiene su capa: el pulso para la carrera y el golpe, los arpegios para el planeta despierto.
 sonido.mezcla({ambiente:.95-.25*ease((timeline-1.6)/.4),carrera:.85*ease((timeline-1.35)/.5)*(1-ease((timeline-3.45)/.4)),despertar:.9*ease((timeline-3.35)/.45)})
}
if(new URLSearchParams(location.search).has('prueba'))window.__exp={get escena(){return escena},sonido,estado:()=>({timeline,chapter,track,trackTarget,ready}),capitulo:i=>lugar(i)};
layout();requestAnimationFrame(frame);
