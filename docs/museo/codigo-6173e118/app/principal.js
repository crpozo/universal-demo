// Museo de «La empresa que aprende»: arranque, navegación, vista completa y cierre.
import { OBRAS, APARTADOS, NOTA, dos, etapa } from './relato.js';
import { Medios } from './medios.js';
import { lista } from './lista.js';
import { musica } from './musica.js';
import { Agente } from './agente.js';

const $ = id => document.getElementById(id);
const par = new URLSearchParams(location.search);
const calma = matchMedia('(prefers-reduced-motion:reduce)').matches;
const compacto = matchMedia('(max-width:999px), (max-height:640px), (max-aspect-ratio:1/1)');
const mod = x => ((x % 6) + 6) % 6;
const numero = s => { const n = +s; return Number.isInteger(n) && n >= 1 && n <= 6 ? n - 1 : 0; };
const lienzo = $('lienzo'), vista = $('vista'), cierre = $('cierre');

let THREE, sala, renderer, medios;
let meta = numero(par.get('obra')), giro = meta, vel = 0, cerca = 0, velCerca = 0, acercarA = 0;
let miraX = 0, miraY = 0, dx = 0, dy = 0, pausado = calma, arrastre = null, sucio = true, apertura = null, empujada = false, visibles = [];
const texturas = Array.from({ length: 6 }, () => ({ poster: null, video: null, puesta: null }));
const indice = () => mod(Math.round(meta));
let vivo = false, viv = 0, velViv = 0, enFicha = false, agente = null; // la pantalla del agente: en la sala (vivo) y en la ficha (enFicha)

// ---------- texturas y videos ----------
// La sala lee los colores tal cual y ajusta filtros y recorte: aquí no se fija nada más.
function cuelga(k) {
  if (!sala) return;
  const o = medios.obras[k], t = texturas[k];
  let T = null;
  if (o.listo && o.el && o.el.readyState >= 2) T = t.video ||= new THREE.VideoTexture(o.el);
  else if (o.imagen) { if (!t.poster) { t.poster = new THREE.Texture(o.imagen); t.poster.needsUpdate = true; } T = t.poster; }
  if (T && T !== t.puesta) { t.puesta = T; sala.pantalla(k, T); }
  sucio = true;
}
// Las obras que se ven desde la posición actual, preguntando a la sala qué hay en una rejilla de puntos.
function miraVisibles() {
  const s = new Set([indice()]);
  for (let x = -.96; x <= .97; x += .16) for (const y of [-.1, .08, .26]) { const k = sala.tocada(x, y); if (k >= 0) s.add(k); }
  visibles = [...s];
}
function pideVideos() {
  if (!medios) return;
  const k = indice(), reproducir = !pausado && !document.hidden && !cierre.open && !(vista.open && enFicha);
  medios.pide(k, reproducir ? [k] : [], vista.open ? [] : visibles);
  mueveAgente();
}

// ---------- navegación ----------
function rotula() {
  const k = indice(), o = OBRAS[k];
  $('cuenta').textContent = `${dos(k + 1)} / 06`;
  $('titulo').textContent = o.corto;
  $('explorar').setAttribute('aria-label', `Explorar la obra ${k + 1}: ${o.corto}`);
  rotulaAgente();
  // Cambiar en el mismo turno que el título evita mostrar una etapa anterior al volver rápido.
  if (agente && (vivo || enFicha) && agente.k !== k) agente.pon(k, pausado);
  $('final').style.visibility = k === 5 ? '' : 'hidden'; // el hueco se reserva en las seis: el título no salta
  document.querySelectorAll('.anillo button').forEach((b, i) => b.setAttribute('aria-current', i === k));
  lienzo.setAttribute('aria-label', `Sala circular con seis cuadros. Al frente: ${o.alt}`);
}
function url(k, ver) {
  const u = new URL(location.href);
  k ? u.searchParams.set('obra', k + 1) : u.searchParams.delete('obra');
  u.searchParams.delete('ver');
  if (ver) u.search += (u.search ? '&' : '?') + 'ver';
  return u;
}
function salto() { if (!calma) return; giro = meta; vel = 0; lienzo.classList.add('salta'); requestAnimationFrame(() => requestAnimationFrame(() => lienzo.classList.remove('salta'))); }
function irA(nueva, anuncia = true) {
  const antes = indice(); meta = nueva; const k = indice(); sucio = true;
  if (k !== antes) {
    asentado = false;
    rotula(); if (anuncia) $('voz').textContent = `Obra ${k + 1} de 6: ${OBRAS[k].corto}`;
    if (!vista.open) history.replaceState(history.state, '', url(k, apertura !== null));
    pideVideos();
  }
  salto();
}
const paso = d => irA(Math.round(meta) + d);
const elige = k => irA(Math.round(meta) + (mod(k - Math.round(meta) + 3) - 3));

