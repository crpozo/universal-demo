// El showroom sin 3D: el mismo recorrido, grabado antes con el motor (cinematics/showroom/grabar.js).
// Ofrece lo justo del mundo 3D para que principal.js no note la diferencia. No usa WebGL ni pide configurar nada.
const crea = (t, c) => { const e = document.createElement(t); e.className = c; return e; };
export function leeCinta() { try { const c = JSON.parse(document.getElementById('cinta-datos').textContent); return c.portada && c.entrada && c['2'] ? c : null; } catch { return null; } }
const TOMA = k => k === 6 ? 'final' : k === 0 ? 'entrada' : String(k + 1);

// Matriz que lleva un rectángulo de w x h a cuatro esquinas (en píxeles): así el video entra en perspectiva en la pantalla.
function perspectiva(w, h, [[x0, y0], [x1, y1], [x2, y2], [x3, y3]]) {
  const dx1 = x1 - x2, dx2 = x3 - x2, dx3 = x0 - x1 + x2 - x3, dy1 = y1 - y2, dy2 = y3 - y2, dy3 = y0 - y1 + y2 - y3, d = dx1 * dy2 - dx2 * dy1, g = (dx3 * dy2 - dx2 * dy3) / d, i = (dx1 * dy3 - dx3 * dy1) / d;
  return `matrix3d(${[(x1 - x0 + g * x1) / w, (y1 - y0 + g * y1) / w, 0, g / w, (x3 - x0 + i * x3) / h, (y3 - y0 + i * y3) / h, 0, i / h, 0, 0, 1, 0, x0, y0, 0, 1].map(n => +n.toFixed(9)).join(',')})`;
}
export class Cinta {
  constructor(lienzo, datos, calma) {
    this.d = datos; this.calma = calma; this.k = -1; this.turno = 0; this.mov = {}; const c = this.caja0 = crea('div', 'cinta'), e = this.e = crea('div', 'c-escena'); lienzo.replaceWith(c); c.id = 'lienzo'; c.tabIndex = -1; c.setAttribute('role', 'img'); c.append(e);
    this.fotos = [crea('img', 'c-foto'), crea('img', 'c-foto')]; this.clips = [0, 1].map(() => { const v = crea('video', 'c-clip'); v.muted = v.defaultMuted = true; v.playsInline = true; v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.disablePictureInPicture = true; return v; }); this.pant = crea('div', 'c-pantalla'); for (const i of this.fotos) i.alt = ''; this.mas = crea('div', 'c-mascara'); this.mas.append(this.pant); e.append(...this.fotos, this.mas, ...this.clips); this.cual = 0; addEventListener('resize', () => this.acomoda()); this.acomoda();
  }
  // ---- escena: en horizontal llena la ventana; en vertical se centra en la pantalla de la estación
  acomoda() {
    const w = this.caja0.clientWidth || innerWidth, h = this.caja0.clientHeight || innerHeight, alto = w < h, q = this.k >= 0 && this.k < 6 ? this.d[TOMA(this.k)].pantalla : null, cx = q ? (q[0][0] + q[1][0]) / 2 : .5; let sh = alto ? h * (this.k < 0 ? 1 : .74) : Math.max(h, w * 9 / 16), sw = sh * 16 / 9; if (sw < w) { sw = w; sh = w * 9 / 16; }
    const x = Math.min(0, Math.max(w - sw, alto ? w / 2 - cx * sw : (w - sw) / 2)), y = alto ? 0 : (h - sh) / 2; this.r = { x, y, w: sw, h: sh }; Object.assign(this.e.style, { left: x + 'px', top: y + 'px', width: sw + 'px', height: sh + 'px' }); if (q) { this.pant.style.transform = perspectiva(640, 360, q.map(([a, b]) => [a * sw, b * sh])); }
    this.globo?.();
  }
  punto(a, b) { return [this.r.x + a * this.r.w, this.r.y + b * this.r.h]; }
  caja(k) { const q = this.d[TOMA(k)].pantalla.map(p => this.punto(...p)), X = q.map(p => p[0]), Y = q.map(p => p[1]), x = Math.min(...X), y = Math.min(...Y); return { x, y, ancho: Math.max(...X) - x, alto: Math.max(...Y) - y }; }
  #foto(src, ms = 450) { return new Promise(ok => { const a = this.fotos[this.cual], b = this.fotos[this.cual ^= 1], n = this.turno; const pon = () => { if (n !== this.turno) return ok(false); b.style.transition = this.calma ? 'none' : `opacity ${ms}ms`; b.style.zIndex = 1; a.style.zIndex = 0; b.style.opacity = 1; setTimeout(() => { if (n === this.turno) a.style.opacity = 0; ok(true); }, this.calma ? 0 : ms); }; b.style.transition = 'none'; b.style.opacity = 0; b.onload = b.onerror = pon; b.src = src; }); }
  /** La portada, en bucle. */
  portada(pausa) { const v = this.clips[0]; this.fotos[0].src = this.d.portada.p; this.fotos[0].style.opacity = 1; v.loop = true; v.src = this.d.portada.v; v.onplaying = () => { v.style.opacity = 1; }; if (!pausa) v.play().catch(() => { }); this.#precarga('entrada'); }
  #precarga(t) { const v = this.clips[1 - (this.activo || 0)], c = this.d[t]; if (!c || v.dataset.t === t || navigator.connection?.saveData) return; v.dataset.t = t; v.loop = false; v.preload = 'auto'; v.src = c.v; }
  #apaga(v) { v.onplaying = v.onended = v.onerror = null; v.style.opacity = 0; setTimeout(() => { if (v.style.opacity === '0') v.pause(); }, 350); }
  /** Aparece en la estación k, con un fundido. */
  async coloca(k) { const n = ++this.turno; this.k = k; this.pant.classList.remove('on'); for (const v of this.clips) this.#apaga(v); this.alFin = null; this.acomoda(); const si = await this.#foto(this.d[TOMA(k)].p); if (si && n === this.turno) this.#lista(k); return si; }
  #lista(k) { const m = this.d[TOMA(k)].m; if (m) this.mas.style.webkitMaskImage = this.mas.style.maskImage = `url(${new URL(m, location.href).href})`; this.pant.classList.toggle('on', k < 6); if (k < 6) this.#precarga(TOMA(k + 1)); }
  /** Viaja a la estación k: con su toma si viene de la anterior; si no, con un fundido. */
  ve(k, _z, _g, cb) {
    const t = TOMA(k), sigue = this.k === k - 1, fin = () => { if (this.alFin === fin) this.alFin = null; cb?.(); }; if (!sigue || this.calma) { this.coloca(k).then(si => si && fin()); return; }
    const n = ++this.turno, i = 1 - (this.activo || 0), v = this.clips[i], otro = this.clips[1 - i]; this.activo = i; this.pant.classList.remove('on'); this.alFin = fin; if (v.dataset.t !== t) { v.dataset.t = t; v.src = this.d[t].v; } v.loop = false; try { v.currentTime = 0; } catch { /* aún sin datos */ }
    let hecho = false; const llega = async () => { if (hecho || n !== this.turno) return; hecho = true; clearTimeout(plazo); this.k = k; this.fotos[this.cual].style.transition = 'none'; this.acomoda(); await this.#foto(this.d[t].p, 1); this.#apaga(v); if (n !== this.turno) return; this.#lista(k); fin(); };
    let plazo = setTimeout(() => { if (v.style.opacity !== '1' || v.paused) llega(); }, 5000); v.onplaying = () => { if (n !== this.turno) return; v.style.opacity = 1; if (this.k < 0) { this.k = 0; this.acomoda(); this.k = -1; } this.#apaga(otro); }; v.onended = v.onerror = llega; v.play().catch(llega); this.salta0 = llega;
  }
  /** Termina el viaje en curso de una vez. */
  suelta() { const s = this.salta0, si = !!this.alFin; if (si) s(); return si; }
  /** Pone el video de la estación dentro de la pantalla del pabellón. */
  cuelga(v) { if (v && v.parentNode !== this.pant) this.pant.replaceChildren(v); }
  pausa(si) { const v = this.clips[0]; if (this.k < 0 && !this.alFin) si ? v.pause() : v.play().catch(() => { }); }
}
