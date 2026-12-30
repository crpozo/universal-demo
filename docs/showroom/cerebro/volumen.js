import * as T from 'three';

// Batch static membranes and tapered tubes into a single indexed mesh.
function anatomy(net){
 const extra=[];
 const positions=[],normals=[],meta=[],indices=[];
 function append(g,p,id,kind,node){
  const {position:a,normal:n,uv}=g.attributes,base=positions.length/3;
  for(let i=0;i<a.count;i++){
   positions.push(a.getX(i)+p.x,a.getY(i)+p.y,a.getZ(i)+p.z);
   normals.push(n.getX(i),n.getY(i),n.getZ(i));
   meta.push(id,kind,node?0:uv.getX(i),node?1:0)
  }
  for(const index of g.index.array)indices.push(base+index);
  g.dispose()
 }
 const origin=new T.Vector3(),point=origin.clone();
 for(const {curve,radius,id,kind} of net.paths){
  const steps=kind?28:radius>.1?10:5,sides=kind?9:5;
  const g=new T.TubeGeometry(curve,steps,radius,sides,false);
  const pos=g.attributes.position;
  for(let i=0;i<=steps;i++){
   const u=i/steps;
   curve.getPointAt(u,point);
   const scale=kind===2?.42+.68*Math.pow(u,6):kind?.56:1.5*Math.exp(-4*u)+.19;
   for(let j=0;j<=sides;j++){
    const k=i*(sides+1)+j;
    pos.setXYZ(k,point.x+(pos.getX(k)-point.x)*scale,point.y+(pos.getY(k)-point.y)*scale,point.z+(pos.getZ(k)-point.z)*scale)
   }
  }
  if(radius<.06)extra.push([g,origin,id,kind,false]);else append(g,origin,id,kind,false)
 }
 for(const {p,r,id,kind=0} of net.nodes){
  const n=r>.2?26:r>.1?10:6;
  const g=new T.SphereGeometry(r,n,Math.ceil(n*.7));
  g.scale(kind===2?1.27:1,.94,1.04);
  if(r<.081)extra.push([g,p,id,kind,true]);else append(g,p,id,kind,true)
 }
 const geometry=new T.BufferGeometry();
 geometry.userData.mainCount=indices.length;
 for(const args of extra)append(...args);
 for(const [name,data,size] of [['position',positions,3],['normal',normals,3],['info',meta,4]])
  geometry.setAttribute(name,new T.Float32BufferAttribute(data,size));
 geometry.setIndex(indices);
 return geometry
}
const vertexShader=`
attribute vec4 info;
varying vec4 data;
varying vec3 norm,eye,world;
varying float fog;
uniform float density;
void main(){
 data=info;
 world=position;
 vec4 p=modelViewMatrix*vec4(position,1.);
 norm=normalMatrix*normal;eye=-p.xyz;
 fog=exp(-density*density*dot(eye,eye));
 gl_Position=projectionMatrix*p;
}`;
const fragmentShader=`
varying vec4 data;
varying vec3 norm,eye,world;
varying float fog;
uniform vec3 ink;
uniform float clock,power,phase,stage,run,shock,delivery,focus,agentFocus,join;
float pulse(float d){return exp(-d*d*390.);}
void main(){
 float id=data.x,k=data.y,u=data.z;
 bool link=k>.5&&k<1.5;
 if(link&&(power<.005||u>power))discard;
 vec3 N=normalize(norm),V=normalize(eye);
 float ndv=clamp(dot(N,V),0.,1.);
 float rim=pow(1.-ndv,2.3);
 float key=max(0.,dot(N,normalize(vec3(-.46,.69,.62))));
 float shine=pow(max(0.,dot(reflect(-V,N),normalize(vec3(-.35,.6,.72)))),18.);
 float breath=.5+.5*sin(clock*(.83+id*.14)+id*4.);
 float light=mix(breath,.55+.45*sin(clock*2.),power);
 float hit=0.;
 if(link)hit=power*pulse(u-phase)*(1.-agentFocus);
 if(k>2.5&&agentFocus>.0){
  bool lit=(k<3.5&&stage<.5)||(k>3.5&&stage>.5&&stage<1.5);
  if(lit)hit=mix(pulse(u-run),.92,data.w)*agentFocus;
  else if(stage>1.5)hit=.36*agentFocus;
 }
 if(id>3.5&&agentFocus>0.&&stage>1.5)hit+=agentFocus*.62;
 if(k>1.5&&k<2.5)hit+=join*(.17+.19*breath)*u+join*data.w*.35;
 if(shock>=0.)hit+=pulse((length(world-vec3(0.,0.,5.))-shock)*.22);
 if(delivery>=0.)hit+=pulse((length(world)-delivery)*.23);
 float selectNode=abs(focus-id)<.1?.26:0.;
 vec3 blue=vec3(.36,.45,.56);
 vec3 cyan=vec3(.33,.85,.82);
 vec3 color=mix(blue,cyan,.52*power);
 vec3 base=color*(.17+.58*key+.38*rim+.16*light+selectNode)+.32*shine;
 if(data.w>.5){
  // Layer a soft nucleus behind a darker shell and a thin grazing rim.
  float core=smoothstep(.75,.995,ndv);
  float shell=pow(1.-ndv,5.);
  base*=.64+.28*rim;
  base+=color*(.48*shell+(.44+.51*light)*core+.1*pulse(ndv-.8));
  base+=vec3(.18,.22,.23)*pow(ndv,38.);
 }
 base*=mix(.68,1.,data.w);
 base+=cyan*hit*.86;
 float attenuation=fog*smoothstep(.42,1.35,length(eye));
 if(k>1.5&&k<2.5)attenuation=mix(attenuation,.96,join*max(data.w,smoothstep(.0,.54,u)));
 if(shock>=0.)attenuation=max(attenuation,.9*pulse((length(world-vec3(0.,0.,5.))-shock)*.22));
 if(delivery>=0.)attenuation=max(attenuation,.94*pulse((length(world)-delivery)*.23));
 if(k<1.5&&delivery<0.)attenuation*=1.-agentFocus*(id<3.5?.77:.0);
 if(k>2.5||(id>3.5&&length(world)<.5))attenuation=max(attenuation,.91*agentFocus);
 if(link)attenuation*=power;
 if(k<1.5&&id<3.5&&delivery<0.)attenuation*=1.-.67*agentFocus;
 gl_FragColor=vec4(mix(ink,base,attenuation),1.);
}`;