// ---------- la pantalla del agente ----------
const mueveAgente = () => agente?.corre(!pausado && !document.hidden && !cierre.open && (vista.open ? enFicha : vivo));
function rotulaAgente() {
  const ana = indice() === 0;
  $('ver-agente').textContent = vivo ? 'Ocultar la pantalla' : ana ? 'Ver la pantalla de Ana' : 'Ver al agente trabajar'; $('ver-agente').setAttribute('aria-expanded', vivo);
  $('v-ver-agente').textContent = ana ? 'La pantalla de Ana' : 'El agente trabajando';
}
function pasos(p, lista) { // el paso que se ve y los botones para ir a los demás
  $('t-num').textContent = `${p + 1}/${lista.length}`; $('t-texto').textContent = lista[p][1];
  $('t-fuente').textContent = lista[p][2]; $('t-detalle').textContent = lista[p][3];
  const c = $('t-pasos');
  if (c.childElementCount !== lista.length || c.dataset.k !== String(agente.k)) {
    c.dataset.k = agente.k;
    c.replaceChildren(...lista.map((a, i) => { const b = document.createElement('button'); b.setAttribute('aria-label', `Paso ${i + 1}: ${a[1]}`); b.title = a[1]; b.onclick = () => agente.salta(i, pausado); return b; }));
  }
  [...c.children].forEach((b, i) => { b.classList.toggle('ya', i < p); b.setAttribute('aria-current', i === p); });
}
function prepara() {
  if (!agente) { agente = new Agente(pasos); $('t-ventana').append(agente.el); formatoAgente(); }
  $(enFicha ? 'v-agente' : 'trabajo').append($('t-bloque'));
}
function formatoAgente(pantalla = !compacto.matches) {
  if (!agente) return;
  agente.breve = !pantalla;
  $('t-bloque').classList.toggle('compacto', compacto.matches);
  $('t-bloque').classList.toggle('breve', agente.breve);
  $('t-modo').textContent = agente.breve ? 'Ver pantalla' : 'Leer paso';
  $('t-modo').setAttribute('aria-expanded', !agente.breve);
  if (agente.k >= 0) agente.pinta();
  if (vista.open) requestAnimationFrame(recorte);
}
function verAgente(si) {
  if (si === vivo) return;
  vivo = si; $('museo').classList.toggle('vivo', si); $('trabajo').inert = !si; rotulaAgente(); sucio = true; asentado = false;
  if (si) { enFicha = false; prepara(); formatoAgente(); agente.pon(indice(), pausado); }
  mueveAgente();
}
function pestana(ag) { // dentro de la ficha: la obra o el agente
  enFicha = ag; $('v-obra').classList.toggle('agente', ag); $('v-agente').hidden = !ag;
  $('v-ver-obra').setAttribute('aria-pressed', !ag); $('v-ver-agente').setAttribute('aria-pressed', ag);
  if (ag) { prepara(); if (agente.k !== indice()) agente.pon(indice(), pausado); }
  pideVideos(); requestAnimationFrame(recorte);
}

