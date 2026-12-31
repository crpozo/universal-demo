// A single vertex buffer carries signals between the nodes of the brand mark.
// The same points flow into the spiral and the closing pulse.
export function swarm(gl,createProgram,branches,loose){
 const program=createProgram(gl,`
 layout(location=0) in vec4 signal;
 layout(location=1) in vec4 seed;
 uniform float phase;
 uniform vec2 size,mouse;
 uniform float t,chapter,force,stacked;
 out vec4 tint;
 void main(){
  float a=seed.x*6.283185, h=seed.y*2.-1., r=sqrt(1.-h*h);
  vec3 radial=vec3(cos(a)*r,h,sin(a)*r);
  float v=seed.z;
  vec3 network=signal.xyz+radial*.009*sin(t*1.6+signal.w*5.);
  float pulse=pow(.5+.5*cos(signal.w*6.28318-phase),8.);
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
  vec3 p=mix(network,coil,scatter);
  p=mix(p,spark,blast);
  p+=radial*(sin(scatter*3.14159)*1.6+sin(blast*3.14159)*.63+fade*5.);

  p+=radial*(1.-smoothstep(1.18,1.94,chapter))*3.;
  float angle=mouse.x*.18+sin(t*.53)*.09+scatter*.24+blast*t*.21;
  p.xz=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*p.xz;
  p.y+=mouse.y*.11;
  float z=max(1.,7.-p.z);
  float mobile=stacked;
  float span=mix(min(size.y*.31,size.x*.153),min(size.y*.18,size.x*.29),mobile);
  vec2 offset=mix(vec2(.42,-.06),vec2(-.42,0.),scatter);
  offset=mix(offset,vec2(.4,.0),blast);
  offset=mix(offset,vec2(.0,-.35+scatter*.7-blast*.7),mobile);
  gl_Position=vec4(p.xy*span*7./size/z+offset,-p.z*.11,1.);
  float energy=seed.w;
  gl_PointSize=clamp(span*(.007+.012*energy)*7./z,1.,9.);
  vec3 mint=mix(vec3(.04,.49,.46),vec3(.63,1.,.91),energy);
  vec3 rgb=mix(mint,vec3(1.,.62,.26),pulse*(1.-scatter));
  gl_PointSize*=1.+pulse*(1.-scatter)*.6;
  rgb=mix(rgb,mix(vec3(.15,.71,.65),vec3(.94,1.,.87),energy),blast);
  float alpha=(.13+.32*energy)*smoothstep(1.12,1.89,chapter)*(1.-fade);
  tint=vec4(rgb,alpha*(1.-blast*speed*.67));
 }`,`
 in vec4 tint;out vec4 color;
 void main(){float r=length(gl_PointCoord-.5);color=vec4(tint.rgb,tint.a*(1.-smoothstep(.1,.5,r)));}
 `);
 const vao=gl.createVertexArray();gl.bindVertexArray(vao);
 const data=[];
 const point=(p,phase,r)=>{
  const a=Math.random()*Math.PI*2,h=Math.random()*2-1,d=Math.sqrt(1-h*h);
  data.push(p[0]+r*d*Math.cos(a),p[1]+r*d*Math.sin(a),p[2]+r*h,phase,
   Math.random(),Math.random(),Math.random(),Math.random())
 };
 const node=(p,r,n)=>{for(let i=0;i<n;i++)point(p,p[1]*.2,r)};
 branches.forEach(path=>path.forEach((p,i)=>{
  node(p,.184,430);
  if(i===0)return;
  const from=path[i-1];
  for(let j=0;j<470;j++){
   const f=j/470;
   point(p.map((v,k)=>from[k]+(v-from[k])*f),(i-1+f)/4,.06*Math.random())
  }
 }));
 loose.forEach(p=>node(p,.105,175));
 const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);
 for(let i=0;i<2;i++){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,4,gl.FLOAT,false,32,i*16)}
 const loc=name=>gl.getUniformLocation(program,name);
 const stacked=loc('stacked');
 const uniforms=['phase','size','mouse','t','chapter','force'].map(loc);
 return (time,u,x,y,force,phase)=>{
  gl.useProgram(program);gl.bindVertexArray(vao);gl.disable(gl.DEPTH_TEST);
  gl.blendFunc(gl.SRC_ALPHA,gl.ONE);
  gl.uniform1f(stacked,matchMedia('(max-width:800px),(max-aspect-ratio:4/5)').matches&&!(innerHeight<=530&&innerWidth>innerHeight)?1:0);
  gl.uniform1f(uniforms[0],phase);gl.uniform2f(uniforms[1],gl.canvas.width,gl.canvas.height);
  gl.uniform2f(uniforms[2],x,y);gl.uniform1f(uniforms[3],time);
  gl.uniform1f(uniforms[4],u);gl.uniform1f(uniforms[5],force);
  gl.drawArrays(gl.POINTS,0,data.length/8);
  gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA)
 }
}
