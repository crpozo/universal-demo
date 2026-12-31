// Sonido: una capa de música por escena, efectos sueltos y el roce de agua que sigue al puntero.
const Contexto=window.AudioContext||window.webkitAudioContext,BUCLE=36;
export function crearSonido(){
 let ctx,maestro,musica,filtro,efectos,agua,filtros,activo=false,inicio=0,mapa={},corta=0;
 const datos={},capas={},nivel={ambiente:0,carrera:0,despertar:0};
 // Se decodifica antes de entrar: así el tambor suena en el mismo instante del clic.
 const pide=async n=>{if(datos[n])return datos[n];return datos[n]=(async()=>{const b=await(await fetch(new URL((n==='ambiente'?'':'audio/')+n+'.mp3',import.meta.url))).arrayBuffer();const D=window.OfflineAudioContext||window.webkitOfflineAudioContext;return new Promise((si,no)=>{const p=new D(2,1,48000).decodeAudioData(b,si,no);p?.catch?.(no)})})()};
 async function prepara(){if(!Contexto)return;mapa=await(await fetch(new URL('audio/efectos.json',import.meta.url))).json();await Promise.all([pide('efectos'),pide('ambiente')])}
 function abre(){
  if(!Contexto)return;if(ctx){if(ctx.state!=='running')ctx.resume().catch(()=>{});return}
  ctx=new Contexto({latencyHint:'interactive'});ctx.resume?.().catch(()=>{});const g=v=>{const n=ctx.createGain();n.gain.value=v;return n};
  maestro=g(0);const lim=ctx.createDynamicsCompressor();lim.threshold.value=-7;lim.ratio.value=8;lim.attack.value=.003;lim.release.value=.22;maestro.connect(lim).connect(ctx.destination);
  musica=g(1);filtro=ctx.createBiquadFilter();filtro.type='lowpass';filtro.frequency.value=18000;filtro.Q.value=.6;musica.connect(filtro).connect(maestro);efectos=g(.9);efectos.connect(maestro);
  // agua: ruido suave por un filtro que se abre con la velocidad del puntero
  const n=ctx.createBuffer(2,ctx.sampleRate*3,ctx.sampleRate);for(let c=0;c<2;c++){const d=n.getChannelData(c);let a=0,b=0;for(let i=0;i<d.length;i++){const w=Math.random()*2-1;a=.985*a+.12*w;b=.86*b+.14*w;d[i]=(a*.55+b*.75)*(1+.35*Math.sin(i/ctx.sampleRate*Math.PI*2*(c?1.333:1)))}const k=4000;for(let i=0;i<k;i++)d[i]=d[i]*(i/k)+d[d.length-k+i]*(1-i/k)}
  const s=ctx.createBufferSource();s.buffer=n;s.loop=true;s.loopEnd=3-4000/ctx.sampleRate;agua=g(0);filtros=[0,1].map(()=>{const f=ctx.createBiquadFilter();f.type='lowpass';f.frequency.value=120;f.Q.value=1.6;return f});s.connect(filtros[0]).connect(filtros[1]).connect(agua).connect(maestro);s.start()
 }
 const rampa=(p,v,s)=>{const t=ctx.currentTime;p.cancelScheduledValues(t);p.setValueAtTime(p.value,t);p.linearRampToValueAtTime(v,t+s)};
 async function capa(n){
  if(capas[n]||!ctx)return;const c=capas[n]={g:ctx.createGain()};c.g.gain.value=0;c.g.connect(musica);
  try{const b=await pide(n),s=ctx.createBufferSource();s.buffer=b;s.loop=true;s.loopStart=0;s.loopEnd=Math.min(BUCLE,b.duration);const t=ctx.currentTime+.03;s.connect(c.g);s.start(t,(t-inicio)%BUCLE);c.s=s;rampa(c.g.gain,nivel[n],n==='ambiente'?4:1.2)}catch(e){console.warn(e);delete capas[n]}
 }
 const suena=(n,{volumen=1,tono=1,lado=0,espera=0}={})=>{
  if(!ctx||!activo||!mapa[n]||ctx.state==='closed')return;Promise.resolve(datos.efectos).then(b=>{if(!b)return;const s=ctx.createBufferSource(),g=ctx.createGain();s.buffer=b;s.playbackRate.value=tono;g.gain.value=volumen;let f=s.connect(g);if(lado&&ctx.createStereoPanner){const p=ctx.createStereoPanner();p.pan.value=lado;f=f.connect(p)}f.connect(efectos);s.start(ctx.currentTime+espera,mapa[n][0],mapa[n][1])}).catch(()=>{})};
 return {prepara,abre,suena,get activo(){return activo},
  entra(con){activo=con;if(!ctx)return;inicio=ctx.currentTime+.03;maestro.gain.value=con?1:0;nivel.ambiente=.95;if(con)suena('entrada',{volumen:1.05});capa('ambiente').then(()=>{capa('carrera');capa('despertar')})},
  enciende(v){activo=v;if(!ctx)return;if(v)ctx.resume?.().catch(()=>{});rampa(maestro.gain,v?1:0,v?.5:.35)},
  pausa(v){if(!ctx)return;if(v)ctx.suspend?.();else if(activo)ctx.resume?.().catch(()=>{})},
  /** Volumen de cada capa, de 0 a 1. */
  mezcla(m){for(const n in m)if(Math.abs((nivel[n]??0)-m[n])>.02){nivel[n]=m[n];if(ctx&&capas[n]?.s)rampa(capas[n].g.gain,m[n],.7)}},
  /** Al mantener pulsado, la música queda como bajo el agua. */
  sumerge(v){if(!ctx)return;const t=ctx.currentTime,f=filtro.frequency;f.cancelScheduledValues(t);f.setValueAtTime(Math.max(60,f.value),t);f.exponentialRampToValueAtTime(v?420:18000,t+.5);rampa(musica.gain,v?.62:1,.5)},
  roza(v){if(!ctx||!activo)return;const t=ctx.currentTime;if(t-corta<.03)return;corta=t;const k=Math.min(1,v);agua.gain.setTargetAtTime(k*.34,t,.05);agua.gain.setTargetAtTime(0,t+.10,.28);for(const f of filtros){f.frequency.setTargetAtTime(170+2300*k**1.3,t,.06);f.frequency.setTargetAtTime(130,t+.10,.30)}}
 }
}