// ---------- vista completa ----------
function llena(k) {
  const o = OBRAS[k], m = medios.obras[k], marco = $('v-marco');
  $('v-cuenta').textContent = `${dos(k + 1)} / 06`;
  $('v-etapa').textContent = `Etapa ${k + 1} de 6 · ${o.corto}`;
  $('v-titulo').textContent = o.titulo;
  $('v-puntos').replaceChildren(...APARTADOS.flatMap(([c, n]) => {
    const t = document.createElement('dt'), d = document.createElement('dd'); t.textContent = n; d.textContent = o[c]; return [t, d];
  }));
  $('v-nota').textContent = NOTA;
  $('v-oficina').href = etapa(k);
  $('v-sig').textContent = k === 5 ? 'Terminar →' : 'Siguiente →';
  $('v-ant').disabled = k === 0;
  const v = medios.video(k);
  if (v) { v.setAttribute('aria-label', o.alt); marco.replaceChildren(v); }
  else { const i = new Image(); i.src = m.poster || ''; i.alt = o.alt; marco.replaceChildren(i); }
  $('v-pausa').hidden = !v;
  $('v-puntos').parentElement.scrollTop = 0; vista.querySelector('.v-cuerpo').scrollTop = 0;
  requestAnimationFrame(recorte);
}
function muestra() {
  apertura = null;
  const de = !calma && sala.caja(indice());
  llena(indice()); vista.showModal(); pestana(vivo); $('v-cerrar').focus(); pideVideos(); botonPausa();
  if (!de || enFicha) return;
  // el cuadro pasa de la pared a su sitio en la vista completa
  const marco = $('v-marco'), a = marco.getBoundingClientRect();
  marco.animate([{ transform: `translate(${de.x + de.ancho / 2 - a.x - a.width / 2}px, ${de.y + de.alto / 2 - a.y - a.height / 2}px) scale(${de.ancho / a.width}, ${de.alto / a.height})` }, { transform: 'none' }], { duration: 520, easing: 'cubic-bezier(.22,.8,.24,1)' });
}
function abre(k, historia = true) {
  if (vista.open || apertura !== null) return;
  apertura = performance.now() + (calma ? 0 : 1400); elige(k); acercarA = 1; sucio = true;
  if (historia) { history.pushState({ vista: true }, '', url(mod(k), true)); empujada = true; }
}
function oculta() {
  apertura = null; acercarA = 0; if (calma) cerca = 0; sucio = true;
  if (!vista.open) return;
  const k = indice(); vista.close(); pestana(false); if (agente) prepara(); medios.guarda(k); $('v-marco').replaceChildren(); pideVideos(); $('explorar').focus({ preventScroll: true });
}
function cierra() {
  if (empujada) history.back();
  else { history.replaceState(null, '', url(indice(), false)); oculta(); }
}
function otraEnVista(d) {
  const k = indice(), n = k + d;
  if (n > 5) { termina(); return; }
  if (n < 0) return;
  medios.guarda(k); meta += d; giro = meta; vel = 0; rotula(); llena(n); history.replaceState(history.state, '', url(n, true)); pideVideos(); botonPausa();
}
function termina() {
  if (vista.open) { history.replaceState(null, '', url(indice(), false)); empujada = false; oculta(); }
  cierre.showModal(); pideVideos();
}

// difumina el borde inferior del relato solo si queda texto por ver
function recorte() { const t = $('v-puntos').parentElement; t.classList.toggle('sigue', t.scrollHeight - t.clientHeight - t.scrollTop > 4); }

// ---------- pausa ----------
function botonPausa() {
  const p = $('pausa');
  p.setAttribute('aria-label', pausado ? 'Reproducir movimiento' : 'Pausar movimiento');
  p.querySelector('path').setAttribute('d', pausado ? 'M4 2.5v11l9-5.5z' : 'M3.5 2.5h3v11h-3zM9.5 2.5h3v11h-3z');
  const t = $('t-pausa');
  t.setAttribute('aria-label', pausado ? 'Reanudar simulación' : 'Pausar simulación'); t.title = t.getAttribute('aria-label');
  t.querySelector('path').setAttribute('d', p.querySelector('path').getAttribute('d'));
  $('v-pausa').textContent = pausado ? 'Reproducir video' : 'Pausar video';
}
let decidio = false; // el visitante ya abrió o cerró la pantalla: no se abre sola
function alterna() { pausado = !pausado; sala.quieto = pausado; botonPausa(); pideVideos(); sucio = true; }

