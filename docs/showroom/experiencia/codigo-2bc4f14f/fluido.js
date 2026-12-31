// Imagen final: escena en HDR, resplandor y un fluido que el puntero empuja.
// La misma simulación da el humo (tinta) y el efecto de agua (refracción con separación de color).
import * as THREE from 'three';
/**
 * RASTRO DEL PUNTERO: todo lo que define la estela del mouse está aquí.
 * Las bocanadas de los gags y del golpe usan otro canal y no dependen de estos valores, salvo `remolino`.
 */
export const RASTRO={
 radio:.0145,        // grosor del trazo, en fracción del alto de la pantalla
 densidad:.55,       // tinta que deja una pasada
 opacidad:.125,      // cuánto se ve esa tinta: 0 la oculta
 color:[.34,.80,.84],// tinte, en luz lineal
 disipa:3.2,         // desvanecimiento por segundo: más alto dura menos
 fuerza:22,          // empuje sobre el fluido
 tope:.9,            // velocidad del puntero (altos de pantalla por segundo) desde la que deja de sumar empuje
 suaviza:.35,        // 0..1: cuánto sigue el empuje a cada movimiento; más bajo es más amortiguado
 remolino:2,         // turbulencia del fluido
 refraccion:.35      // efecto agua del rastro: 1 es la ondulación original
};
const VERT='out vec2 uv0;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv0=p;gl_Position=vec4(p*2.-1.,0.,1.);}';
const CAB='precision highp float;precision highp sampler2D;in vec2 uv0;out vec4 c;\n';
export function crearImagen(renderer){
 const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(new Float32Array(9),3));
 geo.boundingSphere=new THREE.Sphere(new THREE.Vector3(),1e9);
 const cam=new THREE.OrthographicCamera(),plano=new THREE.Mesh(geo),mundo=new THREE.Scene();plano.frustumCulled=false;mundo.add(plano);
 const pase=(frag,uniforms,extra={})=>new THREE.RawShaderMaterial({glslVersion:THREE.GLSL3,vertexShader:VERT,fragmentShader:CAB+frag,uniforms:Object.fromEntries(Object.entries(uniforms).map(([k,value])=>[k,{value}])),depthTest:false,depthWrite:false,...extra});
 const pinta=(m,destino)=>{plano.material=m;renderer.setRenderTarget(destino);renderer.render(mundo,cam)};
 const lienzo=(w,h,op={})=>{const t=new THREE.WebGLRenderTarget(w,h,{type:THREE.HalfFloatType,depthBuffer:false,generateMipmaps:false,...op});return t};
 const doble=(w,h,op)=>{let a=lienzo(w,h,op),b=lienzo(w,h,op);return {get lee(){return a},get escribe(){return b},gira(){[a,b]=[b,a]},libera(){a.dispose();b.dispose()}}};
 // ---- fluido ----
 const avanza=pase(`uniform sampler2D campo,vel;uniform vec2 paso;uniform float dt;uniform vec4 pierde;uniform float tinta;
 void main(){vec2 p=uv0-dt*texture(vel,uv0).xy*paso;vec4 v=texture(campo,p);
  if(tinta>.5){vec2 e=1./vec2(textureSize(campo,0));v=mix(v,.25*(texture(campo,p+vec2(e.x,0))+texture(campo,p-vec2(e.x,0))+texture(campo,p+vec2(0,e.y))+texture(campo,p-vec2(0,e.y))),.05);}
  c=v/(1.+pierde*dt);}`,{campo:null,vel:null,paso:new THREE.Vector2,dt:.016,pierde:new THREE.Vector4,tinta:0});
 const empuja=pase(`uniform sampler2D campo;uniform vec2 a,b;uniform vec4 valor;uniform float radio,aspecto;
 void main(){vec2 p=uv0-a,d=b-a;p.x*=aspecto;d.x*=aspecto;float h=clamp(dot(p,d)/max(dot(d,d),1e-7),0.,1.);
  c=texture(campo,uv0)+valor*exp(-dot(p-d*h,p-d*h)/radio);}`,{campo:null,a:new THREE.Vector2,b:new THREE.Vector2,valor:new THREE.Vector4,radio:.001,aspecto:1});
 const remolino=pase(`uniform sampler2D vel;uniform vec2 px;uniform float dt,fuerza;
 float w(vec2 p){return texture(vel,p+vec2(px.x,0)).y-texture(vel,p-vec2(px.x,0)).y-texture(vel,p+vec2(0,px.y)).x+texture(vel,p-vec2(0,px.y)).x;}
 void main(){float m=w(uv0);vec2 g=vec2(abs(w(uv0+vec2(0,px.y)))-abs(w(uv0-vec2(0,px.y))),abs(w(uv0-vec2(px.x,0)))-abs(w(uv0+vec2(px.x,0))));
  vec2 f=g/(length(g)+1e-4)*m*fuerza;vec2 v=texture(vel,uv0).xy+f*dt;c=vec4(clamp(v,-900.,900.),0,1);}`,{vel:null,px:new THREE.Vector2,dt:.016,fuerza:RASTRO.remolino});
 const diverge=pase(`uniform sampler2D vel;uniform vec2 px;
 void main(){vec2 v=texture(vel,uv0).xy;float l=texture(vel,uv0-vec2(px.x,0)).x,r=texture(vel,uv0+vec2(px.x,0)).x,b=texture(vel,uv0-vec2(0,px.y)).y,t=texture(vel,uv0+vec2(0,px.y)).y;
  if(uv0.x<px.x)l=-v.x;if(uv0.x>1.-px.x)r=-v.x;if(uv0.y<px.y)b=-v.y;if(uv0.y>1.-px.y)t=-v.y;c=vec4(.5*(r-l+t-b),0,0,1);}`,{vel:null,px:new THREE.Vector2});
 const presiona=pase(`uniform sampler2D pre,div;uniform vec2 px;
 void main(){c=vec4((texture(pre,uv0-vec2(px.x,0)).x+texture(pre,uv0+vec2(px.x,0)).x+texture(pre,uv0-vec2(0,px.y)).x+texture(pre,uv0+vec2(0,px.y)).x-texture(div,uv0).x)*.25,0,0,1);}`,{pre:null,div:null,px:new THREE.Vector2});
 const corrige=pase(`uniform sampler2D pre,vel;uniform vec2 px;
 void main(){vec2 g=vec2(texture(pre,uv0+vec2(px.x,0)).x-texture(pre,uv0-vec2(px.x,0)).x,texture(pre,uv0+vec2(0,px.y)).x-texture(pre,uv0-vec2(0,px.y)).x);c=vec4(texture(vel,uv0).xy-.5*g,0,1);}`,{pre:null,vel:null,px:new THREE.Vector2});
 // ---- resplandor ----
 const baja=pase(`uniform sampler2D t;uniform vec2 px;uniform float corta;
 vec3 q(vec2 o){vec3 v=min(texture(t,uv0+o*px).rgb,vec3(24.));if(corta>0.){float l=max(v.r,max(v.g,v.b));v*=smoothstep(corta,corta*2.2,l)/(1.+l*.05);}return v;}
 void main(){vec3 s=q(vec2(0))*4.+q(vec2(-1,-1))+q(vec2(1,-1))+q(vec2(-1,1))+q(vec2(1,1));c=vec4(s/8.,1);}`,{t:null,px:new THREE.Vector2,corta:0});
 const sube=pase(`uniform sampler2D t;uniform vec2 px;uniform float g;
 void main(){vec3 s=texture(t,uv0+vec2(-px.x*2.,0)).rgb+texture(t,uv0+vec2(px.x*2.,0)).rgb+texture(t,uv0+vec2(0,px.y*2.)).rgb+texture(t,uv0-vec2(0,px.y*2.)).rgb;
  s+=2.*(texture(t,uv0+px*vec2(-1,1)).rgb+texture(t,uv0+px).rgb+texture(t,uv0-px).rgb+texture(t,uv0+px*vec2(1,-1)).rgb);c=vec4(s/12.*g,1);}`,{t:null,px:new THREE.Vector2,g:1},{blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,blendEquation:THREE.AddEquation});
 // ---- composición ----
 const final=pase(`uniform sampler2D escena,brillo,vel,tinta,hondo;uniform vec4 rastro;uniform float refr;uniform vec2 pantalla;uniform float t,luz,golpe,agua,vineta;uniform vec3 humo;
 float az(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
 vec2 ola(vec2 p){vec2 a=texture(tinta,p).ra;return a/(1.+1.6*a);} // x: bocanadas, y: rastro
 // El rastro solo existe sobre el fondo vacío: nunca encima del robot, el planeta, las rocas ni el título.
 float libre(vec2 p){vec2 k=1.25/pantalla;float z=min(min(texture(hondo,p).r,texture(hondo,p+k).r),min(texture(hondo,p-k).r,min(texture(hondo,p+vec2(k.x,-k.y)).r,texture(hondo,p+vec2(-k.x,k.y)).r)));
  return step(.999999,z)*(1.-smoothstep(.10,.45,dot(texture(escena,p).rgb,vec3(.3,.5,.2))));}
 vec3 tono(vec3 x){x*=.82;vec3 a=x*(x+.0245786)-.000090537,b=x*(.983729*x+.4329510)+.238081;return a/b;}
 void main(){
  vec2 e=1./vec2(textureSize(tinta,0));vec4 d=texture(tinta,uv0);
  // la tinta actúa como altura de la superficie: su pendiente dobla la imagen
  vec2 n=vec2(0),m=n;for(int i=1;i<4;i++){vec2 k=e*float(i)*3.,x=ola(uv0+vec2(k.x,0))-ola(uv0-vec2(k.x,0)),y=ola(uv0+vec2(0,k.y))-ola(uv0-vec2(0,k.y));n+=vec2(x.x,y.x);m+=vec2(x.y,y.y);}n*=.33;m*=.33;
  vec2 q=1.5/vec2(textureSize(vel,0));vec2 v=.34*texture(vel,uv0).xy;for(int i=0;i<6;i++){float a=float(i)*1.0472;v+=.11*texture(vel,uv0+vec2(cos(a),sin(a))*q).xy;}float rap=length(v);v/=1.+rap*.011;
  float boca=smoothstep(.004,.06,d.r),sitio=libre(uv0);vec2 dr=(v*.00019-m*.026)*refr*sitio;dr*=step(.5,libre(uv0-dr*1.7));
  vec2 desv=(mix(dr,v*.00019,boca)-n*.026)*agua;vec2 centro=uv0-.5;desv+=centro*golpe*.05;
  float sep=.55*agua+golpe*.45;
  vec3 col=vec3(texture(escena,uv0-desv*(1.+sep)-centro*.0009).r,texture(escena,uv0-desv).g,texture(escena,uv0-desv*(1.-sep)+centro*.0009).b);
  vec3 br=vec3(texture(brillo,uv0-desv*(1.+sep)).r,texture(brillo,uv0-desv).g,texture(brillo,uv0-desv*(1.-sep)).b);
  float espec=pow(clamp(dot(normalize(vec3(-n*9.,1.)),normalize(vec3(-.45,.62,.65))),0.,1.),26.)*smoothstep(.0,.03,length(n));
  float den=d.r/(1.+d.r*.9),est=d.a/(1.+d.a*1.2);
  col+=br*.42;
  col=col*(1.-.30*clamp(den,0.,1.))+humo*den*(.085+.20*smoothstep(-.12,.22,n.y-n.x*.6));
  col+=humo*espec*.10*agua;
  col+=rastro.rgb*rastro.a*est*(.60+.40*smoothstep(-.10,.14,m.y-m.x*.6))*sitio;
  float vig=smoothstep(1.28,.28,length(centro*vec2(1.12,1.)*1.55));col*=mix(1.,vig,vineta);
  col=tono(col*luz);col=mix(col*12.92,1.055*pow(max(col,1e-5),vec3(1./2.4))-.055,step(.0031308,col));
  col+=(az(uv0*pantalla+fract(t)*61.)-.5)*.026*(1.-.5*col);c=vec4(col,1);
 }`,{escena:null,brillo:null,vel:null,tinta:null,pantalla:new THREE.Vector2,t:0,luz:1,golpe:0,agua:1,vineta:.8,humo:new THREE.Color(.62,.86,.88),hondo:null,rastro:new THREE.Vector4(...RASTRO.color,RASTRO.opacidad),refr:RASTRO.refraccion});
 let w=0,h=0,escena,niveles=[],vel,pre,div,tinta,muestras=4;
 function mide(W,H){
  if(W===w&&H===h)return;w=W;h=H;escena?.dispose();niveles.forEach(n=>n.dispose());
  escena=lienzo(w,h,{samples:muestras,depthBuffer:true,depthTexture:new THREE.DepthTexture(w,h)});niveles=[];
  for(let k=0,a=w,b=h;k<6&&Math.min(a,b)>12;k++){a=Math.max(1,a>>1);b=Math.max(1,b>>1);niveles.push(lienzo(a,b))}
  const asp=w/h,V=112,D=360,talla=n=>asp>1?[Math.round(n*asp),n]:[n,Math.round(n/asp)];
  if(vel){vel.libera();pre.libera();div.dispose();tinta.libera()}
  vel=doble(...talla(V));pre=doble(...talla(V),{minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter});div=lienzo(...talla(V),{minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter});tinta=doble(...talla(D));
  // Se limpia con alfa 0: la tinta vive en ese canal y, si no, la pantalla arrancaría cubierta de humo.
  const alfa=renderer.getClearAlpha();renderer.setClearAlpha(0);
  for(const t of [vel.lee,vel.escribe,pre.lee,pre.escribe,tinta.lee,tinta.escribe]){renderer.setRenderTarget(t);renderer.clear()}
  renderer.setClearAlpha(alfa);
 }
 const px=(m,t)=>m.uniforms.px.value.set(1/t.width,1/t.height);
 let vivo=0;const impulso=[0,0];
 const mancha=(ax,ay,bx,by,fx,fy,radio,r,a)=>{
  if(!vel)return;vivo=5;const u=empuja.uniforms;u.a.value.set(ax,ay);u.b.value.set(bx,by);u.aspecto.value=w/h;
  u.radio.value=radio;u.valor.value.set(fx,fy,0,0);u.campo.value=vel.lee.texture;pinta(empuja,vel.escribe);vel.gira();
  u.radio.value=radio*.8;u.valor.value.set(r,0,0,a);u.campo.value=tinta.lee.texture;pinta(empuja,tinta.escribe);tinta.gira()
 };
 return {
  get objetivo(){return escena},final:final.uniforms,mide,
  calidad(n){if(n!==muestras){muestras=n;const a=w,b=h;w=0;mide(a,b)}},
  /** Mancha de fluido entre dos puntos en 0..1. fuerza en píxeles del campo por segundo. */
  toca(ax,ay,bx,by,fx,fy,{radio=.0009,tinta:cant=.3}={}){mancha(ax,ay,bx,by,fx,fy,radio,cant,0)},
  /** Estela del puntero. Se reparte por distancia recorrida: no depende de cuántos eventos mande el mouse. */
  estela(ax,ay,bx,by,dt){
   const asp=w/h,dx=(bx-ax)*asp,dy=by-ay,largo=Math.hypot(dx,dy),k=1/Math.max(dt,.008),freno=1/(1+largo*k/RASTRO.tope),paso=Math.min(1,largo/RASTRO.radio);
   impulso[0]+=(dx*k*freno-impulso[0])*RASTRO.suaviza;impulso[1]+=(dy*k*freno-impulso[1])*RASTRO.suaviza;
   mancha(ax,ay,bx,by,impulso[0]*RASTRO.fuerza*paso,impulso[1]*RASTRO.fuerza*paso,RASTRO.radio**2,0,RASTRO.densidad*paso)
  },
  simula(dt){
   if(vivo<=0||!vel)return;vivo-=dt;dt=Math.min(dt,1/30);const f=Math.exp(-dt*8);impulso[0]*=f;impulso[1]*=f;
   remolino.uniforms.vel.value=vel.lee.texture;remolino.uniforms.dt.value=dt;px(remolino,vel.lee);pinta(remolino,vel.escribe);vel.gira();
   diverge.uniforms.vel.value=vel.lee.texture;px(diverge,div);pinta(diverge,div);
   presiona.uniforms.div.value=div.texture;px(presiona,div);for(let k=0;k<12;k++){presiona.uniforms.pre.value=pre.lee.texture;pinta(presiona,pre.escribe);pre.gira()}
   corrige.uniforms.pre.value=pre.lee.texture;corrige.uniforms.vel.value=vel.lee.texture;px(corrige,div);pinta(corrige,vel.escribe);vel.gira();
   const a=avanza.uniforms;a.dt.value=dt;a.paso.value.set(1/vel.lee.width,1/vel.lee.height);
   a.vel.value=vel.lee.texture;a.campo.value=vel.lee.texture;a.pierde.value.setScalar(1.9);a.tinta.value=0;pinta(avanza,vel.escribe);vel.gira();
   a.vel.value=vel.lee.texture;a.campo.value=tinta.lee.texture;a.pierde.value.set(.95,.95,.95,RASTRO.disipa);a.tinta.value=1;pinta(avanza,tinta.escribe);tinta.gira()
  },
  compone(destino=null){
   baja.uniforms.corta.value=1.2;let t=escena.texture;
   for(const n of niveles){baja.uniforms.t.value=t;baja.uniforms.px.value.set(1/(t.image.width),1/(t.image.height));pinta(baja,n);t=n.texture;baja.uniforms.corta.value=0}
   const auto=renderer.autoClear;renderer.autoClear=false;
   for(let k=niveles.length-1;k>0;k--){const n=niveles[k];sube.uniforms.t.value=n.texture;sube.uniforms.px.value.set(1/n.width,1/n.height);sube.uniforms.g.value=.82;pinta(sube,niveles[k-1])}
   renderer.autoClear=auto;
   const u=final.uniforms;u.escena.value=escena.texture;u.brillo.value=niveles[0].texture;u.vel.value=vel.lee.texture;u.tinta.value=tinta.lee.texture;u.hondo.value=escena.depthTexture;u.pantalla.value.set(w,h);pinta(final,destino)
  }
 }
}
