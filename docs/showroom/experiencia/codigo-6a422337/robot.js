// El robot de MindfulTech: piezas rígidas articuladas, ojos con gestos y todas sus poses.
// El modelo sale de herramientas/robot/modelar.py. Unidades: la cabeza mide 1 de radio y las suelas quedan en y=0.
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
const {sin,cos,PI,min,max,abs,sqrt,acos,atan2,exp,floor}=Math;
export const suave=(x,a=0,b=1)=>{const t=min(1,max(0,(x-a)/(b-a)));return t*t*(3-2*t)};
export const mezcla=(a,b,t)=>a+(b-a)*t;
const rebote=(t,f,d)=>exp(-t*d)*cos(t*f);
// ---------- poses ----------
// Una pose es una lista de números; así se mezclan sin crear objetos.
const CAMPOS=['y','x','z','inclina','ladea','gira','caderaX','caderaY','caderaZ','cinturaX','cinturaY','cinturaZ','pechoX','pechoY','pechoZ','cuelloX','cabezaX','cabezaY','cabezaZ','resorte','giroCabeza','turbina',
 ...['I','D'].flatMap(l=>['hombroX','hombroZ','hombroY','codo','munecaX','munecaY','puno','musloX','musloZ','rodilla','pie'].map(c=>c+l))];