// A thresholded, pulse-only additive pass. Gaussian point kernels avoid
// full-screen HDR targets and prevent highlights on glass from blooming.
function sprites(scene,count,bloom){
 const g=new T.BufferGeometry(),pos=new T.BufferAttribute(new Float32Array(count*3),3);
 const size=new T.BufferAttribute(new Float32Array(count),1);
 g.setAttribute('position',pos);g.setAttribute('strength',size);
 const uniforms={scale:{value:1},density:{value:.04}};
 const mat=new T.ShaderMaterial({uniforms,transparent:true,depthWrite:false,blending:T.AdditiveBlending,
  defines:bloom?{PULSE:1}:{},
  vertexShader:`
   attribute float strength;
   uniform float scale,density;
   varying float intensity;
   void main(){
    vec4 p=modelViewMatrix*vec4(position,1.);
    float z=max(.1,-p.z);
    intensity=exp(-density*density*z*z)*smoothstep(.6,1.5,z);
    #ifdef PULSE
     intensity*=smoothstep(.88,1.15,strength);
     gl_PointSize=clamp(scale*.83/z,6.,180.);
     p.z+=.09;
    #else
     gl_PointSize=clamp(scale*strength/z,1.,7.);
    #endif
    gl_Position=projectionMatrix*p;
   }`,
  fragmentShader:`
   varying float intensity;
   void main(){
    vec2 p=gl_PointCoord-.5;float r=dot(p,p);
    #ifdef PULSE
     gl_FragColor=vec4(vec3(.54,.98,.94),intensity*(.23*exp(-r*20.)+.88*exp(-r*410.)));
    #else
     gl_FragColor=vec4(.6,.72,.85,intensity*.57*exp(-r*19.));
    #endif
   }`
 });
 const points=new T.Points(g,mat);points.frustumCulled=false;scene.add(points);
 return {pos,size,uniforms,g}
}
export function volume(canvas,net,view,lost){
 const context=canvas.getContext('webgl2',{alpha:true,antialias:false,failIfMajorPerformanceCaveat:true});
 if(!context)throw Error('WebGL2');
 canvas.addEventListener('webglcontextlost',lost,{once:true});
 const renderer=new T.WebGLRenderer({canvas,context,alpha:true});
 const scene=new T.Scene(),camera=view.camera;
 scene.fog=new T.FogExp2(0x101822,.035);
 const uniforms={ink:{value:new T.Vector3(.052,.082,.121)}};
 for(const key of ['density','clock','power','phase','stage','run','shock','delivery','focus','agentFocus','join'])uniforms[key]={value:0};
 const material=new T.ShaderMaterial({uniforms,vertexShader,fragmentShader});
 const body=anatomy(net);
 scene.add(new T.Mesh(body,material));
 const dust=sprites(scene,2200,false),glow=sprites(scene,20,true);
 for(let i=0;i<dust.pos.count;i++){
  dust.pos.setXYZ(i,net.rand()*38-19,net.rand()*25-12.5,net.rand()*28-16);
  dust.size.setX(i,.012+net.rand()*.05)
 }
 function resize(low){
  const cap=low?455000:2050000;
  body.setDrawRange(0,low?body.userData.mainCount:Infinity);
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.65,Math.sqrt(cap/(innerWidth*innerHeight))));
  renderer.setSize(innerWidth,innerHeight,false);
  dust.g.setDrawRange(0,low?950:2200)
 }
 resize(false);
 // The beam grows from the draggable tip in world space.
 const beam=new T.Mesh(new T.CylinderGeometry(.017,.033,1,10),new T.MeshBasicMaterial({color:0xb1f8ee}));
 beam.rotation.z=Math.PI/2;scene.add(beam);
 const point=new T.Vector3();
 function render(s){
  const density=scene.fog.density=.023*Math.min(1,camera.aspect*1.1)+.16*s.inside+.195*s.join+.13*s.agent;
  const values={density,clock:s.reduced?0:s.time,power:s.power,phase:s.phase,stage:s.stage,run:s.run,shock:s.shock,delivery:s.delivery,focus:s.tool,agentFocus:s.agent,join:s.join};
  for(const key in values)uniforms[key].value=values[key];
  for(const layer of [dust,glow]){
   layer.uniforms.scale.value=canvas.height*camera.zoom;
   layer.uniforms.density.value=density
  }
  let n=0;
  function flash(p,strength=1.2){
   glow.pos.setXYZ(n,p.x,p.y,p.z);glow.size.setX(n++,strength)
  }
  const span=s.join>.01?s.fill:s.power;
  beam.visible=span>0&&s.p>.41;
  if(beam.visible){
   beam.scale.y=1.66*span;beam.position.set(-.83+.83*span,0,5);
   flash(point.copy(net.tips[0]).lerp(net.tips[1],s.fill),1.2*s.join)
  }
  if(s.join>.1&&s.fill<1){
   for(let i=0;i<6;i++){
    const t=((s.reduced?0:s.time)*.53+i*.173)%1;
    flash(point.set((i%2?1:-1)*(.59-t*.21),.092*Math.sin(i*8+t*5),5.08),s.join*(.9+.12*Math.sin(t*Math.PI)))
   }
  }
  if(s.power>.01&&s.agent<.9)for(const curve of net.links)flash(curve.getPoint(s.phase,point),1.2*s.power);
  if(s.agent>.1&&s.stage<2)net.routes.forEach((c,i)=>{
   if((i===0)===(s.stage===0))flash(c.getPoint(s.run,point),1.22*s.agent)
  });
  if(s.delivery>=0||s.shock>=0)for(const p of net.centers){
   const d=s.delivery>=0?p.length()-s.delivery:p.distanceTo(beam.position)-s.shock;
   if(Math.abs(d)<.85)flash(p,1.24-.38*Math.abs(d))
  }
  glow.g.setDrawRange(0,n);glow.pos.needsUpdate=glow.size.needsUpdate=true;
  renderer.render(scene,camera)
 }
 return {resize,render}
}
