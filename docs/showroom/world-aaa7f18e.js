import * as T from 'three';

// All chapters share one small drawing buffer, one camera and the same materials.
export function createStage(canvas,onFallback){
 const gl=canvas.getContext('webgl2',{alpha:true,antialias:false,failIfMajorPerformanceCaveat:true,powerPreference:'low-power'});
 if(!gl)throw Error('WebGL 2 unavailable');
 const renderer=new T.WebGLRenderer({canvas,context:gl,alpha:true});
 canvas.addEventListener('webglcontextlost',onFallback,{once:true});
 const camera=new T.PerspectiveCamera(36,1,.1,38),scene=new T.Scene();
 camera.position.z=9;
 const group=parent=>{const g=new T.Group();parent.add(g);return g};
 const body=group(scene),orbit=group(scene);
 const geometry=new Map(),materials=new Map();
 const ball=new T.SphereGeometry(1,20,14),box=new T.BoxGeometry();
 const up=new T.Vector3(0,1,0),V=(x,y,z)=>new T.Vector3(x,y,z);
 const add=(parent,geo,mat,x=0,y=0,z=0)=>{
  const m=new T.Mesh(geo,mat);m.position.set(x,y,z);parent.add(m);return m
 };
 // Baked studio reflections, no environment downloads, lights or shadow maps.
 function enamel(ink){
  if(materials.has(ink))return materials.get(ink);
  const c=document.createElement('canvas');c.width=c.height=192;
  const g=c.getContext('2d'),base=new T.Color(ink);
  const tint=(white,k)=>'#'+base.clone().lerp(new T.Color(white),k).getHexString();
  let grad=g.createLinearGradient(32,0,138,185);
  for(const [pos,col] of [[0,'white'],[.12,tint(0xffffff,.42)],[.38,ink],[.58,tint(0x00181f,.85)],[.76,ink],[1,tint(0xffffff,.52)]])grad.addColorStop(pos,col);
  g.fillStyle=grad;g.fillRect(0,0,192,192);
  grad=g.createRadialGradient(96,96,40,96,96,96);
  for(const [pos,col] of [[0,'#ffffff00'],[.72,'#ffffff00'],[.87,'#ffffff99'],[.94,'#ffffffee'],[1,'#083838b0']])grad.addColorStop(pos,col);
  g.fillStyle=grad;g.fillRect(0,0,192,192);
  g.fillStyle='#ffffffce';g.beginPath();g.ellipse(61,45,31,9,-.48,0,Math.PI*2);g.fill();
  g.fillStyle='#ffffff85';g.beginPath();g.ellipse(149,124,5,24,.56,0,Math.PI*2);g.fill();
  const texture=new T.CanvasTexture(c);texture.colorSpace=T.SRGBColorSpace;
  const mat=new T.MeshMatcapMaterial({matcap:texture});
  materials.set(ink,mat);return mat
 }
 const mint=enamel('#20baa1'),dark=enamel('#12344d'),ice=enamel('#c4efe9'),blue=enamel('#5695c2'),amber=enamel('#ffad63');
 const solid=color=>new T.MeshBasicMaterial({color});
 const white=solid(0xffffff),light=solid(0x8affed);
 const sphere=(parent,m,x,y,z,r)=>{const o=add(parent,ball,m,x,y,z);o.scale.setScalar(r);return o};
 function rod(parent,a,b,r,m){
  const delta=b.clone().sub(a),mid=a.clone().lerp(b,.5);
  const o=add(parent,cylinder,m,mid.x,mid.y,mid.z);
  o.scale.set(r,delta.length(),r);o.quaternion.setFromUnitVectors(up,delta.normalize());return o
 }
 const cylinder=new T.CylinderGeometry(1,1,1,12);
 function ring(parent,r,tube,mat){
  const key=r+'-'+tube;
  if(!geometry.has(key))geometry.set(key,new T.TorusGeometry(r,tube,6,88));
  return add(parent,geometry.get(key),mat)
 }
 const hero=group(body),paths=[],sparks=[];
 const logo=[[[141,136,0],[119,65,.32],[165,22,-.27],[114,18,.12],[64,35,-.31]],
 [[156,91,.39],[192,55,.04],[218,96,-.1],[195,143,.35],[168,196,-.1]],
 [[84,95,.2],[95,134,-.26],[46,133,.14],[33,58,-.16],[14,99,.33]]];
 function brain(parent){
  for(const branch of logo){
   const points=branch.map(([x,y,z])=>V((x-116)/47,(106-y)/47,z));
   points.forEach((p,i)=>{
    sphere(parent,mint,p.x,p.y,p.z,.286);
    if(i)rod(parent,points[i-1],p,.125,mint)
   });
   paths.push(points);sparks.push(sphere(parent,light,0,0,0,.144))
  }
  for(const [i,[x,y]] of [[113,113],[159,57],[187,101],[89,58],[60,70],[169,127],[19,129],[151,169]].entries()){
   sphere(parent,i%3===0?dark:mint,(x-116)/47,(106-y)/47,Math.sin(i*3.7)*.48,.17)
  }
 }
 brain(hero);
 // Batch fixed nodes and links without grouping the moving pulses.
 function batch(parent,geo,material){
  const items=parent.children.filter(o=>o.geometry===geo&&o.material===material);
  const instances=new T.InstancedMesh(geo,material,items.length);
  items.forEach((item,i)=>{
   item.updateMatrix();instances.setMatrixAt(i,item.matrix);parent.remove(item)
  });
  instances.computeBoundingSphere();parent.add(instances)
 }
 batch(hero,ball,mint);batch(hero,ball,dark);batch(hero,cylinder,mint);
 const points=[],links=[];
 // Fibonacci distribution avoids clumps and keeps the flight deterministic.
 for(let i=0;i<128;i++){
  const y=1-2*(i+.5)/128,a=i*2.399963,r=Math.sqrt(1-y*y);
  const v=V(Math.cos(a)*r,y,Math.sin(a)*r).multiplyScalar(2.52);
  points.push(v);
  if(i>=13){links.push(points[i-13],v);if(i%2===0)links.push(points[i-8],v)}
 }
 const meshNet=new T.LineSegments(new T.BufferGeometry().setFromPoints(links),new T.LineBasicMaterial({color:0x5fb8b0,transparent:true,opacity:.21,depthWrite:false}));
 const dust=new T.Points(new T.BufferGeometry().setFromPoints(points),new T.PointsMaterial({color:0x399990,size:.05,transparent:true,opacity:.65}));
 orbit.add(meshNet,dust);
 const systems=group(body);
 const satellites=[];
 for(let i=0;i<6;i++){
  const a=i*Math.PI/3+.18,v=V(2.11*Math.cos(a),2.11*Math.sin(a),.42*Math.sin(2*a));
  const s=group(systems);s.position.copy(v);satellites.push(s);
  rod(systems,V(0,0,0),v,.018,mint);
  sphere(s,[ice,mint,blue,ice,dark,mint][i],0,0,0,.32);
  const halo=ring(s,.42,.018,dark);halo.rotation.x=1.2;
 }
 batch(systems,cylinder,mint);
 const charts=group(body),bars=[];
 for(let i=0;i<3;i++){
  const x=(i-1)*1.38;
  const bar=add(charts,box,[mint,amber,ice][i],x,0,0);
  bars.push(bar);
  const base=add(charts,box,i===1?amber:dark,x,-1.69,0);base.scale.set(1.23,.15,1.23)
 }
 const agent=group(body);
 sphere(agent,ice,0,.35,0,1).scale.set(1.54,1.17,1.12);
 sphere(agent,dark,0,.32,.6,1).scale.set(1.36,.86,.67);
 const eyes=[];
 for(const s of [-1,1]){
  const eye=sphere(agent,light,s*.46,.4,1.226,.15);eyes.push(eye);
  sphere(agent,mint,s*1.45,.35,0,.35).scale.set(.28,.53,.45);
  sphere(agent,mint,s*.83,-1.28,0,.3).scale.set(.25,.49,.36)
 }
 sphere(agent,ice,0,-1.19,0,.72).scale.y=.83;
 ring(agent,.65,.065,mint).position.y=-1.15;
 rod(agent,V(0,1.32,0),V(0,1.96,0),.045,dark);sphere(agent,mint,0,2,0,.17);
 const stage=ring(agent,1.32,.04,mint);stage.rotation.x=1.34;stage.position.y=-2.03;
 const portal=group(body);
 for(let i=0;i<3;i++){const o=ring(portal,2.14+i*.17,i===0?.08:.024,[mint,ice,mint][i]);o.rotation.x=.08*i}
 const flight=group(scene);
 for(let i=0;i<5;i++){
  const o=ring(flight,1.55+i*.12,.026,i%2?mint:ice);
  o.position.z=4-i*2.5;o.rotation.y=.22*Math.sin(i);o.rotation.x=.16*Math.cos(i)
 }
 // One canvas texture per document. The text stays in the DOM for assistive technology.
 function sheet(kind){
  const c=document.createElement('canvas');c.width=928;c.height=672;
  const g=c.getContext('2d');g.fillStyle=kind==='bill'?'#ffffff':'#f0faf9';g.fillRect(0,0,928,672);
  g.strokeStyle='#9bcac4';g.lineWidth=5;g.strokeRect(0,0,928,672);
  const text=(s,x,y,sz=35,color='#143044')=>{g.fillStyle=color;g.font='500 '+sz+'px Outfit, sans-serif';g.fillText(s,x,y)};
  if(kind==='bill'){
   g.fillStyle='#12394a';g.fillRect(0,0,928,122);
   text('Ventas    /    Diciembre',52,78,42,'white');text('USD',771,76,33,'#96d8ce');
   for(const [i,line] of [['Cliente','Factura','Importe'],['Grupo Norte','4468','1.247,50'],['Grupo Norte','4468','1.247,50'],['Casa Sur','4469','850,00']].entries()){
    g.fillStyle=['#fff','#e1f6ef','#ffe8c8','#fff'][i];g.fillRect(24,146+i*116,880,113);
    line.forEach((s,j)=>text(s,[52,447,690][j],216+i*116,i?39:31))
   }
  }else{
   text('Grupo Norte',54,86,48);text('09:42',730,86,35);
   g.fillStyle='#96d8ce';g.fillRect(54,120,800,3);g.font='500 47px Outfit, sans-serif';const left=54+g.measureText('la factura ').width;
   g.fillRect(left-4,250,g.measureText('4468').width+8,62);
   text('Hola, ¿me confirman el total de',54,209,47);
   text('la factura 4468?',54,297,47)
  }
  const texture=new T.CanvasTexture(c);texture.colorSpace=T.SRGBColorSpace;
  return new T.MeshBasicMaterial({map:texture})
 }
 const ledger=group(body),mail=group(body);
 function slab(parent,w,h,d,m,x,y,z){
  const o=add(parent,box,m,x,y,z);o.scale.set(w,h,d);return o
 }
 for(const i of [2,1,0]){
  const page=slab(ledger,4.53,3.29,.055,[white,ice,mint][i],0,0,-i*.24);
  page.rotation.z=i===1?.115:i===2?-.13:0
 }
 const pageGeo=new T.PlaneGeometry(4.53,3.29);
 const bill=add(ledger,pageGeo,white,0,0,.031);
 const laser=slab(ledger,4.66,.037,.06,mint,0,0,.09);
 slab(mail,4.34,2.58,.09,mint,0,-.7,-.25);
 const flap=fold([[-2.17,0],[2.17,0],[0,1.66]],mint,-.36);flap.position.y=.6;
 const letter=add(mail,pageGeo,white,0,.63,0);letter.scale.setScalar(.87);
 function fold(coords,m,z){
  const shape=new T.Shape(coords.map(([x,y])=>new T.Vector2(x,y)));
  return add(mail,new T.ShapeGeometry(shape),m,0,0,z)
 }
 fold([[-2.17,-2],[-2.17,.63],[0,-.9],[2.17,.63],[2.17,-2]],mint,.06);
 fold([[-2.17,-2],[0,-.42],[2.17,-2]],ice,.09);
 sphere(mail,dark,0,-.79,.13,.27);sphere(mail,light,0,-.79,.37,.095);
 let mx=0,my=0,previous=-1,stamp=0,limit=mobileLimit(),size=0;
 function mobileLimit(){return matchMedia('(pointer:coarse)').matches?640:880}
 function resize(px){
  const next=Math.min(limit,Math.max(240,Math.round(px*Math.min(1.6,Math.max(1.2,devicePixelRatio)))));
  if(next!==size){size=next;renderer.setSize(size,size,false)}
 }
 function render(i,phase,time,progress,x,y,quiet,scanAge){
  if(previous!==i){previous=i;stamp=time}
  const elapsed=quiet?5:time-stamp,t=quiet?0:time;
  const ease=u=>Math.min(1,Math.max(0,u)),zoom=ease((Math.abs(phase)-.13)/.37);
  mx+=(x-mx)*.1;my+=(y-my)*.1;
  const tilt=(i===1||i===3) ? .48 : 1;
  body.rotation.set(quiet?0:my*.15*tilt,quiet?0:(mx*.3+Math.sin(t*.72)*.15)*tilt,0);
  body.position.y=quiet?0:Math.sin(t*1.25)*.07;
  hero.visible=i===0||i===5;systems.visible=i===5;charts.visible=i===2;
  ledger.visible=i===1;mail.visible=i===3;agent.visible=i===4;portal.visible=i===6;
  hero.scale.setScalar(i===5 ? .43 : .95);
  hero.rotation.y=i===5?Math.sin(t)*.25:Math.sin(t*.52)*.19;
  for(let j=0;j<sparks.length;j++){
   const a=(t*.9+j*1.35)%4,k=Math.floor(a);
   sparks[j].position.lerpVectors(paths[j][k],paths[j][k+1],a-k);sparks[j].position.z+=.095
  }
  orbit.visible=i===0||i===5||zoom>.05;
  orbit.rotation.set(.12*t,.16*t+phase*2,phase);
  flight.visible=zoom>.04;flight.rotation.z=phase*2;
  flight.scale.setScalar(1+3*(1-zoom));flight.position.z=zoom*5;
  body.rotation.y+=phase*1.75;
  camera.position.z=9-zoom*6;
  body.scale.setScalar(phase>0?1:1-zoom*.66);
  if(i===1){
   if(bill.material===white)bill.material=sheet('bill');
   ledger.rotation.set(-.14,-.19,.035);
   laser.visible=scanAge<.8&&!quiet;laser.position.y=1.2-2.55*ease(scanAge/.8)
  }
  if(i===2){
   charts.rotation.set(.33,-.46,0);
   bars.forEach((bar,k)=>{
    const height=(k===1?3.18*progress+.025:k===0?3.18:2.17)*ease((elapsed-k*.08)*2.2);
    bar.scale.set(1.03,height,1.03);bar.position.y=-1.6+height/2
   })
  }
  if(i===3){
   if(letter.material===white)letter.material=sheet('mail');
   const lift=ease(elapsed*1.25);letter.position.y=-.46+1.25*lift;
   flap.rotation.x=(1-lift)*1.45;mail.rotation.z=.055*(1-lift)
  }
  if(i===4){
   agent.rotation.y=Math.sin(t)*.25;
   for(const eye of eyes)eye.scale.y=.25*(quiet?1:1-.92*Math.pow(Math.max(0,Math.cos(t*2.2)),90))
  }
  if(i===5){
   systems.rotation.z=t*.16;
   satellites.forEach((s,k)=>{s.rotation.y=t+k;s.scale.setScalar(ease((elapsed-k*.06)*2.5))})
  }
  if(i===6){body.rotation.set(0,phase,0);body.position.y=0;portal.rotation.z=t*.35}
  renderer.render(scene,camera)
 }
 return {render,resize,stats:()=>({...renderer.info.render,...renderer.info.memory}),lower(){limit=480;resize(size)},dispose(){renderer.dispose()}}
}
