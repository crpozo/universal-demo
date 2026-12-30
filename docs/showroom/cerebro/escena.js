import * as T from 'three';
export const clamp=x=>Math.max(0,Math.min(1,x));
export const ease=x=>clamp(x)**2*(3-2*clamp(x));
export const V=(...a)=>new T.Vector3(...a);
const spline=points=>new T.CatmullRomCurve3(points);
export function network(){
 let seed=913;
 const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
 const centers=[V(-4,1.9,1),V(4,1.7,1.6),V(-3,-2,-1),V(3.6,-1.9,-1.6),V()];
 const ports=[V(-1.25,.04,.03),V(1.12,.52,0),V(1.12,-.52,0)];
 const tips=[V(-.83,0,5),V(.83,0,5)];
 const paths=[],nodes=[];
 function branch(points,radius,id,kind=0){
  const curve=spline(points);
  paths.push({curve,radius,id,kind});
  return curve
 }
 // kind 0 local, 1 inter-cluster, 2 terminals, 3..5 agent routes
 centers.forEach((c,id)=>{
  nodes.push({p:c,r:id===4?.34:.52,id});
  const count=id===4?5:16;
  for(let i=0;i<count;i++){
   const a=6.283*(i+rand()*.65)/count,d=V(Math.cos(a),Math.sin(a),rand()*1.9-.95);
   const side=V(-d.y,d.x,rand()-.5),len=(id===4?1.18:2.15)*(.55+rand()*.65);
   const at=(u,k)=>c.clone().addScaledVector(d,len*u).addScaledVector(side,k);
   const end=at(1,rand()*.44-.22);
   if(id===4){end.z=-1.2;d.z=-1.1}
   branch([c,at(.24,-.06),at(.62,.12),end],.14,id);
   nodes.push({p:end,r:.065+rand()*.125,id});
   for(let j=-1;j<=1;j+=2){
    const fork=end.clone().addScaledVector(d,.4+rand()*.56).addScaledVector(side,j*(.2+rand()*.42));
    branch([end,end.clone().lerp(fork,.54).addScaledVector(side,-j*.08),fork],.045,id);
    nodes.push({p:fork,r:.035+rand()*.045,id})
   }
  }
 });
 const links=centers.slice(0,4).map((c,i)=>branch([V(),V(c.x*.3,c.y*.7,-.55),V(c.x*.75,c.y*.52,c.z+.5),c],.072,i,1));
 tips.forEach((p,i)=>{
  const sign=i?1:-1;
  branch([centers[i],V(4*sign,.35,3.6),V(2.2*sign,-.22,4.85),p],.17,i,2);
  nodes.push({p,r:.235,id:i,kind:2})
 });
 const routes=ports.map((p,i)=>{
  nodes.push({p,r:.17,id:4,kind:i+3});
  const mid=V(p.x*.55,p.y*.45+(i===2?-.12:.12),.3);
  return branch(i?[V(),mid,p]:[p,mid,V()],.075,4,i+3)
 });
 return {centers,ports,tips,paths,nodes,links,routes,rand}
}