const K=Object.fromEntries(CAMPOS.map((c,i)=>[c,i]));
export const pose=v=>{const p=new Float32Array(CAMPOS.length);for(const k in v)p[K[k]]=v[k];return p};
export const mezclaPose=(a,b,t,s=a)=>{for(let i=0;i<a.length;i++)s[i]=a[i]+(b[i]-a[i])*t;return s};
const pon=(p,v)=>{for(const k in v){const i=K[k];if(i===undefined)throw Error('pose: '+k);p[i]=v[k]}return p};
const L1=.68,L2=.91;
/** Lleva el tobillo a (adelante, arriba) medido desde la cadera. */
function pierna(p,l,z,y,pie=0,abre=0){
 const d=min(L1+L2-.004,max(.35,Math.hypot(z,y))),a=atan2(z,-y),c1=(L1*L1+d*d-L2*L2)/(2*L1*d),c2=(L1*L1+L2*L2-d*d)/(2*L1*L2);
 const m=a+acos(min(1,max(-1,c1))),r=PI-acos(min(1,max(-1,c2)));
 p[K['muslo'+'X'+l]]=m;p[K['rodilla'+l]]=r;p[K['pie'+l]]=pie-(m-r);p[K['musloZ'+l]]=abre
}
const ciclo=(claves,t)=>{ // curva cerrada que pasa por las claves [t,valores...]
 const n=claves.length;t-=floor(t);let i=0;while(i<n-1&&claves[i+1][0]<=t)i++;
 const q=k=>claves[(k+n)%n],a=q(i),b=q(i+1),z=q(i-1),y=q(i+2),t1=a[0],t2=b[0]+(i===n-1?1:0),u=(t-t1)/(t2-t1);
 return a.slice(1).map((v,j)=>{const s=j+1,p0=z[s],p2=b[s],p3=y[s];return .5*(2*v+(p2-p0)*u+(2*p0-5*v+4*p2-p3)*u*u+(3*v-p0-3*p2+p3)*u*u*u)})
};
// adelante, altura del tobillo, inclinación del pie
const PASO=[[0,.60,.56,.30],[.10,.30,.50,.02],[.24,-.24,.50,-.02],[.36,-.70,.62,-.62],[.47,-.98,1.06,-1.15],[.60,-.62,1.36,-.95],[.74,.18,1.24,-.35],[.87,.74,.90,.16]];
export const P={
 quieto(t,p=pose()){
  p.fill(0);const r=sin(t*1.7),q=sin(t*.83);pon(p,{y:-.035+.012*r,pechoX:-.02+.018*r,cinturaY:.03*q,cinturaZ:.018*q,cabezaZ:.045*sin(t*.61),cabezaX:.02*sin(t*1.7+.6),turbina:t*.5});
  for(const[l,s]of[['I',1],['D',-1]]){pon(p,{['hombroX'+l]:.05+.03*sin(t*1.7+s),['hombroZ'+l]:.24+.018*r,['codo'+l]:.38+.03*sin(t*1.3+s),['puno'+l]:.42+.1*sin(t*.9+s*2)});pierna(p,l,s*.05,-1.555,0,.03)}
  return p
 },
 /** Fase en vueltas completas. brio 1 = trote, 2 = a toda velocidad. */
 corre(f,brio=1,p=pose()){
  p.fill(0);const w=2*PI*f,alto=-.27+.085*cos(2*w-1.15)*brio;
  pon(p,{y:alto,inclina:.20+.10*brio,caderaY:.24*cos(w),caderaZ:.05*sin(w),cinturaY:-.20*cos(w),pechoY:-.28*cos(w),pechoX:.06+.03*cos(2*w),cuelloX:-.10,cabezaX:-.20-.06*brio+.05*cos(2*w-.6),cabezaY:.18*cos(w),cabezaZ:.05*sin(w+.6),turbina:f*9});
  for(const[l,d]of[['I',0],['D',.5]]){
   const[z,y,a]=ciclo(PASO,f+d),amp=.82+.18*brio;pierna(p,l,z*amp,y-2.09-alto,a+.30,.02);
   const s=cos(2*PI*(f+d)+.35);pon(p,{['hombroX'+l]:-.12-s*1.02*amp,['hombroZ'+l]:.20,['codo'+l]:1.62-.34*s,['puno'+l]:.85,['munecaX'+l]:.12})
  }
  return p
 },
 /** Salto: k de 0 (agacharse) a 1 (a punto de caer). */
 salta(k,p=pose()){
  p.fill(0);const c=suave(k,0,.22)*(1-suave(k,.22,.42)),v=suave(k,.24,.5),g=suave(k,.62,1);
  pon(p,{y:-.62*c,inclina:.42*c+.05*v-.30*v*(1-g)+.55*g,cinturaX:.25*c-.24*v+.62*g,pechoX:.2*c-.2*v+.34*g,pechoY:-.62*v*(1-g)+.5*g,cinturaY:-.36*v*(1-g)+.25*g,cabezaX:-.2*c+.24*v-.40*g,cabezaY:.4*v*(1-g)-.4*g,turbina:k*14});
  // brazo derecho cargado atrás y arriba; el izquierdo abre
  pon(p,{hombroXD:-.9*c+2.75*v-.9*g,hombroZD:.25+.55*v-.35*g,codoD:.6*c+1.55*v-1.1*g,punoD:1,hombroXI:-.9*c+.9*v-1.7*g,hombroZI:.3+.7*v,codoI:.7+.3*v,punoI:.7});
  pierna(p,'I',mezcla(mezcla(.1,.62,v),.78,g),mezcla(-1.55+.62*c,-1.02,v)-.22*g,-.1*v);pierna(p,'D',mezcla(mezcla(-.1,-.72,v),-.62,g),mezcla(-1.55+.62*c,-1.05,v)+.10*g,-.7*v);return p
 },
 /** Aterrizaje de héroe con el puño en el suelo. a=0 recién golpeado, 1 levanta la mirada. */
 golpe(a,t,p=pose()){
  p.fill(0);pon(p,{y:-1.17+.02*sin(t*1.5),inclina:.42,cinturaX:.44,cinturaY:.16,cinturaZ:-.12,pechoX:.36,pechoY:.30,pechoZ:-.10,cuelloX:-.25,cabezaX:mezcla(.10,-.92,a),cabezaY:mezcla(-.1,-.52,a),cabezaZ:mezcla(.1,-.12,a)+.02*sin(t),turbina:t*1.2,
   hombroXD:1.36,hombroZD:.10,codoD:.17,punoD:1,munecaXD:.1,hombroXI:-1.42,hombroZI:1.0,hombroYI:.2,codoI:.34,punoI:.15,munecaXI:-.3});
  pierna(p,'I',.78,-.44,-.42-.0,.16);pierna(p,'D',-.86,-.56,-1.35,.12);p[K.pieI]=.0-(p[K.musloXI]-p[K.rodillaI])-.42;return p
 },
 vuela(t,p=pose()){
  p.fill(0);pon(p,{inclina:1.12+.05*sin(t*2),cinturaX:-.12,pechoX:-.16,cuelloX:-.35,cabezaX:-.62,cabezaZ:.08*sin(t*1.4),turbina:t*7,hombroXD:3.0,hombroZD:.14,codoD:.08,punoD:1,hombroXI:-.35,hombroZI:.42,codoI:.5,punoI:.8});
  pierna(p,'I',-.22+.1*sin(t*5),-1.5,-1.1,.05);pierna(p,'D',.28-.1*sin(t*5),-1.28,-1.0,.05);return p
 },
 saluda(t,p=pose()){P.quieto(t,p);return pon(p,{hombroXD:.35,hombroZD:2.35+.06*sin(t*5),hombroYD:-.2,codoD:.55+.42*sin(t*5),munecaYD:0,punoD:.02,pechoZ:.07,cinturaZ:.05,cabezaZ:-.14+.04*sin(t*2.5)})},
 /** Sostiene y observa el planeta: una mano adelante, dedos abiertos. */
 dirige(t,p=pose()){P.quieto(t,p);return pon(p,{hombroXD:1.42+.10*sin(t*1.1),hombroZD:.30+.12*sin(t*.9),codoD:.42+.12*sin(t*1.3),punoD:.10+.12*sin(t*1.7),munecaXD:-.35,hombroXI:.30,hombroZI:.36,codoI:.95,punoI:.5,pechoY:.16,cabezaX:-.05})}
};
// ---------- ojos ----------
export const OJO={redondo:0,feliz:1,equis:2,espiral:3,aprieta:4,decidido:5,sorpresa:6};
const LENTE_V='out vec2 q;out vec3 N,V;void main(){q=position.xy;vec4 m=modelViewMatrix*vec4(position,1.);N=normalMatrix*normal;V=-m.xyz;gl_Position=projectionMatrix*m;}';
const LENTE_F=`in vec2 q;in vec3 N,V;out vec4 c;
uniform float t,luz,abre,mezcla,lado;uniform int a,b;uniform vec2 mira;uniform vec3 tono;
float seg(vec2 p,vec2 u,vec2 v){vec2 k=v-u;return length(p-u-k*clamp(dot(p-u,k)/dot(k,k),0.,1.));}
// Distancia a cada gesto; negativa por dentro.
float gesto(int k,vec2 p){
 if(k==1){vec2 u=p+vec2(0,.34);return max(abs(length(u)-.60)-.155,-u.y-.02);}
 if(k==2)return min(seg(p,vec2(-.48),vec2(.48)),seg(p,vec2(-.48,.48),vec2(.48,-.48)))-.145;
 if(k==3){float r=length(p),h=atan(p.y,p.x*lado)-t*7.;float s=abs(fract(r*3.1-h/6.28318)-.5)/3.1;return max(s-.075,r-.86);}
 if(k==4){vec2 u=vec2(p.x*lado,p.y);return min(seg(u,vec2(.42,.42),vec2(-.34,0)),seg(u,vec2(-.34,0),vec2(.42,-.42)))-.14;}
 if(k==5)return max(length(p)-.90,(p.y-.30)*.9+p.x*lado*.42);
 if(k==6)return length(p)-.97;
 return length(p)-.90;}
void main(){
 vec2 p=q/.232;vec3 n=normalize(N),v=normalize(V);
 vec2 u=vec2(p.x,p.y/max(.03,abre));
 float d=mix(gesto(a,u),gesto(b,u),mezcla)*mix(max(.25,abre),1.,.3);
 float f=fwidth(d)+.012,on=1.-smoothstep(-f,f,d);
 float nucleo=exp(-dot(p-mira*.34,p-mira*.34)*1.7),borde=smoothstep(-.34,0.,d);
 vec3 enc=mix(tono*1.7,vec3(1.9,2.25,2.15),clamp(nucleo*1.15,0.,1.))*(1.-.30*borde);
 vec3 r=reflect(-v,n);float vid=pow(max(0.,dot(r,normalize(vec3(-.45,.7,.55)))),60.),fr=pow(1.-max(0.,dot(n,v)),4.);
 vec3 apagado=vec3(.006,.016,.018)+tono*.05*luz*exp(-max(d,0.)*3.5);
 c=vec4(mix(apagado,enc,on*luz)+vec3(.8,.9,.95)*vid*.55+vec3(.10,.22,.24)*fr,1.);}`;
