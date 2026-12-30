// Showroom de «La empresa que aprende»: carga, portada, recorrido, fichas y cierre. El 3D está en ../mundo/.
import { OBRAS, APARTADOS, NOTA, SALUDO, DICE, dos, etapa } from './relato.js';
import { Medios } from './medios.js';
import { lista } from './lista.js';
import { musica, alternaMusica } from './musica.js';
import { Agente } from './agente.js';
import { Minimapa } from './minimapa.js';
import * as sonidos from './sonidos.js';

const $ = id => document.getElementById(id);
const par = new URLSearchParams(location.search);
const calma = matchMedia('(prefers-reduced-motion:reduce)').matches;
const compacto = matchMedia('(max-width:999px), (max-height:640px), (max-aspect-ratio:1/1)');
const tactil = matchMedia('(pointer:coarse)');
const numero = s => { const n = +s; return Number.isInteger(n) && n >= 1 && n <= 6 ? n - 1 : 0; };
const lienzo = $('lienzo'), vista = $('vista'), cierre = $('cierre'), menu = $('menu'), museo = $('museo');
const FINAL = 6;                                                       // el aro «¿Y tu empresa?»

let THREE, renderer, mundo, guia, agente3d, piezas, portada, medios, mapa;
let estado = 'carga', pausado = calma, sucio = true, noche = 0, nocheA = 0;
let aqui = -1, obra = 0, vistas = new Set(), rumbo = -1;               // aqui: estación en la que está. obra: la última. rumbo: a dónde va sola
let apertura = null, cerca = 0, cercaA = 0, empujada = false;
let vivo = false, enFicha = false, agente = null;                      // la pantalla del agente: en la estación (vivo) y en la ficha (enFicha)
const texturas = Array.from({ length: 6 }, () => ({ poster: null, video: null, puesta: null }));
const dialogo = () => vista.open || cierre.open || menu.open;

// ---------- pantallas ----------
function cuelga(k) {
  if (!mundo) return;
  const o = medios.obras[k], t = texturas[k]; let T = null;
  if (o.listo && o.el && o.el.readyState >= 2) T = t.video ||= new THREE.VideoTexture(o.el);
  else if (o.imagen) { if (!t.poster) { t.poster = new THREE.Texture(o.imagen); t.poster.needsUpdate = true; } T = t.poster; }
  if (T && T !== t.puesta) { t.puesta = T; mundo.pantalla(k, T); }
  sucio = true;
}
function pideVideos() {
  if (!medios) return;
  const si = estado === 'mundo' && aqui >= 0 && aqui < FINAL && !pausado && !document.hidden && !cierre.open && !menu.open && !(vista.open && enFicha);
  medios.pide(obra, si ? [obra] : [], vista.open || estado === 'carga' ? [] : [0, 1, 2, 3, 4, 5]);
  mueveAgente();
}

