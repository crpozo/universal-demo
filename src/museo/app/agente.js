// La pantalla del agente trabajando: una simulación por obra, que avanza sola, se repite y se puede llevar a cualquier paso.
// El dibujo está en pantallas.html y pantallas.css; aquí solo está el reloj.
const RITMO = .88; // un poco más lento que en la demo, para que dé tiempo de leer
export const TRABAJO = [
  { quien: 'Ana', titulo: 'Pantalla de Ana, Ventas', dura: 12.5,
    pasos: [[0, 'Copia datos de Excel a mano'], [4.6, 'Le pide un resumen a su IA'], [7.4, 'Lo reenvía por Gmail']],
    cursor: [[1.5, 'x0row'], [4.7, 'x0chat'], [7.5, 'x0mail']] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 35,
    pasos: [[0, 'Entra al Excel y completa lo que falta'], [7.6, 'Revisa las facturas en Contífico'], [12.3, 'Concilia los pagos del banco'], [16.3, 'Le escribe al cliente por Gmail'], [21.8, 'Recibe el documento'], [24.4, 'Arma el reporte para gerencia'], [29.8, 'Hace un descubrimiento']],
    cursor: [[1.2, 'x1a'], [3.9, 'x1b'], [4.7, 'x1c'], [7.6, 't1a'], [8.9, 'r1'], [10.5, 'r5'], [12.3, 't1b'], [14.3, 'c1'], [16.3, 't1c'], [19.3, 's1send'], [22.6, 'g1n'], [24.4, 't1d']] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 19,
    pasos: [[0, 'Lee una factura en foto'], [5.2, 'La registra en Contífico'], [6.4, 'Cuenta la fila en la cámara'], [10.6, 'Avisa a Atención al cliente'], [14, 'Hace un descubrimiento']],
    cursor: [[1.2, 'f2a'], [5.2, 'f2ok'], [10.6, 'f2al']] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 19,
    pasos: [[0, 'Contesta una llamada'], [3.4, 'Llena el sistema mientras habla'], [9.6, 'Atiende seis llamadas a la vez'], [14, 'Hace un descubrimiento']], cursor: [] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 21.5,
    pasos: [[0, 'Junta lo que sabe cada área'], [5, 'Encuentra la oportunidad'], [8, 'Arma un prototipo'], [12, 'Se lo propone a gerencia'], [17.6, 'Gerencia aprueba']],
    cursor: [[10.4, 'p4c'], [12.5, 'm4q']] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 12.5,
    pasos: [[0, 'El producto sale al mercado'], [4, 'El equipo cambia de trabajo']], cursor: [] },
];
const tope = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), suave = x => { x = tope(x); return x * x * (3 - 2 * x); };
const cifra = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
let piezas = null;
const carga = () => piezas ??= Promise.all(['pantallas.html', 'pantallas.css'].map(f => fetch(new URL('./' + f, import.meta.url)).then(r => { if (!r.ok) throw new Error(f); return r.text(); }))).catch(e => { piezas = null; throw e; });

