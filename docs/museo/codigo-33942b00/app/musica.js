// Música ambiental: empieza con el primer gesto del visitante, se repite sin corte y se puede silenciar (la elección se recuerda).
const VUELTA = 72, NIVEL = .55, CLAVE = 'mindfultech-musica'; // la pista dura 80 s: los 8 últimos suenan sobre el comienzo de la vuelta siguiente
const ICONO = { si: 'M2 6h2.6L8 3v10L4.6 10H2zM10 5.6a3.4 3.4 0 0 1 0 4.8M11.8 3.8a6 6 0 0 1 0 8.4', no: 'M2 6h2.6L8 3v10L4.6 10H2zM10.4 6.2l3.6 3.6M14 6.2l-3.6 3.6' };
let ctx = null, gan = null, pista = null, proxima = 0, reloj = 0, cargando = null;
const recuerda = v => { try { if (v === undefined) return localStorage.getItem(CLAVE); localStorage.setItem(CLAVE, v); } catch { return null; } };
let quiere = recuerda() !== 'no' && !navigator.connection?.saveData;

function programa() { // siempre hay una vuelta lista por delante
  while (proxima < ctx.currentTime + 20) {
    const f = ctx.createBufferSource(); f.buffer = pista; f.connect(gan);
    const t = Math.max(proxima, ctx.currentTime + .05); f.start(t); proxima = t + VUELTA;
  }
}
async function arranca() {
  const C = window.AudioContext || window.webkitAudioContext; if (!C) return;
  if (!ctx) { ctx = new C(); gan = ctx.createGain(); gan.gain.value = 0; gan.connect(ctx.destination); }
  ctx.resume(); // dentro del gesto, para que Safari lo permita
  if (!pista) {
    cargando ??= fetch(new URL('./ambiente.mp3', import.meta.url)).then(r => { if (!r.ok) throw r.status; return r.arrayBuffer(); }).then(b => new Promise((bien, mal) => ctx.decodeAudioData(b, bien, mal)));
    try { pista = await cargando; } catch { cargando = null; return; }
    programa(); reloj = setInterval(programa, 8000);
  }
  if (quiere) sube(NIVEL, 2.5);
}
function sube(v, s) { const t = ctx.currentTime; gan.gain.cancelScheduledValues(t); gan.gain.setValueAtTime(gan.gain.value, t); gan.gain.linearRampToValueAtTime(v, t + s); }
function pinta() {
  for (const b of document.querySelectorAll('.musica')) {
    b.setAttribute('aria-label', quiere ? 'Silenciar el sonido' : 'Activar el sonido'); b.title = b.getAttribute('aria-label'); b.querySelector('path').setAttribute('d', quiere ? ICONO.si : ICONO.no);
  }
}
export function alternaMusica() {
  quiere = !quiere; recuerda(quiere ? 'si' : 'no'); pinta();
  if (quiere) arranca(); else if (ctx) { sube(0, .5); setTimeout(() => { if (!quiere) ctx.suspend(); }, 600); }
}
export function musica() {
  pinta();
  for (const b of document.querySelectorAll('.musica')) b.onclick = alternaMusica;
  const gestos = ['pointerup', 'keydown'], primero = e => {
    if (e.target.closest?.('.musica') || ['Tab', 'Shift', 'Control', 'Alt', 'Meta'].includes(e.key)) return;
    gestos.forEach(g => removeEventListener(g, primero, true)); if (quiere) arranca();
  };
  gestos.forEach(g => addEventListener(g, primero, true));
  document.addEventListener('visibilitychange', () => { if (!ctx) return; if (document.hidden) ctx.suspend(); else if (quiere) ctx.resume(); });
}
export const estadoMusica = () => ({ quiere, estado: ctx?.state ?? 'sin iniciar', cargada: !!pista, dura: pista?.duration ?? 0, ganancia: gan?.gain.value ?? 0 });
