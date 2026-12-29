// Sonidos del recorrido, sintetizados: zumbido de la patineta, impulso y campana de llegada. Siguen el botón de sonido.
import { estadoMusica } from './musica.js';
let ctx = null, zum = null, fil = null, gan = null, sal = null;
function arma() {
  const C = window.AudioContext || window.webkitAudioContext; if (!C || ctx) return; ctx = new C(); sal = ctx.createGain(); sal.gain.value = 0; sal.connect(ctx.destination); gan = ctx.createGain(); gan.gain.value = 0; fil = ctx.createBiquadFilter(); fil.type = 'lowpass'; fil.frequency.value = 240; fil.connect(gan); gan.connect(sal);
  zum = [62, 62.7, 124.6].map((f, i) => { const o = ctx.createOscillator(), g = ctx.createGain(); o.type = i < 2 ? 'sawtooth' : 'triangle'; o.frequency.value = f; g.gain.value = i < 2 ? .10 : .07; o.connect(g); g.connect(fil); o.start(); return o; });
  document.addEventListener('visibilitychange', () => document.hidden ? ctx.suspend() : ctx.resume());
}
/** Hay que llamarla dentro de un gesto del visitante. */
export function despierta() { arma(); ctx?.resume(); }
export function zumba(vel, activo) {
  if (!ctx) return; const t = ctx.currentTime, si = activo && estadoMusica().quiere; sal.gain.setTargetAtTime(si ? 1 : 0, t, .15); gan.gain.setTargetAtTime(.035 + Math.min(.17, vel * .018), t, .12); fil.frequency.setTargetAtTime(210 + vel * 70, t, .12); zum.forEach((o, i) => o.frequency.setTargetAtTime([62, 62.7, 124.6][i] * (1 + vel * .045), t, .15));
}
export function campana(notas = [659.3, 987.8]) {
  if (!ctx || !estadoMusica().quiere) return; notas.forEach((f, i) => { const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime + i * .11; o.type = 'sine'; o.frequency.value = f; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.10, t + .015); g.gain.exponentialRampToValueAtTime(.0006, t + 1.3); o.connect(g); g.connect(ctx.destination); o.start(t); o.stop(t + 1.35); });
}
export function impulso() {
  if (!ctx || !estadoMusica().quiere) return; const n = ctx.sampleRate * .6 | 0, b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0); for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1); const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(), t = ctx.currentTime; s.buffer = b; f.type = 'bandpass'; f.Q.value = 1.2; f.frequency.setValueAtTime(260, t); f.frequency.exponentialRampToValueAtTime(1500, t + .3); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.11, t + .08); g.gain.exponentialRampToValueAtTime(.0008, t + .58); s.connect(f); f.connect(g); g.connect(ctx.destination); s.start(t);
}
