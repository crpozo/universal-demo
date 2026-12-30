// Perspective in world coordinates; the branching membranes are baked once, then reused at depth.
const TAU=Math.PI*2, {sin,cos,PI}=Math;
const mix=(a,b,k)=>a+(b-a)*k;
export const clamp=x=>Math.max(0,Math.min(1,x));
export const ease=x=>clamp(x)**2*(3-2*clamp(x));
const rng=seed=>()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296};
const branches=[[[141,136,0],[119,65,9],[165,22,-5],[114,18,0],[64,35,3]],[[156,91,6],[192,55,-5],[218,96,3],[195,143,-3],[168,196,0]],[[84,95,3],[95,134,0],[46,133,-5],[33,58,5],[14,99,0]]];
const loose=[[113,113],[159,57],[187,101],[89,58],[60,70],[169,127],[19,129],[151,169]];
const links=[[0,0,2,1],[0,1,1,0],[0,4,2,3]];
function disc(g,x,y,r,c){
 g.fillStyle=c;g.beginPath();g.arc(x,y,Math.max(.02,r),0,TAU);g.fill()
}
function aura(g,x,y,r,colors){
 const l=g.createRadialGradient(x,y,0,x,y,r);
 colors.forEach((c,i)=>l.addColorStop(i/(colors.length-1),c));
 g.fillStyle=l;g.fillRect(x-r,y-r,r*2,r*2)
}
function line(g,a,b,color,width=1){
 g.strokeStyle=color;g.lineWidth=width;g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.stroke()
}
function outline(g,x,y,r,c,w=1,end=1){
 g.beginPath();g.arc(x,y,r,-PI/2,TAU*end-PI/2);g.strokeStyle=c;g.lineWidth=w;g.stroke()
}
function organic(g,x,y,r,seed=0){
 g.beginPath();
 for(let i=0;i<=96;i++){
  const a=i/96*TAU,k=r*(1+.087*sin(a*5+seed)+.047*cos(a*9+seed*.3)+.04*cos(3*a));
  g.lineTo(x+k*cos(a),y+k*sin(a))
 }
 g.closePath()
}
function neuron(seed,size){
 const cv=document.createElement('canvas'),g=cv.getContext('2d'),rand=rng(seed);
 cv.width=cv.height=size;g.scale(size/960,size/960);g.translate(480,480);g.lineCap='round';
 function limb(x,y,a,length,w,level){
  const bend=(rand()-.5)*1.65,points=[];
  for(let j=0;j<=19;j++){
   const f=j/19,ang=a+bend*f*.55+.065*sin(8*f+seed);
   points.push([x+cos(ang)*length*f,y+sin(ang)*length*f])
  }
  for(let j=1;j<20;j++){
   const b=points[j],p=points[j-1],r=w*(1-j/22);
   line(g,p,b,'#50b8b426',r*2.2);
   line(g,p,b,'#124f52',r);
   line(g,[p[0],p[1]-r*.24],[b[0],b[1]-r*.24],'#8cfff1af',Math.max(.7,r*.17));
   if(rand()>.67)disc(g,b[0],b[1],r*.26+rand()*1.4,'#a5ffedac')
  }
  if(level)for(const j of [9,14,19]){
   const p=points[j];limb(...p,a+bend*.7+(rand()-.5)*2.1,length*(.38+rand()*.36),w*.33,level-1)
  }
 }
 for(let i=0;i<11;i++)limb(0,0,(i+rand()*.44)*TAU/11,154+rand()*102,12+rand()*23,2);
 aura(g,0,0,165,['#93fffda1','#48e4dd26','#48e4dd00']);
 const grad=g.createRadialGradient(-18,-16,2,0,0,64);
 ['#f3ffff','#67ffee','#167779','#073639','#45e4cf'].forEach((v,i)=>grad.addColorStop(i/4,v));
 organic(g,0,0,59,seed);g.fillStyle=grad;g.fill();
 for(let i=0;i<8;i++){organic(g,0,0,45+i*3,seed+i*.32);g.strokeStyle='#9affe574';g.lineWidth=1;g.stroke()}
 for(let i=0;i<230;i++){
  const a=rand()*TAU,r=rand()*51;disc(g,r*cos(a),r*sin(a),rand()*1.5,'#ccfff992')
 }
 aura(g,-7,-6,34,['#ffffff','#a0fff4aa','#65ffed00']);
 return cv
}
export function makeScene(canvas){
 const g=canvas.getContext('2d',{alpha:false}),rand=rng(587),cells=[],stars=[],trail=[];
 let W,H,M,portrait,scale,quality=1;
 for(let i=0;i<230;i++)stars.push([rand()*2-1,rand()*2-1,rand(),rand()]);
 const forest=[[0,0,16,2],[-.39,-.25,12,2.8],[.37,.28,10,2.4],[.08,-.32,8,1.75],[-.16,.16,7,1.7],[.3,-.03,5,1.6],[-.37,.06,4.7,1.5],[-.1,-.44,4.3,1.28],[.47,.39,4.2,1.6]];
 function resize(){
  W=innerWidth;H=innerHeight;M=Math.min(W,H);portrait=W/H<=.8;
  scale=Math.min(devicePixelRatio,1.65,Math.sqrt(1850000/(W*H)))*quality;
  canvas.width=Math.round(W*scale);canvas.height=Math.round(H*scale);
  g.setTransform(scale,0,0,scale,0,0);g.lineCap='round';trail.length=0
 }
 resize();
 function warm(){
  if(cells.length===3)return;
  cells.push(neuron(91+cells.length*129,M<520?650:980));
  if(cells.length<3)setTimeout(warm,80)
 }
 setTimeout(warm,300);
 function spark(x,y,r,t){
  aura(g,x,y,r*4,['#d9ffff','#48eee477','#22eca900']);
  disc(g,x,y,r*.68,'#eaffff')
 }
 function crystal(x,y,r,on){
  const l=g.createRadialGradient(x-r*.32,y-r*.42,r*.05,x,y,r*1.02);
  const colors=on?['#effffc','#96efe1','#36b59e','#147169','#9ce8de']:['#ffffff','#eef3f2','#bdccce','#899fa4','#eff7f6'];
  colors.forEach((c,i)=>l.addColorStop([0,.27,.66,.91,1][i],c));
  disc(g,x,y,r,l);outline(g,x,y,r,'#49797938');
  disc(g,x-r*.32,y-r*.47,r*.105,'#ffffffc9')
 }
 function brain(s,stage,t,age){
  const asleep=stage<=1,final=stage===8;
  const k=asleep?Math.min(W*(portrait?.00395:.00218),H*(portrait?.0021:.00328)):final?Math.min(W*(portrait?.0026:.00162),H*(portrait?.0016:.0029)):Math.min(W*.0037,H*.00265);
  const cx=W*(portrait?.5:asleep?.69:final?.275:.5);
  const cy=H*(asleep?(portrait?.605:.48):final?(portrait?.31:.49):.40);
  const yaw=final?0:sin(t*.55)*.09+(s.x/W-.5)*.23;
  const project=([x,y,z=0])=>{
   const u=x-116,d=460/(460-z*cos(yaw)+u*sin(yaw));
   return [cx+k*d*(u*cos(yaw)+z*sin(yaw)),cy+k*d*(y-106),k*d]
  };
  const P=branches.map(b=>b.map(project)),dots=loose.map(project);
  const awake=final?1:stage===7?ease(age/2.6):0;
  aura(g,cx,cy,k*148,['#96d8ce42','#a7e4dc14','#ecffff00']);
  g.save();
  function cable(a,b,width,lit){
   const angle=Math.atan2(b[1]-a[1],b[0]-a[0]),dx=-sin(angle)*width/2,dy=cos(angle)*width/2;
   const l=g.createLinearGradient(a[0]-dx,a[1]-dy,a[0]+dx,a[1]+dy);
   (lit?['#0c655d','#a6fff2','#52cab6','#1f9287']:['#a2b2b6','#fbfffe','#c6d6d8','#8a9a9e']).forEach((c,i)=>l.addColorStop(i/3,c));
   line(g,a,b,l,width)
  }
  if(stage===7){
   const connections=links.map(([a,b,c,d])=>[P[a][b],P[c][d]]);
   dots.forEach((v,i)=>connections.push([P[[0,0,1,0,2,1,2,1][i]][[0,2,1,1,3,3,2,4][i]],v]));
   connections.forEach(([a,b],i)=>{
    const f=ease(age*1.5-i*.23);if(!f)return;
    const end=[mix(a[0],b[0],f),mix(a[1],b[1],f)];
    cable(a,end,k*3,true);if(f<1)disc(g,...end,k*3,'#b0fff8')
   })
  }
  for(const [j,b] of P.entries()){
   for(let i=1;i<b.length;i++)cable(b[i-1],b[i],k*10,awake>(j+i)*.1);
   b.forEach(([x,y,d],i)=>crystal(x,y,d*13,awake>(j+i)*.09))
  }
  dots.forEach(([x,y,d],i)=>{
   const lit=asleep&&s.tool===i;
   crystal(x,y,d*7.6,lit||awake>i*.09);
   if(asleep){outline(g,x,y,Math.max(12,d*10)+sin(t*2+i)*2,lit?'#338f84':'#759a9b70');s.place(s.tools[i],x,y)}
  });
  g.restore();
 }
 function dark(t,d=0){
  g.fillStyle='#03171e';g.fillRect(0,0,W,H);
  aura(g,W*.54,H*.41,Math.max(W,H)*.73,['#105155','#08343c','#02181f00']);
  for(const [u,v,z,j] of stars){
   const depth=.6+((z+d+1)%1),x=W*(.5+u*.78/depth),y=H*(.5+v*.78/depth)+sin(t*j+u*10)*8;
   if(x<0||x>W||y<0||y>H)continue;
   disc(g,x,y,(.45+j*1.38)/depth,j>.8?'#a3ffedac':'#92f7ef56')
  }
 }
 function woods(s,t,drive,documents){
  dark(t,drive*.24);
  const cx=W*.5,cy=H*.5,fov=Math.min(H*1.15,W*1.25);
  const panX=(s.x/W-.5)*.64+sin(t*.27)*.16,panY=(s.y/H-.5)*.46;
  g.save();g.globalCompositeOperation='screen';
  forest.forEach(([x,y,z,r],i)=>{
   const cell=cells[i%3];if(!cell||(portrait&&(i===3||i===8)))return;
   const f=fov/(z-drive),a=cx+(x*W*z/fov-panX+sin(t*.21+i)*.09)*f,b=cy+(y*H*z/fov-panY)*f,w=f*r*4.15;
   if(a+w*.5<0||a-w*.5>W||b+w*.5<0||b-w*.5>H)return;
   g.globalAlpha=Math.min(.94,4.5/(z-drive))*(portrait?.72:1);g.drawImage(cell,a-w/2,b-w/2,w,w)
  });
  g.restore();
  if(!documents)return;
  for(let j=0;j<8;j++){
   const x=W*(.12+.78*((.34+j*.389)%1))+17*sin(t*.47+j),y=H*(.17+.55*((j*.72)%1))+12*cos(t*.35+j);
   const dist=Math.hypot(x-s.x,y-s.y),r=M*(.014+j*.0019);
   g.save();g.translate(x,y);g.rotate(sin(t*.44+j)*.38);g.globalAlpha=.38+clamp(1-dist/145)*.62;
   g.fillStyle='#0d4044db';g.strokeStyle='#bcfff8';g.lineWidth=1.2;
   g.fillRect(-r,-r*.76,r*2,r*1.52);g.strokeRect(-r,-r*.76,r*2,r*1.52);
   if(j%2){
    line(g,[-r,-r*.76],[0,.12*r],'#bcfff8');line(g,[0,.12*r],[r,-r*.76],'#bcfff8')
   }else for(let n=0;n<3;n++)line(g,[-r*.65,r*(n-1)*.38],[r*.65,r*(n-1)*.38],'#bcfff8');
   g.restore()
  }
  const shade=g.createLinearGradient(0,H*.61,0,H);shade.addColorStop(0,'#02171b00');shade.addColorStop(1,'#02171be6');g.fillStyle=shade;g.fillRect(0,H*.61,W,H*.39);
 }
 function iris(s,t,open){
  woods(s,t,0,false);
  const x=W/2,y=H/2,r=M*(.04+.282*ease((s.u-1.68)/.55))+open*Math.hypot(W,H)*.6;
  g.save();g.translate(x,y);g.scale(1.04,1);
  organic(g,0,0,r,t*.5);g.rect(-W,-H,W*2,H*2);g.fillStyle='#fafdfc';g.fill('evenodd');
  for(let i=0;i<65;i++){
   const a=i*TAU/65;
   line(g,[cos(a)*r*1.19,sin(a)*r*1.19],[cos(a)*r*(1.36+stars[i][2]),sin(a)*r*(1.36+stars[i][2])],'#6396954a',i%11?1:3)
  }
  for(let i=0;i<12;i++){
   organic(g,0,0,r*(1+i*.014),t*.5+i*.032);g.strokeStyle=i?'#49858230':'#438f86';g.lineWidth=i?1:2;g.stroke()
  }
  g.restore();

 }
 function synapse(s,t,age){
  const y=H*.55,progress=s.connected?ease(age/.8):0;
  const gap=M*(.145-.134*progress),a=W/2-gap,b=W/2+gap;
  dark(t);
  if(progress>0){
   g.save();g.globalAlpha=progress*.44;
   woods(s,t,Math.min(age,2.4),false);g.restore()
  }
  for(let side of [-1,1]){
   const x=side<0?a:b;g.save();g.translate(x,y);g.scale(side,1);
   const len=W*.54,rad=M*.154;
   const l=g.createLinearGradient(0,-rad,0,rad);
   ['#79e7d614','#327274','#0b464b','#165963','#0a2939'].forEach((c,k)=>l.addColorStop(k/4,c));
   g.fillStyle=l;
   g.beginPath();g.moveTo(0,-rad);g.bezierCurveTo(len*.49,-rad,len*.24,0,len,-rad*.88);g.lineTo(len,rad*.72);g.bezierCurveTo(len*.57,0,len*.34,rad,0,rad);g.fill();
   for(let i=0;i<44;i++){
    const f=i/21.5-1;g.beginPath();g.moveTo(0,f*rad);g.bezierCurveTo(len*.36,rad*f,len*.38,rad*.3*sin(t+i*.4),len,rad*(f+sin(i*7)*.32));g.strokeStyle=i%6?'#b4fff528':'#a9fff4a8';g.lineWidth=i%6?1:1.6;g.stroke()
   }
   g.scale(.34,1);aura(g,0,0,rad*1.45,['#99fff755','#5cffda33','#2cfad300']);disc(g,0,0,rad,'#0e5557');
   outline(g,0,0,rad,'#a5fff1',4);
   for(let j=0;j<32;j++){
    const [u,v]=stars[j];if(u*u+v*v>.85)continue;
    disc(g,u*rad,v*rad,rad*.06,'#7cf6d6');outline(g,u*rad,v*rad,rad*.09,'#5af5dc',2)
   }
   g.restore()
  }

  const x=mix(a,b,ease((s.u-4.52)/.57));
  if(!s.connected){

   line(g,[x,y],[b,y],'#c3fffb44');
   spark(x,y,Math.max(10,M*.019),t)
  }else{
   aura(g,W/2,y,M*.5,['#d4fffdce','#55fadb44','#5ce3ed00']);
   for(let j=0;j<12;j++){
    const k=(age*.5+j*.093)%1;outline(g,W/2,y,k*W*.7,'rgba(141,255,232,'+(.7*(1-k))+')',1)
   }
   for(let j=0;j<32;j++){
    const k=clamp((age-.18-stars[j][2]*.8)*.68),a=j*2.4;
    if(k>0&&k<1){
     const u=W/2+cos(a)*k*W*.7,v=y+sin(a)*k*H*.7;
     line(g,[mix(W/2,u,.74),mix(y,v,.74)],[u,v],'#7dffedab',1.4);
     disc(g,u,v,2.3,'#d3fffa')
    }
   }
   spark(W/2,y,M*.015,t)
  }
 }
 function tube(s,t,age){
  const d=s.reduced?0:Math.min(age,5)+(s.approved?Math.min(s.delivery,1.7)*2.1:0);
  dark(t,d*.26);
  const x=W*.5,y=H*.45;
  function ring(z){
   const f=M*.43/(.34+z*.43);
   return [x+sin(z*.7+t*.18)*f*.17,y+sin(z*.82)*f*.1,f]
  }
  for(let j=0;j<48;j++){
   const a=TAU*j/48;g.beginPath();
   for(let k=0;k<=44;k++){
    const [cx,cy,r]=ring(k*.34),b=a+k*.018;
    g.lineTo(cx+cos(b)*r,cy+sin(b)*r)
   }
   g.strokeStyle=j%6?'#78dedb30':'#8dfdee95';g.lineWidth=j%6?1:2;g.stroke()
  }
  for(let j=s.depth?-1:37;j>=0;j--){
   const z=j*.55-d;if(z<0)continue;
   const [cx,cy,r]=ring(z),big=j%5===0;
   outline(g,cx,cy,r,big?'#7ee8d7bc':'#5ddacc42',big?Math.max(1,r*.038):1);
   if(big)outline(g,cx,cy,r*.956,'#d7fff9b0')
  }
  aura(g,x,y,M*.32,['#031b20','#07282bd9','#051a1f00']);

 }
 function layer(s,t,age){
  const i=s.step;
  g.fillStyle='#f9fbfa';g.fillRect(0,0,W,H);
  if(i===0||i===1||i>=7){
   if(i===7){
    g.fillStyle='#06282e';g.fillRect(0,0,W,H);
    const a=ease(age/3);
    aura(g,W/2,H*.42,M*(.32+a),['#cefff8','#48c6b678','#0d554900']);
    g.save();g.translate(W/2,H*.4);g.scale(1.6-.6*a,1.6-.6*a);g.translate(-W/2,-H*.4)
   }
   if(!s.depth)brain(s,i,t,age);
   else if(i!==7){
    const x=portrait?W*.5:i===8?W*.26:W*.705,y=H*(portrait?(i===8?.31:.63):.5);
    aura(g,x,y,M*.62,['#b7e4df','#e0f2ef88','#f9fbfa00'])
   }
   if(i===7)g.restore()
  }else if(i===2)iris(s,t,s.fly);
  else if(i===3){woods(s,t,s.depth?-.95:.32+ease((s.u-2.5)/2)*2.4,true)}
  else if(i===4)synapse(s,t,s.connected?s.since:0);
  else if(i===5)tube(s,t,age);
  else{
   woods(s,t,-1,false);
   g.fillStyle='#03181f77';g.fillRect(0,0,W,H);

  }
 }
 const previous=document.createElement('canvas'),bg=previous.getContext('2d',{alpha:false});
 function paint(s,t,age,bounds){
  const near=s.reduced?-1:bounds.findIndex((v,i)=>i>0&&Math.abs(v-s.u)<.195);
  if(near<0){layer(s,t,age);return}
  const u=s.u,delta=u-bounds[near],a=ease((delta+.195)/.39);
  if(previous.width!==canvas.width||previous.height!==canvas.height){
   previous.width=canvas.width;previous.height=canvas.height
  }
  const draw=k=>layer({...s,step:k},t,k===5?Math.max(0,(u-5.66)*1.72):k===7?Math.max(0,(u-10.85)*3):age);
  draw(near);bg.drawImage(canvas,0,0);draw(near+1);
  g.save();g.resetTransform();g.globalAlpha=1-a;g.drawImage(previous,0,0);g.restore()
 }
 return {paint,resize,reduce(){quality=.68;resize()},reset(){trail.length=0}}
}
