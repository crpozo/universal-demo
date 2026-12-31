// El planeta: roca apagada que se enciende con las pisadas, se rompe con el golpe y termina automatizado.
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {suave,mezcla} from './robot.js';
export const RADIO=30;
const {sin,cos,PI,min,max,abs,sqrt,atan2,acos,floor}=Math,V3=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z);
export function azar(s){return()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
// ruido de valor en 3D, igual para la forma y para lo que se apoya en ella
const H=(x,y,z)=>{const s=sin(x*127.1+y*311.7+z*74.7)*43758.5453;return s-floor(s)};
function ruido(x,y,z){const i=floor(x),j=floor(y),k=floor(z);x-=i;y-=j;z-=k;const u=x*x*(3-2*x),v=y*y*(3-2*y),w=z*z*(3-2*z),m=mezcla;
 return m(m(m(H(i,j,k),H(i+1,j,k),u),m(H(i,j+1,k),H(i+1,j+1,k),u),v),m(m(H(i,j,k+1),H(i+1,j,k+1),u),m(H(i,j+1,k+1),H(i+1,j+1,k+1),u),v),w)*2-1}
export const fbm=(x,y,z,o=4)=>{let s=0,a=.5;for(let i=0;i<o;i++){s+=a*ruido(x,y,z);x=x*2.03+7.1;y=y*2.03+3.7;z=z*2.03+1.9;a*=.5}return s};
/** Material de roca: normal y color proyectados por los tres ejes, sin costuras. `extra` añade luz propia en GLSL. */
export function roca(tex,{color=0x8b9092,oscuro=0x1b2022,escala=.16,fuerza=1,rug=.9,metal=.0,uniforms={},cabeza='',emite='',vertice='',verticeCab=''}={}){
 const m=new THREE.MeshStandardMaterial({roughness:rug,metalness:metal,color:0xffffff,envMapIntensity:.55}),u={roca:{value:tex},escR:{value:escala},fuR:{value:fuerza},cA:{value:new THREE.Color(color)},cB:{value:new THREE.Color(oscuro)},...uniforms};m.userData.u=u;
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,u);
  s.vertexShader='out vec3 pR,nR;out mat3 mR;\n'+verticeCab+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
   vec3 eR=vec3(1);mat3 iR=mat3(1);
   #ifdef USE_INSTANCING
   iR=mat3(instanceMatrix);eR=vec3(length(iR[0]),length(iR[1]),length(iR[2]));iR=mat3(iR[0]/eR.x,iR[1]/eR.y,iR[2]/eR.z);
   #endif
   pR=position*eR;nR=normal;mR=normalMatrix*iR;
   #ifdef USE_INSTANCING
   pR+=instanceMatrix[3].yzx*.37;
   #endif
   ${vertice}`);
  s.fragmentShader='in vec3 pR,nR;in mat3 mR;uniform sampler2D roca;uniform float escR,fuR;uniform vec3 cA,cB;float altR;vec3 nuR;\n'+cabeza+s.fragmentShader.replace('#include <map_fragment>',`
   vec3 wR=pow(abs(normalize(nR)),vec3(6.));wR/=wR.x+wR.y+wR.z;vec3 qR=pR*escR;
   vec3 tx=texture(roca,qR.zy).xyz,ty=texture(roca,qR.xz).xyz,tz=texture(roca,qR.xy).xyz;altR=dot(wR,vec3(tx.z,ty.z,tz.z));
   vec2 ax=(tx.xy*2.-1.)*fuR,ay=(ty.xy*2.-1.)*fuR,az=(tz.xy*2.-1.)*fuR;vec3 bR=normalize(nR);
   nuR=normalize(mR*normalize(bR+wR.x*vec3(0,ax.y,ax.x)+wR.y*vec3(ay.x,0,ay.y)+wR.z*vec3(az,0)));
   float amp=texture(roca,qR.xz*.13+.3).z*.5+texture(roca,qR.zy*.11).z*.5;
   diffuseColor.rgb*=mix(cB,cA,smoothstep(.12,.88,altR))*(.62+.76*amp);`)
   .replace('#include <roughnessmap_fragment>','float roughnessFactor=roughness*mix(1.05,.72,smoothstep(.45,.9,altR));')
   .replace('#include <normal_fragment_maps>','normal=nuR*faceDirection;')
   .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n'+emite)};
 m.customProgramCacheKey=()=>emite+cabeza+vertice+verticeCab;return m
}
/** Piedra tallada: una esfera recortada por planos al azar. */
export function piedra(semilla,detalle=20,planos=17,aspero=.05){
 const r=azar(semilla),n=[];for(let i=0;i<planos;i++){const d=V3(r()-.5,r()-.5,r()-.5).normalize();n.push([d,.62+.38*r()])}
 const est=V3(.75+.5*r(),.75+.5*r(),.75+.5*r());let g=cuboEsfera(detalle);const p=g.attributes.position,d=V3();
 for(let i=0;i<p.count;i++){d.fromBufferAttribute(p,i);let a=1.4;for(const[k,h]of n){const c=d.dot(k);if(c>.05)a=min(a,h/c)}a*=1+aspero*fbm(d.x*3+semilla,d.y*3,d.z*3,4)*2;p.setXYZ(i,d.x*a*est.x,d.y*a*est.y,d.z*a*est.z)}
 g.computeVertexNormals();return g
}
export function cuboEsfera(n){
 const P=[],I=[],t=i=>Math.tan((i/n-.5)*PI/2),mapa=new Map;
 const v=(a,b,c)=>{const l=sqrt(a*a+b*b+c*c);a/=l;b/=l;c/=l;const k=`${Math.round(a*1e4)},${Math.round(b*1e4)},${Math.round(c*1e4)}`;let i=mapa.get(k);if(i===undefined){i=P.length/3;P.push(a,b,c);mapa.set(k,i)}return i};
 for(const f of [(a,b)=>[1,b,-a],(a,b)=>[-1,b,a],(a,b)=>[a,1,-b],(a,b)=>[a,-1,b],(a,b)=>[a,b,1],(a,b)=>[-a,b,-1]]){
  const g=[];for(let j=0;j<=n;j++)for(let i=0;i<=n;i++)g.push(v(...f(t(i),t(j))));
  for(let j=0;j<n;j++)for(let i=0;i<n;i++){const a=j*(n+1)+i;I.push(g[a],g[a+1],g[a+n+2],g[a],g[a+n+2],g[a+n+1])}}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setIndex(I);return g
}
// ---------- terreno ----------
const PISTA=3.0;
const crateres=(()=>{const r=azar(4),c=[];while(c.length<44){const d=V3(r()-.5,r()-.5,r()-.5).normalize(),a=.045+.16*r()**2.4;if(abs(d.z)*RADIO-a*RADIO*1.5>PISTA)c.push([d,a])}return c})();
export function altura(d){
 const lejos=suave(abs(d.z)*RADIO,PISTA*.55,PISTA*1.9);let h=fbm(d.x*3.1+4,d.y*3.1,d.z*3.1,5)*1.9*lejos+fbm(d.x*13,d.y*13,d.z*13,2)*.10;
 for(const[c,a]of crateres){const k=acos(min(1,max(-1,c.dot(d))))/a;if(k<1.7)h+=(k<1?-.95*(1-k*k)**1.1+.42*k**6:.42*Math.exp(-(k-1)*5.5))*a*7}
 return h
}
export const sobre=(d,extra=0)=>d.clone().multiplyScalar(RADIO+altura(d)+extra);
export function crearPlaneta(tex,humo){
 const grupo=new THREE.Group(),r=azar(21);
 const u={onda:{value:0},vida:{value:0},t:{value:0},impacto:{value:V3(0,1,0)},grieta:{value:0},cima:{value:0},paso:{value:0},corre:{value:0},pulso:{value:0},menta:{value:new THREE.Color(.10,.95,.80)},ambar:{value:new THREE.Color(1.,.40,.10)}};
 const COMUN='uniform float onda,vida,t,grieta,cima,corre,pulso;uniform vec3 impacto,menta,ambar;\n';
 // suelo
 const g=cuboEsfera(118);{const p=g.attributes.position,d=V3();for(let i=0;i<p.count;i++){d.fromBufferAttribute(p,i);const h=RADIO+altura(d);p.setXYZ(i,d.x*h,d.y*h,d.z*h)}g.computeVertexNormals()}
 const suelo=new THREE.Mesh(g,roca(tex,{color:0x7d8a90,oscuro:0x12191d,escala:.105,fuerza:1.05,rug:.96,uniforms:u,cabeza:COMUN+`
  float rR(vec2 p){return texture(roca,p).z;}
  float rS(vec2 p){return textureLod(roca,p,4.).z;}
  vec3 brasa(vec3 p){
   vec3 d=normalize(p),e=vec3(0);float a=acos(clamp(dot(d,impacto),-1.,1.));
   // pisadas de luz: quedan marcadas detrás del robot y se apagan
   float f=atan(d.x,d.y)+cima;f=mod(f+3.14159,6.28318)-3.14159;float s=-f*30.;
   if(corre>0.&&s>-.6&&s<26.){float an=atan(d.x,d.y)*30.,c=an/1.8,i=floor(c),lz=(mod(i,2.)<.5?1.:-1.)*.42;vec2 q=vec2((fract(c)-.5)*1.8/.62,(p.z-lz)/.30);float h=length(q);
    float ap=exp(-max(s,0.)*.12)*smoothstep(-.5,.1,s)*corre;e+=menta*ap*(2.6*smoothstep(1.,.72,h)*(.35+.65*smoothstep(.15,.8,h))+.20*exp(-h*.9)+.05*exp(-abs(p.z)*.7));}
   // grietas del golpe
   if(grieta>0.&&a<.62){vec3 x=normalize(cross(impacto,vec3(.13,.2,1.))),y=cross(impacto,x);vec2 q=vec2(dot(d,x),dot(d,y));float an=atan(q.y,q.x),R=length(q)*30.;
    float w=(rS(q*2.3)-.5)*2.2+(rS(q*5.)-.5)*.30,sec=an*1.9099+w*min(1.,R*.22);float z=abs(fract(sec)-.5)*2.*R*.5236;float an2=abs(fract(sec*2.+.31)-.5)*R*.5236;
    float lim=grieta*13.*(.55+.6*fract(sin(floor(sec)*17.3)*91.7));float en=smoothstep(lim,lim*.45,R);float l=max((1.-smoothstep(.0,.10+.16*en,z))*en,(1.-smoothstep(0.,.05+.08*en,an2))*en*smoothstep(1.4,3.,R)*.8);
    float an3=abs(R-3.1-w*2.6);l=max(l,(1.-smoothstep(0.,.13,an3))*en*.9);
    l/=1.+max(0.,fwidth(R)-.02)*9.;vec3 cal=mix(ambar,menta,smoothstep(.05,.6,onda));e+=cal*(l*7.*(.8+.2*sin(t*2.+R))+.42*exp(-R*.42)*grieta+.10*en*exp(-z*1.6));}
   // frente de la ola que despierta al planeta
   float fr=a-onda*1.06;e+=menta*(exp(-fr*fr*190.)*1.7*step(.001,onda)*(1.-smoothstep(2.7,3.2,onda)));
   // brillo de ciudad en lo ya despierto
   float on=smoothstep(.02,-.25,fr)*step(.001,onda);float n=rR(p.xz*.021+.2)*rR(p.zy*.026+.6);e+=menta*on*(.030+.42*smoothstep(.28,.50,n))*(.8+.2*sin(t*1.3+n*40.))*(1.+pulso*1.6);
   // luces de ciudad: puntos en una rejilla sobre la cara dominante
   vec3 ab=abs(d);vec2 g2=(ab.x>ab.y&&ab.x>ab.z?p.yz:ab.y>ab.z?p.xz:p.xy)*2.6;vec2 id=floor(g2);float z1=fract(sin(dot(id,vec2(12.98,78.23)))*43758.5),z2=fract(z1*91.7);vec2 c2=fract(g2)-.5-(vec2(z2,fract(z2*37.))-.5)*.6;
   float dens=smoothstep(.20,.46,n);float pt=smoothstep(.16,.03,length(c2))*step(1.-dens*.62,z1)/(1.+max(0.,fwidth(g2.x)-.12)*7.);e+=on*pt*mix(menta,vec3(1.,.66,.30),step(.55,z2))*(2.4+1.6*sin(t*(1.+z2*2.)+z1*50.))*(1.+pulso);
   return e;}\n`,emite:`{vec3 bz=brasa(pR);float aD=acos(clamp(dot(normalize(pR),impacto),-1.,1.));diffuseColor.rgb*=mix(vec3(1.),vec3(.34,.62,.64),smoothstep(.02,-.4,aD-onda*1.06)*step(.001,onda));totalEmissiveRadiance+=bz;}`}));
 suelo.material.userData.despierta=true;suelo.receiveShadow=true;grupo.add(suelo);
 // ---- red: nodos, tramos y arcos ----
 const nodos=[];for(let i=0;i<150;i++){const y=1-2*(i+.5)/150,a=i*2.399963,q=sqrt(1-y*y);const d=V3(cos(a)*q,y,sin(a)*q);d.x+=(r()-.5)*.12;d.y+=(r()-.5)*.12;d.z+=(r()-.5)*.12;d.normalize();if(abs(d.z)*RADIO<PISTA)d.z=(d.z<0?-1:1)*(PISTA+.6)/RADIO;nodos.push(d.normalize())}
 const pares=new Set;nodos.forEach((d,i)=>nodos.map((q,j)=>[d.dot(q),j]).sort((a,b)=>b[0]-a[0]).slice(1,4).forEach(([,j])=>pares.add(min(i,j)+'_'+max(i,j))));
 const cinta=(puntos,ancho,semilla,salida)=>{const n=puntos.length,b=salida.p.length/3;let largo=0;puntos.forEach((p,i)=>{const s=(puntos[min(n-1,i+1)]).clone().sub(puntos[max(0,i-1)]),l=s.cross(p).normalize().multiplyScalar(ancho);if(i)largo+=p.distanceTo(puntos[i-1]);
   for(const k of [-1,1]){salida.p.push(p.x+l.x*k,p.y+l.y*k,p.z+l.z*k);salida.d.push(k,i/(n-1),semilla,largo)}
   if(i<n-1){const a=b+i*2;salida.i.push(a,a+1,a+2,a+1,a+3,a+2)}})};
 const lin={p:[],d:[],i:[]},arc={p:[],d:[],i:[]};
 for(const k of pares){const[i,j]=k.split('_').map(Number),a=nodos[i],b=nodos[j],n=14,c=[],l=a.clone().cross(b).normalize().multiplyScalar((r()-.5)*.05);for(let q=0;q<=n;q++){const f=q/n,d=a.clone().lerp(b,f).addScaledVector(l,sin(f*PI)).normalize();c.push(sobre(d,.10))}cinta(c,.30,r(),lin)}
 const ciudades=[];{const w=nodos.map((d,i)=>i).sort(()=>r()-.5);for(const i of w){if(ciudades.length>=30)break;if(ciudades.every(j=>nodos[j].dot(nodos[i])<.90))ciudades.push(i)}}
 const rutas=[];for(let k=0;k<30;k++){const a=nodos[ciudades[k%ciudades.length]],b=nodos[ciudades[floor(r()*ciudades.length)]],an=a.angleTo(b);if(an<.25||an>1.75)continue;const alto=2.2+an*4.2,c=[];for(let q=0;q<=36;q++){const f=q/36,d=a.clone().lerp(b,f).normalize();c.push(sobre(d).setLength(RADIO+.4+alto*sin(PI*f)**.8))}cinta(c,.22,r(),arc);rutas.push([a,b,alto])}
 const geoC=o=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(o.p,3));g.setAttribute('dato',new THREE.Float32BufferAttribute(o.d,4));g.setIndex(o.i);return g};
 const luz=(frag,extra={})=>new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:u,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,
  vertexShader:'in vec4 dato;out vec4 q;out vec3 p;void main(){q=dato;p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:COMUN+'in vec4 q;in vec3 p;out vec4 c;void main(){float a=acos(clamp(dot(normalize(p),impacto),-1.,1.));float on=smoothstep(.02,-.18,a-onda*1.06);if(on<.004)discard;'+frag+'}',...extra});
 const red=new THREE.Mesh(geoC(lin),luz('float n=exp(-q.x*q.x*26.),h=exp(-q.x*q.x*3.5)*(1.-q.x*q.x);float s=fract(q.w*.10-t*(.35+.3*q.z)-q.z*7.);float pu=smoothstep(.80,1.,s)*(1.-smoothstep(.985,1.,s));c=vec4((menta*(n*1.05+h*.16)+vec3(.85,1.,.95)*pu*(n*4.+h*.5))*on*(1.+pulso),1.);'));
 const vuelos=new THREE.Mesh(geoC(arc),luz('float al=smoothstep(0.,1.,vida*1.6-.5-q.z*.35);float n=exp(-q.x*q.x*14.);float s=fract(q.y*.9-t*(.16+.12*q.z)-q.z*5.);float pu=smoothstep(.70,1.,s)*(1.-smoothstep(.992,1.,s));vec3 k=mix(menta,ambar*1.3,step(.72,q.z));c=vec4(k*n*(.16+pu*4.2*(1.+pulso))*al,1.);'));
 grupo.add(red,vuelos);
 // ---- ciudades ----
 const torre=mergeGeometries([[1,1,1,0,.5,0],[.72,.55,.72,0,1.25,0],[.34,.35,.34,0,1.68,0]].map(([a,b,c,x,y,z])=>new THREE.BoxGeometry(a,b,c).translate(x,y,z))),domo=mergeGeometries([new THREE.SphereGeometry(1,22,10,0,2*PI,0,PI/2),new THREE.CylinderGeometry(1.12,1.18,.16,24).translate(0,.05,0)]),antena=mergeGeometries([new THREE.CylinderGeometry(.03,.09,2,6).translate(0,1,0),new THREE.SphereGeometry(.13,8,6).translate(0,2.02,0),new THREE.CylinderGeometry(.34,.05,.16,14).rotateX(.7).translate(.12,1.35,.10)]);
 const casa=(tipo)=>{const m=new THREE.MeshStandardMaterial({color:tipo===1?0x4f8f8c:0x7d8784,roughness:tipo===1?.18:.55,metalness:tipo===2?.8:.12,envMapIntensity:.8});
  m.onBeforeCompile=s=>{Object.assign(s.uniforms,u);s.vertexShader='out vec3 pc;out float sc;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\npc=position;sc=fract(instanceMatrix[3].x*3.7+instanceMatrix[3].z*1.3);');
   s.fragmentShader='uniform float t,pulso;uniform vec3 menta,ambar;in vec3 pc;in float sc;\n'+s.fragmentShader.replace('#include <emissivemap_fragment>',tipo===0?'{vec2 w=vec2((abs(pc.x)>abs(pc.z)?pc.z:pc.x)*5.,pc.y*7.);vec2 f=abs(fract(w)-.5),id=floor(w);float az=fract(sin(dot(id,vec2(12.9,78.2))+sc*91.)*4375.5);float v=step(f.x,.30)*step(f.y,.26)*step(.42,az)*step(pc.y,1.5);totalEmissiveRadiance+=mix(menta,vec3(1.,.72,.38),step(.66,az))*v*(1.7+1.2*pulso)*(.75+.25*sin(t*(1.+az*2.)+az*30.));totalEmissiveRadiance+=menta*step(1.84,pc.y)*3.;}'
    :tipo===1?'{float g=min(abs(fract(atan(pc.z,pc.x)*1.9099)-.5),abs(fract(pc.y*4.)-.5));totalEmissiveRadiance+=menta*(.22+1.3*smoothstep(.46,.5,max(abs(fract(atan(pc.z,pc.x)*1.9099)-.5),abs(fract(pc.y*4.)-.5))))*(1.+pulso);}':'{totalEmissiveRadiance+=ambar*step(1.88,pc.y)*5.*(.5+.5*sin(t*3.+sc*40.));}')};m.customProgramCacheKey=()=>'casa'+tipo;return m};
 const obras=[[],[],[]],arriba=V3(0,1,0);
 ciudades.forEach(i=>{const c=nodos[i],n=9+floor(r()*8),t1=V3().crossVectors(c,V3(.3,.8,.5)).normalize(),t2=V3().crossVectors(c,t1);
  for(let k=0;k<n;k++){const a=r()*2*PI,R=(.5+3.*sqrt(r()))*(k?1:.1),d=c.clone().multiplyScalar(RADIO).addScaledVector(t1,cos(a)*R).addScaledVector(t2,sin(a)*R).normalize();if(abs(d.z)*RADIO<PISTA-.4)continue;
   const tipo=k===1?1:r()<.12?2:r()<.12?1:0,alto=tipo===0?(.55+1.5*r()**2)*(1.35-.26*R):tipo===1?.55+.4*r():1.+r()*.6,an=tipo===0?.42+.34*r():tipo===1?alto:alto;
   obras[tipo].push({p:sobre(d,-.12),q:new THREE.Quaternion().setFromUnitVectors(arriba,d).multiply(new THREE.Quaternion().setFromAxisAngle(arriba,r()*PI)),e:V3(an,alto,an),d,z:r()})}});
 const edif=[torre,domo,antena].map((g,k)=>{const m=new THREE.InstancedMesh(g,casa(k),obras[k].length);m.frustumCulled=false;grupo.add(m);return m});
 let ondaPrev=-1;const M=new THREE.Matrix4,E=V3();
 function construye(onda){if(abs(onda-ondaPrev)<.001)return;ondaPrev=onda;obras.forEach((l,k)=>{l.forEach((o,i)=>{const a=o.d.angleTo(u.impacto.value),f=max(0,min(1,(onda*1.06-a-.05-o.z*.22)/.30)),s=f<=0?0:1+sin(f*PI*1.6)*.35*(1-f)-(1-f)**3;M.compose(o.p,o.q,E.copy(o.e).multiplyScalar(max(1e-4,s)));edif[k].setMatrixAt(i,M)});edif[k].instanceMatrix.needsUpdate=true;edif[k].visible=onda>.02})}
 // ---- órbitas: anillos, satélites y carga ----
 const orbita=new THREE.Group();grupo.add(orbita);
 const anillos=[[RADIO*1.27,.5,.20,.10],[RADIO*1.42,-.62,-.25,.07]].map(([R,ix,iz,an])=>{const m=new THREE.Mesh(new THREE.TorusGeometry(R,an,6,220),new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:u,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,vertexShader:'out vec2 q;void main(){q=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:COMUN+'in vec2 q;out vec4 c;void main(){float k=smoothstep(q.x-.02,q.x,vida*1.5-.45);float s=fract(q.x*5.-t*.10);c=vec4(menta*(.28+2.6*smoothstep(.75,1.,s))*k*(1.+pulso),1.);}'}));m.rotation.set(PI/2+ix,iz,0);orbita.add(m);return m});
 const metal=new THREE.MeshStandardMaterial({color:0xcfc8b6,metalness:.7,roughness:.35}),panel=new THREE.MeshStandardMaterial({color:0x0c4a50,metalness:.6,roughness:.25,emissive:0x0a5a55,emissiveIntensity:.7});
 const sat=[0,1,2,3,4,5].map(k=>{const s=new THREE.Group(),c=new THREE.Mesh(new THREE.CylinderGeometry(.42,.42,1.1,10),metal),f=new THREE.Mesh(new THREE.SphereGeometry(.17,10,8),new THREE.MeshBasicMaterial({color:new THREE.Color(.4,3.2,2.8)}));f.position.y=.72;s.add(c,f);for(const l of [-1,1]){const p=new THREE.Mesh(new THREE.BoxGeometry(1.9,.05,.85),panel);p.position.x=l*1.45;s.add(p)}s.scale.setScalar(1.15);(anillos[k%2]).add(s);return s});
 const carga=new THREE.InstancedMesh(new THREE.BoxGeometry(.34,.34,.34),new THREE.MeshStandardMaterial({color:0xe6b06a,emissive:0xff8a2a,emissiveIntensity:.9,roughness:.5}),rutas.length*2);carga.frustumCulled=false;grupo.add(carga);
 // ---- atmósfera ----
 const aire=new THREE.Mesh(new THREE.SphereGeometry(RADIO*1.18,72,48),new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:{...u,fuerza:{value:1},centro:{value:V3()},sol:{value:V3(-.45,.75,.35).normalize()}},transparent:true,depthWrite:false,side:THREE.BackSide,blending:THREE.AdditiveBlending,
  vertexShader:'out vec3 w;void main(){w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}',
  fragmentShader:`in vec3 w;out vec4 c;uniform float vida,fuerza,pulso;uniform vec3 centro,sol,menta;
  void main(){vec3 d=normalize(w-cameraPosition),o=cameraPosition-centro;float b=dot(o,d),h=sqrt(max(0.,dot(o,o)-b*b))/30.;if(b>0.)h=length(o)/30.;
   vec3 n=normalize(o-b*d);float s=.30+.70*smoothstep(-.5,.9,dot(n,sol));float x=max(0.,h-.985);
   float g=exp(-x*11.)*.55+exp(-x*34.)*1.25;g*=1.-smoothstep(.10,.185,x);
   vec3 k=mix(vec3(.16,.42,.60),mix(vec3(.10,.75,.78),menta,.4),vida);c=vec4((k*g*1.5+vec3(.75,.95,1.)*exp(-x*60.)*.9)*s*fuerza*(1.+pulso*.4),1.);}`}));
 aire.renderOrder=-1;
 return {grupo,aire,u,suelo,actualiza(t,dt,onda,vida,mundo){
  u.t.value=t;u.onda.value=onda;u.vida.value=vida;construye(onda);red.visible=onda>.01;vuelos.visible=vida>.2;orbita.visible=vida>.25;aire.material.uniforms.centro.value.setFromMatrixPosition(mundo);
  const s=suave(vida,.45,.85);sat.forEach((o,k)=>{const R=RADIO*(k%2?1.42:1.27),a=k*2.1+t*(k%2?-.10:.13);o.position.set(cos(a)*R,sin(a)*R,0);o.rotation.set(0,t*.3,a);o.scale.setScalar(1.15*s+.0001)});
  carga.visible=vida>.35;if(carga.visible){const q=new THREE.Quaternion,p=V3();rutas.forEach(([a,b,h],i)=>{for(let k=0;k<2;k++){const f=(t*.055*(1+(i%5)*.13)+i*.37+k*.5)%1;p.copy(a).lerp(b,f).normalize().multiplyScalar(RADIO+.4+h*sin(PI*f)**.8);q.setFromAxisAngle(E.set(.3,1,.2).normalize(),t+i);const e=s*sin(PI*min(1,max(0,f)))**.3;M.compose(p,q,E.setScalar(max(1e-4,e)));carga.setMatrixAt(i*2+k,M)}});carga.instanceMatrix.needsUpdate=true}
 }}
}
// ---------- rocas y polvo del golpe ----------
export function crearGolpe(tex,humo){
 const grupo=new THREE.Group(),r=azar(33),u={calor:{value:V3()},foco:{value:V3()},t:{value:0}};
 const emite='{vec3 lz=foco-pM;float dl=length(lz);float dif=max(0.,dot(normalize((vec4(normal,0.)*viewMatrix).xyz),lz/dl));totalEmissiveRadiance+=diffuseColor.rgb*calor*(dif*.95+.05)/(1.+dl*dl*.035);}';
 const mat=()=>roca(tex,{color:0x9a9c9a,oscuro:0x17191a,escala:.36,fuerza:1.15,rug:.88,uniforms:u,cabeza:'uniform vec3 calor,foco;in vec3 pM;\n',emite,verticeCab:'out vec3 pM;\n',vertice:`vec4 wM=vec4(transformed,1.);
  #ifdef USE_INSTANCING
  wM=instanceMatrix*wM;
  #endif
  pM=(modelMatrix*wM).xyz;`}),mr=mat();
 // grandes, colocadas a mano: [x,y,z,tamaño] respecto del puño, con la cámara en +z
 const grandes=[[1.75,1.15,5.2,.40],[3.30,3.42,4.0,.27],[-4.6,4.2,-3.5,.95],[4.4,5.1,-2.6,.80],[1.3,5.9,-3.8,.62],[-3.6,.9,4.0,.30],[5.9,3.6,-1.8,.62],[-6.4,2.0,-1.0,.60],[2.2,.55,5.4,.24],[9.6,5.2,-5.5,1.15],[2.9,7.0,-1.5,.40],[-1.6,6.8,-2.0,.34],[7.4,1.4,-.5,.62]].map(([x,y,z,s],i)=>{const m=new THREE.Mesh(piedra(50+i,26,16,.06),mr);m.castShadow=true;m.receiveShadow=true;grupo.add(m);return{m,p:V3(x,y,z),s,eje:V3(r()-.5,r()-.5,r()-.5).normalize(),g:(.6+r())*(r()<.5?-1:1),f:r()*6}});
 const serie=(n,geo,tam,abre,alto)=>{const m=new THREE.InstancedMesh(geo,mr,n);m.frustumCulled=false;grupo.add(m);const l=[];for(let i=0;i<n;i++){const a=r()*2*PI,d=.8+abre*r()**.8;l.push({p:V3(cos(a)*d,.2+alto*r()**1.25*(1.25-d/abre*.7),sin(a)*d*.85),s:tam[0]+(tam[1]-tam[0])*r()**3,eje:V3(r()-.5,r()-.5,r()-.5).normalize(),g:(1+3*r())*(r()<.5?-1:1),f:r()*6})}return{m,l}};
 const series=[serie(64,piedra(80,9,13,.08),[.09,.34],11,7),serie(420,piedra(81,3,9,.0),[.014,.075],12,8.5)];
 // losas que se levantan alrededor del cráter
 const losas=Array.from({length:17},(_,i)=>{const a=i/17*2*PI+r()*.25,R=2.3+r()*1.5,m=new THREE.Mesh(piedra(100+i%6,14,14,.06),mr);m.receiveShadow=m.castShadow=true;grupo.add(m);return{m,a,R,e:V3(.75+.6*r(),.30+.2*r(),.55+.4*r()),in:.5+.55*r()}});
 // polvo
 const NP=58,cuadro=new THREE.InstancedBufferGeometry();cuadro.setAttribute('position',new THREE.Float32BufferAttribute([-1,-1,0,1,-1,0,1,1,0,-1,1,0],3));cuadro.setIndex([0,1,2,0,2,3]);
 {const a=[],b=[];for(let i=0;i<NP;i++){const an=r()*2*PI,d=1.2+9*r();a.push(cos(an)*d,.1+1.5*r()**1.6,sin(an)*d*.8,1.5+2.6*r());b.push(r(),r()*6.28,floor(r()*4),r())}cuadro.setAttribute('sitio',new THREE.InstancedBufferAttribute(new Float32Array(a),4));cuadro.setAttribute('azarP',new THREE.InstancedBufferAttribute(new Float32Array(b),4));cuadro.instanceCount=NP}
 const pu={...u,humo:{value:humo},q:{value:0},ve:{value:0}};
 const polvo=new THREE.Mesh(cuadro,new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:pu,transparent:true,depthWrite:false,vertexShader:`in vec4 sitio,azarP;uniform float q,t,ve;out vec2 k;out float al,ab;
  void main(){float s=sitio.w*(.35+.65*q)*(1.+.12*sin(t*.4+azarP.y));vec3 p=vec3(sitio.xyz*vec3(q,.4+.6*q,q))+vec3(sin(t*.17+azarP.y),.12*sin(t*.3+azarP.y*2.),cos(t*.13+azarP.y))*.35;
  vec4 m=modelViewMatrix*vec4(p,1.);float a=azarP.y+t*.05*(azarP.x-.5);m.xy+=mat2(cos(a),sin(a),-sin(a),cos(a))*position.xy*s;
  k=(position.xy*.5+.5+vec2(mod(azarP.z,2.),floor(azarP.z/2.)))*.5;ab=position.y*cos(a)+position.x*sin(a);al=ve*(.17+.22*azarP.w)*smoothstep(3.,8.,-m.z);gl_Position=projectionMatrix*m;}`,
  fragmentShader:'uniform sampler2D humo;uniform vec3 calor;in vec2 k;in float al,ab;out vec4 c;void main(){vec4 h=texture(humo,k);float a=h.r*al;vec3 l=vec3(.050,.066,.072)*(.7+.9*smoothstep(-.4,1.,ab))+calor*.030*smoothstep(.9,-1.,ab);c=vec4(l,a);}'}));
 polvo.frustumCulled=false;polvo.renderOrder=5;grupo.add(polvo);
 const lampara=new THREE.PointLight(0xff8a3a,0,26,1.6);lampara.position.set(.3,2.4,.8);grupo.add(lampara);
 const Q=new THREE.Quaternion,Mx=new THREE.Matrix4,p=V3(),E=V3(),amb=new THREE.Color(1,.40,.12),men=new THREE.Color(.10,.95,.80),c=new THREE.Color;
 return {grupo,u,actualiza(t,q,sale,fuerza,verde){ // q: explosión 0..1, sale: 0 visibles, 1 fuera
  grupo.visible=q>.002&&sale<.999;if(!grupo.visible)return;
  const k=1+.30*fuerza,des=1-sale;u.t.value=t;c.copy(amb).lerp(men,verde);const I=q*(1.15+.25*sin(t*2.3)+fuerza*1.1);u.calor.value.set(c.r,c.g,c.b).multiplyScalar(9*I*des);u.foco.value.copy(grupo.position);u.foco.value.y+=.2;lampara.color.copy(c);lampara.intensity=20*I*des;
  const sitio=(o,tm)=>{p.copy(o.p).multiplyScalar(q*k);p.y+=.16*sin(t*.7+o.f)*q-sale*(o.p.y+3)+fuerza*.10*sin(t*17+o.f*9);Q.setFromAxisAngle(o.eje,o.f+o.g*(q*2.2+t*.09*(1+fuerza*3)));E.setScalar(max(1e-4,tm*suave(q,0,.12)*suave(des,0,.3)))};
  for(const o of grandes){sitio(o,o.s);o.m.position.copy(p);o.m.quaternion.copy(Q);o.m.scale.copy(E)}
  for(const s of series){s.l.forEach((o,i)=>{sitio(o,o.s);s.m.setMatrixAt(i,Mx.compose(p,Q,E))});s.m.instanceMatrix.needsUpdate=true}
  for(const o of losas){const a=o.a,R=o.R*(.8+.2*q),b=-(R*R)/(2*RADIO),z0=sin(a)*R,baja=z0>.4?.42:0;o.m.position.set(cos(a)*R,b-.45-baja+.55*q*des,z0);o.m.rotation.set(0,-a,o.in*q,'YXZ');o.m.scale.copy(o.e).multiplyScalar(max(.001,suave(q,0,.2)*des))}
  pu.q.value=q;pu.ve.value=suave(q,.05,.5)*des
 }}
}