export class Agente {
  /** alPaso(indice, pasos): cambió el paso que se está viendo. */
  constructor(alPaso) {
    this.alPaso = alPaso; this.k = -1; this.t = 0; this.paso = -1; this.marcha = false; this.lista = false; this.ultimo = 0; this.K = 1;
    this.el = document.createElement('div'); this.el.className = 'pantalla-agente'; this.el.setAttribute('role', 'img');
    this.raiz = this.el.attachShadow({ mode: 'open' });
    this.cuadro = ms => { if (!this.marcha) return; requestAnimationFrame(this.cuadro); const dt = Math.min(.1, (ms - this.ultimo) / 1000); this.ultimo = ms; if (this.lista && dt > 0) { this.t += dt * RITMO; if (this.t > TRABAJO[this.k].dura) this.t = 0; this.pinta(); } };
    new ResizeObserver(() => { this.K = this.el.clientWidth / 640; this.caja?.style.setProperty('--k', this.K); this.sitios = {}; }).observe(this.el);
  }
  async pon(k, t = 0) {
    this.k = k; this.t = t; this.paso = -1; this.el.setAttribute('aria-label', `${TRABAJO[k].titulo}. ${TRABAJO[k].pasos.map(p => p[1]).join('. ')}.`);
    if (!this.lista) {
      let html, css; try { [html, css] = await carga(); } catch { return; }
      if (!this.lista) {
        this.raiz.innerHTML = `<style>${css}</style><div class="box" aria-hidden="true"><div class="sbar"><i></i><i></i><i></i><em></em><span class="rec">trabajando</span></div><div class="views">${html}</div><div class="ring"></div><div class="cursor"></div><span class="quien"></span></div>`;
        this.caja = this.raiz.querySelector('.box'); this.caja.style.setProperty('--k', this.K);
        this.vistas = [...this.raiz.querySelectorAll('.view')].map(v => ({ v, at: [...v.querySelectorAll('[data-at]')], type: [...v.querySelectorAll('[data-type]')], count: [...v.querySelectorAll('[data-count]')], ondas: [...v.querySelectorAll('.wave')].flatMap(w => Array.from({ length: +w.dataset.n }, () => w.appendChild(document.createElement('i')))) }));
        [this.aro, this.flecha, this.quien] = ['.ring', '.cursor', '.quien'].map(s => this.raiz.querySelector(s)); this.lista = true;
      }
    }
    const w = TRABAJO[this.k]; this.sitios = {};
    this.vistas.forEach((q, i) => { q.v.classList.toggle('act', i === this.k); if (i === this.k) q.at.forEach(e => e.classList.remove('on')); });
    this.raiz.querySelector('.sbar em').textContent = w.titulo; this.quien.textContent = w.quien; this.quien.classList.toggle('ana', !this.k);
    this.pinta();
  }
  salta(i) { this.t = TRABAJO[this.k].pasos[i][0] + (i ? .02 : 0); if (this.lista) this.pinta(); }
  corre(si) { if (si === this.marcha) return; this.marcha = si; if (si) { this.ultimo = performance.now(); requestAnimationFrame(this.cuadro); } }
  // el centro de lo que señala el cursor, en las medidas de la pantalla (640 x 520)
  sitio(id) {
    const ya = this.sitios[id], ahora = performance.now(); if (ya && ahora - ya.ms < 200) return ya.xy;
    const e = this.raiz.getElementById(id); if (!e || !this.K) return [560, 430];
    const r = e.getBoundingClientRect(), b = this.caja.getBoundingClientRect(), z = b.width / 640 || 1; if (!r.width) return [560, 430];
    const xy = [(r.left + Math.min(r.width * .5, 90 * z) - b.left) / z, (r.top + r.height * .55 - b.top) / z]; this.sitios[id] = { xy, ms: ahora }; return xy;
  }
  pinta() {
    const t = this.t, w = TRABAJO[this.k], q = this.vistas[this.k];
    for (const e of q.at) { const o = e.dataset.off; e.classList.toggle('on', t >= +e.dataset.at && (!o || t < +o)); }
    for (const e of q.type) { const x = e.dataset.type.slice(0, Math.max(0, Math.floor((t - e.dataset.at) * (+e.dataset.cps || 30)))); if (e.textContent !== x) e.textContent = x; }
    for (const e of q.count) { const x = cifra(Math.round(+e.dataset.count * suave((t - e.dataset.at) / (+e.dataset.dur || 2)))); if (e.textContent !== x) e.textContent = x; }
    q.ondas.forEach((b, i) => { b.style.transform = `scaleY(${(.12 + .8 * Math.abs(Math.sin(t * 6 + i * .7) * Math.sin(t * 1.7 + i * .31))).toFixed(2)})`; });
    let p = 0; w.pasos.forEach((a, i) => { if (t >= a[0]) p = i; }); if (p !== this.paso) { this.paso = p; this.alPaso?.(p, w.pasos); }
    const ver = w.cursor.length > 0 && !(w.pasos[p][1].startsWith('Hace un'));
    this.flecha.style.opacity = this.quien.style.opacity = ver ? 1 : 0; this.aro.classList.toggle('click', false);
    if (!ver) return;
    let i = -1; w.cursor.forEach((c, j) => { if (t >= c[0]) i = j; });
    let [x, y] = i >= 0 ? this.sitio(w.cursor[i][1]) : [560, 430]; const n = w.cursor[i + 1];
    if (n && t > n[0] - .9) { const f = suave((t - n[0] + .9) / .9), [a, b] = this.sitio(n[1]); x += (a - x) * f; y += (b - y) * f; }
    this.flecha.style.transform = this.quien.style.transform = this.aro.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
    this.aro.classList.toggle('click', i >= 0 && t - w.cursor[i][0] < .35);
  }
}
