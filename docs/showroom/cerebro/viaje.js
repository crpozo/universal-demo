import {makeScene,clamp,ease} from './escena.js?v=dd5996e7';
const $=id=>document.getElementById(id);
const chapters=['Dentro del cerebro','La empresa','El iris','El bosque','La conexión','El agente','Ejemplo de ventas','El despertar','Tu punto'];
const names=['Facturas','WhatsApp','Inventario','Correo','Excel','CRM','Documentos','Cámaras'];
// Se completarán solo con proyectos autorizados para publicación.
const projects=['Recibe','Lee','Trabaja','Entrega'].map((name,i)=>({
 name,description:[
 'Un correo, una foto o un mensaje pueden iniciar una tarea.',
 'El agente encuentra el número de factura y lo contrasta con la hoja de ventas.',
 'Al detectar una copia, el agente calcula el total sin contar dos veces la misma venta.',
 'Revisas el borrador y decides si está listo para enviarse.'
 ][i],url:''
}));
const sections=[...document.querySelectorAll('section')];
const scene=makeScene($('space'));
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const s={step:0,x:innerWidth*.5,y:innerHeight*.5,tool:-1,tools:[],tip:$('toolname'),connected:false,approved:false,reduced:reduced.matches,depth:false};
const menu=$('index'),detail=$('detail');
const paused=()=>document.hidden||menu.open||detail.open;
s.place=(el,x,y)=>{
 const key=Math.round(x)+' '+Math.round(y);
 if(el._last!==key){el.style.left=x+'px';el.style.top=y+'px';el._last=key}
};
function button(parent,label,call){
 const b=document.createElement('button');b.textContent=label;b.onclick=call;$(parent).append(b);return b
}
// Short procedural effects. Audio starts only if requested.
let audio=null,audible=false;
function fx(hz=82,time=.32,level=.09){
 if(!audible||paused())return;
 const o=audio.createOscillator(),g=audio.createGain(),t=audio.currentTime;
 o.frequency.setValueAtTime(hz,t);o.frequency.exponentialRampToValueAtTime(hz*.38,t+time);
 g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(level,t+.018);g.gain.exponentialRampToValueAtTime(.0001,t+time);
 o.connect(g).connect(audio.destination);o.start();o.stop(t+time)
}
$('sound').onclick=()=>{
 if(!window.AudioContext){$('sound').hidden=true;return}
 audio??=new AudioContext();audible=!audible;
 $('sound').setAttribute('aria-pressed',audible);
 if(audible){audio.resume();fx()}else audio.suspend()
};
function focusTool(i){
 if(s.tool===i)return;
 s.tool=i;s.tip.textContent=names[i]||'';dirty=true;
 if(i>=0)fx(380+i*39,.18,.035)
}
names.forEach((n,i)=>{
 const b=button('tools','',()=>focusTool(i));b.setAttribute('aria-label',n);
 b.onpointerenter=b.onfocus=()=>focusTool(i);
 b.onpointerleave=e=>{if(e.pointerType==='mouse')focusTool(-1)};
 b.onblur=()=>focusTool(-1);s.tools.push(b)
});
projects.forEach((item,i)=>{
 const label=(item.url?'Proyecto':'Paso')+' 0'+(i+1);
 const b=button('panes','',()=>{
  $('idcase').textContent=label;$('casename').textContent=item.name;$('description').textContent=item.description;
  $('caseurl').hidden=!item.url;if(item.url)$('caseurl').href=item.url;
  detail.showModal();fx()
 });
 b.className='case';
 const title=document.createElement('b'),id=document.createElement('small'),tile=document.createElement('span');
 id.textContent=label;title.textContent=item.name;tile.className='object';tile.setAttribute('aria-hidden','true');
 const icons=[
  'M3 9 12 3l9 6v12H3Z M3 9l9 7 9-7 M3 21l7-6m11 6-7-6',
  'M16 16l6 6 M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0',
  'M12 2v4m0 12v4M2 12h4m12 0h4M5 5l3 3m8 8 3 3M5 19l3-3m8-8 3-3 M18 12a6 6 0 1 1-12 0 6 6 0 0 1 12 0',
  'M2 10 22 2l-7 20-4-8Z M11 14 22 2'
 ];
 tile.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"><path d="'+icons[i]+'"/></svg>';
 b.append(id,tile,title)
});
const stops=[0,1.15,2.23,3.47,4.92,6.35,9.98,11.56,13];
const boundaries=[.62,1.76,2.74,4.24,5.66,9.32,10.85,12.27];
let engine,gate=-1,dirty=true,slow=0,low=false,time=0,previous=0,lastPaint=0;
let px=innerWidth*.5,py=innerHeight*.5;
const targets=[0,1.15,2.23,3.5,4.85,6.2,10,11.65,13];
function seek(i){
 menu.close();scrollTo({top:(document.documentElement.scrollHeight-innerHeight)*targets[i]/13,behavior:'instant'});
 dirty=true
}
chapters.forEach((name,i)=>button('chapters',name,()=>seek(i)));
$('menu').onclick=()=>menu.showModal();
for(const d of [menu,detail]){
 d.onclose=()=>{dirty=true;previous=performance.now()};
 d.querySelector('[data-close]').onclick=()=>d.close()
}
function motion(v){
 s.reduced=v;document.body.classList.toggle('still',v);$('motion').setAttribute('aria-pressed',v);
 $('motion').textContent=v?'Activar movimiento':'Reducir movimiento';dirty=true
}
motion(s.reduced);reduced.onchange=e=>motion(e.matches);$('motion').onclick=()=>motion(!s.reduced);
$('restart').onclick=()=>{s.approved=false;seek(0)};
$('approve').onclick=()=>{s.approved=true;dirty=true;fx(232,.45)};
function updateGate(k){
 if(k===gate)return;
 gate=k;
 $('gate').querySelector('h2').textContent=['Recibe','Lee','Trabaja','Entrega','Entregado'][k];
 $('action').textContent=['Llega un correo del cliente.','El agente identifica la factura.','Prepara la respuesta con el importe correcto.','Tú das el visto bueno.','Entrega simulada. Tú mantienes el control.'][k];
 $('approve').hidden=$('demo').hidden=k!==3;
 if(k!==3)fx(110,.32);
 if(!s.reduced)$('gate').animate([{opacity:0,transform:'translateY(-50%) scale(.84)'},{opacity:1,transform:'translateY(-50%) scale(1)'}],{duration:550,easing:'ease-out'})
}
function enter(i){
 s.step=i;s.tool=-1;s.tip.textContent='';
 document.body.dataset.step=i;
 document.body.classList.toggle('night',i>=3&&i<=7);
 sections.forEach((el,k)=>{el.hidden=k!==i;el.inert=k!==i});
 [...$('chapters').children].forEach((b,k)=>b.setAttribute('aria-current',k===i));
 if(i===4||i===7)fx(135,.44)
}
function fallback(){
 document.body.classList.remove('depth');engine=null;s.depth=false;$('volume').hidden=true;dirty=true
}
if(window.WebGL2RenderingContext&&!new URLSearchParams(location.search).has('ligero')){
 import('./volumen.js?v=dd5996e7').then(({volume})=>{
  engine=volume($('volume'),fallback);s.depth=true;document.body.classList.add('depth');dirty=true
 }).catch(fallback)
}
addEventListener('pointermove',e=>{if(!paused()&&!s.reduced){px=e.clientX;py=e.clientY}},{passive:true});
addEventListener('resize',()=>{scene.resize();engine?.resize(low);dirty=true});
addEventListener('scroll',()=>dirty=true,{passive:true});
document.addEventListener('visibilitychange',()=>{previous=performance.now();dirty=true});
function frame(ms){
 requestAnimationFrame(frame);
 if(paused()){previous=ms;return}
 if(ms-lastPaint<(low?48:32))return;
 if(s.reduced&&!dirty)return;
 const dt=ms-previous;previous=ms;
 if(dt>72&&dt<400)slow++;else slow=Math.max(0,slow-.5);
 if(slow>8&&!low){low=true;scene.reduce();engine?.resize(true)}
 lastPaint=ms;dirty=false;
 if(!s.reduced)time+=Math.min(60,dt)/1000;
 const u=13*clamp(scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight));
 const i=boundaries.filter(v=>u>=v).length;
 if(i!==s.step)enter(i);
 const k=i===5?Math.min(3,Math.max(0,Math.floor((u-5.66)/.82))):0;
 if(i===5)updateGate(k===3&&s.approved?4:k);
 s.u=s.reduced?(i===5?6.1+k*.82:stops[i]):u;
 s.fly=ease((s.u-2.2)/.54);
 s.connected=s.u>=4.98;
 s.since=Math.max(0,s.u-4.98)*3.3;
 s.delivery=s.approved?Math.max(0,s.u-8.24)*1.5:0;
 s.x+=(px-s.x)*.14;s.y+=(py-s.y)*.14;
 const left=boundaries[i-1]??-1,right=boundaries[i]??14;
 const fade=s.reduced?1:ease(Math.min(u-left,right-u)/.22);
 s.fade=fade;sections[i].style.opacity=fade;
 const drift=s.reduced?0:Math.min(.58,Math.max(-.58,u-stops[i]));
 const copy=sections[i].querySelector('.copy,h2:not(#dive)');
 if(copy&&![4,5,6].includes(i))copy.style.translate='0 '+(-drift*21)+'vh';
 if(i===4){
  const text=s.u>=5.29?'La señal ya circula.':'Falta una conexión.';
  if($('join').firstElementChild.textContent!==text)$('join').firstElementChild.textContent=text;
  $('bridge').hidden=s.u>=5.29
 }
 const age=i===5?(s.u-5.66)*1.72:i===7?(s.u-10.85)*3:time;
 scene.paint(s,time,age,boundaries);
 if(engine)try{engine.render(s,time)}catch(e){fallback()}
}
document.fonts.ready.then(()=>{dirty=true});
s.step=-1;requestAnimationFrame(frame);
