const $=id=>document.getElementById(id);
const body=document.body,music=$('music'),main=document.querySelector('main');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const clamp=x=>Math.min(1,Math.max(0,x));
const ease=x=>clamp(x)**2*(3-2*clamp(x));
let entered=false,started=0,draw,dirty=true,progress=0,x=0,y=0,px=0,py=0;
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
import {swarm} from './particulas.js?v=2';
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
 body.style.setProperty('--portrait',1-ease((value-.12)/.78)+ease((value-4.3)/.7)*.55)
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

// Frontal head surface. The two photographs share a vertex lattice with
// landmarks for the brows, eye line, muzzle, lower jaw and neck.
function portrait(gl,photos){
 const canvas=gl.canvas;
 const program=(vs,fs)=>createProgram(gl,vs,fs);
 const head=program(`
 layout(location=0) in vec3 point;
 layout(location=1) in vec4 coords;
 uniform vec2 screen,turn;
 uniform float pose,zoom,clock;
 out vec4 tex;
 out float height;
 void main(){
  tex=coords;
  float ax=abs(point.x);
  float ear=smoothstep(178.,270.,ax)*(1.-smoothstep(80.,243.,point.y));
  float jaw=smoothstep(398.,520.,point.y)*(1.-smoothstep(520.,720.,point.y));
  float neck=smoothstep(510.,730.,point.y);
  float nod=(1.-pose)*.14+turn.y*.052+.009*sin(clock*1.5);
  float yaw=turn.x*.09+.014*sin(clock*.84);
  float blink=pow(max(0.,cos(clock*1.17+2.)),440.)*pose;
  vec3 v=point;
  v.y=mix(coords.y*820.,point.y,pose);
  v.x+=ear*sin(clock*2.4+sign(v.x))*3.;
  v.y+=ear*4.*sin(clock*2.1+sign(v.x));
  v.y+=jaw*2.6*sin(clock*1.52);
  v.y-=(v.y-192.)*blink*.93*exp(-((ax-126.)/50.)*((ax-126.)/50.)-((point.y-192.)/37.)*((point.y-192.)/37.));
  v.y-=358.;
  v.xz=mat2(cos(yaw),-sin(yaw),sin(yaw),cos(yaw))*v.xz;
  v.yz=mat2(cos(nod),-sin(nod),sin(nod),cos(nod))*v.yz;
  v.y+=358.+3.*sin(clock*1.54);
  v.x+=turn.x*7.;
  float scale=min(screen.y/948.,screen.x/713.)*zoom;
  float center=mix(.495,.43,1.-smoothstep(.54,1.,screen.x/screen.y));
  float perspective=1.+(v.z-point.z)/1650.;
  vec2 pos=vec2(v.x,(v.y-344.))*scale*perspective;
  gl_Position=vec4(pos.x*2./screen.x,1.-2.*(center+pos.y/screen.y),-v.z/650.,1.);
  height=point.y;
 }`,`
 in vec4 tex;
 in float height;
 uniform sampler2D darkFace,litFace;
 uniform float visibility;
 uniform float pose;
 out vec4 color;
 void main(){
  vec3 a=texture(darkFace,tex.xy).rgb;
  vec3 b=texture(litFace,tex.zw).rgb;
  float neck=smoothstep(510.,554.,height);
  a*=1.+pose*neck*.63;
  float sweep=.31+height*.00058;
  float blend=smoothstep(sweep-.09,sweep+.09,pose);
  vec3 rgb=mix(a,b,blend*(1.-neck));
  float x=abs(tex.z*880.-455.);
  float edge=1.-smoothstep(344.,412.,x);
  float mask=smoothstep(-.062,.012,rgb.r-rgb.b);
  float inside=(1.-smoothstep(133.,177.,x)) * smoothstep(18.,98.,height);
  float alpha=max(inside,mask)*edge*smoothstep(0.,8.,height)*(1.-smoothstep(665.,818.,height));
  float ear=1.-smoothstep(.62,.94,length((vec2(x,height)-vec2(263.,112.))/vec2(66.,94.)));
  float cheek=(1.-smoothstep(155.,191.,x))*smoothstep(109.,160.,height)*(1.-smoothstep(255.,343.,height));
  alpha=max(alpha,max(ear,cheek));
  float fur=1.-smoothstep(141.,218.,x);
  alpha*=mix(1.,fur,smoothstep(400.,533.,height));
  color=vec4(rgb,alpha*visibility);
 }`);
 function buffer(loc,values,n){
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(values),gl.STATIC_DRAW);
  gl.vertexAttribPointer(loc,n,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(loc)
 }
 const face=gl.createVertexArray();gl.bindVertexArray(face);
 const points=[],uv=[],indices=[];
 const rows=[[0,0],[80,94],[143,224],[192,265],[240,314],[290,352],[374,470],[408,518],[452,569],[484,576],[496,610],[509,636],[550,681],[820,820]];
 const nx=128,ny=150;
 for(let j=0;j<=ny;j++){
  const v=j*820/ny;
  const i=rows.findIndex(row=>row[0]>=v)||1;
  const [v0,w0]=rows[i-1],[v1,w1]=rows[i];
  const w=w0+(w1-w0)*(v-v0)/(v1-v0);
  for(let k=0;k<=nx;k++){
   const u=k*880/nx,dx=u-455,ax=Math.abs(dx);
   const g=(a,b,c,d)=>Math.exp(-(((ax-a)/c)**2+((v-b)/d)**2));
   const skull=148*Math.sqrt(Math.max(0,1-(dx/269)**2-((v-243)/310)**2));
   const z=skull+97*g(0,350,94,150)+74*g(0,412,76,53)+63*g(86,435,82,67)
    -34*g(127,195,49,34)+22*g(143,138,77,37)-43*g(255,105,70,101)+49*g(0,523,105,63);
   points.push(dx,v,z);
   const sx=436+dx*(1+.07*g(126,213,111,116)+.13*g(165,330,100,94)+.11*g(70,406,60,65));
   uv.push(sx/880,w/820,u/880,v/554);
   if(k<nx&&j<ny){
    const m=j*(nx+1)+k;
    indices.push(m,m+nx+1,m+1,m+1,m+nx+1,m+nx+2)
   }
  }
 }
 buffer(0,points,3);buffer(1,uv,4);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
 gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(indices),gl.STATIC_DRAW);
 photos.forEach((img,i)=>{
  gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
  for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,axis,gl.CLAMP_TO_EDGE);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.uniform1i(gl.getUniformLocation(head,i?'litFace':'darkFace'),i)
 });
 const dust=program(`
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
 buffer(0,Array.from({length:3600},()=>Math.random()),3);
 gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
 const loc=(p,key)=>gl.getUniformLocation(p,key);
 const programs=[dust,head].map(p=>[p,loc(p,'clock'),loc(p,'turn'),loc(p,'zoom')]);
 const visibility=loc(head,'visibility'),screen=loc(head,'screen'),pose=loc(head,'pose');
 return (t,light,scroll,covered=false)=>{
  const ratio=Math.min(devicePixelRatio,1.8,Math.sqrt(1900000/(innerWidth*innerHeight)));
  const w=Math.round(innerWidth*ratio),h=Math.round(innerHeight*ratio);
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h)}
  gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  if(covered)return;
  for(const [p,time,turn,zoom] of programs){
   gl.useProgram(p);gl.uniform1f(time,t);gl.uniform2f(turn,x,y);
   gl.uniform1f(zoom,1+.036*(1-light)+scroll*.72);
   if(p===dust){
    gl.disable(gl.DEPTH_TEST);gl.bindVertexArray(cloud);gl.drawArrays(gl.POINTS,0,1200)
   }else{
    const opacity=1-ease((timeline-.12)/.78)+ease((timeline-4.3)/.7)*.55;
    if(opacity<=0)continue;
    gl.uniform1f(visibility,opacity);
    gl.enable(gl.DEPTH_TEST);gl.bindVertexArray(face);
    gl.uniform2f(screen,w,h);gl.uniform1f(pose,light);
    gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_SHORT,0)
   }
  }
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
 const shader=program(`
 layout(location=0) in vec3 position;
 layout(location=1) in vec3 normal;
 uniform vec2 lens;
 uniform float time;
 uniform bool backdrop;
 out vec3 N,V;
 void main(){
  if(backdrop){
   gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,.99,1.);
   N=vec3(0.);V=gl_Position.xyz;return;
  }
  float turn=.18*(1.-time);
  mat3 rot=mat3(cos(turn),0.,sin(turn),0.,1.,0.,-sin(turn),0.,cos(turn));
  vec3 p=rot*position;
  p.x+=.065*time;
  p.y+=.14*time;
  p.z-=mix(9.6,.34,time*time);
  N=rot*normal;V=-p;
  gl_Position=vec4(p.xy*lens,-1.003*p.z-.16,-p.z);
 }`,`
 in vec3 N,V;
 uniform float time;
 uniform bool backdrop;
 out vec4 color;
 vec3 acesFilm(vec3 c){
  return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
 }
 void main(){
  float alpha=1.-smoothstep(.69,1.,time);
  if(backdrop){
   vec3 sky=mix(vec3(.005,.014,.028),vec3(.049,.117,.161),exp(-dot(V.xy,V.xy)*2.));
   color=vec4(sky,alpha);return;
  }
  vec3 n=normalize(N),v=normalize(V),r=reflect(-v,n);
  float rim=pow(1.-clamp(dot(n,v),0.,1.),2.3);
  float shine=pow(max(dot(r,normalize(vec3(-.5,.72,.5))),0.),24.);
  vec3 c=vec3(.012,.125,.15)*(.3+smoothstep(-.8,1.,r.y));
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
 const backdrop=gl.getUniformLocation(shader,'backdrop');
 return {
  paint(t){
   const w=gl.canvas.width,h=gl.canvas.height,f=2.08*Math.min(w,h);
   gl.useProgram(shader);gl.bindVertexArray(vao);
   gl.uniform2f(lens,f/w,f/h);gl.uniform1f(time,t);
   gl.disable(gl.DEPTH_TEST);gl.uniform1i(backdrop,1);
   gl.drawArrays(gl.TRIANGLES,0,3);
   gl.clear(gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.uniform1i(backdrop,0);
   gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_SHORT,0)
  },
  dispose(){
   gl.deleteBuffer(buffer);gl.deleteBuffer(elements);gl.deleteVertexArray(vao);gl.deleteProgram(shader)
  }
 }
}
const canvas=$('wild');
let ready=false,brain,hadBrain=false;
const nextFrame=()=>new Promise(resolve=>requestAnimationFrame(resolve));
function report(value){
 $('percent').textContent=value+'%';
 $('percent').setAttribute('aria-valuenow',value)
}
async function waitForGPU(gl){
 // Wait for texture uploads, program linking and both warm-up draws, without blocking input.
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
  let decoded=0;
  const photos=await Promise.all(['sombra','luz'].map(async name=>{
   const img=new Image();img.src='./'+name+'.webp';await img.decode();
   report(8+16*++decoded);return img
  }));
  await nextFrame();
  draw=portrait(gl,photos);renderCloud=swarm(gl,createProgram);
  report(74);
  await nextFrame();
  brain=makeBrain(gl,(vs,fs)=>createProgram(gl,vs,fs));
  hadBrain=true;report(88);
  draw(0,0,0);renderCloud(0,2,0,0,0,0);brain.paint(0);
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
 const zoom=still||!brain?1:clamp(age/2.25);
 const last=timeline;
 timeline=still?Math.round(target):timeline+(target-timeline)*(1-Math.exp(-dt*10));
 if(Math.abs(target-timeline)<.0002)timeline=target;
 if(last!==timeline||chapter<0)compose(timeline);
 progress=Math.min(1,timeline);
 force+=(Number(pressed)-force)*(1-Math.exp(-dt*6));
 if(!still)phase+=dt*(6.2+force*7.5);

 const t=still?4:Math.max(0,age-(hadBrain?1.92:0));
 x=still?0:x+(px-x)*(1-Math.exp(-dt*4));
 y=still?0:y+(py-y)*(1-Math.exp(-dt*4));
 const light=ease((t-.85)/1.38);
 if(t<2.8||!body.hasAttribute('data-ready')){
  body.style.setProperty('--reveal',ease((t-1.72)/.92));
  if(t>=2.64)body.dataset.ready=''
 }
 draw?.(still?0:t,light,still?0:progress,zoom<.68);
 if(zoom>=1&&timeline>1.1&&timeline<4.9)renderCloud?.(still?0:t,timeline,x,y,force,phase);
 if(zoom<1)brain.paint(zoom);
 else if(brain){brain.dispose();brain=null}
}
scroll();requestAnimationFrame(frame);