// ---------- estaciones ----------
const sitio = k => { const d = mundo.d; if (k === FINAL) { const [x, z] = d.portico, a = Math.atan2(-x, 27 - z); return [x + Math.sin(a) * 2.7, z + Math.cos(a) * 2.7, a + Math.PI]; } const e = d.estaciones[k]; return [...e.mira, Math.atan2(-e.n[0], -e.n[1])]; };
const siguiente = () => { for (let i = 0; i < 6; i++) { const k = (vistas.size ? obra + 1 + i : i) % 6; if (!vistas.has(k)) return k; } return FINAL; };
const nombre = k => k === FINAL ? '¿Y tu empresa?' : OBRAS[k].corto;
function donde() {
  const p = guia.p, d = mundo.d; if (Math.hypot(p.x - d.portico[0], p.z - d.portico[1]) < 3.6) return FINAL;
  let m = 1e9, r = -1; // la más cercana, con algo de ventaja para la actual
  for (let k = 0; k < 6; k++) { const e = d.estaciones[k], x = p.x - e.muro[0], z = p.z - e.muro[1], n = x * e.n[0] + z * e.n[1], t = x * e.t[0] + z * e.t[1] + .8, q = Math.abs(t) + Math.max(0, n - 6) - (k === aqui ? .8 : 0); if (n < 8.2 && Math.abs(t) < 5 && q < m) { m = q; r = k; } }
  return r;
}
function llega(k) {
  const antes = aqui; aqui = k; if (k === antes) return;
  if (vivo && (k < 0 || k === FINAL)) verAgente(false); if (k < 0) callate();
  if (k >= 0) {
    if (k === rumbo || rumbo < 0) sonidos.campana(k === FINAL ? [659.3, 830.6, 987.8] : undefined);
    if (k < FINAL) { obra = k; if (!vistas.has(k)) { vistas.add(k); pintaMenu(); } agente3d.nivel(Math.max(...vistas) + 1); if (!vista.open) history.replaceState(history.state, '', url(k, apertura !== null)); }
    dice(DICE[k]); $('voz').textContent = k === FINAL ? nombre(k) : `Estación ${k + 1} de 6: ${OBRAS[k].corto}`;
  }
  rotula(); pideVideos();
}
function rotula() {
  const k = aqui, en = k >= 0, meta = rumbo >= 0 ? rumbo : siguiente();
  $('cuenta').textContent = en ? (k === FINAL ? 'Fin del recorrido' : `Estación ${dos(k + 1)} / 06`) : rumbo >= 0 ? 'En camino' : vistas.size ? 'Siguiente' : 'Empieza aquí';
  $('titulo').textContent = nombre(en ? k : meta);
  const b = $('explorar'); b.firstChild.nodeValue = en ? (k === FINAL ? 'Empezar ' : 'Explorar ') : rumbo >= 0 ? 'Detenerse ' : 'Llévame '; b.setAttribute('aria-label', en ? (k === FINAL ? 'Empezar con tu empresa' : `Explorar la estación ${k + 1}: ${OBRAS[k].corto}`) : rumbo >= 0 ? 'Detenerse' : `Llévame a ${nombre(meta)}`);
  $('ver-agente').hidden = !(en && k < FINAL);
  $('ant').style.visibility = (en ? k : obra) > 0 ? '' : 'hidden'; $('sig').style.visibility = en && k === FINAL ? 'hidden' : '';
  rotulaAgente(); if (agente && (vivo || enFicha) && agente.k !== obra) agente.pon(obra, pausado);
  lienzo.setAttribute('aria-label', en && k < FINAL ? `Showroom en 3D. Al frente: ${OBRAS[k].alt}` : 'Showroom en 3D: un pabellón curvo de madera en una isla entre nubes, con seis estaciones.');
}
function url(k, ver) {
  const u = new URL(location.href); u.searchParams.set('obra', k + 1); u.searchParams.delete('ver');
  if (ver) u.search += (u.search ? '&' : '?') + 'ver';
  return u;
}
/** Lleva a la guía hasta una estación. Con movimiento reducido aparece allí directamente. */
function ve(k) {
  if (menu.open) menu.close(); if (estado === 'portada') { entra(k); return; } if (estado !== 'mundo') return;
  const [x, z, g] = sitio(k); callate(); lienzo.focus({ preventScroll: true });
  if (calma) { salto(() => { guia.coloca(x, z, g); rumbo = -1; llega(donde()); }); return; }
  rumbo = k; guia.ve(x, z, g, () => { rumbo = -1; llega(donde()); rotula(); }); rotula();
}
function salto(f) { lienzo.style.transition = 'none'; lienzo.style.opacity = .1; f(); sucio = true; requestAnimationFrame(() => requestAnimationFrame(() => { lienzo.style.transition = 'opacity .3s'; lienzo.style.opacity = 1; })); }
const paso = d => { const b = aqui >= 0 ? aqui : rumbo >= 0 ? rumbo : d > 0 ? siguiente() - 1 : obra + 1; ve(Math.max(0, Math.min(FINAL, b + d))); };
function accion() {
  if (aqui === FINAL) termina(); else if (aqui >= 0) abre(aqui); else if (rumbo >= 0) { guia.suelta(); rumbo = -1; rotula(); } else ve(siguiente());
}

// ---------- el agente que acompaña ----------
let globo = 0; const dicho = $('dice');
function dice(t, s = 7.5) { dicho.textContent = t; dicho.classList.add('on'); globo = s; }
function callate() { globo = 0; dicho.classList.remove('on'); }

// ---------- la pantalla del agente ----------
const mueveAgente = () => agente?.corre(!pausado && !document.hidden && !cierre.open && !menu.open && (vista.open ? enFicha : vivo));
function rotulaAgente() {
  const ana = obra === 0;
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
  vivo = si; museo.classList.toggle('vivo', si); $('trabajo').inert = !si; rotulaAgente(); sucio = true;
  if (si) { callate(); enFicha = false; prepara(); formatoAgente(); agente.pon(obra, pausado); }
  mueveAgente();
}
function pestana(ag) { // dentro de la ficha: el video o el agente
  enFicha = ag; $('v-obra').classList.toggle('agente', ag); $('v-agente').hidden = !ag;
  $('v-ver-obra').setAttribute('aria-pressed', !ag); $('v-ver-agente').setAttribute('aria-pressed', ag);
  if (ag) { prepara(); if (agente.k !== obra) agente.pon(obra, pausado); }
  pideVideos(); requestAnimationFrame(recorte);
}

// ---------- ficha ----------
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
  const de = !calma && mundo.caja(obra);
  llena(obra); vista.showModal(); pestana(vivo); $('v-cerrar').focus(); pideVideos(); botonPausa();
  if (!de || enFicha) return;
  // la pantalla pasa del pabellón a su sitio en la ficha
  const marco = $('v-marco'), a = marco.getBoundingClientRect();
  marco.animate([{ transform: `translate(${de.x + de.ancho / 2 - a.x - a.width / 2}px, ${de.y + de.alto / 2 - a.y - a.height / 2}px) scale(${de.ancho / a.width}, ${de.alto / a.height})` }, { transform: 'none' }], { duration: 480, easing: 'cubic-bezier(.22,.8,.24,1)' });
}
function abre(k, historia = true) {
  if (vista.open || apertura !== null || estado !== 'mundo') return;
  if (aqui !== k) { const [x, z, g] = sitio(k); guia.coloca(x, z, g); rumbo = -1; llega(k); }
  callate(); apertura = performance.now() + (calma ? 0 : 1300); cercaA = 1; sucio = true;
  if (historia) { history.pushState({ vista: true }, '', url(k, true)); empujada = true; } else history.replaceState(history.state, '', url(k, true));
}
function oculta() {
  apertura = null; cercaA = 0; if (calma) cerca = 0; sucio = true;
  if (!vista.open) return;
  vista.close(); pestana(false); if (agente) prepara(); medios.guarda(obra); $('v-marco').replaceChildren(); pideVideos(); $('explorar').focus({ preventScroll: true });
}
function cierra() {
  if (empujada) history.back();
  else { history.replaceState(null, '', url(obra, false)); oculta(); }
}
function otraEnVista(d) {
  const n = obra + d;
  if (n > 5) { termina(); return; }
  if (n < 0) return;
  medios.guarda(obra); const [x, z, g] = sitio(n); guia.coloca(x, z, g); llega(n); callate(); llena(n); history.replaceState(history.state, '', url(n, true)); pideVideos(); botonPausa();
}
function termina() {
  if (vista.open) { history.replaceState(null, '', url(obra, false)); empujada = false; oculta(); }
  cierre.showModal(); pideVideos();
}
// difumina el borde inferior del relato solo si queda texto por ver
function recorte() { const t = $('v-puntos').parentElement; t.classList.toggle('sigue', t.scrollHeight - t.clientHeight - t.scrollTop > 4); }