// ---------- controles ----------
function controles() {
  const anillo = document.querySelector('.anillo');
  OBRAS.forEach((o, k) => {
    const b = document.createElement('button'); b.style.setProperty('--a', k * 60 + 'deg'); b.title = `Obra ${k + 1}: ${o.corto}`; b.setAttribute('aria-label', b.title); b.onclick = () => elige(k); anillo.append(b);
  });
  $('ant').onclick = () => paso(-1); $('sig').onclick = () => paso(1);
  musica(); $('ver-agente').onclick = () => { decidio = true; verAgente(!vivo); }; $('t-cerrar').onclick = () => { decidio = true; verAgente(false); $('ver-agente').focus({ preventScroll: true }); };
  $('v-ver-obra').onclick = () => pestana(false); $('v-ver-agente').onclick = () => pestana(true);
  $('explorar').onclick = () => abre(indice()); $('pausa').onclick = alterna; $('v-pausa').onclick = alterna;
  $('t-pausa').onclick = alterna;
  $('t-repetir').onclick = () => { agente.salta(agente.paso); if (pausado) alterna(); };
  $('t-modo').onclick = () => formatoAgente(agente.breve);
  compacto.addEventListener('change', () => formatoAgente());
  $('v-cerrar').onclick = cierra; $('v-ant').onclick = () => otraEnVista(-1); $('v-sig').onclick = () => otraEnVista(1);
  $('final').onclick = () => { if (apertura === null) termina(); };
  $('c-cerrar').onclick = () => cierre.close(); $('c-otra').onclick = () => { cierre.close(); elige(0); };
  cierre.addEventListener('close', () => { pideVideos(); sucio = true; });
  $('v-puntos').parentElement.addEventListener('scroll', recorte, { passive: true }); addEventListener('resize', () => vista.open && recorte());
  vista.addEventListener('cancel', e => { e.preventDefault(); cierra(); });

  const ndc = e => { const c = lienzo.getBoundingClientRect(); return [(e.clientX - c.left) / c.width * 2 - 1, 1 - (e.clientY - c.top) / c.height * 2]; };
  lienzo.addEventListener('pointerdown', e => {
    if (e.button || acercarA) return;
    arrastre = { x: e.clientX, y: e.clientY, giro, lejos: 0, t: e.timeStamp, ult: e.clientX, v: 0 }; vel = 0; lienzo.setPointerCapture(e.pointerId);
  });
  lienzo.addEventListener('pointermove', e => {
    if (!arrastre) {
      if (e.pointerType !== 'mouse' || !sala) return;
      const [x, y] = ndc(e); lienzo.classList.toggle('toca', sala.tocada(x, y) >= 0); if (!calma) { miraX = x; miraY = y; } return;
    }
    const a = arrastre, ancho = Math.max(320, lienzo.clientWidth * .6);
    a.lejos = Math.max(a.lejos, Math.hypot(e.clientX - a.x, e.clientY - a.y));
    if (a.lejos < 8) return;
    lienzo.classList.add('arrastra');
    const dt = Math.max(8, e.timeStamp - a.t) / 1000; a.v = a.v * .4 + (-(e.clientX - a.ult) / ancho / dt) * .6; a.t = e.timeStamp; a.ult = e.clientX;
    if (!calma) giro = a.giro - (e.clientX - a.x) / ancho;
    sucio = true;
  });
  const suelta = e => {
    const a = arrastre; if (!a) return; arrastre = null; lienzo.classList.remove('arrastra');
    if (a.lejos < 8) {
      if (e.type !== 'pointerup') return;
      const k = sala.tocada(...ndc(e)); if (k < 0) return;
      k === indice() ? abre(k) : elige(k); return;
    }
    if (e.timeStamp - a.t > 120) a.v = 0;
    const base = Math.round(a.giro);
    let destino = Math.round((calma ? base - (e.clientX - a.x) / lienzo.clientWidth * 2 : giro) + a.v * .22);
    if (destino === base && Math.abs(e.clientX - a.x) > 50) destino = base - Math.sign(e.clientX - a.x); // un deslizamiento corto ya pasa a la siguiente
    const tope = e.pointerType === 'touch' ? 1 : 2; // con el dedo, un deslizamiento es una obra
    destino = Math.max(base - tope, Math.min(base + tope, destino));
    vel = calma ? 0 : Math.max(-4, Math.min(4, a.v));
    irA(destino);
  };
  lienzo.addEventListener('pointerup', suelta); lienzo.addEventListener('pointercancel', suelta);

  addEventListener('keydown', e => {
    if (!sala || e.ctrlKey || e.metaKey || e.altKey || cierre.open) return;
    const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
    if (vista.open) { if (d) { e.preventDefault(); otraEnVista(d); } return; }
    if (d) { e.preventDefault(); paso(d); }
    else if (e.key === 'Home') { e.preventDefault(); elige(0); } else if (e.key === 'End') { e.preventDefault(); elige(5); }
    else if (e.key >= '1' && e.key <= '6') elige(e.key - 1);
    else if (e.key === 'Enter' && e.target === document.body) abre(indice());
    else if (e.key === ' ' && e.target === document.body) { e.preventDefault(); alterna(); }
    else if (e.key === 'Escape') { if (acercarA) cierra(); else if (vivo) $('t-cerrar').click(); }
  });
  addEventListener('popstate', () => {
    if (!sala) return;
    const p = new URLSearchParams(location.search), k = numero(p.get('obra'));
    empujada = false;
    if (p.has('ver')) { if (!vista.open) abre(k, false); }
    else {
      if (cierre.open) cierre.close();
      // al salir de la ficha se queda en la obra que se estaba viendo, aunque se haya entrado por otra
      const enFicha = vista.open || apertura !== null; oculta();
      if (enFicha) history.replaceState(null, '', url(indice(), false)); else elige(k);
    }
  });
  document.addEventListener('visibilitychange', () => { pideVideos(); sucio = true; });
}

