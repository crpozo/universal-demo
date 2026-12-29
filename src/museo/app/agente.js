// La pantalla del agente trabajando: una simulación por obra, que avanza sola, se repite y se puede llevar a cualquier paso.
// Pasos: segundo, acción, origen y detalle legible en la vista compacta y sin 3D.
const RITMO = .88; // un poco más lento que en la demo, para que dé tiempo de leer
export const TRABAJO = [
  { quien: 'Ana', titulo: 'Pantalla de Ana, Ventas', dura: 12.5,
    pasos: [
      [0, 'Ana copia una fila de Excel', 'Excel · Andina Insumos', 'Factura 4471 por $4.280,00. La hoja no indica si está aprobada.'],
      [4.6, 'Le pide un resumen a su IA', 'IA personal de Ana', '«Hay una solicitud pendiente. No tengo acceso a tu sistema para confirmarlo».'],
      [7.4, 'Reenvía el resumen', 'Gmail · Para Finanzas', '«Luis, creo que la última versión es la v7. Avísame si te llegó».'],
    ],
    cursor: [[1.5, 'x0row'], [4.7, 'x0chat'], [7.5, 'x0mail']] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 35,
    pasos: [
      [0, 'Completa los datos de Excel', 'Excel · Andina Insumos', 'El agente completa tres celdas y detecta que a la factura 4471 le falta un documento.'],
      [7.6, 'Revisa seis facturas', 'Contífico · Factura 4471', 'Falta el certificado firmado de Andina Insumos para aprobar los $4.280,00.'],
      [12.3, 'Concilia los pagos del banco', 'Contífico · Bancos', 'El agente coteja los movimientos con las facturas. Los 214 pagos coinciden.'],
      [16.3, 'Pide el certificado firmado', 'Gmail · Para Andina Insumos', '«Para cerrar la factura 4471 nos falta el certificado. ¿Nos lo pueden enviar hoy?»'],
      [21.8, 'Recibe el documento', 'Gmail · Andina Insumos', 'El cliente adjunta el certificado firmado. La factura 4471 queda aprobada.'],
      [24.4, 'Prepara el reporte de cobros', 'Reporte · Gerencia', 'Ventas por $84.320 y cobros por $71.540. Quedan $12.780 por cobrar.'],
      [29.8, 'Hace un descubrimiento', 'Contífico y Gmail · 1.204 facturas', 'Una de cada cinco facturas se frena por un documento que el cliente no sabía que debía enviar.'],
    ],
    cursor: [[1.2, 'x1a'], [3.9, 'x1b'], [4.7, 'x1c'], [7.6, 't1a'], [8.9, 'r1'], [10.5, 'r5'], [12.3, 't1b'], [14.3, 'c1'], [16.3, 't1c'], [19.3, 's1send'], [22.6, 'g1n'], [24.4, 't1d']] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 19,
    pasos: [
      [0, 'Lee la foto de una factura', 'Andina Insumos · Factura 001-0982', 'Lee el total de $4.280,00 y la nota manuscrita «Entregar el jueves».'],
      [5.2, 'Registra la factura', 'Contífico · Compras', 'El agente guarda los datos y la nota sin que nadie tenga que transcribirlos.'],
      [6.4, 'Cuenta las personas en fila', 'Cámara de recepción', 'Hay nueve personas esperando. La espera estimada es de 22 minutos.'],
      [10.6, 'Avisa a Atención al cliente', 'Recepción · Alerta', 'El agente pide que se abra otro punto de atención para reducir la espera.'],
      [14, 'Hace un descubrimiento', 'Recepción · Últimos 30 días', 'La mitad de las personas que hacen fila solo viene a entregar un papel.'],
    ],
    cursor: [[1.2, 'f2a'], [5.2, 'f2ok'], [10.6, 'f2al']] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 19,
    pasos: [
      [0, 'Contesta una llamada', 'Grupo Norte · Solicitud 4468', '«¿Ya está aprobada mi solicitud?» El agente confirma la aprobación y ofrece enviar el contrato.'],
      [3.4, 'Actualiza los datos al hablar', 'Contífico · Solicitud 4468', 'El cliente recibe el contrato para firmarlo en línea. El caso se cierra en 58 segundos.'],
      [9.6, 'Atiende seis llamadas a la vez', 'Atención telefónica', 'Responde en español, inglés, portugués, alemán, francés e italiano.'],
      [14, 'Hace un descubrimiento', 'Atención · 3.180 llamadas', 'Seis de cada diez personas llaman para saber si su solicitud está aprobada.'],
    ], cursor: [] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 21.5,
    pasos: [
      [0, 'Reúne los hallazgos', 'Ventas, recepción y atención', 'Faltan documentos, se forman filas para entregarlos y los clientes llaman para saber el resultado.'],
      [5, 'Detecta una oportunidad', 'Análisis de solicitudes', '127 clientes ya han pedido hacer todo el trámite en línea.'],
      [8, 'Prepara un prototipo', 'Servicio en línea', 'El agente prueba con 20 casos un trámite que permite subir documentos, revisarlos y firmar.'],
      [12, 'Lo propone a gerencia', 'WhatsApp · Mensaje del agente', '«127 clientes piden hacer todo en línea. Te armé un prototipo. ¿Lo lanzamos?»'],
      [17.6, 'Gerencia aprueba', 'Decisión de gerencia', 'Tras revisar el prototipo, gerencia autoriza el lanzamiento del servicio.'],
    ],
    cursor: [[10.4, 'p4c'], [12.5, 'm4q']] },
  { quien: 'Agente', titulo: 'Pantalla del agente de IA', dura: 12.5,
    pasos: [
      [0, 'El servicio sale al mercado', 'Servicio en línea · Primer año', 'Llegan 1.240 clientes nuevos. El tiempo de respuesta baja de dos días a cuatro minutos.'],
      [4, 'El equipo cambia de trabajo', 'El mismo equipo de 40 personas', 'Ahora 12 personas diseñan, 9 toman decisiones y 19 crean nuevos productos.'],
    ], cursor: [] },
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
    this.cuadro = ms => {
      if (!this.marcha) return;
      this.frame = requestAnimationFrame(this.cuadro);
      const dt = Math.min(.25, (ms - this.ultimo) / 1000); this.ultimo = ms;
      if ((!this.lista && !this.breve) || dt <= 0) return;
      const w = TRABAJO[this.k];
      // Un paso corto de la animación también necesita tiempo de lectura en un teléfono.
      const duracion = (w.pasos[this.paso + 1]?.[0] ?? w.dura) - w.pasos[this.paso][0];
      this.t += dt * (this.breve ? Math.min(RITMO, duracion / 6) : RITMO);
      if (this.t >= w.dura) this.t = 0;
      this.pinta();
    };
    new ResizeObserver(() => { this.K = this.el.clientWidth / 640; this.caja?.style.setProperty('--k', this.K); this.sitios = {}; }).observe(this.el);
  }
  async pon(k, pausado = false) {
    this.k = k; this.t = this.instante(0, pausado); this.paso = -1; this.el.setAttribute('aria-label', `${TRABAJO[k].titulo}. ${TRABAJO[k].pasos.map(p => p[1]).join('. ')}.`);
    this.actualizaPaso();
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
  instante(i, pausado) {
    // En pausa muestra el resultado del paso, no la ventana aún sin llenar.
    const w = TRABAJO[this.k];
    return pausado ? (w.pasos[i + 1]?.[0] ?? w.dura) - .3 : w.pasos[i][0];
  }
  salta(i, pausado = false) { this.t = this.instante(i, pausado); this.pinta(); }
  corre(si) {
    if (si === this.marcha) return;
    this.marcha = si;
    if (si) { this.ultimo = performance.now(); this.frame = requestAnimationFrame(this.cuadro); }
    else cancelAnimationFrame(this.frame);
  }
  // el centro de lo que señala el cursor, en las medidas de la pantalla (640 x 520)
  sitio(id) {
    const ya = this.sitios[id], ahora = performance.now(); if (ya && ahora - ya.ms < 200) return ya.xy;
    const e = this.raiz.getElementById(id); if (!e || !this.K) return [560, 430];
    const r = e.getBoundingClientRect(), b = this.caja.getBoundingClientRect(), z = b.width / 640 || 1; if (!r.width) return [560, 430];
    const xy = [(r.left + Math.min(r.width * .5, 90 * z) - b.left) / z, (r.top + r.height * .55 - b.top) / z]; this.sitios[id] = { xy, ms: ahora }; return xy;
  }
  actualizaPaso() {
    const pasos = TRABAJO[this.k].pasos;
    let p = 0;
    pasos.forEach((a, i) => { if (this.t >= a[0]) p = i; });
    if (p !== this.paso) { this.paso = p; this.alPaso?.(p, pasos); }
  }
  pinta() {
    this.actualizaPaso();
    if (this.breve || !this.lista) return;
    const t = this.t, w = TRABAJO[this.k], q = this.vistas[this.k];
    for (const e of q.at) { const o = e.dataset.off; e.classList.toggle('on', t >= +e.dataset.at && (!o || t < +o)); }
    for (const e of q.type) { const x = e.dataset.type.slice(0, Math.max(0, Math.floor((t - e.dataset.at) * (+e.dataset.cps || 30)))); if (e.textContent !== x) e.textContent = x; }
    for (const e of q.count) { const x = cifra(Math.round(+e.dataset.count * suave((t - e.dataset.at) / (+e.dataset.dur || 2)))); if (e.textContent !== x) e.textContent = x; }
    q.ondas.forEach((b, i) => { b.style.transform = `scaleY(${(.12 + .8 * Math.abs(Math.sin(t * 6 + i * .7) * Math.sin(t * 1.7 + i * .31))).toFixed(2)})`; });
    const p = this.paso;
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