// Both splines share the same knots. Repeated positions pin the framing during input.
export function rig(net){
 const camera=new T.PerspectiveCamera(46,1,.075,95);
 const knots=[0,.12,.23,.32,.379,.43,.469,.61,.633,.66,.786,.83,.9,1];
 const proj=V(),look=V(),offset=V();
 let path,aim,portrait,w,h;
 function resize(){
  w=innerWidth;h=innerHeight;portrait=w/h<.8;
  camera.aspect=w/h;
  const far=portrait?17.2/camera.aspect:Math.max(14.4,22/camera.aspect);
  const near=4.4;
  const link=9;
  path=spline([V(-.42*far,2,far),V(-3,1,far*.95),V(far*.43,2.6,far*.84),
   V(7,2.2,6),V(4.88,1.33,4.34),V(.74,.24,link-.35),V(0,0,link),V(0,0,link),
   V(0,.04,5.85),V(0,0,near),V(0,0,near),V(-3,1.7,far*.64),V(-2,2,far),V(4,1,far*1.12)]);
  aim=spline([V(),V(),V(),V(3.5,1.6,1),net.centers[1],V(0,0,5),V(0,0,5),V(0,0,5),
   V(),V(),V(),V(),V(),V()])
 }
 function update(s){
  const p=s.p;
  let k=0;
  while(k<knots.length-2&&p>knots[k+1])k++;
  const f=(p-knots[k])/(knots[k+1]-knots[k]);
  // Cubic time remap keeps the spline velocity continuous at chapter boundaries.
  const velocity=j=>[0,6,7,9,10,knots.length-1].includes(j)?0:2/(knots[j+1]-knots[j-1]);
  const span=knots[k+1]-knots[k];
  const t=ease(f)+span*f*(1-f)*((1-f)*velocity(k)-f*velocity(k+1));
  const q=(k+(k===6||k===9?0:t))/(knots.length-1);
  path.getPoint(q,camera.position);aim.getPoint(q,look);
  const start=1-ease((p-.22)/.11),end=ease((p-.9)/.08);
  const strength=1-.85*ease((p-.42)/.07)*(1-ease((p-.78)/.07));
  offset.set(s.mx*.23,s.my*.14,0).multiplyScalar(strength);
  camera.position.add(offset);camera.lookAt(look);
  camera.zoom=1-(1-Math.min(1,camera.aspect*1.09))*ease((p-.29)/.09)*(1-ease((p-.78)/.07));
  camera.updateProjectionMatrix();
  camera.projectionMatrix.elements[8]=portrait?0:-.416*start+.49*end;
  camera.projectionMatrix.elements[9]=portrait?.31*start-.34*end:-.16*ease((p-.8)/.08)*(1-end);
  camera.updateMatrixWorld();
 }
 function screen(p){
  proj.copy(p).project(camera);
  return [(1+proj.x)*w/2,(1-proj.y)*h/2,proj.z]
 }
 function layout(s){
  if(s.step===1)s.tools.forEach((el,i)=>{
   const [x,y,z]=screen(net.centers[i]);
   el.hidden=z>1||z<0;s.place(el,x,y);
   if(i===s.tool)s.place(s.tip,x,y-9)
  });
  if(s.step===3){
   s.ends=net.tips.map(screen);
   s.place(s.terminal,s.ends[0][0]+s.fill*(s.ends[1][0]-s.ends[0][0]),s.ends[0][1])
  }
  if(s.step===4)s.labels.forEach((el,i)=>{
   const [x,y]=screen(net.ports[i]);
   s.place(el,x,y+(i===1?-1:1)*Math.min(42,h*.069))
  })
 }
 resize();
 return {camera,resize,update,layout,screen}
}

// Project the same world for devices without WebGL.
export function light(canvas,net,view){
 const ctx=canvas.getContext('2d');
 function resize(){canvas.width=innerWidth;canvas.height=innerHeight}
 resize();
 function render(s){
  const w=canvas.width,h=canvas.height;
  ctx.clearRect(0,0,w,h);
  function dot(p,r,on){
   const [x,y,z]=view.screen(p);
   if(z>1||z<0)return;
   const size=Math.min(h*.3,r*h*view.camera.zoom*(1-z+.001)*7.8);
   const g=ctx.createRadialGradient(x,y,0,x,y,size);
   g.addColorStop(0,on?'#ccfffb':'#cddbea');g.addColorStop(.7,on?'#478d91':'#475a6d');g.addColorStop(1,'#182633');
   ctx.fillStyle=g;ctx.beginPath();ctx.arc(x,y,size,0,6.284);ctx.fill()
  }
  for(const {curve,kind,id} of net.paths){
   if(kind===1&&!s.power)continue;
   ctx.beginPath();
   let pen=false;
   for(const p of curve.points){
    const [x,y,z]=view.screen(p);
    if(z>1||z<0){pen=false;continue}
    if(pen)ctx.lineTo(x,y);else ctx.moveTo(x,y);pen=true
   }
   ctx.strokeStyle=kind===1?'#65bcbf':'#7990a772';ctx.lineWidth=kind===2?9:1.5;ctx.stroke()
  }
  for(const {p,r,kind} of net.nodes)dot(p,r,kind>=3?s.stage>=+(kind>3):s.power>.5);
  if(s.step===3&&s.fill){
   const [a,b]=s.ends;
   ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(a[0]+(b[0]-a[0])*s.fill,a[1]);
   ctx.strokeStyle='#aefcf7';ctx.lineWidth=4;ctx.stroke()
  }
  if(s.shock>=0||s.delivery>=0){
   const [x,y]=view.screen(s.shock>=0?V(0,0,5):V());
   ctx.strokeStyle='#94efea87';ctx.lineWidth=2;ctx.beginPath();
   ctx.arc(x,y,Math.max(s.shock,s.delivery)*h*.24,0,6.284);ctx.stroke()
  }
  if(s.power&&s.step===5)net.links.forEach(c=>dot(c.getPoint(s.phase),.11,true));
  if(s.step===4&&s.stage<2)net.routes.forEach((c,i)=>{if((i===0)===(s.stage===0))dot(c.getPoint(s.run),.085,true)})
 }
 return {resize,render}
}
