// Dirige la película: qué hacen el robot, la cámara, la luz y el planeta en cada punto del recorrido.
// `u` va de 0 a 5: portada, galería, la carrera, el golpe, el planeta despierto y el portal.
import * as THREE from 'three';
import {cargarRobot,P,pose,mezclaPose,suave,mezcla,OJO,GAGS} from './robot.js';
import {crearPlaneta,crearGolpe,RADIO} from './planeta.js';
import {crearPortal,PORTAL} from './portal.js';
import {crearImagen} from './fluido.js';
const {sin,cos,PI,min,max,abs,exp}=Math,V=(x,y,z)=>new THREE.Vector3(x,y,z);
// Cámara: [u, posición, mira, lente, desplazamiento x, desplazamiento y]. El desplazamiento deja aire para el texto.
const TOMAS=[
 [0,   [-1.0,5.35,8.1],[0,4.98,0],30, 0,.085],
 [.42, [-.4,8.6,13],[0,7.4,0],32, 0,0],
 [1,   [0,24,27],[0,30,0],34, 0,0],
 [1.5, [-9,17,31],[-2,12,0],34, .15,0],
 [2,   [-3.4,3.7,20.6],[.2,3.45,0],30, .42,-.09],
 [2.38,[2.2,2.7,19],[.8,4.4,0],33, .30,-.06],
 [2.62,[6.5,3.2,17.5],[.6,6.0,0],37, .06,-.10],
 [2.80,[4.4,1.5,11.6],[1.5,2.1,0],40, -.20,-.14],
 [3,   [4.9,1.75,11.9],[1.7,2.75,0],38, -.36,-.14],
 [3.3, [6.6,2.6,16.5],[1.6,3.8,0],38, -.30,-.10],
 [4,   [-7,9,90],[0,-12.5,0],36, .45,0],
 [4.3, [-3,-6,122],[0,-18,0],38, .10,0],
 [4.62,[0,-22,172],[0,-26,60],40, 0,0],
 [5,   [-3,-22.5,PORTAL.z+96],[1.2,-28.2,PORTAL.z],33, 0,.05]];
