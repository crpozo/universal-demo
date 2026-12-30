import {network,rig,light,clamp,ease} from './escena.js?v=d54def7a';
const $=id=>document.getElementById(id);
const chapters=['Dentro del cerebro','La empresa','El bosque','La conexión','El agente','El despertar'];
const names=['Facturas','WhatsApp','Inventario','Correo','CRM'];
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
const net=network(),view=rig(net),gallery=$('gallery');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const s={step:0,tool:-1,tools:[],tip:$('toolname'),connected:false,approved:false,reduced:reduced.matches};
const menu=$('index'),detail=$('detail');
const paused=()=>document.hidden||menu.open||detail.open||gallery.open;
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
const stops=[0,.18,.38,.55,.72,.89];
const borders=[.105,.299,.465,.636,.806];
let previous=0,dirty=true,low=false,slow=0,target=0,px=0,py=0;
let driver,started=-1,connectedAt=-10,approvedAt=-10,drag=null,auto=false;
const mouse=matchMedia('(hover:hover) and (pointer:fine)');
s.terminal=$('terminal');s.labels=[...$('labels').children];
Object.assign(s,{step:-1,p:0,time:0,mx:0,my:0,fill:0,stage:-1});
function readScroll(){
 target=clamp(scrollY/Math.max(1,document.documentElement.scrollHeight-innerHeight));dirty=true
}
readScroll();s.p=target;
function seek(i){
 menu.close();scrollTo({top:(document.documentElement.scrollHeight-innerHeight)*stops[i],behavior:'instant'});
 readScroll();s.p=target
}
chapters.forEach((name,i)=>button('chapters',name,()=>seek(i)));
$('menu').onclick=()=>menu.showModal();
$('examples').onclick=()=>gallery.showModal();
for(const d of [menu,detail,gallery]){
 d.onclose=()=>{dirty=true;previous=performance.now()};
 d.querySelector('[data-close]').onclick=()=>d.close()
}
function motion(v){
 s.reduced=v;document.body.classList.toggle('still',v);$('motion').setAttribute('aria-pressed',v);
 $('motion').textContent=v?'Activar movimiento':'Reducir movimiento';dirty=true
}
motion(s.reduced);reduced.onchange=e=>motion(e.matches);$('motion').onclick=()=>motion(!s.reduced);
function resetAgent(){
 s.approved=false;approvedAt=-10;started=s.time;s.stage=-1;dirty=true
}
$('restart').onclick=()=>{
 s.connected=false;connectedAt=-10;s.fill=0;auto=false;resetAgent();seek(0)
};
$('approve').onclick=()=>{
 if(s.approved){resetAgent();return}
 if(s.stage!==2)return;
 s.approved=true;approvedAt=s.time;dirty=true;fx(232,.45)
};
function agent(){
 const age=s.time-started;
 const k=s.approved?3:age<1.25?0:age<2.75?1:2;
 s.run=s.reduced?.55:clamp(k===0?age/1.25:(age-1.25)/1.5);
 if(k===s.stage)return;
 s.stage=k;
 [...$('steps').children].forEach((el,i)=>{
  el.classList.toggle('done',i<k);
  if(i===k)el.setAttribute('aria-current','step');else el.removeAttribute('aria-current')
 });
 s.labels.forEach((el,i)=>el.classList.toggle('lit',k===0?i===0:k===1?i>0:k===3));
 $('action').textContent=['Llega un correo del cliente.','Consulta CRM y Operaciones.','Borrador listo para revisión.','Entrega simulada en 4 s · Flujo completado'][k];
 $('approve').disabled=k<2;
 $('approve').textContent=k===3?'Repetir simulación ↻':'Aprobar entrega →';
 $('demo').hidden=k===3;
 if(k<3)fx(110+k*40,.32)
}
function showCircuit(){
 $('join').firstElementChild.textContent=s.connected?'La señal ya circula.':'Falta una conexión.';
 for(const id of ['terminal','connect','single'])$(id).hidden=s.connected;
 $('bridge').textContent=s.connected?'Circuito cerrado ↓':''
}
function complete(){
 if(s.connected)return;
 s.fill=1;s.connected=true;connectedAt=s.time;drag=null;auto=false;showCircuit();dirty=true;fx(195,.52)
}
function cancel(){drag=null;if(!s.connected){auto=false;s.fill=0;dirty=true}}
for(const el of [s.terminal,$('connect')]){
 el.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0||s.connected)return;
  el.setPointerCapture(e.pointerId);
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,tip:el===s.terminal,from:s.time,moved:false};
  auto=false;dirty=true
 };
 el.onpointermove=e=>{
  if(!drag||drag.id!==e.pointerId||!drag.tip)return;
  const dx=e.clientX-drag.x;
  if(Math.abs(dx)>6)drag.moved=true;
  if(!drag.moved)return;
  s.fill=clamp(dx/Math.max(1,s.ends[1][0]-s.ends[0][0]));
  dirty=true;
  if(s.fill>.87)complete()
 };
 el.onpointerup=e=>{
  if(drag?.id!==e.pointerId)return;
  const tap=!drag.moved&&s.time-drag.from<.25;
  cancel();auto=tap
 };
 el.onlostpointercapture=el.onpointercancel=e=>{if(drag?.id===e.pointerId)cancel()};
 el.onclick=e=>{if(e.detail===0)auto=dirty=true}
}
$('single').onclick=()=>{auto=dirty=true};
function circuit(dt){
 if(!s.connected){
  if(auto)s.fill=s.reduced?1:clamp(s.fill+dt*2.3);
  else if(drag&&!drag.moved)s.fill=clamp((s.time-drag.from)/1.08);
  if(s.fill>=1)complete()
 }
 if(s.lastFill!==s.fill){s.lastFill=s.fill;$('connect').style.setProperty('--fill',Math.round(s.fill*100)+'%')}
}
function enter(i){
 cancel();s.step=i;s.tool=-1;s.tip.textContent='';
 document.body.dataset.step=i;
 sections.forEach((el,k)=>{el.hidden=k!==i;el.inert=k!==i});
 [...$('chapters').children].forEach((b,k)=>b.setAttribute('aria-current',k===i));
 if(i===3)showCircuit();
 if(i===4&&!s.approved)resetAgent();
 if(i===3||i===5)fx(135,.44)
}
function fallback(){
 $('volume').hidden=true;
 driver=light($('space'),net,view);dirty=true
}
if(window.WebGL2RenderingContext&&!new URLSearchParams(location.search).has('ligero')){
 import('./volumen.js?v=d54def7a').then(({volume})=>{
  driver=volume($('volume'),net,view,fallback);dirty=true
 }).catch(fallback)
}else fallback();
addEventListener('pointermove',e=>{
 if(mouse.matches&&e.pointerType==='mouse'&&!paused()){px=e.clientX*2/innerWidth-1;py=1-e.clientY*2/innerHeight}
},{passive:true});
addEventListener('resize',()=>{view.resize();driver?.resize(low);readScroll()});
addEventListener('scroll',readScroll,{passive:true});
document.addEventListener('visibilitychange',()=>{cancel();previous=performance.now();dirty=true});
const windowAt=(a,b,c,d)=>ease((s.p-a)/(b-a))*(1-ease((s.p-c)/(d-c)));
function frame(ms){
 requestAnimationFrame(frame);
 const dt=Math.max(0,Math.min(.25,(ms-previous)/1000));previous=ms;
 if(paused()){if(drag)cancel();return}
 if(s.reduced&&!dirty&&!drag&&!auto&&!(s.step===4&&s.stage<2))return;
 if(dt>.023)slow++;else slow=Math.max(0,slow-.5);
 if(slow>12&&!low){low=true;driver?.resize(true)}
 dirty=false;s.time+=dt;
 const smooth=1-Math.exp(-dt*10);
 s.p+= (target-s.p)*smooth;
 if(Math.abs(target-s.p)<.00008)s.p=target;
 const i=borders.filter(v=>(s.reduced?target:s.p)>=v).length;
 if(s.reduced)s.p=i===5&&target>.935?1:stops[i];
 if(i!==s.step)enter(i);
 const pointer=!s.reduced&&mouse.matches&&innerWidth>740;
 s.mx=pointer?s.mx+(px-s.mx)*smooth*.6:0;s.my=pointer?s.my+(py-s.my)*smooth*.6:0;
 if(i===3)circuit(dt);
 if(i===4)agent();
 const fade=s.reduced?1:ease(Math.min(s.p-(borders[i-1]??-1),(borders[i]??2)-s.p)/.023);
 sections[i].style.opacity=fade;
 if(i===5){
  const end=ease((s.p-.915)/.05);
  $('learn').style.opacity=Math.max(0,1-end*2);
  $('end').hidden=end<=.5;$('end').style.opacity=Math.max(0,end*2-1)
 }
 s.inside=windowAt(.27,.38,.41,.48);
 s.join=windowAt(.415,.47,.606,.635);
 s.agent=windowAt(.635,.66,.78,.84);
 s.power=Math.max(s.connected?ease((s.p-.466)/.03)*(s.reduced?1:ease((s.time-connectedAt)/.95)):0,ease((s.p-.636)/.045));
 s.phase=s.reduced?.58:(s.time*.42)%1;
 s.shock=s.reduced?-10:(s.time-connectedAt)*6;
 s.delivery=s.reduced?-10:(s.time-approvedAt)*5;
 if(s.shock>10)s.shock=-10;
 if(s.delivery>10)s.delivery=-10;
 view.update(s);view.layout(s);
 driver?.render(s)
}
document.fonts.ready.then(()=>{dirty=true});
requestAnimationFrame(frame);