// ---------- menú ----------
function pintaMenu() {
  $('m-lista').replaceChildren(...OBRAS.map((o, k) => {
    const li = document.createElement('li'), b = document.createElement('button'), i = new Image(), t = document.createElement('b'), n = document.createElement('i'), s = document.createElement('span');
    i.alt = ''; i.loading = 'lazy'; i.src = medios.obras[k].poster || ''; n.textContent = dos(k + 1); t.append(n, o.corto); s.textContent = o.titulo; if (vistas.has(k)) { const e = document.createElement('em'); e.textContent = ' · Visitada'; s.append(e); }
    b.append(i, t, s); b.onclick = () => ve(k); li.append(b); return li;
  }));
}
function abreMenu() { if (estado !== 'mundo' || dialogo()) return; pintaMenu(); menu.showModal(); pideVideos(); }

// ---------- pausa, noche ----------
const PLAY = 'M4 2.5v11l9-5.5z', ALTO = 'M3.5 2.5h3v11h-3zM9.5 2.5h3v11h-3z';
function botonPausa() {
  const p = $('pausa'), d = pausado ? PLAY : ALTO;
  p.setAttribute('aria-label', pausado ? 'Reanudar movimiento' : 'Pausar movimiento'); p.title = p.getAttribute('aria-label'); p.querySelector('path').setAttribute('d', d);
  const t = $('t-pausa'); t.setAttribute('aria-label', pausado ? 'Reanudar simulación' : 'Pausar simulación'); t.title = t.getAttribute('aria-label'); t.querySelector('path').setAttribute('d', d);
  $('v-pausa').textContent = pausado ? 'Reproducir video' : 'Pausar video';
}
function alterna() { pausado = !pausado; botonPausa(); pideVideos(); sucio = true; }
async function alternaNoche() {
  const b = $('b-noche'), si = nocheA < .5; b.setAttribute('aria-pressed', si);
  if (si) { b.setAttribute('aria-busy', 'true'); try { await mundo.cargarNoche(); } catch (e) { console.error(e); b.setAttribute('aria-pressed', false); return; } finally { b.removeAttribute('aria-busy'); } }
  nocheA = b.getAttribute('aria-pressed') === 'true' ? 1 : 0; if (calma) { noche = nocheA; mundo.poneNoche(noche); } $('voz').textContent = nocheA ? 'Showroom de noche' : 'Showroom de día'; sucio = true;
}

