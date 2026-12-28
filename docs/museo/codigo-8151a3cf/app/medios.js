// Pósters y videos de las obras: qué se descarga, cuándo se reproduce y qué se cuelga en la sala.
// Primero el póster, después el video de la obra activa y al final los vecinos. Los que no se ven se pausan.

const red = navigator.connection || {};
export const LIGERO = !!red.saveData || /(^|-)(2g|3g)$/.test(red.effectiveType || '') || (red.downlink > 0 && red.downlink < 4)
  || matchMedia('(pointer:coarse)').matches || Math.max(innerWidth, innerHeight) < 1000;

export function leeMedios() {
  let l = [];
  try { l = JSON.parse(document.getElementById('medios').textContent); } catch { /* sin lista: se usan sustitutos */ }
  return Array.from({ length: 6 }, (_, k) => {
    const m = l[k] || {};
    return { video: (LIGERO ? m.m || m.v : m.v || m.m) || null, poster: m.p || null };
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
    this.alCambiar = alCambiar; this.bloqueado = false; this.queridos = new Set(); this.activa = 0; this.cargaVecinos = false;
    this.obras = leeMedios().map(m => ({ ...m, imagen: null, el: null, listo: false, roto: !m.video }));
    this.deposito = document.createElement('div'); this.deposito.className = 'deposito'; this.deposito.setAttribute('aria-hidden', 'true'); document.body.append(this.deposito);
    const reintenta = () => { if (this.bloqueado) { this.bloqueado = false; this.aplica(); } };
    for (const e of ['pointerdown', 'touchend', 'keydown']) addEventListener(e, reintenta, { capture: true, passive: true });
  }
  // Primero el póster de la obra por la que se entra; en cuanto está, su video empieza a bajar mientras se arma la sala.
  async posters(progreso, primera = 0) {
    let n = 0;
    const uno = async k => {
      const o = this.obras[k], i = o.poster && await imagen(o.poster);
      o.imagen = i || sustituto(k); if (!i) o.poster = o.imagen.toDataURL('image/jpeg', .85);
      progreso(++n / 6); this.alCambiar(k);
    };
    await uno(primera);
    if (!matchMedia('(prefers-reduced-motion:reduce)').matches) this.video(primera);
    await Promise.all([0, 1, 2, 3, 4, 5].filter(k => k !== primera).map(uno));
  }
  video(k) {
    const o = this.obras[k];
    if (o.el || o.roto) return o.el;
    const v = o.el = document.createElement('video');
    v.muted = v.defaultMuted = true; v.loop = true; v.playsInline = true; v.setAttribute('muted', ''); v.setAttribute('playsinline', '');
    v.preload = 'auto'; v.disablePictureInPicture = true; v.src = o.video; if (o.poster) v.poster = o.poster;
    v.addEventListener('playing', () => { o.listo = true; this.alCambiar(k); if (k === this.activa && !this.cargaVecinos) { this.cargaVecinos = true; this.aplica(); } });
    v.addEventListener('error', () => { o.roto = true; o.el = null; o.listo = false; v.remove(); this.cargaVecinos = true; this.alCambiar(k); this.aplica(); });
    this.deposito.append(v);
    return v;
  }
  // activa: obra al frente; queridos: las que deben moverse (vacío si está en pausa)
  pide(activa, queridos) { this.activa = activa; this.queridos = new Set(queridos); this.aplica(); }
  aplica() {
    const a = this.obras[this.activa];
    if (a.roto) this.cargaVecinos = true;
    this.obras.forEach((o, k) => {
      const quiere = this.queridos.has(k) && (k === this.activa || this.cargaVecinos);
      if (!quiere) { o.el?.pause(); return; }
      const v = this.video(k);
      if (v && v.paused) v.play().catch(e => { if (e.name === 'NotAllowedError') this.bloqueado = true; });
    });
  }
  guarda(k) { const v = this.obras[k].el; if (v) { v.controls = false; this.deposito.append(v); this.aplica(); } }
}