// ---------- armado ----------
const PADRE={cintura:'cadera',pecho:'cintura',cuello:'pecho',cabeza:'cuello',turbina:'cabeza',brazo:'pecho',antebrazo:'brazo',mano:'antebrazo',falange:'mano',yema:'falange',pulgar:'mano',muslo:'cadera',espinilla:'muslo',pie:'espinilla'};
export async function cargarRobot(base,avisa=()=>{}){
 const gl=new GLTFLoader();gl.setMeshoptDecoder(MeshoptDecoder);
 const tl=new THREE.TextureLoader();let listos=0;const cuenta=x=>{avisa(++listos/7);return x};
 const tex=async(n,color)=>{const t=await tl.loadAsync(base+n+'.webp');t.flipY=false;t.colorSpace=color?THREE.SRGBColorSpace:THREE.NoColorSpace;t.anisotropy=8;return cuenta(t)};
 const [g,cc,co,cn,uc,uo,un]=await Promise.all([gl.loadAsync(base+'robot.glb').then(cuenta),tex('cabeza_color',1),tex('cabeza_orm'),tex('cabeza_normal'),tex('cuerpo_color',1),tex('cuerpo_orm'),tex('cuerpo_normal')]);
 const mat=(map,orm,normalMap)=>new THREE.MeshStandardMaterial({map,aoMap:orm,roughnessMap:orm,metalnessMap:orm,normalMap,roughness:1,metalness:1,envMapIntensity:1});
 const mCabeza=mat(cc,co,cn),mCuerpo=mat(uc,uo,un),piezas={};
 g.scene.updateMatrixWorld(true);
 g.scene.traverse(o=>{if(o.isMesh){let n=o;while(n&&!(n.name in PADRE)&&n.name!=='cadera')n=n.parent;if(n)piezas[n.name]={malla:o,en:n.getWorldPosition(new THREE.Vector3)}}});
 const grupo=new THREE.Group(),raiz=new THREE.Group(),nodos={};grupo.add(raiz);raiz.rotation.order='YXZ';
 const crea=(n,clave,padre,enPadre)=>{
  const o=new THREE.Group(),m=piezas[n].malla,k=new THREE.Mesh(m.geometry,n==='cabeza'||n==='turbina'?mCabeza:mCuerpo);
  // el compresor guarda una escala por pieza
  m.updateWorldMatrix(true,false);k.matrixAutoUpdate=false;k.matrix.copy(m.matrixWorld).premultiply(new THREE.Matrix4().makeTranslation(piezas[n].en.clone().negate()));
  k.castShadow=k.receiveShadow=true;o.add(k);o.position.copy(piezas[n].en).sub(enPadre);padre.add(o);nodos[clave]=o;return o
 };
 crea('cadera','cadera',raiz,new THREE.Vector3);
 for(const n of ['cintura','pecho','cuello'])crea(n,n,nodos[PADRE[n]],piezas[PADRE[n]].en);
 // la cabeza gira desde la nuca, no desde su centro
 const nuca=new THREE.Vector3(0,4.52,-.06),eje=new THREE.Group();eje.position.copy(nuca).sub(piezas.cuello.en);nodos.cuello.add(eje);nodos.eje=eje;
 crea('cabeza','cabeza',eje,nuca);nodos.cuello.rotation.order='XYZ';eje.rotation.order='YXZ';
 const lados={I:1,D:-1};
 for(const l in lados)for(const[ini,cadena]of[['pecho',['brazo','antebrazo','mano','falange','yema']],['cadera',['muslo','espinilla','pie']],['cabeza',['turbina']]]){
  const espejo=new THREE.Group();espejo.scale.x=lados[l];nodos[ini].add(espejo);let padre=espejo,en=piezas[ini].en;
  for(const n of cadena){padre=crea(n,n+l,padre,en);en=piezas[n].en}
  if(ini==='pecho')crea('pulgar','pulgar'+l,nodos['mano'+l],piezas.mano.en);
  for(const n of ['brazo','muslo'])if(nodos[n+l])nodos[n+l].rotation.order='XZY'
 }
 // ojos y luz del pecho
 const disco=new THREE.CircleGeometry(.236,48);{const p=disco.attributes.position;for(let i=0;i<p.count;i++){const r=Math.hypot(p.getX(i),p.getY(i))/.236;p.setZ(i,.050*(1-r*r))}disco.computeVertexNormals()}
 const u={t:{value:0},luz:{value:1},abre:{value:1},mezcla:{value:0},a:{value:0},b:{value:0},mira:{value:new THREE.Vector2},tono:{value:new THREE.Color(.10,.88,.80)}};
 const lente=lado=>new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,vertexShader:LENTE_V,fragmentShader:LENTE_F,uniforms:{...u,lado:{value:lado}}});
 const ojos=[1,-1].map(s=>{const m=new THREE.Mesh(disco,lente(-s)),d=new THREE.Vector3(s*.4835,.035,.8745);m.position.set(d.x*1.02,d.y*.985,d.z).multiplyScalar(.973);m.rotation.set(-.03,s*.45,0,'YXZ');nodos.cabeza.add(m);return m});
 const nucleo=new THREE.Mesh(new THREE.CircleGeometry(.094,32),new THREE.MeshBasicMaterial({color:new THREE.Color(.3,2.1,1.85)}));nucleo.position.set(0,.440,.497);nucleo.rotation.x=-.12;nodos.pecho.add(nucleo);
 // resorte del gag: solo se ve cuando la cabeza salta
 const vueltas=8,helice=new (class extends THREE.Curve{getPoint(k,v=new THREE.Vector3){const a=k*vueltas*2*PI,r=.105;return v.set(cos(a)*r,k,sin(a)*r)}});
 const tubo=new THREE.TubeGeometry(helice,220,.021,7),acero=new THREE.MeshStandardMaterial({color:0x9aa3a6,metalness:1,roughness:.24});
 {const p=tubo.attributes.position,n=tubo.attributes.normal;tubo.setAttribute('centro',new THREE.BufferAttribute(Float32Array.from({length:p.count},(_,i)=>p.getY(i)-n.getY(i)*.021),1))}
 const alto={value:.1};acero.onBeforeCompile=s=>{s.uniforms.alto=alto;s.vertexShader='uniform float alto;attribute float centro;\n'+s.vertexShader.replace('#include <begin_vertex>','vec3 transformed=position;transformed.y=centro*alto+(position.y-centro);')};
 const resorte=new THREE.Mesh(tubo,acero);resorte.position.set(0,.52,-.03);resorte.castShadow=true;resorte.frustumCulled=false;resorte.visible=false;nodos.cuello.add(resorte);
 // zonas de clic
 const zona=new THREE.Mesh(new THREE.SphereGeometry(1.1,12,8),new THREE.MeshBasicMaterial),tronco=new THREE.Mesh(new THREE.CapsuleGeometry(.75,2.2,2,8),zona.material);zona.material.visible=false;nodos.cabeza.add(zona);nodos.cintura.add(tronco);
 const base0=nodos.cadera.position.y,ejeY=eje.position.y;
 function aplica(p){
  const v=k=>p[K[k]],N=nodos;
  raiz.position.set(v('x'),0,v('z'));N.cadera.position.y=base0+v('y');
  raiz.rotation.set(0,v('gira'),0);N.cadera.rotation.set(v('inclina')+v('caderaX'),v('caderaY'),v('ladea')+v('caderaZ'));
  N.cintura.rotation.set(v('cinturaX'),v('cinturaY'),v('cinturaZ'));N.pecho.rotation.set(v('pechoX'),v('pechoY'),v('pechoZ'));
  N.cuello.rotation.x=v('cuelloX');eje.rotation.set(v('cabezaX'),v('cabezaY')+v('giroCabeza'),v('cabezaZ'));
  const r=v('resorte');eje.position.y=ejeY+max(-.10,r);resorte.visible=r>.02;alto.value=max(.05,r+.09);
  for(const l in lados){
   N['turbina'+l].rotation.x=v('turbina');
   N['brazo'+l].rotation.set(-v('hombroX'+l),v('hombroY'+l),v('hombroZ'+l));N['antebrazo'+l].rotation.x=-v('codo'+l);
   N['mano'+l].rotation.set(-v('munecaX'+l),v('munecaY'+l),0);const f=v('puno'+l);N['falange'+l].rotation.x=-1.25*f;N['yema'+l].rotation.x=-1.35*f;N['pulgar'+l].rotation.set(-.55*f,0,.75*f);
   N['muslo'+l].rotation.set(-v('musloX'+l),0,v('musloZ'+l));N['espinilla'+l].rotation.x=v('rodilla'+l);N['pie'+l].rotation.set(-v('pie'+l),0,-v('musloZ'+l))
  }
 }
 // ---------- gestos de los ojos ----------
 let parpadeo=1.4,cara=0,caraT=1;
 function gesticula(k){if(k===cara)return;u.a.value=cara;u.b.value=k;cara=k;caraT=0}
 function ojosAl(dt,t,mx,my,quieto){
  caraT=min(1,caraT+dt*9);u.mezcla.value=caraT;if(caraT>=1){u.a.value=cara;u.mezcla.value=0}
  u.t.value=t;u.mira.value.set(mx,-my);parpadeo-=dt;if(parpadeo<-.16)parpadeo=1.6+Math.random()*3.8;
  u.abre.value=quieto||cara!==0||parpadeo>0?1:max(.04,abs(1+parpadeo/.08))
 }
 return {grupo,raiz,nodos,ojos,zonas:[zona,tronco],aplica,gesticula,ojosAl,luz:u.luz,tono:u.tono,nucleo,materiales:[mCabeza,mCuerpo],get cara(){return cara}}
}
// ---------- gags: qué hace cuando le haces clic ----------
// Cada gag modifica la pose de ese instante y avisa sus sonidos. Dura lo que dice y vuelve solo.
export const GAGS=[
 {nombre:'resorte',dura:3.3,sonidos:[[0,'resorte'],[2.28,'encaja'],[2.75,'feliz']],humo:[[.02,'cuello'],[2.3,'cuello']],hace(p,t){ // la cabeza sale disparada como caja sorpresa
  const sube=t<2.28?(t<.16?(t/.16)**.6*1.55:1.15+rebote(t-.16,11,1.5)*.42):max(0,1.05*(1-((t-2.28)/.10)))-.10*exp(-(t-2.38)*7)*sin(max(0,t-2.38)*26);
  const en=suave(t,0,.12)*(1-suave(t,2.25,2.42)),sus=suave(t,.05,.2)*(1-suave(t,1.05,1.35)),busca=suave(t,1.25,1.6)*(1-suave(t,2.38,2.75)),empuja=suave(t,2.12,2.28)*(1-suave(t,2.45,2.8));
  p[K.resorte]+=sube;p[K.giroCabeza]+=2*PI*suave(t,.1,1.15);p[K.cabezaZ]+=en*.30*sin(t*8.5)*exp(-t*.7);p[K.cabezaX]+=en*(.12*sin(t*6.1)-.05)+.16*exp(-max(0,t-2.36)*6)*(t>2.36);
  for(const[l,s]of[['I',1],['D',-1]]){
   p[K['hombroZ'+l]]+=sus*(1.15+.22*sin(t*24+s))+busca*.62-empuja*.12;p[K['hombroX'+l]]+=busca*2.35+empuja*.18;p[K['codo'+l]]+=sus*.4+busca*(.62+.2*sin(t*9+s*1.5));p[K['puno'+l]]=mezcla(p[K['puno'+l]],.05,max(sus,busca))}
  p[K.y]+=-.10*exp(-t*5)*sin(t*20)-empuja*.10;p[K.turbina]+=t*18*en;return t<1.15?OJO.sorpresa:t<2.3?OJO.redondo:t<2.5?OJO.aprieta:OJO.feliz}},
 {nombre:'estornudo',dura:2.6,sonidos:[[0,'estornudo']],humo:[[.93,'boca',1]],hace(p,t){ // ah... ah... ¡chís!
  const a=suave(t,0,.85)*(1-suave(t,.88,.95)),b=t>.9?exp(-(t-.9)*3.1):0,j=t>.9?rebote(t-.9,15,4.2):0;
  p[K.cabezaX]+=-.52*a+.62*b*suave(t,.9,.98);p[K.pechoX]+=-.22*a+.30*b;p[K.cinturaX]+=-.12*a+.24*b;p[K.y]+=.03*a-.16*b;p[K.resorte]+=.22*max(0,j)*(t>.9);p[K.cabezaZ]+=.07*a*sin(t*26)*a;p[K.turbina]+=t>.9?(1-exp(-(t-.9)*1.6))*26:0;
  for(const l of ['I','D']){p[K['hombroX'+l]]+=.55*a-.95*b;p[K['hombroZ'+l]]+=.25*a+.35*b;p[K['codo'+l]]+=.75*a}
  const lim=suave(t,1.55,1.8)*(1-suave(t,2.2,2.55));p[K.hombroXD]+=lim*1.75;p[K.codoD]+=lim*1.55;p[K.hombroYD]+=-lim*.5;p[K.cabezaZ]+=lim*.10*sin(t*16);return t<.86?OJO.aprieta:t<1.5?OJO.aprieta:OJO.redondo}},
 {nombre:'mareo',dura:3.4,sonidos:[[0,'mareo'],[2.75,'feliz']],humo:[],hace(p,t){ // cosquillas: le da vueltas la cabeza y se marea
  const e=suave(t,0,.2)*(1-suave(t,2.5,2.95)),v=t<1.5?6*PI*suave(t,0,1.5):6*PI,s=2*PI*.95*t;
  p[K.giroCabeza]+=v;p[K.cabezaZ]+=e*.26*sin(s);p[K.cabezaX]+=e*.16*cos(s);p[K.cinturaZ]+=e*.17*sin(s+.8);p[K.pechoX]+=e*.12*cos(s+.8);p[K.ladea]+=e*.05*sin(s+1.6);p[K.y]-=e*.05;p[K.turbina]+=t*12;
  for(const[l,q]of[['I',1],['D',-1]]){p[K['hombroZ'+l]]+=e*(.72+.28*sin(s+q));p[K['hombroX'+l]]+=e*.35*cos(s+q);p[K['codo'+l]]+=e*.35;p[K['puno'+l]]*=1-e*.8}
  return t<2.72?OJO.espiral:OJO.feliz}}
];