// ---------- controles ----------
const teclas = new Set(), MUEVE = { KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1], KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0] }, palanca = { x: 0, z: 0, id: null }; let turbo = false, movio = 0;
function lee() { // junta teclado, palanca y turbo
  let x = palanca.x, z = palanca.z; for (const t of teclas) { x += MUEVE[t][0]; z += MUEVE[t][1]; } const l = Math.hypot(x, z); if (l > 1) { x /= l; z /= l; }
  guia.mov.x = x; guia.mov.z = z; const antes = guia.mov.turbo; guia.mov.turbo = turbo && l > .1; if (guia.mov.turbo && !antes) sonidos.impulso();
  if (l > .1) { if (guia.suelta() || rumbo >= 0) { rumbo = -1; rotula(); } }
}
function controles() {
  $('ant').onclick = () => paso(-1); $('sig').onclick = () => paso(1); $('explorar').onclick = accion;
  $('b-menu').onclick = $('mapa').onclick = abreMenu; $('m-cerrar').onclick = () => menu.close(); $('m-final').onclick = () => ve(FINAL);
  $('b-mapa').onclick = () => { const no = museo.classList.toggle('sinmapa'); $('b-mapa').setAttribute('aria-pressed', !no); sucio = true; };
  $('b-noche').onclick = alternaNoche; musica();
  $('ver-agente').onclick = () => verAgente(!vivo); $('t-cerrar').onclick = () => { verAgente(false); $('ver-agente').focus({ preventScroll: true }); };
  $('v-ver-obra').onclick = () => pestana(false); $('v-ver-agente').onclick = () => pestana(true);
  $('pausa').onclick = $('v-pausa').onclick = $('t-pausa').onclick = alterna;
  $('t-repetir').onclick = () => { agente.salta(agente.paso); if (pausado) alterna(); };
  $('t-modo').onclick = () => formatoAgente(agente.breve);
  compacto.addEventListener('change', () => formatoAgente());
  $('v-cerrar').onclick = cierra; $('v-ant').onclick = () => otraEnVista(-1); $('v-sig').onclick = () => otraEnVista(1);
  $('c-cerrar').onclick = () => cierre.close(); $('c-otra').onclick = () => { cierre.close(); ve(0); };
  for (const d of [cierre, menu]) d.addEventListener('close', () => { pideVideos(); sucio = true; }); menu.addEventListener('click', e => { if (e.target === menu) menu.close(); });
  $('v-puntos').parentElement.addEventListener('scroll', recorte, { passive: true }); addEventListener('resize', () => vista.open && recorte());
  vista.addEventListener('cancel', e => { e.preventDefault(); cierra(); });

  // portada
  const en = $('entrar'); en.onclick = () => { if (en.getAttribute('aria-disabled') !== 'true') entra(); }; for (const [e, v] of [['pointerenter', 1], ['focus', 1], ['pointerleave', 0], ['blur', 0]]) en.addEventListener(e, () => { if (!calma && listo) portada?.asoma(v); });

  // ratón y dedo sobre el lienzo: girar la vista o tocar una estación
  const ndc = e => { const c = lienzo.getBoundingClientRect(); return [(e.clientX - c.left) / c.width * 2 - 1, 1 - (e.clientY - c.top) / c.height * 2]; }, rayo = new THREE.Raycaster(); let ar = null;
  const tocada = e => { rayo.setFromCamera(new THREE.Vector2(...ndc(e)), mundo.camara); const [o] = rayo.intersectObjects(mundo.pantallas.map(p => p.o), false); return o && o.distance < 26 ? o.object.userData.estacion : -1; };
  lienzo.addEventListener('pointerdown', e => { sonidos.despierta(); if (e.button || estado !== 'mundo' || cercaA || ar) return; ar = { id: e.pointerId, x: e.clientX, y: e.clientY, lejos: 0 }; lienzo.setPointerCapture(e.pointerId); });
  lienzo.addEventListener('pointermove', e => {
    if (estado === 'portada') { const [x, y] = ndc(e); if (!calma) portada.mira(x, y); return; }
    if (!ar || ar.id !== e.pointerId) { if (!ar && e.pointerType === 'mouse' && estado === 'mundo') lienzo.classList.toggle('toca', tocada(e) >= 0); return; }
    const dx = e.clientX - ar.x, dy = e.clientY - ar.y; ar.lejos += Math.abs(dx) + Math.abs(dy); ar.x = e.clientX; ar.y = e.clientY; if (ar.lejos < 7) return; lienzo.classList.add('arrastra'); const f = e.pointerType === 'touch' ? 1.5 : 1; guia.arrastra(dx * .0052 * f, dy * .0032 * f); sucio = true;
  });
  const suelta = e => { if (!ar || ar.id !== e.pointerId) return; const c = ar.lejos < 7 && e.type === 'pointerup'; ar = null; lienzo.classList.remove('arrastra'); if (!c) return; const k = tocada(e); if (k >= 0) k === aqui ? abre(k) : ve(k); };
  lienzo.addEventListener('pointerup', suelta); lienzo.addEventListener('pointercancel', suelta);

  // palanca y turbo
  const pa = $('palanca'), bola = pa.firstElementChild, mueve = e => { const r = pa.getBoundingClientRect(), R = r.width / 2; let x = (e.clientX - r.left - R) / R, y = (e.clientY - r.top - R) / R; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } palanca.x = l < .12 ? 0 : x; palanca.z = l < .12 ? 0 : -y; bola.style.transform = `translate(${x * R * .62}px,${y * R * .62}px)`; lee(); };
  pa.addEventListener('pointerdown', e => { e.preventDefault(); sonidos.despierta(); palanca.id = e.pointerId; pa.setPointerCapture(e.pointerId); mueve(e); }); pa.addEventListener('pointermove', e => { if (palanca.id === e.pointerId) mueve(e); });
  const deja = e => { if (palanca.id !== e.pointerId) return; palanca.id = null; palanca.x = palanca.z = 0; bola.style.transform = ''; lee(); }; pa.addEventListener('pointerup', deja); pa.addEventListener('pointercancel', deja);
  const tb = $('turbo'), pt = v => e => { e.preventDefault(); turbo = v; tb.classList.toggle('on', v); lee(); }; tb.addEventListener('pointerdown', pt(true)); for (const t of ['pointerup', 'pointercancel', 'pointerleave']) tb.addEventListener(t, pt(false));
  const toca = () => museo.classList.toggle('tocable', tactil.matches); toca(); tactil.addEventListener('change', toca);

  addEventListener('keydown', e => {
    if (!mundo || e.ctrlKey || e.metaKey || e.altKey) return; sonidos.despierta();
    if (vista.open) { const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0; if (d) { e.preventDefault(); otraEnVista(d); } return; }
    if (cierre.open || menu.open || estado !== 'mundo') return;
    if (MUEVE[e.code]) { e.preventDefault(); teclas.add(e.code); lee(); return; }
    if (e.key === 'Shift') { turbo = true; lee(); return; }
    const enBoton = e.target.closest?.('button,a');
    if (e.key >= '1' && e.key <= '6') ve(e.key - 1); else if (e.code === 'KeyE' && !e.repeat || e.key === 'Enter' && !enBoton) { e.preventDefault(); if (apertura === null) accion(); }
    else if (e.code === 'KeyM') abreMenu(); else if (e.code === 'KeyN') alternaNoche(); else if (e.code === 'KeyP') alterna();
    else if (e.key === 'Escape') { if (cercaA) cierra(); else if (vivo) $('t-cerrar').click(); }
  });
  addEventListener('keyup', e => { if (teclas.delete(e.code)) lee(); if (e.key === 'Shift') { turbo = false; lee(); } });
  const suelto = () => { teclas.clear(); turbo = false; if (guia) lee(); }; addEventListener('blur', suelto); for (const d of [vista, cierre, menu]) d.addEventListener('toggle', suelto);
  addEventListener('popstate', () => {
    if (!mundo || estado !== 'mundo') return;
    const p = new URLSearchParams(location.search), k = numero(p.get('obra')); empujada = false;
    if (p.has('ver')) { if (!vista.open) abre(k, false); }
    else { if (cierre.open) cierre.close(); const estaba = vista.open || apertura !== null; oculta(); if (estaba) history.replaceState(null, '', url(obra, false)); else ve(k); }
  });
  document.addEventListener('visibilitychange', () => { pideVideos(); sucio = true; });
}

