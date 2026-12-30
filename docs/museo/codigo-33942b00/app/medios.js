// Pósters y videos de las obras: qué se descarga, cuándo se reproduce y qué se cuelga en la sala.
// Solo la obra activa reproduce video. Las demás usan su póster cuando entran en el encuadre.

const red = navigator.connection || {};
const tactil = matchMedia('(pointer:coarse)').matches;
const PEQUENO = !!red.saveData || /(^|-)(2g|3g)$/.test(red.effectiveType || '') || innerWidth <= 500 || (tactil && innerHeight <= 500);
export const LIGERO = PEQUENO || (red.downlink > 0 && red.downlink < 4) || tactil || Math.max(innerWidth, innerHeight) < 1000;

export function leeMedios() {
  let l = [];
  try { l = JSON.parse(document.getElementById('medios').textContent); } catch { /* sin lista: se usan sustitutos */ }
  return Array.from({ length: 6 }, (_, k) => {
    const m = l[k] || {};
    const video = PEQUENO ? m.s || m.m || m.v : LIGERO ? m.m || m.v || m.s : m.v || m.m || m.s;
    return { video: video || null, poster: m.p || null };
  });
}

// Imagen de reserva cuando una obra todavía no tiene póster: formas abstractas, sin texto.
export function sustituto(k) {
  const c = document.createElement('canvas'); c.width = 960; c.height = 540;
  const g = c.getContext('2d'), calida = k === 0;
  const f = g.createLinearGradient(0, 0, 0, 540); f.addColorStop(0, '#333a46'); f.addColorStop(1, '#171a20'); g.fillStyle = f; g.fillRect(0, 0, 960, 540);
  g.strokeStyle = calida ? 'rgba(232,160,70,.55)' : 'rgba(41,98,255,.7)'; g.lineWidth = 2;
  for (let i = 0; i < 9; i++) {
    g.beginPath();
    for (let x = 0; x <= 960; x += 12) g.lineTo(x, 270 + Math.sin(x / (90 + k * 14) + i * (.25 + k * .07)) * (40 + i * 9));
    g.stroke();
  }
  return c;
}
const imagen = src => new Promise(ok => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });

export class Medios {
  // alCambiar(k): hay algo nuevo que colgar o dibujar para la obra k
  constructor(alCambiar) {
    this.alCambiar = alCambiar; this.bloqueado = false; this.reproducir = false; this.activa = 0;
    this.obras = leeMedios().map(m => ({ ...m, imagen: null, el: null, listo: false, roto: !m.video }));
    this.deposito = document.createElement('div'); this.deposito.className = 'deposito'; this.deposito.setAttribute('aria-hidden', 'true'); document.body.append(this.deposito);
    const reintenta = () => { if (this.bloqueado) { this.bloqueado = false; this.aplica(); } };
    for (const e of ['pointerdown', 'touchend', 'keydown']) addEventListener(e, reintenta, { capture: true, passive: true });
  }
  async poster(k) {
    const o = this.obras[k];
    if (o.imagen || o.cargando) return;
    o.cargando = true;
    const i = o.poster && await imagen(o.poster);
    o.imagen = i || sustituto(k); o.cargando = false;
    if (!i) o.poster = o.imagen.toDataURL('image/jpeg', .85);
    this.alCambiar(k);
  }
  // Solo se espera el póster inicial. Su video puede empezar a cargar mientras se arma la sala.
  async posters(progreso, primera = 0) {
    this.activa = primera;
    await this.poster(primera);
    progreso(1);
    if (!matchMedia('(prefers-reduced-motion:reduce)').matches) this.video(primera, 'auto');
  }
  video(k, precarga = 'none') {
    const o = this.obras[k];
    if (o.el && !o.el.hasAttribute('src')) o.el.src = o.video;
    if (o.el || o.roto) return o.el;
    const v = o.el = document.createElement('video');
    v.muted = v.defaultMuted = true; v.loop = true; v.playsInline = true; v.setAttribute('muted', ''); v.setAttribute('playsinline', '');
    v.preload = precarga; v.disablePictureInPicture = true; v.src = o.video; if (o.poster) v.poster = o.poster;
    v.addEventListener('playing', () => { if (k === this.activa && !v.paused) { o.listo = true; this.alCambiar(k); } });
    v.addEventListener('error', () => { o.roto = true; o.el = null; o.listo = false; v.remove(); this.alCambiar(k); });
    this.deposito.append(v);
    return v;
  }
  // Los pósteres visibles se necesitan incluso con el movimiento en pausa.
  pide(activa, queridos, visibles = queridos) {
    const anterior = this.obras[this.activa], v = anterior.el;
    if (activa !== this.activa && v) {
      v.pause();
      // Cancela las descargas en curso, pero conserva el video ya cargado si se vuelve atrás.
      if (v.networkState !== v.NETWORK_IDLE || v.readyState < v.HAVE_ENOUGH_DATA) { v.removeAttribute('src'); v.load(); }
      anterior.listo = false; this.alCambiar(this.activa);
    }
    this.activa = activa; this.reproducir = queridos.includes(activa);
    this.poster(activa); this.aplica();
    for (const k of visibles) if (k !== activa) this.poster(k);
  }
  aplica() {
    if (!this.reproducir) { this.obras[this.activa].el?.pause(); return; }
    const v = this.video(this.activa);
    if (v && v.paused) v.play().catch(e => { if (e.name === 'NotAllowedError') this.bloqueado = true; });
  }
  guarda(k) { const v = this.obras[k].el; if (v) { v.controls = false; this.deposito.append(v); this.aplica(); } }
}
