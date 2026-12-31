// Each point belongs to a segment of the skeleton. Only the joints are
// uploaded per frame. The same cloud forms the spiral and the final burst.
export function swarm(gl,createProgram){
 const program=createProgram(gl,`
 layout(location=0) in vec4 bone;
 layout(location=1) in vec4 seed;
 uniform vec3 joints[48];
 uniform vec2 size,mouse;
 uniform float t,chapter,force;
 out vec4 tint;
 void main(){
  float a=seed.x*6.283185, h=seed.y*2.-1., r=sqrt(1.-h*h);
  vec3 radial=vec3(cos(a)*r,h,sin(a)*r);
  vec3 A=joints[int(bone.x)],B=joints[int(bone.y)];
  vec3 d=normalize(B-A),side=normalize(cross(d,vec3(0.,0.,1.)));
  vec3 local=d*radial.x*bone.z+side*radial.y*bone.w+vec3(0.,0.,radial.z*bone.w*.80);
  vec3 cat=(A+B)*.5+local;
  float v=seed.z;
  float turn=(v-.5)*13.+t*.47+force*2.2;
  float dist=.71+seed.w*.31+.14*cos(a*3.+turn);
  vec3 coil=vec3((v-.5)*5.,sin(turn)*dist,cos(turn)*dist);
  coil.yz+=.26*vec2(cos(a),sin(a));
  coil.xy=mat2(.78,.626,-.626,.78)*coil.xy;
  float scatter=smoothstep(2.08,2.97,chapter);
  float blast=smoothstep(3.1,3.95,chapter);
  float fade=smoothstep(4.05,4.89,chapter);
  float speed=fract(v+t*.12);
  vec3 spark=radial*(.41+speed*speed*(3.1+force*2.)+.08*sin(a*7.+t));
  spark.xy*=1.+.25*sin(4.*a+t*.26);
  vec3 p=mix(cat,coil,scatter);
  p=mix(p,spark,blast);
  p+=radial*(sin(scatter*3.14159)*1.6+sin(blast*3.14159)*.63+fade*5.);

  p+=radial*force*(.06+.18*seed.w);
  p+=radial*(1.-smoothstep(1.18,1.94,chapter))*3.;
  float angle=mouse.x*.18+sin(t*.53)*.09+scatter*.24+blast*t*.21;
  p.xz=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*p.xz;
  p.y+=mouse.y*.11;
  float z=max(1.,7.-p.z);
  float mobile=size.x<=800.&&size.x<=size.y?1.:1.-smoothstep(.78,1.,size.x/size.y);
  float span=min(size.y*.36,size.x*.29);
  vec2 offset=mix(vec2(.40,-.09),vec2(-.42,0.),scatter);
  offset=mix(offset,vec2(.4,.0),blast);
  offset=mix(offset,vec2(.0,-.35+scatter*.7-blast*.7),mobile);
  gl_Position=vec4(p.xy*span*7./size/z+offset,-p.z*.11,1.);
  float energy=seed.w;
  gl_PointSize=clamp(span*(.006+.01*energy)*7./z,1.,9.);
  float spots=smoothstep(.72,.96,sin(cat.x*37.+sin(cat.y*19.))*cos(cat.y*43.+cat.x*5.));
  float light=(.56+.44*radial.y)*(.64+.36*radial.z);
  vec3 gold=mix(vec3(.85,.29,.065),vec3(1.,.87,.53),light);
  gold*=mix(1.-.92*spots,1.,scatter);
  vec3 rgb=mix(gold,mix(vec3(.04,.43,.63),vec3(.59,1.,1.),energy),scatter);
  rgb=mix(rgb,mix(vec3(1.,.26,.04),vec3(1.,.96,.65),energy),blast);
  float alpha=(.19+.41*energy)*smoothstep(1.12,1.89,chapter)*(1.-fade);
  tint=vec4(rgb,alpha*(1.-blast*speed*.67));
 }`,`
 in vec4 tint;out vec4 color;
 void main(){float r=length(gl_PointCoord-.5);color=vec4(tint.rgb,tint.a*(1.-smoothstep(.1,.5,r)));}
 `);
 const vao=gl.createVertexArray();gl.bindVertexArray(vao);
 const data=[],points=new Float32Array(48*3);
 const segment=(a,b,radius,length,n)=>{
  for(let i=0;i<n;i++)data.push(a,b,length,radius,Math.random(),Math.random(),Math.random(),Math.random())
 };
 // Spine, shoulder, neck, skull, muzzle, ears.
 segment(0,1,.37,.62,3000);segment(1,2,.285,.60,2800);segment(2,3,.39,.54,3000);
 segment(3,4,.263,.41,1800);segment(4,5,.25,.30,1600);segment(5,6,.125,.18,650);
 segment(4,7,.074,.116,230);segment(4,8,.071,.112,220);
 for(let i=0;i<4;i++){
  const k=9+i*5;
  segment(k,k+1,i<2?.129:.18,.34,740);segment(k+1,k+2,.077,.32,510);
  segment(k+2,k+3,.052,.207,350);segment(k+3,k+4,.064,.118,180)
 }
 for(let i=29;i<44;i++)segment(i,i+1,.042,.119,96);
 const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);
 for(let i=0;i<2;i++){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,4,gl.FLOAT,false,32,i*16)}
 const loc=name=>gl.getUniformLocation(program,name);
 const uniforms=['joints[0]','size','mouse','t','chapter','force'].map(loc);
 const set=(k,X,Y,Z=0)=>{points[k*3]=X;points[k*3+1]=Y;points[k*3+2]=Z};
 const {sin,cos}=Math;
 function stride(phase){
  const extend=cos(phase),lift=.093*cos(phase*2),arch=.17*(1-extend);
  const rump=-.89-.14*extend,front=.76+.14*extend;
  set(0,rump,lift);set(1,-.33,lift+.08+arch);set(2,.22,lift+.03+arch*.56);
  set(3,front,lift+.055);set(4,front+.5,.29+.5*lift);set(5,front+.72,.25+.5*lift);
  set(6,front+.93,.13+.5*lift);
  set(7,front+.44,.54+.5*lift,-.13);set(8,front+.50,.52+.5*lift,.13);
  for(let i=0;i<4;i++){
   const k=9+i*5,sign=i<2?1:-1,depth=i%2?.18:-.18;
   const a=phase+(i%2?.68:-.34)+(i<2?0:.39);
   let X=i<2?front:rump,Y=lift;
   set(k,X,Y,depth);
   for(const [j,angle,len] of [[1,sign*(.89*cos(a)-.34),.54],[2,sign*(.96*cos(a-.72)+.47),.56],[3,sign*(1.1*cos(a-1.08)-.08),.36]]){
    X+=sin(angle)*len;Y-=cos(angle)*len;set(k+j,X,Y,depth)
   }
   set(k+4,X+.155,Y-.026,depth)
  }
  for(let i=0;i<=15;i++)set(29+i,rump-.15-i*.122,lift+.15+.18*sin(i*.37-phase*.68)+.005*i*i-.059*i,.1*sin(i*.42))
 }
 return (time,u,x,y,force,phase)=>{
  stride(phase);
  gl.useProgram(program);gl.bindVertexArray(vao);gl.disable(gl.DEPTH_TEST);
  gl.blendFunc(gl.SRC_ALPHA,gl.ONE);
  gl.uniform3fv(uniforms[0],points);gl.uniform2f(uniforms[1],gl.canvas.width,gl.canvas.height);
  gl.uniform2f(uniforms[2],x,y);gl.uniform1f(uniforms[3],time);
  gl.uniform1f(uniforms[4],u);gl.uniform1f(uniforms[5],force);
  gl.drawArrays(gl.POINTS,0,data.length/8);
  gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA)
 }
}