// ---------- marcadores sobre el 3D ----------
const marcas = []; let tV = null, globoX = 0, globoY = 0;
function creaMarcas() {
  for (let k = 0; k <= FINAL; k++) { const b = document.createElement('button'), i = document.createElement('i'), s = document.createElement('span'); b.className = 'marca3d no'; b.tabIndex = -1; b.setAttribute('aria-hidden', 'true'); i.textContent = k === FINAL ? '?' : k + 1; s.textContent = nombre(k); b.append(i, s); b.onclick = () => ve(k); $('marcas').append(b); const d = mundo.d, e = d.estaciones[k]; marcas.push({ b, p: k === FINAL ? [d.portico[0], 3.75, d.portico[1]] : [e.pantalla[0], 4.55, e.pantalla[1]], w: 0 }); }
}
function proyecta(x, y, z) { tV ||= new THREE.Vector3(); tV.set(x, y, z).project(mundo.camara); return tV.z < 1 && tV.z > -1 ? [(tV.x + 1) / 2 * mundo.w, (1 - tV.y) / 2 * mundo.h] : null; }
function pintaMarcas() {
  const sig = rumbo >= 0 ? rumbo : siguiente(), W = mundo.w, puestas = [], c = mundo.camara.position;
  const L = marcas.map((m, k) => ({ m, k, d: Math.hypot(m.p[0] - c.x, m.p[2] - c.z), q: proyecta(...m.p) })).sort((a, b) => (b.k === sig) - (a.k === sig) || a.d - b.d);
  for (const { m, k, d, q } of L) {
    const f = globo > 0 && q && Math.abs(q[0] - globoX) < 210 && Math.abs(q[1] - globoY) < 90 || guia.cam.foco > .4 || cerca > 0 || !q || k === aqui || q[0] < 20 || q[0] > W - 20 || q[1] < 60; const corto = d > 27 && k !== sig || W < 520 && k !== sig; m.b.classList.toggle('lejos', corto); m.b.classList.toggle('ya', vistas.has(k)); m.b.classList.toggle('sigue', k === sig);
    let no = f; if (!no) { const w = corto ? 36 : 58 + nombre(k).length * 8.2; if (puestas.some(p => Math.abs(p[0] - q[0]) < (p[2] + w) / 2 + 4 && Math.abs(p[1] - q[1]) < 40)) no = true; else puestas.push([q[0], q[1], w]); }
    m.b.classList.toggle('no', no); if (q) m.b.style.transform = `translate(${q[0].toFixed(1)}px,${q[1].toFixed(1)}px) translate(-50%,-100%)`;
  }
  if (globo > 0) { // en la estación el globo va sobre el piso, para no tapar la pantalla ni la pieza
    const abajo = aqui >= 0 && aqui < FINAL, g = agente3d.g.position, q = proyecta(g.x, g.y + (abajo ? -.42 : .52), g.z), w = Math.min(300, W * .64); dicho.classList.toggle('abajo', abajo);
    if (q) { const x = Math.max(12, Math.min(W - w - 12, q[0] - (abajo ? 30 : 0))), tope = museo.classList.contains('tocable') ? $('palanca').offsetTop : mundo.h - $('estacion').offsetHeight - 40, y = abajo ? Math.min(tope - 10 - dicho.offsetHeight, q[1] + 14) : Math.max(70 + dicho.offsetHeight, Math.min(mundo.h - 210, q[1])); globoX = x + w / 2; globoY = y - (abajo ? -30 : 30); dicho.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)${abajo ? '' : ' translateY(-100%)'}`; }
  }
}

// ---------- dibujo ----------
let ultimo = 0, dibujado = 0, escala = 1, lentos = 0, medidos = 0, tMapa = 0; let LIMITE = tactil.matches ? 1.5e6 : 3.2e6;
function mide() {
  if (!mundo) return; const w = lienzo.clientWidth || innerWidth, h = lienzo.clientHeight || innerHeight; mundo.tamano(w, h, Math.min(devicePixelRatio || 1, 2, Math.sqrt(LIMITE / Math.max(1, w * h))) * escala); portada?.tamano(w, h); sucio = true;
}
// Si el equipo va lento baja la resolución, luego los reflejos y al final las plantas pequeñas. Nunca vuelve a subir.
function vigila(ms) {
  if (ms <= 0 || ms > 1000 || document.hidden) return; medidos++; if (ms > 34) lentos++; if (medidos < 80 && lentos <= 28) return;
  if (lentos > 28) { if (escala > .8) { escala = .8; mide(); } else if (!mundo.sinReflejo) mundo.sinReflejo = true; else if (escala > .6) { escala = .6; mide(); } else mundo.menudas.forEach((o, i) => { if (i % 2) o.visible = false; }); } medidos = lentos = 0;
}
const mano = []; // punto al que va el agente
function avanza(dt) { // un paso del mundo; separado del dibujo para poder probarlo
  const quieto = pausado, t = quieto ? 0 : dt;
  if (Math.abs(noche - nocheA) > .001) { noche += Math.sign(nocheA - noche) * Math.min(Math.abs(nocheA - noche), dt / 1.6); mundo.poneNoche(noche); }
  if (Math.abs(cerca - cercaA) > 1e-3) cerca = calma ? cercaA : Math.max(0, Math.min(1, cerca + Math.sign(cercaA - cerca) * dt / .85)); else cerca = cercaA;
  guia.avanzar(dt, quieto); if (estado === 'mundo') { const k = donde(); if (k !== aqui && !vista.open) llega(rumbo >= 0 && k !== rumbo ? -1 : k); }
  mundo.avanzar(t); piezas.avanzar(dt, mundo.hora, guia.p.x, guia.p.z); guia.camara(dt, aqui < FINAL ? aqui : -1, cerca, calma);
  const s = Math.sin(guia.giro), c = Math.cos(guia.giro), e = aqui >= 0 && aqui < FINAL && guia.vel < 1 ? mundo.d.estaciones[aqui] : null; tV ||= new THREE.Vector3(); mano[0] ||= new THREE.Vector3(); mano[1] ||= new THREE.Vector3();
  if (e) { mano[0].set(e.muro[0] + e.n[0] * 3.1 + e.t[0] * 1.75, 1.05, e.muro[1] + e.n[1] * 3.1 + e.t[1] * 1.75); mano[1].copy(mundo.camara.position); } else { mano[0].set(guia.p.x + s * .9 - c * 1.15, 1.75, guia.p.z + c * .9 + s * 1.15); mano[1].set(guia.p.x + s * 7, 1.5, guia.p.z + c * 7); if (globo > 0) mano[1].copy(mundo.camara.position); }
  agente3d.avanzar(Math.min(dt, .04), mundo.hora, mano[0], mano[1]); gente?.forEach(p => { p.mx.update(t); });
  if (globo > 0 && (globo -= dt) <= 0) callate(); if (guia.vel > 1.2) { movio += dt; if (movio > 3.5) $('teclas').classList.add('ido'); } sonidos.zumba(guia.vel, estado !== 'carga' && !dialogo() && !document.hidden);
}
function cuadro(ms) {
  if (!mundo) return; requestAnimationFrame(cuadro);
  const real = ms - ultimo, dt = Math.min(.05, Math.max(0, real / 1000)); ultimo = ms; if (vista.open || document.hidden) return;
  if (estado === 'portada') {
    vigila(real); if (pausado && !portada.sale && !sucio) return; portada.avanzar(dt, pausado); if (!mundo) return;
    if (portada?.portal.visible) avanza(portada.sale ? dt : dt * .5); portada ? portada.dibujar() : mundo.dibujar(); sucio = false; return;
  }
  if (estado !== 'mundo') return; if (menu.open || cierre.open) { if (!sucio) return; }
  vigila(real); avanza(dt); if (apertura !== null && (cerca > .985 || performance.now() >= apertura)) { muestra(); return; }
  if (pausado && !sucio && guia.vel < .02 && !guia.ruta && !guia.cam.vuelo && Math.abs(cerca - cercaA) < 1e-3 && !guia.cam.libre && (guia.cam.quieta > 3 || aqui < 0 && guia.cam.quieta > .5)) return;
  mundo.dibujar(); pintaMarcas(); if (ms - tMapa > 66) { tMapa = ms; mapa.pinta(guia.p, guia.giro, aqui, vistas, guia.ruta && [...guia.ruta.P]); } dibujado = ms; sucio = false;
}

// ---------- visitantes ----------
let gente = null;
async function invita(clona, cargador, conSonda, nuevaSonda) { // personas junto a las estaciones: llegan después, sin frenar la entrada
  const chico = mundo.calidad !== 'alta', L = [['ana', 0, 1.7, 3.5, 'Idle'], ['kenji', 1, 1.5, 4.4, 'Talk'], ['sofia', 1, 2.75, 4.75, 'Idle'], ['nadia', 3, 1.6, 4.0, 'Talk'], ['tomas', 4, 1.7, 3.7, 'Idle'], ['luis', 5, 1.5, 4.0, 'Talk']].filter((_, i) => !chico || i < 3); gente = [];
  const g = document.createElement('canvas'); g.width = g.height = 64; const x = g.getContext('2d'), r = x.createRadialGradient(32, 32, 2, 32, 32, 32); r.addColorStop(0, 'rgba(12,14,20,.62)'); r.addColorStop(1, 'rgba(12,14,20,0)'); x.fillStyle = r; x.fillRect(0, 0, 64, 64); const som = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(g), transparent: true, depthWrite: false }), disco = new THREE.PlaneGeometry(.95, .95).rotateX(-Math.PI / 2);
  for (const [n, k, t, s, clip] of L) {
    try {
      const m = await cargador.loadAsync(new URL(`../mundo/personas/q_${n}.glb`, import.meta.url).href), o = m.scene, e = mundo.d.estaciones[k], so = nuevaSonda(), px = e.muro[0] + e.n[0] * s + e.t[0] * (t + 3.0), pz = e.muro[1] + e.n[1] * s + e.t[1] * (t + 3.0), ya = new Map();
      o.traverse(q => { if (!q.isMesh) return; q.frustumCulled = false; const v = q.material; if (/Epaul/.test(v.name)) q.visible = false; if (!ya.has(v)) ya.set(v, conSonda(v, so)); });
      mundo.sondea(px, pz, so); o.position.set(px, 0, pz); const a = n === 'kenji' ? [e.muro[0] + e.n[0] * 4.75 + e.t[0] * 5.75, e.muro[1] + e.n[1] * 4.75 + e.t[1] * 5.75] : n === 'sofia' ? [e.muro[0] + e.n[0] * 4.4 + e.t[0] * 4.5, e.muro[1] + e.n[1] * 4.4 + e.t[1] * 4.5] : [e.podio[0], e.podio[1]]; o.rotation.y = Math.atan2(a[0] - px, a[1] - pz);
      const mx = new THREE.AnimationMixer(o), c = m.animations.find(q => q.name.startsWith(clip)); if (c) { const ac = mx.clipAction(c); ac.time = (k * 1.7) % c.duration; ac.play(); } mx.update(.01); const d = new THREE.Mesh(disco, som); d.position.set(px, .012, pz); mundo.escena.add(o, d); mundo.solo.push(d); guia.cir.push([px, pz, .38]); gente.push({ mx, o }); sucio = true;
    } catch (e) { console.warn('persona', n, e); }
  }
}

// ---------- entrada ----------
let listo = false;
function entra(k = -1) {
  if (estado !== 'portada' || !listo) return; sonidos.despierta(); $('bienvenida').classList.add('va'); $('bienvenida').inert = true; const s = mundo.d.inicio; guia.coloca(...(k >= 0 ? sitio(k) : [s[0], s[1], Math.PI])); guia.c.raiz.visible = true; agente3d.coloca(new THREE.Vector3(s[0] + 1.2, 1.7, s[1] - 1));
  const fin = () => { portada.liberar(); portada = null; estado = 'mundo'; museo.classList.remove('portada'); museo.classList.add('recorrido', 'llega'); lienzo.focus({ preventScroll: true }); rotula(); sucio = true; };
  const aterriza = () => { museo.classList.remove('llega'); if (aqui < 0) dice(SALUDO, 8); pideVideos(); };
  if (calma) { salto(() => { fin(); aterriza(); }); return; }
  sonidos.impulso(); guia.vuela(4.6, aterriza); portada.entra(fin, 2.0);
}
function directo(k) { // enlaces ?obra=3: sin portada
  guia.c.raiz.visible = true; guia.coloca(...sitio(k)); const [x, z] = sitio(k); agente3d.coloca(new THREE.Vector3(x + .8, 1.6, z + .8)); estado = 'mundo'; museo.classList.add('recorrido'); obra = k; llega(k); rotula(); pideVideos();
}

// ---------- arranque ----------
const barra = x => { const v = Math.round(x * 100); $('carga').value = v; $('carga-txt').textContent = `Abriendo el showroom · ${v} %`; };
// Si la tarjeta gráfica se cae, la página se vuelve a abrir sola en versión ligera. Tras varias caídas seguidas Chrome deja de dar 3D, así que no se insiste más.
const CAIDAS = 'showroom-caidas', caidas = n => { try { if (n === undefined) return +sessionStorage.getItem(CAIDAS) || 0; sessionStorage.setItem(CAIDAS, n); } catch { return n === undefined ? 0 : undefined; } };
/** Pide el 3D varias veces y con menos exigencias cada vez, porque la negativa puede ser pasajera. */
async function pideGrafica(ligera) {
  let motivo = ''; lienzo.addEventListener('webglcontextcreationerror', e => { motivo = e.statusMessage || motivo; });
  for (const [ms, op] of [[0, { powerPreference: ligera ? 'default' : 'high-performance' }], [0, {}], [600, { powerPreference: 'low-power' }], [1600, { antialias: false }]]) { if (ms) await new Promise(ok => setTimeout(ok, ms)); const gl = lienzo.getContext('webgl2', { alpha: true, antialias: true, ...op }); if (gl && !gl.isContextLost()) return { gl }; }
  return { motivo };
}
function porPrograma(gl) { const x = gl.getExtension('WEBGL_debug_renderer_info'); return x && /swiftshader|llvmpipe|software|basic render/i.test(gl.getParameter(x.UNMASKED_RENDERER_WEBGL)); }   // sin tarjeta: el procesador hace todo
function sin3D(motivo, ayuda) {
  agente?.corre(false); agente = null; medios?.pide(obra, []); medios = null; mundo = null; museo.remove(); for (const d of [vista, cierre, menu]) d.remove(); $('velo').remove(); document.querySelector('.deposito')?.remove(); lista(motivo, ayuda);
}
async function inicia() {
  if (par.has('plano')) return sin3D('');
  const { gl, motivo } = await pideGrafica(caidas() > 0);
  if (!gl) return sin3D('Este navegador tiene el 3D apagado o bloqueado.', { detalle: motivo });
  const ligera = par.get('calidad') === 'ligera' || caidas() > 0 || par.get('calidad') !== 'alta' && porPrograma(gl); if (ligera) LIMITE = 1e6;
  const cae = () => { const n = caidas() + 1; caidas(n); if (n <= 2) location.reload(); else sin3D('La tarjeta gráfica de este equipo detuvo el showroom en 3D.', { detalle: `${n} caídas seguidas` }); };
  lienzo.addEventListener('webglcontextlost', e => { e.preventDefault(); if (mundo) cae(); });
  let M;
  try { M = await Promise.all([import('three'), import('../mundo/mundo.js'), import('../mundo/guia.js'), import('../mundo/portada.js'), import('../mundo/piezas.js'), import('../mundo/agente3d.js'), import('three/addons/utils/SkeletonUtils.js')]); THREE = M[0]; }
  catch (e) { console.error(e); return sin3D('No se pudo cargar el showroom en 3D.', { detalle: String(e?.message || e), red: true }); }
  const [, { Mundo, conSonda, nuevaSonda, cargador }, { Guia, cargaGuia }, { Portada }, { Piezas }, { Agente3D }, { clone }] = M, conPortada = !par.has('obra') && !par.has('ver'); let pM = 0, pG = 0;
  const avance = () => barra(.05 + .75 * pM + .2 * pG); avance();
  try {
    renderer = new THREE.WebGLRenderer({ canvas: lienzo, context: gl, antialias: true }); renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.06; renderer.autoClear = false; renderer.info.autoReset = true;
    const chico = tactil.matches || navigator.deviceMemory < 4; const w = new Mundo(renderer, { calidad: ligera || chico || par.get('calidad') === 'media' ? 'media' : 'alta' });
    const [, g] = await Promise.all([w.cargar(p => { pM = p; avance(); }), cargaGuia().then(x => { pG = 1; avance(); return x; }), document.fonts.load('500 40px Outfit', 'Show').catch(() => { }), document.fonts.load('600 40px Outfit', '01').catch(() => { })]);
    mundo = w; medios = new Medios(cuelga); obra = numero(par.get('obra')); await medios.posters(() => { }, obra); cuelga(obra); mundo.rotula(OBRAS.map(o => o.corto));
    guia = new Guia(mundo, g, clone); agente3d = new Agente3D(mundo); piezas = new Piezas(mundo); mapa = new Minimapa($('mapa').firstElementChild, mundo); creaMarcas();
    if (conPortada) { portada = new Portada(mundo, g, clone); const s = mundo.d.inicio; guia.coloca(s[0], s[1], Math.PI); guia.vuela(1e7); estado = 'portada'; museo.classList.add('portada'); }
    controles(); botonPausa(); mide(); if (!conPortada) directo(obra); else rotula();
    renderer.compile(mundo.escena, mundo.camara); avanza(1 / 60); if (portada) { portada.avanzar(1 / 60, pausado); portada.dibujar(); } else { for (let i = 0; i < 90; i++) guia.camara(1 / 30, aqui, 0, calma); mundo.dibujar(); }
    listo = true; const en = $('entrar'); en.removeAttribute('aria-disabled'); en.innerHTML = 'Entrar al showroom <span aria-hidden="true">→</span>'; pideVideos();
  } catch (e) { console.error(e); return gl.isContextLost() ? cae() : sin3D('No se pudo abrir el showroom en 3D.', { detalle: String(e?.message || e), red: true }); }
  barra(1);
  new ResizeObserver(mide).observe(lienzo);
  requestAnimationFrame(ms => { ultimo = ms; requestAnimationFrame(cuadro); $('velo').classList.add('fuera'); });
  if (par.has('ver') && !conPortada) abre(obra, false); if (par.has('noche')) alternaNoche();
  const calmo = window.requestIdleCallback || (f => setTimeout(f, 1500)); calmo(async () => { if (ligera) return; await invita(clone, cargador, conSonda, nuevaSonda); if (!navigator.connection?.saveData) mundo?.cargarNoche().catch(() => { }); }, { timeout: 4000 });
  window.__museo = {
    estado: () => ({ estado, aqui: aqui + 1, obra: obra + 1, rumbo, vistas: [...vistas].map(k => k + 1), pos: guia.p.toArray().map(x => +x.toFixed(2)), giro: +guia.giro.toFixed(2), vel: +guia.vel?.toFixed(2), foco: +guia.cam.foco.toFixed(2), cerca, vista: vista.open, menu: menu.open, cierre: cierre.open, vivo, enFicha, pausado, noche, escala, ligera, caidas: caidas(), reflejo: !mundo.sinReflejo, gente: gente?.length, dibujos: renderer.info.render, videos: medios.obras.map(o => o.el ? (o.el.paused ? 'pausa' : 'marcha') + (o.listo ? '' : '?') : o.roto ? 'sin' : '-') }),
    corre: (s, paso = 1 / 30) => { for (let t = 0; t < s && estado === 'mundo'; t += paso) avanza(paso); sucio = true; }, mundo: () => mundo, guia: () => guia, portada: () => portada, avanza, ve, entra,
  };
}
inicia();
