import * as T from 'three';
const {cos,sin,PI}=Math, tau=PI*2;
const V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const mix=(a,b,f)=>a+(b-a)*f;
const ramp=(a,b,t)=>{const k=Math.max(0,Math.min(1,(t-a)/(b-a)));return k*k*(3-2*k)};
export function volume(el,fallback){
 const context=el.getContext('webgl2',{alpha:true,failIfMajorPerformanceCaveat:true,powerPreference:'low-power',antialias:false});
 if(!context)throw Error('WebGL unavailable');
 el.addEventListener('webglcontextlost',fallback,{once:true});
 const renderer=new T.WebGLRenderer({canvas:el,context,alpha:true}),camera=new T.PerspectiveCamera(43,1,.06,65);
 const scene=new T.Scene(),brain=new T.Group(),forest=new T.Group(),tunnel=new T.Group();
 scene.add(brain,forest,tunnel);
 let seed=37653;
 const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
 const mesh=(parent,geometry,material)=>{
  const o=new T.Mesh(geometry,material);parent.add(o);return o
 };
 // Analytic studio lights and Fresnel edge. No reflection targets or external textures.
 const glass=new T.ShaderMaterial({
  uniforms:{awake:{value:0}},
  vertexShader:`varying vec3 n; varying vec3 v;
  void main(){vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=-p.xyz;gl_Position=projectionMatrix*p;}`,
  fragmentShader:`varying vec3 n;varying vec3 v;uniform float awake;
  void main(){
   vec3 N=normalize(n),V=normalize(v),R=reflect(-V,N);
   float edge=pow(1.-max(dot(N,V),0.),2.);
   float sky=smoothstep(-.25,.95,R.y);
   vec3 ink=mix(vec3(.035,.20,.23),vec3(.01,.36,.31),awake);
   vec3 col=mix(ink,vec3(.66,.98,.95),sky*.87+.12);
   col+=vec3(.12,.42,.38)*pow(max(-R.y,0.),3.);
   col+=vec3(.6,.99,.93)*edge;
   col+=.74*pow(max(dot(R,normalize(vec3(-.52,.72,.44))),0.),22.);
   col+=.7*smoothstep(.92,.96,R.x)*smoothstep(-.7,.4,R.y);
   col+=.48*exp(-abs(R.y-.24)*42.);
   gl_FragColor=vec4(col,1.);
  }`
 });
 const paths=[[[141,136,0],[119,65,12],[165,22,-7],[114,18,2],[64,35,-5]],[[156,91,9],[192,55,-6],[218,96,3],[195,143,10],[168,196,-5]],[[84,95,3],[95,134,0],[46,133,-8],[33,58,7],[14,99,0]]];
 const loose=[[113,113],[159,57],[187,101],[89,58],[60,70],[169,127],[19,129],[151,169]];
 const position=([x,y,z=0])=>V((x-116)/46,(106-y)/46,z/46);
 const dots=loose.map(position),branches=paths.map(arr=>arr.map(position));
 const globe=new T.SphereGeometry(1,24,16),pipe=new T.CylinderGeometry(1,1,1,16);
 const yAxis=V(0,1,0);
 const links=[];
 function beam(a,b,r,material=glass){
  const o=mesh(brain,pipe,material),dir=b.clone().sub(a);
  o.position.lerpVectors(a,b,.5);o.scale.set(r,dir.length(),r);o.quaternion.setFromUnitVectors(yAxis,dir.normalize());return o
 }
 function orb(v,r){
  const o=mesh(brain,globe,glass);o.position.copy(v);o.scale.setScalar(r);return o
 }
 for(const path of branches)path.forEach((p,i)=>{orb(p,.283);if(i)beam(path[i-1],p,.116)});
 const nodes=dots.map(p=>orb(p,.151));
 const ends=[[branches[0][0],branches[2][1]],[branches[0][1],branches[1][0]],[branches[0][4],branches[2][3]]];
 dots.forEach((v,i)=>ends.push([branches[[0,0,1,0,2,1,2,1][i]][[0,2,1,1,3,3,2,4][i]],v]));
 for(const [a,b] of ends)links.push(beam(a,b,.05));
 const wires=[],tips=[];
 for(let j=0;j<36;j++){
  const a=rand()*tau,r=1.8+rand()*1.5,b=V(r*cos(a),r*.86*sin(a),rand()*2-1);
  tips.push(b);
  let prev=dots[j%8];
  const curve=new T.QuadraticBezierCurve3(prev,V(b.x*.5+sin(a),b.y*.5+cos(a),rand()*3-1.5),b);
  for(let k=1;k<=16;k++){const q=curve.getPoint(k/16);wires.push(prev,q);prev=q}
 }
 function lines(group,data,color,opacity){
  const o=new T.LineSegments(new T.BufferGeometry().setFromPoints(data),new T.LineBasicMaterial({color,opacity,transparent:true,depthWrite:false}));group.add(o);return o
 }
 lines(brain,wires,0x368f88,.24);
 brain.add(new T.Points(new T.BufferGeometry().setFromPoints(tips),new T.PointsMaterial({color:0x49aa9d,size:.046})));
 // A shared branching mesh with tapered dendrites. All branches are batched in one buffer.
 const vertices=[],normals=[],indices=[];
 function tendril(base,dir,len,r,level){
  const n=level===2?13:7,sides=5;
  let p=base.clone(),d=dir.clone(),previous=-1;
  for(let i=0;i<=n;i++){
   const f=i/n,rad=r*(1-.91*f),start=vertices.length/3;
   const right=V().crossVectors(d,V(.12,.44,1)).normalize(),up=V().crossVectors(right,d);
   for(let j=0;j<sides;j++){
    const a=tau*j/sides,m=right.clone().multiplyScalar(cos(a)).addScaledVector(up,sin(a));
    vertices.push(p.x+rad*m.x,p.y+rad*m.y,p.z+rad*m.z);normals.push(m.x,m.y,m.z);
    if(previous>=0){
     const k=(j+1)%sides;
     indices.push(previous+j,previous+k,start+j,start+j,previous+k,start+k)
    }
   }
   if(level&&[Math.floor(n*.38),Math.floor(n*.73)].includes(i)){
    const off=right.clone().multiplyScalar(rand()>.5?1:-1).addScaledVector(up,rand()-.5);
    tendril(p,d.clone().addScaledVector(off,.82).normalize(),len*(.44+.22*rand()),rad*.57,level-1)
   }
   previous=start;d.addScaledVector(right,(rand()-.5)*.5).addScaledVector(up,(rand()-.5)*.4).normalize();
   p.addScaledVector(d,len/n)
  }
 }
 for(let i=0;i<9;i++){
  const a=i*tau/9;tendril(V(),V(cos(a),sin(a),rand()-.5).normalize(),1.65+rand(),.11+rand()*.08,2)
 }
 const geo=new T.BufferGeometry();
 geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3));geo.setAttribute('normal',new T.Float32BufferAttribute(normals,3));geo.setIndex(indices);
 const tissue=new T.ShaderMaterial({side:T.DoubleSide,
  vertexShader:`varying vec3 n; varying vec3 v; void main(){
   vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);v=-p.xyz;gl_Position=projectionMatrix*p;}`,
  fragmentShader:`varying vec3 n;varying vec3 v;void main(){
   vec3 N=normalize(n);float rim=pow(1.-abs(dot(normalize(v),N)),1.5);
   float shine=pow(max(dot(N,normalize(vec3(-.35,.7,.42))),0.),6.);
   vec3 col=vec3(.018,.15,.19)+vec3(.08,.58,.53)*rim+vec3(.27,.53,.46)*shine;
   gl_FragColor=vec4(mix(vec3(.045,.23,.26),col,1.-smoothstep(2.,15.,length(v))),1.);}`
 });
 const core=new T.MeshBasicMaterial({color:0x99fff2});
 const glow=document.createElement('canvas');glow.width=glow.height=128;
 const pen=glow.getContext('2d'),light=pen.createRadialGradient(64,64,1,64,64,64);
 light.addColorStop(0,'#ecffff');light.addColorStop(.17,'#75fff9cc');light.addColorStop(.47,'#4ae4d940');light.addColorStop(1,'#3affef00');
 pen.fillStyle=light;pen.fillRect(0,0,128,128);
 const halo=new T.SpriteMaterial({map:new T.CanvasTexture(glow),depthWrite:false,blending:T.AdditiveBlending});
 const cells=[];
 for(let j=0;j<10;j++){
  const cell=new T.Group();forest.add(cell);cells.push(cell);
  mesh(cell,geo,tissue);mesh(cell,globe,tissue).scale.set(.4,.36,.34);
  const nucleus=mesh(cell,globe,core);nucleus.scale.setScalar(.105);nucleus.position.z=.32;
  const haze=new T.Sprite(halo);haze.position.z=.46;haze.scale.setScalar(1.6);cell.add(haze);
  cell.rotation.set(rand()*.5-.25,rand()*.55-.27,j*2.37);
  cell.userData.size=.85+rand()*.55
 }
 const spores=Array.from({length:440},()=>V((rand()-.5)*12,(rand()-.5)*10,5-rand()*34));
 forest.add(new T.Points(new T.BufferGeometry().setFromPoints(spores),new T.PointsMaterial({color:0x95fff4,size:.023,transparent:true,opacity:.76})));
 const cables=[];
 for(let n=0;n<18;n++){
  const angle=n*tau/18;let prev;
  for(let j=0;j<65;j++){
   const a=angle+j*.033,r=2.7+sin(j*.23+angle)*.19;
   const q=V(r*cos(a)+sin(j*.13),r*sin(a)+cos(j*.16)*.45,6-j*.65);
   if(prev)cables.push(prev,q);prev=q
  }
 }
 lines(tunnel,cables,0x9cffed,.19);
 const torus=new T.TorusGeometry(2.46,.049,6,80);
 for(let j=0;j<8;j++){
  const o=mesh(tunnel,torus,glass);
  o.position.set(sin((j*4+6)*.2),cos((j*4+6)*.246)*.45,-j*4);
  o.rotation.y=.16*sin(j)
 }
 // A single shared buffer renders the four sculptures in their reserved DOM slots.
 const exhibits=new T.Scene(),ortho=new T.OrthographicCamera(0,1,1,0,.1,2200);
 ortho.position.z=1000;
 const models=Array.from({length:4},()=>{const g=new T.Group();exhibits.add(g);return g});
 const pearl=new T.MeshPhongMaterial({color:0xc8f6f2,specular:0xffffff,shininess:64});
 const sea=new T.MeshPhongMaterial({color:0x25b8a6,specular:0xbcfff9,shininess:32});
 const shadow=new T.MeshPhongMaterial({color:0x126273,specular:0x68ddd1,shininess:42});
 exhibits.add(new T.HemisphereLight(0xe7fffe,0x1f625b,1.65));
 const key=new T.DirectionalLight(0xffffff,2.25);key.position.set(-3,6,5);exhibits.add(key);
 const rim=new T.DirectionalLight(0x82fff1,2.4);rim.position.set(4,1,-2);exhibits.add(rim);
 function relief(parent,points,material,z=0,depth=.09,bevel=.025){
  const shape=new T.Shape(points.map(([x,y])=>new T.Vector2(x,y)));
  const geo=new T.ExtrudeGeometry(shape,{depth,bevelSize:bevel,bevelThickness:bevel,bevelSegments:3});
  const object=mesh(parent,geo,material);object.position.z=z;return object
 }
 const [mail,lens,gear,plane]=models;
 relief(mail,[[-.88,-.62],[.88,-.62],[.88,.37],[0,.93],[-.88,.37]],shadow,-.2);
 relief(mail,[[-.65,-.41],[.65,-.41],[.65,.69],[-.65,.69]],pearl,-.06);
 for(let j=0;j<2;j++){
  const stripe=mesh(mail,new T.BoxGeometry(.79-j*.21,.06,.025),sea);stripe.position.set(-.09-j*.105,.48-j*.177,.07)
 }
 relief(mail,[[-.88,-.62],[.88,-.62],[.88,.36],[0,-.2],[-.88,.36]],sea,.09);
 relief(mail,[[-.88,-.62],[.88,-.62],[0,-.02]],glass,.21);
 const lensHead=mesh(lens,new T.TorusGeometry(.6,.115,12,56),glass);lensHead.position.set(-.21,.21,0);
 const pane=mesh(lens,new T.CircleGeometry(.56,40),new T.MeshPhongMaterial({color:0x62dad6,transparent:true,opacity:.35,side:T.DoubleSide}));pane.position.copy(lensHead.position);
 const grip=mesh(lens,new T.CapsuleGeometry(.135,.65,5,16),pearl);grip.position.set(.53,-.53,0);grip.rotation.z=PI/4;
 const cog=new T.Shape();
 for(let n=0;n<40;n++){
  const a=tau*n/40,r=n%4<2?.89:.69;
  if(!n)cog.moveTo(r,0);else cog.lineTo(cos(a)*r,sin(a)*r)
 }
 cog.closePath();const hole=new T.Path();hole.absarc(0,0,.35,0,tau,true);cog.holes.push(hole);
 const wheel=mesh(gear,new T.ExtrudeGeometry(cog,{depth:.27,bevelSize:.038,bevelThickness:.045,bevelSegments:3}),sea);
 wheel.position.z=-.14;
 mesh(gear,new T.TorusGeometry(.37,.05,10,44),pearl).position.z=.17;
 relief(plane,[[-1,.12],[.97,.79],[-.34,-.18]],pearl,0,.06);
 relief(plane,[[-.34,-.18],[.97,.79],[-.29,-.81]],shadow,0,.055);
 relief(plane,[[-.18,-.32],[.97,.79],[.36,-.73]],glass,.085,.055);
 relief(plane,[[-.29,-.81],[-.18,-.32],[.11,-.55]],sea,.018,.04);
 const slots=[...document.querySelectorAll('.case .object')];
 let frames;
 function display(t,s){
  if(!frames)frames=slots.map(el=>el.getBoundingClientRect());
  ortho.right=width;ortho.top=height;ortho.updateProjectionMatrix();
  models.forEach((model,i)=>{
   const b=frames[i],unit=Math.min(b.width,b.height)*.405;
   model.position.set(b.x+b.width/2,height-b.y-b.height/2+unit*.035*sin(t*1.4+i),0);
   const active=slots[i].parentElement.matches(':hover,:focus-visible');
   const tilt=s.reduced?0:(s.x/width-.5)*.29+.13*sin(t*.84+i);
   model.rotation.set(-.16+.06*sin(t+i),[-.39,.35,-.5,.39][i]+tilt,(i===2?t*.21:.04*cos(t*.9+i)));
   model.scale.setScalar(unit*(active&&!s.reduced?1.06:1))
  });
  renderer.render(exhibits,ortho)
 }
 // Rounded axon terminals, with a moving light under the membrane.
 const synapse=new T.Group();scene.add(synapse);
 const skin=new T.ShaderMaterial({
  uniforms:{stamp:{value:0},joined:{value:0}},side:T.DoubleSide,
  vertexShader:`varying vec3 n,v,p;
   void main(){vec4 q=modelViewMatrix*vec4(position,1.);p=position;n=normalize(normalMatrix*normal);v=-q.xyz;gl_Position=projectionMatrix*q;}`,
  fragmentShader:`varying vec3 n,v,p;uniform float stamp,joined;
   void main(){
    vec3 N=normalize(n),V=normalize(v),R=reflect(-V,N);
    float fres=pow(1.-abs(dot(V,N)),2.2);
    float key=clamp(dot(N,normalize(vec3(-.2,.9,.55))),0.,1.);
    float glow=exp(-p.y*2.4);
    float pulse=pow(.5+.5*cos(4.*p.y+stamp*2.),7.);
    vec3 col=mix(vec3(.008,.065,.108),vec3(.035,.52,.51),key);
    col+=vec3(.21,.63,.58)*pow(max(0.,R.y),12.);
    col+=vec3(.36,.98,.89)*fres;
    col+=vec3(.25,.9,.79)*glow*(.42+joined*.4);
    col+=vec3(.025,.15,.15)*pulse;
    col+=vec3(.06,.26,.26)*pow(max(-R.y,0.),6.);
    gl_FragColor=vec4(col,1.);
   }`
 });
 const profile=[];
 for(let j=0;j<=72;j++){
  const u=j/72,x=11*u*u;
  const r=(1.04-.61*ramp(.62,2.54,x)+.06*sin(1.38*x))*Math.sqrt(1-Math.exp(-4*x));
  profile.push(new T.Vector2(r,x))
 }
 const membrane=new T.LatheGeometry(profile,40);
 const terminals=[-1,1].map(direction=>{
  const o=mesh(synapse,membrane,skin);
  o.rotation.z=-direction*PI/2;
  return o
 });
 const impulse=mesh(synapse,globe,core);impulse.scale.setScalar(.105);
 const bloom=new T.Sprite(halo);synapse.add(bloom);
 function link(s,t){
  const joined=ramp(4.72,5.34,s.u),span=7.1*Math.min(1,camera.aspect);
  const gap=span*mix(.167,.006,joined);
  skin.uniforms.stamp.value=t;skin.uniforms.joined.value=joined;
  terminals.forEach((o,i)=>{
   const dir=i?1:-1;
   o.position.set(gap*dir,-.16,0);
   o.scale.set(span*.133,Math.max(1,camera.aspect*.5),span*.133);
   o.rotation.y=dir*(.18+.08*sin(t*.6));
   o.rotation.z=-dir*PI/2+.095+.04*sin(t*.7+i)
  });
  impulse.position.set(gap*(2*ramp(4.37,4.98,s.u)-1),-.16,.07+joined*.52);
  impulse.scale.setScalar(span*(.016+joined*.009));bloom.position.copy(impulse.position);
  bloom.position.z+=.11;bloom.scale.setScalar(span*(.22+.025*sin(t*3)+joined*.45))
 }
 let width,height,compact;
 function resize(low=false){
  frames=null;width=document.documentElement.clientWidth;height=innerHeight;compact=width/height<.8;
  const d=Math.min(devicePixelRatio,1.65,Math.sqrt((low?500000:1350000)/(width*height)));
  renderer.setSize(Math.round(width*d),Math.round(height*d),false);
  camera.aspect=width/height;camera.updateProjectionMatrix();
  cells.forEach((o,i)=>{
   o.position.set((i%2?1:-1)*(compact?.98:1.94),sin(i*2.6+.38)*1.45,1-i*2.25);
  })
 }
 resize();
 function render(s,t){
  const u=s.u,exit=ramp(11.7,13,u),zoom=ramp(1.2,2.26,u);
  const a=width/height;
  el.classList.toggle("sculptures",s.step===6);
  if(s.step===6){
   el.style.opacity=s.fade;
   display(t,s);return
  }
  frames=null;
  brain.visible=u<2.24||u>10.86;
  forest.visible=u>2.36&&u<4.24;
  synapse.visible=s.step===4;
  tunnel.visible=s.step===5;
  if(!brain.visible&&!forest.visible&&!tunnel.visible&&!synapse.visible){el.style.opacity=0;return}
  camera.position.set(0,0,9);camera.rotation.set(0,0,0);
  let opacity=1;
  if(synapse.visible){link(s,t);opacity=s.fade}
  else if(brain.visible){
   const final=u>10,depth=final?1-ramp(10.74,11.64,u):zoom;
   const cx=compact?.5:final?mix(.5,.26,exit):mix(.704,.5,zoom);
   const cy=compact?(final?mix(.425,.32,exit):mix(.63,.5,zoom)):(final?mix(.425,.5,exit):.49);
   const span=9*Math.tan(43*PI/360)*2;
   const factor=compact?Math.min(a*1.18,final?.98:1.03):Math.min(a*.62,1.08);
   brain.position.set((cx-.5)*span*a,(.5-cy)*span,depth*7.6);
   brain.scale.setScalar(factor*(1-.19*exit));
   brain.rotation.set(s.reduced?0:(s.y/height-.5)*.28,s.reduced?0:sin(t*.43)*.18+(s.x/width-.5)*.38+.64*depth+(final?0:sin(u*2.55)*.48),final?-.22*depth:.17*(1-ramp(0,1.12,u))-.28*zoom);
   brain.updateMatrixWorld();camera.updateMatrixWorld();
   glass.uniforms.awake.value=final?1:1-ramp(0,.97,u);
   links.forEach((m,i)=>{const f=ramp(10.88+i*.065,11.31+i*.065,u)*(1-exit);m.visible=f>.01;m.scale.x=m.scale.z=.057*f});
   nodes.forEach((m,i)=>{
    m.scale.setScalar(s.tool===i?.22:.155);
    if(s.step===1){
     const q=m.getWorldPosition(V()).project(camera),x=(q.x+1)*width/2,y=(1-q.y)*height/2;
     s.place(s.tools[i],x,y);if(s.tool===i)s.place(s.tip,x,y-12)
    }
   });
   opacity=final?ramp(10.75,11.18,u):1-ramp(1.67,2.18,u)
  }else if(forest.visible){
   const travel=ramp(2.38,4.94,u);
   camera.position.set(sin(travel*9)*.25+(s.x/width-.5)*.39,cos(travel*8)*.26+(s.y/height-.5)*.23,7-travel*19);
   camera.rotation.z=.115*sin(travel*tau);
   cells.forEach((o,i)=>{
    const distance=camera.position.z-o.position.z;
    o.visible=distance>1.3;
    if(o.visible){
     o.scale.setScalar(o.userData.size*(compact?.68:.86)*ramp(1.3,4.8,distance));
     o.rotation.z=i*2.37+.065*sin(t*.6+i)
    }
   });
   opacity=ramp(2.36,2.93,u)*(1-ramp(3.9,4.24,u))
  }else{
   const z=6-31*ramp(5.46,9.42,u);
   camera.position.set(sin((6-z)*.2),cos((6-z)*.246)*.45,z);
   camera.rotation.z=.38*z;
   opacity=ramp(5.66,6.1,u)*(1-ramp(8.97,9.32,u))
  }
  el.style.opacity=opacity;renderer.render(scene,camera)
 }
 return {render,resize}
}