// ---------- dibujo ----------
let ultimo = 0, dibujado = 0, asentado = false, escala = 1, lentos = 0, medidos = 0;
function mide() {
  if (!sala) return;
  const w = lienzo.clientWidth || innerWidth, h = lienzo.clientHeight || innerHeight, tope = LIMITE / Math.max(1, w * h);
  acomoda();
  sala.tamano(w, h, Math.min(devicePixelRatio || 1, 2, Math.sqrt(tope)) * escala);
  asentado = false; sucio = true;
}
// La obra deja sitio: en vertical sube (al rótulo y a la pantalla del agente); en horizontal se corre a la izquierda.
function acomoda() {
  const w = lienzo.clientWidth || innerWidth, h = lienzo.clientHeight || innerHeight, alto = w <= h;
  const margen = h <= 620 ? .17 : h <= 740 ? .14 : .11;
  sala.subir = alto ? .05 + margen * viv : 0;
  sala.correr = alto ? 0 : (compacto.matches ? .24 : .17) * viv;
}
const LIMITE = matchMedia('(pointer:coarse)').matches ? 1.6e6 : 3.7e6; // píxeles de pantalla que se dibujan como máximo
// Si el equipo va lento se baja primero la resolución y después la calidad de la sala. Nunca se vuelve a subir.
function vigila(ms) {
  if (ms <= 0 || ms > 1000 || document.hidden) return; // pestaña dormida o salto aislado: no cuenta
  medidos++; if (ms > 40) lentos++;
  if (medidos < 90 && !(lentos > 30)) return;
  if (lentos > 30) {
    if (escala > .65) { escala *= .8; mide(); }
    else if (sala.calidad !== 'media') { sala.calidad = 'media'; sala.piso.material.uniforms.taps.value = 8; mide(); }
  }
  medidos = lentos = 0;
}
// Resorte crítico: arranca y frena con suavidad, sin rebote.
function resorte(x, v, destino, w, dt) { const e = x - destino, c = v + w * e, f = Math.exp(-w * dt); return [destino + (e + c * dt) * f, (v - w * c * dt) * f]; }
function cuadro(ms) {
  if (!sala) return;
  requestAnimationFrame(cuadro);
  const dt = Math.min(.1, Math.max(0, (ms - ultimo) / 1000)); const real = ms - ultimo; ultimo = ms;
  if (vista.open) return;
  vigila(real);
  let mueve = false;
  if (!arrastre || arrastre.lejos < 8) {
    if (Math.abs(giro - meta) > 4e-4 || Math.abs(vel) > 2e-3) { [giro, vel] = resorte(giro, vel, meta, 6.5, dt); mueve = true; }
    else if (giro !== meta) { giro = meta; vel = 0; sucio = true; }
  } else mueve = true;
  if (Math.abs(cerca - acercarA) > 1e-3) { [cerca, velCerca] = calma ? [acercarA, 0] : resorte(cerca, velCerca, acercarA, 7.5, dt); cerca = Math.max(0, Math.min(1, cerca)); mueve = true; }
  if (apertura !== null && (cerca > .93 || performance.now() >= apertura)) muestra();
  if (Math.abs(viv - vivo) > 1e-3) { [viv, velViv] = calma ? [+vivo, 0] : resorte(viv, velViv, +vivo, 7, dt); mueve = true; } else if (viv !== +vivo) { viv = +vivo; mueve = true; }
  if (mueve || viv !== 0 || sala.correr || sala.subir > .05) acomoda();
  // paralaje leve que sigue al ratón
  const paralaje = Math.abs(miraX - dx) + Math.abs(miraY - dy) > .01;
  if (paralaje) { const f = 1 - Math.exp(-dt * 4); dx += (miraX - dx) * f; dy += (miraY - dy) * f; sucio = true; }
  if (mueve) asentado = false;
  // sin girar, la sala se redibuja a unos 30 cuadros (videos, nubes y luz); en pausa, solo cuando algo cambia
  if (!mueve && !sucio && (pausado || ms - dibujado < 32)) return;
  sala.poner({ giro: mod(giro), activo: mod(Math.round(giro)), acercar: cerca, dx, dy });
  if (!mueve && !asentado && !acercarA) { asentado = true; miraVisibles(); pideVideos(); }
  sala.dibujar(); dibujado = ms; sucio = false;
}