const TOMAS_ALTO={0:[[-1.1,5.4,9.6],[0,5.0,0],36,0,.10],2:[[-1.5,4,27],[.4,3.6,0],38,0,-.34],2.38:[[1.5,3,25],[.6,4.4,0],38,0,-.30],2.62:[[4,3.4,24],[.6,6,0],40,0,-.2],2.8:[[4,1.6,18],[1.4,2.6,0],44,-.05,.12],3:[[4.3,2,19.5],[1.6,3,0],44,-.05,.18],3.3:[[5,3,24],[1.4,3.8,0],44,0,.1],4:[[-5,10,122],[0,-14,0],42,0,-.26],5:[[-2,-21,PORTAL.z+128],[3,-27,PORTAL.z],42,0,.12]};
function camaraEn(u,alto,s){
 let i=0;while(i<TOMAS.length-2&&TOMAS[i+1][0]<u)i++;
 const toma=k=>{const q=TOMAS[k];return alto&&TOMAS_ALTO[q[0]]?TOMAS_ALTO[q[0]]:q.slice(1)},n=TOMAS.length,a=toma(i),b=toma(i+1),t0=TOMAS[i][0],t1=TOMAS[i+1][0],k=min(1,max(0,(u-t0)/(t1-t0)));
 // Hermite con tangentes limitadas: pasa por cada toma sin frenar ni pasarse
 const z=toma(max(0,i-1)),y=toma(min(n-1,i+2)),tz=TOMAS[max(0,i-1)][0],ty=TOMAS[min(n-1,i+2)][0],h=t1-t0;
 const f=(p0,p1,p2,p3)=>{const d=(p2-p1)/h,dl=t0>tz?(p1-p0)/(t0-tz):0,dr=ty>t1?(p3-p2)/(ty-t1):0,lim=(x,w)=>x*w<=0?0:2*x*w/(x+w),m1=t0>tz?lim(dl,d):0,m2=ty>t1?lim(d,dr):0,k2=k*k,k3=k2*k;return (2*k3-3*k2+1)*p1+(k3-2*k2+k)*h*m1+(3*k2-2*k3)*p2+(k3-k2)*h*m2};
 for(let j=0;j<3;j++){s.pos.setComponent(j,f(z[0][j],a[0][j],b[0][j],y[0][j]));s.mira.setComponent(j,f(z[1][j],a[1][j],b[1][j],y[1][j]))}
 s.lente=f(z[2],a[2],b[2],y[2]);s.dx=f(z[3],a[3],b[3],y[3]);s.dy=f(z[4],a[4],b[4],y[4]);return s
}
function ambiente(renderer){ // estudio de luz para los reflejos del metal
 const e=new THREE.Scene(),caja=new THREE.BoxGeometry,pon=(x,y,z,a,b,c,r,g,bl)=>{const m=new THREE.Mesh(caja,new THREE.MeshBasicMaterial({color:new THREE.Color(r,g,bl)}));m.position.set(x,y,z);m.scale.set(a,b,c);m.lookAt(0,0,0);e.add(m)};
 e.add(new THREE.Mesh(new THREE.SphereGeometry(40,32,16),new THREE.ShaderMaterial({side:THREE.BackSide,vertexShader:'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec3 p;void main(){float y=p.y*.5+.5;gl_FragColor=vec4(mix(vec3(.012,.022,.028),vec3(.075,.17,.185),pow(y,1.5))+vec3(.10,.055,.02)*smoothstep(-.1,-.7,p.y),1.);}'})));
 pon(-9,10,9,7,7,.2,9,8.1,6.9);pon(11,5,4,2.2,11,.2,1.5,3.3,3.6);pon(2,3,14,9,2,.2,1.1,1.25,1.3);pon(7,7,-11,8,8,.2,1.2,5.2,4.9);pon(-13,1,-5,2,9,.2,.5,2.0,2.1);pon(0,-9,6,10,10,.2,.32,.24,.16);
 const g=new THREE.PMREMGenerator(renderer),t=g.fromScene(e,.025).texture;g.dispose();return t
}
export async function crearEscena(canvas,{avisa=()=>{},suena=()=>{},gesto=()=>{}}={}){
 const renderer=new THREE.WebGLRenderer({canvas,antialias:false,alpha:false,powerPreference:'high-performance',stencil:false});
 if(!renderer.capabilities.isWebGL2)throw Error('Se necesita WebGL2');
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.toneMapping=THREE.NoToneMapping;renderer.outputColorSpace=THREE.LinearSRGBColorSpace;
 const escena=new THREE.Scene(),camara=new THREE.PerspectiveCamera(30,1,.1,2600);escena.add(camara);
 avisa(.04);
 const carga=new THREE.TextureLoader(),tex=async n=>{const t=await carga.loadAsync(new URL('texturas/'+n+'.webp',import.meta.url).href);t.wrapS=t.wrapT=n==='roca'?THREE.RepeatWrapping:THREE.ClampToEdgeWrapping;t.anisotropy=8;return t};
 let f1=0,f2=0;const parte=()=>avisa(.04+.5*f1+.1*f2);
 const [robot,roca,humo]=await Promise.all([cargarRobot(new URL('robot/',import.meta.url).href,x=>{f1=x;parte()}),tex('roca').then(t=>{f2+=.8;parte();return t}),tex('humo').then(t=>{f2+=.2;parte();return t})]);
 const respira=()=>new Promise(r=>setTimeout(r));
 escena.environment=ambiente(renderer);await respira();avisa(.68);
 const planeta=crearPlaneta(roca,humo);planeta.grupo.position.y=-RADIO;planeta.aire.position.y=-RADIO;escena.add(planeta.grupo,planeta.aire);await respira();avisa(.78);
 const golpe=crearGolpe(roca,humo);escena.add(golpe.grupo);const portal=crearPortal(roca);escena.add(portal.grupo);await respira();avisa(.85);
 escena.add(robot.grupo);
 // ---- luces ----
 const sol=new THREE.DirectionalLight(0xffecd2,3.3),contra=new THREE.DirectionalLight(0x5fe6dc,1.9),relleno=new THREE.HemisphereLight(0x9fd0d6,0x0c1518,.30);
 sol.castShadow=true;sol.shadow.mapSize.set(2048,2048);sol.shadow.bias=-.0006;sol.shadow.normalBias=.03;sol.shadow.radius=4;
 const cs=sol.shadow.camera;cs.near=1;cs.far=90;const abreSombra=r=>{if(cs.right===r)return;cs.left=cs.bottom=-r;cs.right=cs.top=r;cs.updateProjectionMatrix()};abreSombra(7);
 escena.add(sol,sol.target,contra,contra.target,relleno);
 // ---- fondo y polvo ----
 const uf={halo:{value:new THREE.Vector2(.68,1.1)},luz:{value:1},tinte:{value:new THREE.Color(.012,.085,.092)},aspecto:{value:1}};
 const fg=new THREE.BufferGeometry;fg.setAttribute('position',new THREE.BufferAttribute(new Float32Array([-1,-1,1,3,-1,1,-1,3,1]),3));
 const fondo=new THREE.Mesh(fg,new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:uf,depthTest:false,depthWrite:false,vertexShader:'out vec2 q;void main(){q=position.xy*.5+.5;gl_Position=vec4(position.xy,1.,1.);}',fragmentShader:'in vec2 q;out vec4 c;uniform vec2 halo;uniform vec3 tinte;uniform float luz,aspecto;void main(){vec2 d=(q-halo)*vec2(min(aspecto,1.6)*.62,1.);float g=exp(-dot(d,d)*2.6);vec3 b=mix(vec3(.0004,.0011,.0032),vec3(.0014,.0085,.0115),smoothstep(-.1,1.1,q.y+.25*(.5-q.x)));c=vec4((b+tinte*g)*luz,1.);}'}));
 fondo.frustumCulled=false;fondo.renderOrder=-10;escena.add(fondo);
 const NP=760,pg=new THREE.InstancedBufferGeometry();pg.setAttribute('position',new THREE.Float32BufferAttribute([-1,-1,0,1,-1,0,1,1,0,-1,1,0],3));pg.setIndex([0,1,2,0,2,3]);pg.instanceCount=NP;pg.setAttribute('sitio',new THREE.InstancedBufferAttribute(Float32Array.from({length:NP*4},Math.random),4));
 const up={caja:{value:V(60,34,60)},vel:{value:V(0,0,0)},corre:{value:V(0,0,0)},t:{value:0},brillo:{value:1},px:{value:.001},centro:{value:V(0,0,0)}};
 const polvo=new THREE.Mesh(pg,new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:up,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,vertexShader:`in vec4 sitio;uniform vec3 caja,vel,corre,centro;uniform float t,px;out vec2 q;out float a;out vec3 k;
  void main(){vec3 p=sitio.xyz*caja+corre+vec3(sin(t*.11+sitio.w*30.),sin(t*.09+sitio.w*50.),cos(t*.10+sitio.w*40.))*.7;p=mod(p-centro+caja*.5,caja)-caja*.5+centro;
  vec4 m=viewMatrix*vec4(p,1.);vec3 v=(viewMatrix*vec4(vel,0.)).xyz;float r=(.018+.05*pow(sitio.w,5.));float dz=-m.z;r=max(r,px*dz*.75);vec2 d=length(v.xy)>1e-3?normalize(v.xy):vec2(1,0);float l=min(length(v.xy)*.028,2.2);
  vec2 o=d*position.x*(r+l)+vec2(-d.y,d.x)*position.y*r;m.xy+=o;q=position.xy;float e=.5+.5*sin(t*(.6+sitio.w*2.)+sitio.x*60.);a=(.25+.75*e)*smoothstep(.6,3.,dz)*smoothstep(caja.z*.62,caja.z*.3,dz)*(.30+.7*sitio.w)*(1./(1.+l*.7));k=mix(vec3(.62,.9,.95),vec3(1.,.78,.5),step(.86,sitio.y));gl_Position=projectionMatrix*m;}`,
  fragmentShader:'in vec2 q;in float a;in vec3 k;out vec4 c;uniform float brillo;void main(){float r=dot(q,q);if(r>1.)discard;c=vec4(k*a*exp(-r*2.6)*1.25*brillo,1.);}'}));polvo.frustumCulled=false;escena.add(polvo);
 {const n=1500,p=new Float32Array(n*3),c=new Float32Array(n*3);for(let i=0;i<n;i++){const v=V(Math.random()-.5,Math.random()-.5,Math.random()-.5).normalize().multiplyScalar(1500),b=.25+1.1*Math.random()**5;p.set([v.x,v.y,v.z],i*3);c.set([b*.8,b*.95,b],i*3)}
  const g=new THREE.BufferGeometry;g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('color',new THREE.BufferAttribute(c,3));const m=new THREE.Points(g,new THREE.PointsMaterial({size:2.1,sizeAttenuation:false,vertexColors:true,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending}));m.frustumCulled=false;m.name='estrellas';escena.add(m);var estrellas=m}
 // ---- texto que pasa por detrás de las rocas ----
 const lt=document.createElement('canvas'),tt=new THREE.CanvasTexture(lt);tt.colorSpace=THREE.SRGBColorSpace;tt.generateMipmaps=false;tt.minFilter=THREE.LinearFilter;
 const letrero=new THREE.Mesh(new THREE.PlaneGeometry(1,1),new THREE.MeshBasicMaterial({map:tt,transparent:true,depthWrite:false,color:new THREE.Color(1.75,1.75,1.75)}));letrero.visible=false;letrero.renderOrder=2;camara.add(letrero);let tituloEl=null,talla=[0,0];
 function escribe(el){tituloEl=el;const e=getComputedStyle(el),r=el.getBoundingClientRect(),d=min(2.5,devicePixelRatio||1),w=Math.ceil(r.width),h=Math.ceil(r.height);if(!w||!h){talla=[0,0];return}
  talla=[w,h];const m=16;lt.width=(w+m*2)*d;lt.height=(h+m*2)*d;const g=lt.getContext('2d');g.scale(d,d);g.font=`${e.fontWeight} ${e.fontSize} ${e.fontFamily}`;if('letterSpacing'in g)g.letterSpacing=e.letterSpacing;g.fillStyle='#fff';g.textBaseline='middle';g.textAlign=e.textAlign==='right'?'right':e.textAlign==='center'?'center':'left';
  const l=el.innerText.split('\n').filter(Boolean),x=g.textAlign==='right'?w+m:g.textAlign==='center'?w/2+m:m;l.forEach((s,i)=>g.fillText(s,x,m+h*(i+.5)/l.length));letrero.geometry.dispose();letrero.geometry=new THREE.PlaneGeometry((w+m*2),(h+m*2));tt.dispose();tt.needsUpdate=true}
 // ---- estado ----
 const imagen=crearImagen(renderer),toma={pos:V(0,0,0),mira:V(0,0,0),lente:30,dx:0,dy:0},A=pose(),B=pose(),C=pose(),D=pose(),v1=V(0,0,0),v2=V(0,0,0),q1=new THREE.Quaternion;
 let ancho=1,alto=1,fase=0,giro=0,imp=0,onda=0,luzP=0,temblor=0,rapidez=0,gag=null,cual=-1,uPrev=0,brinco=0,despierto=1,ultimoPaso=0,escala=1,lento=0,cuenta=0,pideCaptura=null;
 const marcaImpacto=()=>{planeta.u.impacto.value.copy(golpe.grupo.position).setY(golpe.grupo.position.y+RADIO).normalize().applyAxisAngle(v1.set(0,0,1),-giro)};
 golpe.grupo.position.set(1.72,-.05,.62);marcaImpacto();
 function mide(w,h,dpr){ancho=w;alto=h;const base=min(dpr,1.75,Math.sqrt(2.2e6/(w*h)))*escala;renderer.setPixelRatio(1);renderer.setSize(Math.round(w*base),Math.round(h*base),false);imagen.mide(Math.round(w*base),Math.round(h*base))}
 const esAlto=()=>ancho/alto<.86||(ancho<=800&&alto>530);
 const aPantalla=o=>{o.getWorldPosition(v1).project(camara);return[v1.x*.5+.5,v1.y*.5+.5,v1.z<1]};
 /** Mueve el agua y el humo entre dos puntos de la pantalla, en 0..1 con y hacia arriba. */
 const agita=(ax,ay,bx,by,dt)=>{const k=1/max(dt,.008),fx=(bx-ax)*k*ancho/alto,fy=(by-ay)*k,r=Math.hypot(fx,fy),t=min(1,r*.6);imagen.toca(ax,ay,bx,by,fx*52,fy*52,{radio:.0011+.0008*t,tinta:.05+.20*t})};
 const soplo=(x,y,fx,fy,n=1)=>imagen.toca(x,y,x+.0005,y,fx,fy,{radio:.0030*n,tinta:.30});
 // zonas de clic
 const rayo=new THREE.Raycaster,pm=new THREE.Vector2;
 const toca=(x,y)=>{if(!(uPrev<.55||uPrev>4.85))return false;pm.set(x*2-1,y*2-1);rayo.setFromCamera(pm,camara);return rayo.intersectObjects(robot.zonas,false).length>0};
 function hazGag(){if(gag&&gag.t<gag.g.dura-.35)return false;cual=(cual+1)%GAGS.length;gag={g:GAGS[cual],t:0,s:0,h:0};return true}
 function dibuja({t,dt,u,x=0,y=0,fuerza=0,quieto=false,llega=1,libre=null}){
  const cruza=(n)=>uPrev<n&&u>=n,alt=esAlto();cuenta++;
  // ---- tiempos ----
  const corriendo=u>1.15&&u<2.46?1:u>3.52&&u<4.16?1:0,brio=1+.55*fuerza*(u<2.5?1:0);
  rapidez+=((quieto?0:corriendo*(1+.75*fuerza))-rapidez)*(1-exp(-dt*(corriendo?5:9)));
  const sigue=(a,b,s,b2=s)=>quieto?b:a+(b-a)*(1-exp(-dt*(b>a?s:b2)));
  const pega=u>2.80&&u<3.75;if(cruza(2.80)&&!quieto){temblor=1;marcaImpacto();suena('golpe',{volumen:1.1});const[a,b]=aPantalla(golpe.grupo);imagen.toca(a-.05,b,a+.05,b,0,120,{radio:.004,tinta:.10})}else if(quieto)marcaImpacto();
  if(cruza(2.42)&&!quieto)suena('salto');if(cruza(3.42)&&!quieto)suena('despertar',{volumen:.8});if(cruza(4.34)&&!quieto)suena('portal',{volumen:.85});
  imp=sigue(imp,u>2.80?1:0,3.4,6);const vaO=u<2.8?0:suave(u,3.32,3.98)*PI*1.06;onda+=(vaO-onda)*(quieto?1:1-exp(-dt*3.2));if(u<2.7)onda=0;
  const vida=suave(onda,.7,3.0),sale=suave(u,3.18,3.62);luzP=suave(u,4.05,4.6);temblor*=exp(-dt*2.6);
  if(!quieto){fase+=dt*rapidez*1.62;giro+=dt*rapidez*1.62*3.75/RADIO;if(u>3.9)giro+=dt*.045*(1+fuerza*2)}
  portal.coloca(alt);
  // ---- pose del robot ----
  const lugar=robot.raiz.position;let gr=0,px=0,py=0,pz=0,esc=1,cara=OJO.redondo,sigueMouse=1;
  const suelta=(p,x)=>mezclaPose(A,p,x);
  if(u<.98){P.quieto(t,A);gr=-.10+.10*x;sigueMouse=1}
  else if(u<2.80){
   gr=PI/2;P.corre(fase,brio,A);cara=OJO.decidido;sigueMouse=.35;
   if(u>2.34){const k=suave(u,2.34,2.42);P.salta((u-2.36)/.44,B);suelta(B,k);const s=max(0,(u-2.46)/.34);py=4.9*4*s*(1-s)*.98;px=mezcla(0,-.15,s);cara=OJO.decidido}
  }else if(u<3.62){
   gr=PI/2;const a=suave(u,2.92,3.12)*(1-.0);P.golpe(max(a,fuerza),t,A);sigueMouse=.15;cara=u<2.95&&!quieto&&imp<.8?OJO.aprieta:OJO.decidido;
   const s=suave(u,3.26,3.6);if(s>0){P.corre(fase,1,B);suelta(B,s)}A[0]+=-.12*temblor*sin(t*50)
  }else if(u<4.12){gr=PI/2;P.corre(fase,1+.4*fuerza,A);cara=OJO.feliz;sigueMouse=.3}
  else{
   const k=(u-4.12)/.70;P.salta(min(.42,k*2.2),A);P.vuela(t,B);suelta(B,suave(k,.16,.34));
   const f=suave(k,.14,.98),a=V(0,0,0),d=v2.copy(PORTAL).add(portal.sitio),c1=V(alt?-3:-11,9,52),c2=V(alt?-2:-7,-23,PORTAL.z+9),g=1-f;
   px=g*g*g*a.x+3*g*g*f*c1.x+3*g*f*f*c2.x+f*f*f*d.x;py=g*g*g*a.y+3*g*g*f*c1.y+3*g*f*f*c2.y+f*f*f*d.y;pz=g*g*g*a.z+3*g*g*f*c1.z+3*g*f*f*c2.z+f*f*f*d.z;
   gr=mezcla(PI/2,.0,suave(k,.05,.3));esc=mezcla(1,1.72,suave(k,.45,1));cara=OJO.feliz;sigueMouse=suave(k,1,1.1);
   const l=suave(k,.86,1.0);if(l>0){P.quieto(t,C);mezclaPose(C,P.saluda(t,D),suave(sin(t*.45)*.5+.5,.25,.6),C);gr=mezcla(gr,-.42+.12*x,l);suelta(C,l);A[0]-=.35*sin(PI*suave(k,.94,1.12))}
  }
  // ---- gag ----
  if(gag){gag.t+=dt;const g=gag.g,s=gag.t;if(s>g.dura||!(u<.7||u>4.8)){gag=null;gesto('')}else{
   cara=g.hace(A,s);while(gag.s<g.sonidos.length&&g.sonidos[gag.s][0]<=s)suena(g.sonidos[gag.s++][1]);sigueMouse=.25;
   while(gag.h<g.humo.length&&g.humo[gag.h][0]<=s){const h=g.humo[gag.h++];const[a,b]=aPantalla(h[1]==='boca'?robot.nodos.cabeza:robot.nodos.cuello);if(h[2])for(let i=0;i<7;i++)soplo(a-.006*i,b-.10-.014*i,-30*(i-3),-190-30*i,1.2);else for(let i=-2;i<3;i++)soplo(a+i*.022,b,i*95,70,.9)}}}
  // la cabeza sigue al puntero
  if(!quieto){A[16]+=y*.30*sigueMouse;A[17]+=x*.52*sigueMouse;A[18]+=-x*.10*sigueMouse;A[14]+=x*.05*sigueMouse;A[13]+=x*.10*sigueMouse}
  if(llega<1){A[16]+=.46*(1-llega);A[0]-=.10*(1-llega)}
  robot.aplica(A);robot.gesticula(cara);robot.ojosAl(dt,t,x,y,quieto);robot.luz.value=suave(llega,.42,.80)*(llega<.95&&llega>.45&&sin(t*61)>.55?.35:1);robot.nucleo.material.color.setRGB(.3,2.1,1.85).multiplyScalar(robot.luz.value*(1+fuerza*1.4));
  robot.grupo.position.set(px,py,pz);robot.grupo.rotation.y=gr;robot.grupo.scale.setScalar(esc);
  if(quieto===false&&rapidez>.6){const n=Math.floor(fase*2+.1);if(n!==ultimoPaso){ultimoPaso=n;if(u>1.6&&u<2.5)suena('paso',{volumen:.32*suave(u,1.6,1.95),tono:n%2?1:.93,lado:.2});}}
  // ---- mundo ----
  planeta.grupo.rotation.z=giro;const pu=planeta.u;pu.cima.value=-giro;pu.corre.value=suave(u,1.5,2)*(1-suave(u,3.2,3.6));pu.grieta.value=imp*(1-suave(onda,1.6,2.8));pu.pulso.value=fuerza*(.6+.4*sin(t*7));
  const enPlaneta=u>.1;planeta.actualiza(t,dt,onda,vida,planeta.grupo.matrixWorld);planeta.aire.material.uniforms.fuerza.value=mezcla(.55,1,suave(u,.1,.6))*(1-.35*suave(u,4.3,5));
  golpe.actualiza(t,1-(1-imp)**2.2,sale,fuerza*(u>2.8&&u<3.6?1:0),suave(onda,.05,.6));portal.actualiza(t,luzP*(quieto?1:.88+.12*sin(t*1.3)),u>4.4?fuerza+(gag?.4:0):0);
  // ---- cámara ----
  camaraEn(u,alt,toma);if(!alt&&ancho/alto<1.45){const k=(1.45-ancho/alto)*.55;toma.pos.sub(toma.mira).multiplyScalar(1+k).add(toma.mira)}
  if(llega<1)toma.pos.z+=2.6*(1-llega)**2;
  if(!quieto){const w=u<.6?.32:u<3.4?.7:u<4.3?3.2:3.4;toma.pos.x+=x*w;toma.pos.y+=-y*w*.45+.04*sin(t*.7);if(u>1.9&&u<2.5){toma.pos.y+=.05*sin(fase*4*PI);toma.pos.x+=.05*sin(fase*2*PI)}
   if(u>2.7&&u<3.7){toma.pos.x+=.35*sin(t*.21);toma.pos.y+=.12*sin(t*.33)}toma.pos.x+=temblor*.30*sin(t*71);toma.pos.y+=temblor*.34*sin(t*83+1);toma.lente-=fuerza*2.6}
  if(toma.pos.y<.55&&u<3.5)toma.pos.y=.55;
  if(libre){toma.pos.fromArray(libre.pos).add(robot.grupo.position);toma.mira.fromArray(libre.mira).add(robot.grupo.position);toma.lente=libre.lente;toma.dx=toma.dy=0;golpe.grupo.visible=false}
  camara.position.copy(toma.pos);camara.up.set(.02*temblor*sin(t*60),1,0);camara.lookAt(toma.mira);camara.fov=toma.lente;camara.aspect=ancho/alto;camara.updateProjectionMatrix();camara.projectionMatrix.elements[8]=-toma.dx;camara.projectionMatrix.elements[9]=-toma.dy;camara.projectionMatrixInverse.copy(camara.projectionMatrix).invert();camara.updateMatrixWorld();
  // ---- luz ----
  const fin=suave(u,4.4,4.85),lej=suave(u,3.5,3.9),osc=suave(llega,.05,.75);
  sol.target.position.set(px,py+3,pz);sol.position.copy(sol.target.position).add(v1.set(mezcla(-13,-20,fin),mezcla(19,20,fin),mezcla(16,26,fin)));sol.intensity=mezcla(mezcla(3.5,3.3,lej),1.6,fin)*mezcla(.10,1,osc);
  contra.target.position.copy(sol.target.position);contra.position.copy(sol.target.position).add(v1.set(15,8,-16));contra.intensity=mezcla(3.4,1.6,fin)*mezcla(.55,1,osc);relleno.intensity=.30*osc;escena.environmentIntensity=mezcla(.95,.75,fin)*mezcla(.16,1,osc);
  sol.color.setRGB(1,mezcla(.87,.93,fin),mezcla(.70,.95,fin));abreSombra(u>4.3?22:u>2.7&&u<3.6?13:7.5);
  uf.halo.value.set(mezcla(.68,.5,fin),mezcla(1.1,.55,fin));uf.aspecto.value=ancho/alto;uf.tinte.value.setRGB(.0055+.012*imp*(1-lej),.054-.020*imp*(1-lej),.058-.020*imp*(1-lej)).multiplyScalar(mezcla(1,.62,fin));uf.luz.value=mezcla(.25,1,osc);
  // ---- polvo ----
  up.t.value=t;up.centro.value.copy(camara.position).addScaledVector(camara.getWorldDirection(v2),24);const vc=up.vel.value;vc.set(-rapidez*15.5*(u<3?1:0),0,0);if(u>4.2&&u<4.9)vc.z=-abs(brinco)*50;up.corre.value.addScaledVector(vc,dt);up.px.value=2*Math.tan(camara.fov*PI/360)/alto;up.brillo.value=mezcla(.5,1,osc)*(u>3.5&&u<4.4?.5:1);
  brinco+=((u-uPrev)/max(dt,.004)-brinco)*(1-exp(-dt*8));estrellas.position.copy(camara.position);
  // ---- letrero detrás de las rocas ----
  letrero.visible=false;if(!alt&&tituloEl&&talla[0]&&u>2.55&&u<3.6){const r=tituloEl.getBoundingClientRect(),op=+getComputedStyle(tituloEl.parentNode).opacity;if(op>.004&&r.width){const Z=10.9,e=2*Z*Math.tan(camara.fov*PI/360)/alto;letrero.visible=true;letrero.material.opacity=op;letrero.scale.setScalar(e);letrero.position.set(((r.left+r.width/2)-ancho/2-toma.dx*ancho/2)*e,(alto/2-(r.top+r.height/2)-toma.dy*alto/2)*e,-Z)}}
  // ---- render ----
  const f=imagen.final;f.t.value=t%100;f.golpe.value=temblor*.7+min(.32,abs(brinco)*.10)*(u>4.1&&u<4.95?1:.2);f.luz.value=mezcla(.02,1,suave(llega,0,.4));f.vineta.value=.85;
  if(portal.grupo.visible&&u>4.5&&!imagen.sinReflejo)portal.refleja(renderer,escena,camara,renderer.domElement.width,renderer.domElement.height);
  renderer.setRenderTarget(imagen.objetivo);renderer.render(escena,camara);if(!quieto)imagen.simula(dt);imagen.compone();uPrev=u
 }
 mide(max(2,innerWidth),max(2,innerHeight),devicePixelRatio||1);
 return {renderer,dibuja,mide,agita,toca,hazGag,escribe,robot,imagen,golpe,get gag(){return gag&&gag.g.nombre},
  /** Compila y dibuja una vez cada escena para que el recorrido no se trabe. */
  async calienta(){for(const u of [0,2,3,4,5]){renderer.compile(escena,camara);dibuja({t:3,dt:.016,u,quieto:true});await respira()}dibuja({t:0,dt:.016,u:0,quieto:true,llega:0});imp=onda=0;uPrev=0},
  /** Baja la nitidez si el equipo no mantiene el ritmo. */
  ritmo(ms){lento=lento*.95+ms*.05;if(cuenta<70)return false;if(lento>27&&escala>.5){escala=max(.5,escala-.14);cuenta=0;lento=16;if(escala<.8){imagen.calidad(2);sol.shadow.mapSize.set(1024,1024);sol.shadow.map?.dispose();sol.shadow.map=null}return true}return false},
  suelta(){renderer.dispose()}}
}
