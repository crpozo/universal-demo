// A single indexed mesh, with rigid local transforms for each moving part.
const {PI,sin,cos}=Math;
const tau=2*PI;
const smooth=x=>{const n=Math.max(0,Math.min(1,x));return n*n*(3-2*n)};
const mix=(a,b,t)=>a+(b-a)*t;
function matrix(x=0,y=0,z=0,rx=0,ry=0,rz=0){
 const a=cos(rx),b=sin(rx),c=cos(ry),d=sin(ry),e=cos(rz),f=sin(rz);
 return [c*e,c*f,-d,0,b*d*e-a*f,b*d*f+a*e,b*c,0,a*d*e+b*f,a*d*f-b*e,a*c,0,x,y,z,1]
}
function mul(a,b){
 const out=[];
 for(let i=0;i<16;i++){
  const j=i&3,k=i-j;
  out.push(a[j]*b[k]+a[j+4]*b[k+1]+a[j+8]*b[k+2]+a[j+12]*b[k+3])
 }
 return out
}
export function makeRobot(gl,compile){
 const shader=compile(gl,`
 layout(location=0) in vec3 pos;
 layout(location=1) in vec3 normal;
 layout(location=2) in vec2 id;
 uniform mat4 bones[14];
 uniform vec4 lens;
 out vec3 N,V,local;
 flat out int material;
 void main(){
  mat4 m=bones[int(id.x)];
  vec3 p=(m*vec4(pos,1.)).xyz;
  N=mat3(m)*normal;V=-p;local=pos;material=int(id.y);
  gl_Position=vec4(p.xy*lens.xy-lens.zw*p.z,-1.005*p.z-.2,-p.z);
 }`,`
 in vec3 N,V,local;
 flat in int material;
 uniform float opacity;
 uniform float wake;
 out vec4 color;
 void main(){
  vec3 n=normalize(N),v=normalize(V),r=reflect(-v,n);
  float edge=pow(1.-clamp(dot(n,v),0.,1.),3.);
  float sun=max(0.,dot(n,normalize(vec3(-.52,.76,.57))));
  float bounce=max(0.,dot(n,normalize(vec3(.8,-.5,.4))));
  vec3 ivory=vec3(.91,.93,.91);
  vec3 ink=vec3(.042,.075,.093);
  vec3 mint=vec3(.08,.57,.55);
  vec3 base=ivory;
  if(material==1)base=ink;
  if(material==2)base=mint;
  if(material==3)base=vec3(.34,.43,.46);
  if(material==4){
   float seam=local.y-.60-.23*smoothstep(.02,.63,abs(local.x));
   float band=.39-abs(local.x)+.105*max(0.,local.z);
   float panel=min(band,max(seam,-local.z-.22));
   base=mix(ivory,ink,smoothstep(-.012,.0,panel));
   base=mix(base,mint,smoothstep(.005,.016,panel));
   base*=.82+.18*smoothstep(-.65,.44,local.y);
  }
  vec3 lit=base*(vec3(.45,.5,.55)+sun*vec3(.68,.63,.55)+.15*bounce);
  float key=pow(max(dot(r,normalize(vec3(-.68,.7,.38))),0.),28.);
  float strip=smoothstep(.83,.99,r.x)*smoothstep(-.5,.2,r.y);
  lit+=vec3(.85,.95,1.)*(.25*key+.31*strip+.11*smoothstep(.79,.99,r.y));
  lit+=vec3(.31,.85,.86)*edge*(.4+.55*max(n.x,0.));
  if(material==5){
   float center=pow(max(0.,dot(n,v)),4.);
   lit=vec3(.055,.15,.17)+wake*mix(vec3(.07,.66,.59),vec3(1.,1.,.88),center);
   lit+=vec3(.9)*key;
  }
  if(material==6)lit=vec3(.21,1.,.88)*wake;
  color=vec4(lit,opacity);
 }`);
 const data=[],indices=[];
 // Profiles are pairs of height and radius, ordered from bottom to top.
 function lathe(bone,mat,at,profile,count=24,scale=[1,1,1],angles=[]){
  const start=data.length/8,m=matrix(...at,...angles);
  for(let j=0;j<profile.length;j++){
   const [h,r]=profile[j],lo=profile[Math.max(j-1,0)],hi=profile[Math.min(j+1,profile.length-1)];
   const dy=hi[0]-lo[0],dr=hi[1]-lo[1];
   for(let i=0;i<=count;i++){
    const a=i*tau/count,c=cos(a),s=sin(a);
    const point=[c*r*scale[0],h*scale[1],s*r*scale[2]];
    const n=[dy*c/scale[0],-dr/scale[1],dy*s/scale[2]];
    const len=Math.hypot(...n)||1;
    for(let k=0;k<3;k++)data.push(m[k]*point[0]+m[k+4]*point[1]+m[k+8]*point[2]+m[k+12]);
    for(let k=0;k<3;k++)data.push((m[k]*n[0]+m[k+4]*n[1]+m[k+8]*n[2])/len);
    data.push(bone,mat);
    if(i<count&&j){
     const b=start+j*(count+1)+i;
     indices.push(b,b+1,b-count-1,b+1,b-count,b-count-1)
    }
   }
  }
 }
 function oval(b,m,p,r,angles=[],res=24){
  const rows=Math.ceil(res*.6);
  lathe(b,m,p,Array.from({length:rows+1},(_,i)=>[-cos(PI*i/rows),sin(PI*i/rows)]),res,r,angles)
 }
 function drum(b,m,p,r,h,angles=[],res=28){
  lathe(b,m,p,[[-.5,0],[-.5,.9],[-.46,.98],[-.38,1],[.38,1],[.46,.98],[.5,.9],[.5,0]],res,[r,h,r],angles)
 }
 const front=[PI/2,0,0],side=[0,0,PI/2];
 // Head shell, recessed eye cups, articulated shutters and ear vents.
 oval(1,4,[0,0,0],[1.015,1,1.005],[],80);
 for(const s of [-1,1]){
  const angle=s*.44,ax=sin(angle),az=cos(angle);
  const eye=d=>[ax*d,-.095,az*d];
  const rot=[PI/2,angle,0];
  drum(1,0,eye(.972),.302,.091,rot,48);
  drum(1,3,eye(1.013),.276,.045,rot,48);
  drum(1,1,eye(1.036),.253,.048,rot,48);
  oval(s<0?2:3,5,[0,0,0],[.197,.201,.073],[],40);
  oval(1,3,[s*.936,0,0],[.113,.445,.445],[],36);
  drum(1,0,[s*.987,0,0],.389,.14,side);
  drum(1,1,[s*1.061,0,0],.248,.04,side);
  drum(1,2,[s*1.088,0,0],.204,.045,side);
  for(let k=0;k<8;k++){
   const a=tau*k/8;
   oval(1,1,[s*1.112,.144*cos(a),.144*sin(a)],[.018,.034,.022],[a,0,0],12)
  }
  drum(1,3,[s*1.117,0,0],.071,.038,side,16)
 }
 // Ribbed neck and ceramic chest.
 for(let i=0;i<5;i++)drum(0,i%2?3:1,[0,1.08+i*.077,0],.164,.073);
 lathe(0,0,[0,0,0],[[.47,0],[.47,.5],[.49,.541],[.56,.55],[.76,.524],[.9,.45],[1.04,.33],[1.12,.21],[1.12,0]],44,[1,1,.84]);
 drum(0,1,[0,.455,0],.454,.08);
 for(let i=0;i<4;i++)drum(0,i%2?1:3,[0,.35-i*.122,0],.421-i*.008,.113);
 oval(0,0,[0,-.32,0],[.51,.42,.4]);
 drum(0,1,[0,.746,.423],.142,.058,front);
 drum(0,6,[0,.746,.455],.086,.012,front);
 for(let i=0;i<2;i++){
  const s=i?1:-1,arm=4+2*i,fore=arm+1,leg=8+2*i,shin=leg+1;
  oval(arm,3,[0,0,0],[.19,.195,.19]);
  drum(arm,0,[s*.112,0,0],.145,.11,side);
  drum(arm,2,[s*.172,0,0],.091,.02,side);
  drum(arm,3,[0,-.39,0],.066,.48);
  drum(arm,1,[0,-.53,0],.084,.109);
  oval(fore,1,[0,0,0],[.129,.129,.129]);
  lathe(fore,0,[0,0,0],[[-.94,0],[-.94,.19],[-.92,.225],[-.8,.236],[-.48,.218],[-.24,.166],[-.12,.094],[-.12,0]]);
  drum(fore,2,[0,-.928,0],.207,.053);
  oval(fore,1,[0,-1.01,0],[.187,.187,.18]);
  for(let k=-1;k<=1;k++){
   drum(fore,3,[k*.101,-1.183,0],.033,.164,[0,0,k*.22],12);
   oval(fore,0,[k*.123,-1.269,.018],[.063,.085,.07],[],12)
  }
  oval(fore,0,[-s*.203,-1.099,.07],[.084,.11,.086],[],14);
  oval(leg,1,[0,0,0],[.19,.195,.19]);
  drum(leg,3,[0,-.41,0],.073,.59);
  oval(shin,3,[0,0,0],[.143,.144,.143]);
  lathe(shin,0,[0,0,0],[[-.99,0],[-.99,.26],[-.96,.302],[-.83,.303],[-.52,.258],[-.29,.19],[-.11,.091],[-.11,0]]);
  oval(shin,1,[0,-1.082,.127],[.267,.197,.436]);
  oval(shin,2,[0,-1.18,.124],[.237,.109,.414]);
 }
 const vao=gl.createVertexArray();gl.bindVertexArray(vao);
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);
 for(const [i,n,offset] of [[0,3,0],[1,3,12],[2,2,24]]){
  gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,n,gl.FLOAT,false,32,offset)
 }
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
 gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(indices),gl.STATIC_DRAW);
 const [bones,lens,opacity,wake]=['bones[0]','lens','opacity','wake'].map(k=>gl.getUniformLocation(shader,k));
 const poses=new Float32Array(16*14);
 return (t,u,arrival,x,y,grab,still)=>{
  const leave=smooth((u-.07)/.82),meet=smooth((u-1.1)/.82)*(1-smooth((u-2.14)/.68)),end=smooth((u-4.18)/.75);
  const alpha=1-leave+meet+end;
  if(alpha<.001)return;
  const {width:w,height:h}=gl.canvas,ratio=w/h;
  const mobile=ratio<.86||(innerWidth<=800&&innerHeight>530);
  const focal=2.75;
  const hero=Math.max(6.75,4.12/ratio);
  const distance=mix(hero,Math.max(mobile?21:12.4,7.4/ratio)+end*(mobile?4:11),leave)-1.65*(1-arrival);
  const focus=mix(2.28,.42,leave);
  const m=[];
  const set=(i,p)=>{m[i]=p;poses.set(p,16*i)};
  const float=sin(t*1.9)*.054;
  set(0,matrix(0,-focus+float,-distance,.04,-.09+.33*meet+.14*x,.06*sin(t*.86)));
  set(1,mul(m[0],matrix(0,2.37,0,.38*(1-arrival)+.13*y-.055+.039*sin(t*1.72),.19*sin(t*.88)+x*.36-.2*meet,.061*sin(t*1.26))));
  const blink=still?1:1-.96*Math.pow(Math.max(0,cos(t*1.68+1.8)),280);
  for(let i=0;i<2;i++){
   const s=i?1:-1,a=.44*s,arm=4+i*2,leg=8+i*2;
   const eye=matrix(1.066*sin(a),-.095,1.066*cos(a),0,a);
   eye[5]*=blink;set(i+2,mul(m[1],eye));
   const wave=i?0:Math.min(1,meet*(.78+.22*grab)+end);
   set(arm,mul(m[0],matrix(.582*s,.751,0,.13,-s*.12,s*(.36+.065*sin(t*1.6)+wave*1.04))));
   set(arm+1,mul(m[arm],matrix(0,-.698,0,-.19-.38*wave,0,s*(.035+wave*(1.39+.27*sin(t*(grab>.5?8:4)))))));
   set(leg,mul(m[0],matrix(.414*s,-.478,0,s*.135*cos(t*1.93),0,s*.093)));
   set(leg+1,mul(m[leg],matrix(0,-.768,0,.21+.1*sin(t*2+s),s*.15,0)))
  }
  const cx=mobile?0:.43*meet;
  const cy=mix(.22,mobile?-.26:0,meet)+.13*end;
  gl.enable(gl.DEPTH_TEST);gl.clear(gl.DEPTH_BUFFER_BIT);
  gl.bindVertexArray(vao);gl.useProgram(shader);
  gl.uniformMatrix4fv(bones,false,poses);
  gl.uniform4f(lens,focal/ratio,focal,cx,cy);
  gl.uniform1f(opacity,alpha);gl.uniform1f(wake,.08+.92*smooth((arrival-.29)/.47));
  // Fade only the nearest surface so hidden joints and back faces stay hidden.
  if(alpha<1){
   gl.colorMask(false,false,false,false);
   gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_INT,0);
   gl.colorMask(true,true,true,true);
   gl.depthFunc(gl.EQUAL)
  }
  gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_INT,0);
  if(alpha<1)gl.depthFunc(gl.LESS)
 }
}