// ---------- arranque ----------
const barra = x => { const v = Math.round(x * 100); $('carga').value = v; $('carga-txt').textContent = `Abriendo el museo · ${v} %`; };
function sinSala(motivo) {
  agente?.corre(false); agente = null;
  medios?.pide(indice(), []); medios = null;
  sala = null; $('museo').remove(); vista.remove(); cierre.remove(); $('velo').remove(); document.querySelector('.deposito')?.remove();
  lista(motivo);
}
async function inicia() {
  const gl = !par.has('plano') && document.createElement('canvas').getContext('webgl2');
  if (!gl) return sinSala('Este navegador no puede mostrar la sala en 3D. Aquí están las seis obras.');
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  let Sala;
  try { [THREE, { Sala }] = await Promise.all([import('three'), import('../sala/sala.js')]); }
  catch (e) { console.error(e); return sinSala('No se pudo cargar la sala en 3D. Aquí están las seis obras.'); }
  let pSala = 0, pPost = 0;
  const avanza = () => barra(.05 + .65 * pSala + .3 * pPost);
  avanza();
  try {
    renderer = new THREE.WebGLRenderer({ canvas: lienzo, antialias: true, powerPreference: 'high-performance' });
    sala = new Sala(renderer); sala.quieto = pausado;
    medios = new Medios(cuelga);
    await Promise.all([
      sala.cargar(p => { pSala = Math.max(pSala, Math.min(1, +p || 0)); avanza(); }),
      medios.posters(p => { pPost = p; avanza(); }, meta),
    ]);
    cuelga(indice());
    controles(); rotula(); botonPausa(); mide();
    sala.poner({ giro: mod(giro), activo: indice(), acercar: 0, dx: 0, dy: 0 }); miraVisibles(); sala.dibujar(); pideVideos();
  } catch (e) { console.error(e); return sinSala('No se pudo abrir la sala en 3D. Aquí están las seis obras.'); }
  barra(1);
  lienzo.addEventListener('webglcontextlost', e => { e.preventDefault(); sinSala('La tarjeta gráfica detuvo la sala en 3D. Aquí están las seis obras.'); });
  new ResizeObserver(mide).observe(lienzo);
  requestAnimationFrame(ms => { ultimo = ms; requestAnimationFrame(cuadro); $('velo').classList.add('fuera'); });
  // en pantallas anchas la pantalla del agente se presenta sola, una vez, después de dejar ver la obra
  if (!calma) setTimeout(() => { if (sala && !decidio && !vivo && !vista.open && apertura === null && !cierre.open && !compacto.matches) verAgente(true); }, 4500);
  if (par.has('ver')) abre(indice(), false);
  window.__museo = {
    estado: () => ({ obra: indice() + 1, giro: mod(giro), cerca, vista: vista.open, pausado, vivo, enFicha, agente: agente && { k: agente.k, t: +agente.t.toFixed(1), paso: agente.paso, marcha: agente.marcha }, visibles: visibles.map(k => k + 1), escala,
      videos: medios.obras.map(o => o.el ? (o.el.paused ? 'pausa' : 'marcha') + (o.listo ? '' : '?') : o.roto ? 'sin' : '-') }),
    sala: () => sala,
  };
}
inicia();
