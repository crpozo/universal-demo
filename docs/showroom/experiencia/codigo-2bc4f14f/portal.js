// El final: un anillo de piedra sobre el agua por donde se ve el planeta ya despierto.
import * as THREE from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
import {suave} from './robot.js';
import {piedra,roca,azar} from './planeta.js';
const {sin,cos,PI,max}=Math;
export const PORTAL=new THREE.Vector3(0,-26,150);
const ANCHO=new THREE.Vector3(27.5,-6.4,7),ANGOSTO=new THREE.Vector3(8.6,-15.6,19),PEDESTAL=ANCHO.clone();
const AGUA=-19.5;
export function crearPortal(tex){
 const grupo=new THREE.Group();grupo.position.copy(PORTAL);
 const u={t:{value:0},luz:{value:0},pulso:{value:0},menta:{value:new THREE.Color(.10,.95,.80)},ambar:{value:new THREE.Color(1.,.56,.18)}};
 const piedraM=(op={})=>roca(tex,{color:0x8d9296,oscuro:0x14191c,escala:.075,fuerza:1.1,rug:.92,...op});
 // anillo de piedra con ranuras de luz
 const R0=13.6,R1=18.2,H=1.5,b=.35,per=[[R0,-H+b],[R0+b,-H],[R1-b,-H],[R1,-H+b],[R1,H-b],[R1-b,H],[16.9,H],[16.7,H-.35],[16.2,H-.35],[16,H],[R0+b,H],[R0,H-b],[R0,-H+b]].map(([x,y])=>new THREE.Vector2(x,y));
 const aro=new THREE.LatheGeometry(per,160);aro.rotateX(PI/2);aro.computeVertexNormals();
 const anillo=new THREE.Mesh(aro.toNonIndexed(),piedraM({escala:.11,uniforms:u,cabeza:'uniform float t,luz,pulso;uniform vec3 menta,ambar;\n',
  emite:'{float r=length(pR.xy),a=atan(pR.y,pR.x);float gajo=abs(fract(a*2.8648+.5)-.5)*r*.349;float cara=step(1.05,pR.z);float mu=smoothstep(.10,.03,gajo)*step(16.95,r);diffuseColor.rgb*=1.-.8*smoothstep(.16,.06,gajo)*step(13.9,r);float en=.6+.4*sin(t*1.1+floor(a*2.8648+.5)*2.1);totalEmissiveRadiance+=menta*mu*cara*2.2*luz*en;float can=smoothstep(.22,.05,abs(r-16.45))*cara;float co=fract(a/6.28318*3.-t*.07);totalEmissiveRadiance+=mix(ambar,menta,.25)*can*luz*(.8+3.4*smoothstep(.72,1.,co))*(1.+pulso);}'}));
 anillo.geometry.computeVertexNormals();grupo.add(anillo);
 const hilo=(r,g,c,z=1.35)=>{const m=new THREE.Mesh(new THREE.TorusGeometry(r,g,10,200),new THREE.MeshBasicMaterial({color:c}));m.position.z=z;grupo.add(m);return m};
 const oro=new THREE.Color,men=new THREE.Color,h1=hilo(13.75,.13,oro),h2=hilo(14.45,.07,men,1.5);
 // dientes de bronce que giran
 const bronce=new THREE.MeshStandardMaterial({color:0xc08a4a,metalness:1,roughness:.32,envMapIntensity:1.2}),diente=new THREE.InstancedMesh(new THREE.BoxGeometry(.62,.95,.5),bronce,36),giro=new THREE.Group();
 {const m=new THREE.Matrix4,q=new THREE.Quaternion,e=new THREE.Euler;for(let i=0;i<36;i++){const a=i/36*2*PI;q.setFromEuler(e.set(0,0,a));m.compose(new THREE.Vector3(-sin(a)*15.2,cos(a)*15.2,1.6),q,new THREE.Vector3(i%3?.55:1,i%3?.7:1.1,1));diente.setMatrixAt(i,m)}giro.add(diente);grupo.add(giro)}
 const clave=new THREE.Mesh(new THREE.CylinderGeometry(1.35,.55,4.4,4,1).rotateY(PI/4),bronce);clave.scale.z=.55;clave.position.set(0,18.4,1.35);grupo.add(clave);
 // velo de energía y rayos
 const plano=(w,frag,z)=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(w,w),new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,uniforms:u,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,vertexShader:'out vec2 q;void main(){q=(uv-.5)*2.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:'in vec2 q;out vec4 c;uniform float t,luz,pulso;uniform vec3 menta,ambar;float h(float n){return fract(sin(n*91.7)*4375.5);}float s(float x){float i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(h(i),h(i+1.),f);}void main(){float r=length(q),a=atan(q.y,q.x);'+frag+'}'}));m.position.z=z;grupo.add(m);return m};
 plano(27.4,'if(r>1.)discard;float o=sin(r*26.-t*1.6+sin(a*3.+t*.4)*1.2)*.5+.5;c=vec4(menta*(pow(r,7.)*.75+o*.035*r)*luz*(1.+pulso*2.),1.);',.2);
 plano(150,'float k=a*2.5465;float n=s(mod(k*4.+t*.16,64.))*s(mod(k*9.-t*.11+8.,144.)+3.);float dentro=smoothstep(.17,.235,r);vec3 z=mix(menta,ambar,smoothstep(.35,.75,s(k*2.+11.)));c=vec4(z*pow(n,2.)*1.15*dentro*pow(max(0.,1.-r),2.1)*luz*(1.+pulso),1.);',-2.5);
 // escalones con filo de luz
 const filo=new THREE.MeshBasicMaterial({color:oro}),esc=piedraM({escala:.13});
 for(let i=0;i<6;i++){const w=17-i*-1.7,g=new THREE.Mesh(new THREE.BoxGeometry(w,1.1,2.6),esc),f=new THREE.Mesh(new THREE.BoxGeometry(w-.3,.10,.10),filo);g.position.set(0,-14.4-i*.95,2.6+i*2.1);f.position.set(0,-13.92-i*.95,3.93+i*2.1);g.receiveShadow=true;grupo.add(g,f)}
 // rocas de la isla
 const r=azar(77),mr=piedraM(),geos=[1,2,3,4,5].map(i=>piedra(200+i,34,20,.075));
 for(const[x,y,z,sx,sy,sz,g,ry]of [[-22,-15,-2,10,9,8,0,.3],[-31,-17,-6,11,12,9,1,1.2],[-17.5,-17,5,6,5.4,6,2,2.1],[-40,-19,2,10,6,9,3,.6],[-28,-19,9,8,4,7,4,2.7],[21,-17,-3,8,9,8,2,1.7],[28,-15.4,5,9,10.2,8.4,0,2.6],[36,-17,-5,11,9.5,9,4,.4],[44,-19,3,9,5.5,8,1,2.2],[22,-19,12,7,3.6,6,3,1.1],[-52,-20,-9,12,6,10,0,1.9],[55,-20,-10,13,5.4,10,2,.2],[-15,-19.4,13,4,2,4,1,.9],[14.5,-19.6,17,3.4,1.7,3.2,4,2.4]]){const m=new THREE.Mesh(geos[g],mr);m.position.set(x,y,z);m.scale.set(sx,sy,sz);m.rotation.set(.2*sin(x),ry,.18*cos(x*2));m.castShadow=m.receiveShadow=true;grupo.add(m)}
 const suelta=new THREE.InstancedMesh(piedra(230,9,14,.07),mr,90);{const m=new THREE.Matrix4,q=new THREE.Quaternion,e=new THREE.Euler;for(let i=0;i<90;i++){const s=i%2?1:-1,x=s*(12+44*r()**1.3),s0=.4+1.9*r()**2;q.setFromEuler(e.set(r()*6,r()*6,r()*6));m.compose(new THREE.Vector3(x,AGUA+.1+.25*s0*r(),-4+27*r()),q,new THREE.Vector3(s0,s0*.75,s0));suelta.setMatrixAt(i,m)}}grupo.add(suelta);
 // pedestal del robot
 const base=new THREE.Mesh(mergeGeometries([new THREE.CylinderGeometry(4.3,4.7,.7,8).translate(0,-.36,0),new THREE.CylinderGeometry(3.3,3.9,1.5,8).translate(0,-1.4,0)]).toNonIndexed(),esc);base.geometry.computeVertexNormals();base.receiveShadow=base.castShadow=true;
 const cinto=new THREE.Mesh(new THREE.TorusGeometry(4.42,.09,8,8),filo);cinto.rotation.set(PI/2,0,PI/8);cinto.position.y=-.30;const tarima=new THREE.Group();tarima.position.copy(PEDESTAL);tarima.add(base,cinto);grupo.add(tarima);
 // agua con reflejo
 const espejo=new THREE.WebGLRenderTarget(512,288,{type:THREE.HalfFloatType}),MP=new THREE.Matrix4,cam2=new THREE.PerspectiveCamera;
 const agua=new THREE.Mesh(new THREE.PlaneGeometry(520,240),new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,transparent:true,uniforms:{...u,ref:{value:espejo.texture},roca:{value:tex},mp:{value:MP}},vertexShader:'uniform mat4 mp;out vec4 q;out vec3 w;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;q=mp*p;gl_Position=projectionMatrix*viewMatrix*p;}',
  fragmentShader:`in vec4 q;in vec3 w;out vec4 c;uniform sampler2D ref,roca;uniform float t,luz;
  void main(){vec3 v=cameraPosition-w;float d=length(v);v/=d;vec2 p=w.xz;
   vec2 n=(texture(roca,p*vec2(.020,.050)+vec2(t*.010,t*.014)).xy+texture(roca,p*vec2(.047,.11)-vec2(t*.016,-t*.011)).xy-1.);
   vec2 s=q.xy/q.w+n*vec2(.030,.085)*min(1.,26./d+.22);vec3 r=texture(ref,s).rgb;
   float f=.10+.90*pow(1.-max(0.,v.y),3.2);c=vec4(vec3(.0016,.0060,.0085)+r*f*.86,smoothstep(122.,140.,w.z));}`}));
 agua.rotation.x=-PI/2;agua.position.set(0,AGUA,90);grupo.add(agua);
 const corte=new THREE.Plane(new THREE.Vector3(0,1,0),-(PORTAL.y+AGUA)-.05),lampara=new THREE.PointLight(0x4fe8cf,0,95,1.1);lampara.position.set(0,0,9);grupo.add(lampara);
 const calida=new THREE.PointLight(0xffb25a,0,30,1.4);calida.position.set(-3,2,6);tarima.add(calida);
 /** En pantallas verticales el robot espera en los escalones, para que quepa en el cuadro. */
 const coloca=angosto=>{PEDESTAL.copy(angosto?ANGOSTO:ANCHO);tarima.position.copy(PEDESTAL)};
 return {grupo,u,giro,coloca,sitio:PEDESTAL,actualiza(t,luz,pulso){grupo.visible=luz>.001;if(!grupo.visible)return;u.t.value=t;u.luz.value=luz;u.pulso.value=pulso;giro.rotation.z=-t*.06;clave.position.y=18.4+.12*sin(t*.8);
   oro.setRGB(2.6,1.5,.55).multiplyScalar(luz*(1+.5*pulso));men.setRGB(.25,2.3,1.95).multiplyScalar(luz*(1+pulso));h1.material.color.copy(oro);h2.material.color.copy(men);filo.color.copy(oro).multiplyScalar(.8);lampara.intensity=95*luz*(1+pulso);calida.intensity=42*luz},
  refleja(renderer,escena,camara,ancho,alto){
   const w=Math.round(ancho*.45),h=Math.round(alto*.45);if(espejo.width!==w||espejo.height!==h)espejo.setSize(w,h);
   const y=PORTAL.y+AGUA;cam2.copy(camara,false);const E=new THREE.Matrix4().makeScale(1,-1,1).setPosition(0,2*y,0);
   // cámara reflejada en el agua: se invierte la escena, no el lente
   cam2.matrixAutoUpdate=false;cam2.matrixWorldAutoUpdate=false;cam2.matrixWorld.multiplyMatrices(E,camara.matrixWorld).multiply(new THREE.Matrix4().makeScale(1,-1,1));cam2.matrixWorldInverse.copy(cam2.matrixWorld).invert();cam2.projectionMatrix.copy(camara.projectionMatrix);cam2.projectionMatrix.elements[9]*=-1;cam2.projectionMatrixInverse.copy(cam2.projectionMatrix).invert();
   MP.set(.5,0,0,.5,0,.5,0,.5,0,0,.5,.5,0,0,0,1).multiply(cam2.projectionMatrix).multiply(cam2.matrixWorldInverse);
   agua.visible=false;const cp=renderer.clippingPlanes,sh=renderer.shadowMap.autoUpdate;renderer.clippingPlanes=[corte];renderer.shadowMap.autoUpdate=false;renderer.setRenderTarget(espejo);renderer.clear();renderer.render(escena,cam2);renderer.clippingPlanes=cp;renderer.shadowMap.autoUpdate=sh;agua.visible=true
  }}
}
