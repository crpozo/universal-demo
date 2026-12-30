// Showroom de «La empresa que aprende»: carga, portada, recorrido, fichas y cierre. El 3D está en ../mundo/.
import { OBRAS, APARTADOS, NOTA, SALUDO, DICE, dos, etapa } from './relato.js';
import { Medios } from './medios.js';
import { lista } from './lista.js';
import { musica, alternaMusica } from './musica.js';
import { Agente } from './agente.js';
import { Minimapa } from './minimapa.js';
import { Cinta, leeCinta } from './cinta.js';
import * as sonidos from './sonidos.js';

const $ = id => document.getElementById(id);
const par = new URLSearchParams(location.search);
const calma = matchMedia('(prefers-reduced-motion:reduce)').matches;
const compacto = matchMedia('(max-width:999px), (max-height:640px), (max-aspect-ratio:1/1)');
const tactil = matchMedia('(pointer:coarse)');
const numero = s => { const n = +s; return Number.isInteger(n) && n >= 1 && n <= 6 ? n - 1 : 0; };
let lienzo = $('lienzo'); const  vista = $('vista'), cierre = $('cierre'), menu = $('menu'), museo = $('museo');
const FINAL = 6;                                                       // el aro «¿Y tu empresa?»

let THREE, renderer, mundo, guia, agente3d, piezas, portada, medios, mapa;
let cinta = null;                                                      // el recorrido grabado, para equipos sin 3D: ocupa el lugar de mundo y guia
let estado = 'carga', pausado = calma, sucio = true, noche = 0, nocheA = 0;
let aqui = -1, obra = 0, vistas = new Set(), rumbo = -1;               // aqui: estación en la que está. obra: la última. rumbo: a dónde va sola
let apertura = null, cerca = 0, cercaA = 0, empujada = false;
let vivo = false, enFicha = false, agente = null;                      // la pantalla del agente: en la estación (vivo) y en la ficha (enFicha)
const texturas = Array.from({ length: 6 }, () => ({ poster: null, video: null, puesta: null }));
const dialogo = () => vista.open || cierre.open || menu.open;

// ---------- pantallas ----------
function cuelga(k) {
  if (!mundo || cinta) return;
  const o = medios.obras[k], t = texturas[k]; let T = null;
  if (o.listo && o.el && o.el.readyState >= 2) T = t.video ||= new THREE.VideoTexture(o.el);
  else if (o.imagen) { if (!t.poster) { t.poster = new THREE.Texture(o.imagen); t.poster.needsUpdate = true; } T = t.poster; }
  if (T && T !== t.puesta) { t.puesta = T; mundo.pantalla(k, T); }
  sucio = true;
}
function pideVideos() {
  if (!medios) return;
  const si = estado === 'mundo' && aqui >= 0 && aqui < FINAL && !pausado && !document.hidden && !cierre.open && !menu.open && !(vista.open && enFicha);
  medios.pide(obra, si ? [obra] : [], vista.open || cinta || estado === 'carga' ? [] : [0, 1, 2, 3, 4, 5]);
  if (cinta && aqui >= 0 && aqui < FINAL && !vista.open) cinta.cuelga(medios.video(aqui));
  mueveAgente();
}

// ---------- estaciones ----------
const sitio = k => { if (cinta) return [k]; const d = mundo.d; if (k === FINAL) { const [x, z] = d.portico, a = Math.atan2(-x, 27 - z); return [x + Math.sin(a) * 2.7, z + Math.cos(a) * 2.7, a + Math.PI]; } const e = d.estaciones[k]; return [...e.mira, Math.atan2(-e.n[0], -e.n[1])]; };
const siguiente = () => { for (let i = 0; i < 6; i++) { const k = (vistas.size ? obra + 1 + i : i) % 6; if (!vistas.has(k)) return k; } return FINAL; };
const nombre = k => k === FINAL ? '¿Y tu empresa?' : OBRAS[k].corto;
function donde() {
  if (cinta) return cinta.k;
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
  const b = $('explorar'); b.firstChild.nodeValue = en ? (k === FINAL ? 'Empezar ' : 'Explorar ') : rumbo >= 0 ? (cinta ? 'Saltar ' : 'Detenerse ') : 'Llévame '; b.setAttribute('aria-label', en ? (k === FINAL ? 'Empezar con tu empresa' : `Explorar la estación ${k + 1}: ${OBRAS[k].corto}`) : rumbo >= 0 ? (cinta ? 'Saltar el viaje' : 'Detenerse') : `Llévame a ${nombre(meta)}`);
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
  if (cinta) { if (k === aqui && rumbo < 0) return; aqui = -1; rumbo = k; rotula(); pideVideos(); if (!calma) sonidos.impulso(); cinta.ve(k, 0, 0, () => { rumbo = -1; llega(k); rotula(); }); return; }
  if (calma) { salto(() => { guia.coloca(x, z, g); rumbo = -1; llega(donde()); }); return; }
  rumbo = k; guia.ve(x, z, k === FINAL ? g : undefined, () => { rumbo = -1; llega(donde()); rotula(); }); rotula();
}
function salto(f) { lienzo.style.transition = 'none'; lienzo.style.opacity = .1; f(); sucio = true; requestAnimationFrame(() => requestAnimationFrame(() => { lienzo.style.transition = 'opacity .3s'; lienzo.style.opacity = 1; })); }
const paso = d => { const b = aqui >= 0 ? aqui : rumbo >= 0 ? rumbo : d > 0 ? siguiente() - 1 : obra + 1; ve(Math.max(0, Math.min(FINAL, b + d))); };
function accion() {
  if (aqui === FINAL) termina(); else if (aqui >= 0) abre(aqui); else if (rumbo >= 0) { guia.suelta(); if (cinta) return; rumbo = -1; rotula(); } else ve(siguiente());
}

// ---------- el agente que acompaña ----------
let globo = 0; const dicho = $('dice');
let callar = 0;
function dice(t, s = 7.5) { dicho.textContent = t; dicho.classList.add('on'); globo = s; if (cinta) { clearTimeout(callar); callar = setTimeout(callate, s * 1000); cinta.globo(); } }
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
  callate(); apertura = performance.now() + (calma ? 0 : 1300); cercaA = cinta ? 0 : 1; sucio = true;
  if (historia) { history.pushState({ vista: true }, '', url(k, true)); empujada = true; } else history.replaceState(history.state, '', url(k, true));
  if (cinta) muestra();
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
function alterna() { pausado = !pausado; botonPausa(); pideVideos(); cinta?.pausa(pausado); sucio = true; }
async function alternaNoche() {
  const b = $('b-noche'), si = nocheA < .5; b.setAttribute('aria-pressed', si);
  if (si) { b.setAttribute('aria-busy', 'true'); try { await mundo.cargarNoche(); } catch (e) { console.error(e); b.setAttribute('aria-pressed', false); return; } finally { b.removeAttribute('aria-busy'); } }
  nocheA = b.getAttribute('aria-pressed') === 'true' ? 1 : 0; if (calma) { noche = nocheA; mundo.poneNoche(noche); } $('voz').textContent = nocheA ? 'Showroom de noche' : 'Showroom de día'; sucio = true;
}

// ---------- controles ----------
const teclas = new Set(), MUEVE = { KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1], KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0] }, palanca = { x: 0, z: 0, id: null }; let turbo = false, movio = 0;
function lee() { // junta teclado, palanca y turbo
  if (cinta) return;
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

  if (!cinta) mirada();
  teclado();
}
function mirada() { // ratón, dedo, palanca y turbo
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
}
function teclado() {

  addEventListener('keydown', e => {
    if (!mundo || e.ctrlKey || e.metaKey || e.altKey) return; sonidos.despierta();
    if (vista.open) { const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0; if (d) { e.preventDefault(); otraEnVista(d); } return; }
    if (cierre.open || menu.open || estado !== 'mundo') return;
    if (cinta && MUEVE[e.code]) { e.preventDefault(); if (!e.repeat) paso(MUEVE[e.code][0] + MUEVE[e.code][1]); return; }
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
let ultimo = 0, dibujado = 0, lentos = 0, medidos = 0, tMapa = 0;
// Calidad (las plantas pequeñas se ralean parejo, sin dejar zonas vacías): empieza baja y sube sola mientras el equipo mantenga el ritmo. px: píxeles que se dibujan; plantas: parte de las pequeñas.
const NIVELES = [{ px: .5e6, reflejo: false, plantas: 0 }, { px: .95e6, reflejo: false, plantas: .5 }, { px: 1.7e6, reflejo: true, plantas: 1 }, { px: 3.2e6, reflejo: true, plantas: 1 }]; let nivel = 1, tope = 3, fijo = false, buenos = 0, suma = 0, ahogos = 0, alSubir = null;
function mide() {
  if (!mundo) return; const w = lienzo.clientWidth || innerWidth, h = lienzo.clientHeight || innerHeight; mundo.tamano(w, h, Math.min(devicePixelRatio || 1, 2, Math.sqrt(Math.min(NIVELES[nivel].px, tactil.matches ? 1.5e6 : 9e9) / Math.max(1, w * h)))); portada?.tamano(w, h); sucio = true;
}
function ponNivel(n) { nivel = n; const q = NIVELES[n]; mundo.sinReflejo = !q.reflejo; for (const o of mundo.menudas) { const e = o.userData.especie, mata = e === 'arbusto' || e === 'boj', f = q.plantas === 1 ? 1 : mata ? (q.plantas ? 1 : .6) : e === 'pasto' ? 0 : q.plantas ? .6 : .3; o.count = Math.round(o.instanceMatrix.count * f); o.visible = o.count > 0; } medidos = lentos = buenos = suma = 0; mide(); if (n >= 2) alSubir?.(); }
// Mira cuánto tarda cada cuadro. Si baja de nivel no vuelve a intentar el de arriba. Si ni el más bajo alcanza, pasa a la versión cartoon.
function vigila(ms) {
  if (mundo.regula) return mundo.regula(ms);   // el cartoon se ajusta solo
  if (fijo || ms <= 0 || ms > 1500 || document.hidden) return; medidos++; suma += ms; if (ms > 40) lentos++; if (ms < 20) buenos++;
  if (lentos > 22) { if (nivel > 0) { tope = nivel - 1; ponNivel(tope); } else { if (suma / medidos > 85 && ++ahogos > 1 && !par.has('calidad')) return aCartoon(); medidos = lentos = buenos = suma = 0; } }
  else if (medidos >= 70) { if (buenos > 58 && nivel < Math.min(tope, estado === 'portada' ? 2 : 3)) ponNivel(nivel + 1); else medidos = lentos = buenos = suma = 0; }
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
  const { GENTE, lugar } = await import('../mundo/gente.js'), chico = mundo.calidad !== 'alta', L = GENTE.filter((_, i) => !chico || i < 3); gente = [];
  const g = document.createElement('canvas'); g.width = g.height = 64; const x = g.getContext('2d'), r = x.createRadialGradient(32, 32, 2, 32, 32, 32); r.addColorStop(0, 'rgba(12,14,20,.62)'); r.addColorStop(1, 'rgba(12,14,20,0)'); x.fillStyle = r; x.fillRect(0, 0, 64, 64); const som = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(g), transparent: true, depthWrite: false }), disco = new THREE.PlaneGeometry(.95, .95).rotateX(-Math.PI / 2);
  for (const quien of L) {
    const [n, k, , , clip] = quien;
    try {
      const m = await cargador.loadAsync(new URL(`../mundo/personas/q_${n}.glb`, import.meta.url).href), o = m.scene, so = nuevaSonda(), [px, pz, giro] = lugar(quien, mundo.d), ya = new Map();
      o.traverse(q => { if (!q.isMesh) return; q.frustumCulled = false; const v = q.material; if (/Epaul/.test(v.name)) q.visible = false; if (!ya.has(v)) ya.set(v, conSonda(v, so)); });
      mundo.sondea(px, pz, so); o.position.set(px, 0, pz); o.rotation.y = giro;
      const mx = new THREE.AnimationMixer(o), c = m.animations.find(q => q.name.startsWith(clip)); if (c) { const ac = mx.clipAction(c); ac.time = (k * 1.7) % c.duration; ac.play(); } mx.update(.01); const d = new THREE.Mesh(disco, som); d.position.set(px, .012, pz); mundo.escena.add(o, d); mundo.solo.push(d); guia.cir.push([px, pz, .38]); gente.push({ mx, o }); sucio = true;
    } catch (e) { console.warn('persona', n, e); }
  }
}

// ---------- entrada ----------
let listo = false;
function entra(k = -1) {
  if (estado !== 'portada' || !listo) return; sonidos.despierta(); $('bienvenida').classList.add('va'); $('bienvenida').inert = true;
  if (cinta) { estado = 'mundo'; museo.classList.remove('portada'); museo.classList.add('recorrido'); lienzo.focus({ preventScroll: true }); ve(Math.max(0, k)); return; }
  const s = mundo.d.inicio; guia.coloca(...(k >= 0 ? sitio(k) : [s[0], s[1], Math.PI])); guia.c.raiz.visible = true; agente3d.coloca(new THREE.Vector3(s[0] + 1.2, 1.7, s[1] - 1));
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
// Qué versión se abre: el 3D completo si hay tarjeta gráfica que aguante; si no la hay, se cae o va muy lenta, el cartoon, que no la necesita.
// El recorrido grabado queda para quien lo pida (?cinta) o por si el cartoon fallara.
const memoria = (c, n) => { try { if (n === undefined) return +sessionStorage.getItem(c) || 0; sessionStorage.setItem(c, n); } catch { return 0; } }, caidas = n => memoria('showroom-caidas', n);
const aCartoon = () => { memoria('showroom-cartoon', 1); location.reload(); };
/** Pide el 3D varias veces, porque la negativa puede ser pasajera. */
async function pideGrafica() {
  for (const [ms, op] of [[0, {}], [250, { powerPreference: 'low-power' }], [500, { antialias: false }]]) { if (ms) await new Promise(ok => setTimeout(ok, ms)); const gl = lienzo.getContext('webgl2', { alpha: true, antialias: true, ...op }); if (gl && !gl.isContextLost()) return gl; }
  return null;
}
function porPrograma(gl) { const x = gl.getExtension('WEBGL_debug_renderer_info'); return x && /swiftshader|llvmpipe|software|basic render/i.test(gl.getParameter(x.UNMASKED_RENDERER_WEBGL)); }   // sin tarjeta: el procesador hace todo y va a tirones
function sin3D(motivo) {
  agente?.corre(false); agente = null; medios?.pide(obra, []); medios = null; mundo = null; museo.remove(); for (const d of [vista, cierre, menu]) d.remove(); $('velo').remove(); document.querySelector('.deposito')?.remove(); lista(motivo);
}
/** El mismo showroom sin 3D: funciona en cualquier navegador que reproduzca video. */
function iniciaCinta(probar3D) {
  const datos = leeCinta(); if (!datos) return sin3D('Aquí están las seis estaciones con sus videos.');
  cinta = guia = mundo = new Cinta(lienzo, datos, calma); lienzo = $('lienzo'); agente3d = { nivel() { }, coloca() { } }; medios = new Medios(cuelga); obra = numero(par.get('obra')); museo.classList.add('encinta');
  cinta.globo = () => { if (!dicho.classList.contains('on')) return; const f = aqui === FINAL, [x, y] = cinta.punto(...(f ? [.62, .30] : [.585, .70])), w = dicho.offsetWidth, W = innerWidth; dicho.classList.toggle('abajo', !f); dicho.style.transform = `translate(${Math.max(12, Math.min(W - w - 12, x)).toFixed(1)}px,${Math.min(y, innerHeight - $('estacion').offsetHeight - dicho.offsetHeight - 40).toFixed(1)}px)`; };
  controles(); botonPausa(); lienzo.addEventListener('click', e => { if (e.target.closest('.c-pantalla') && aqui >= 0 && aqui < FINAL) abre(aqui); }); if (probar3D) { const a = document.createElement('a'); a.className = 'claro'; a.href = '?calidad=ligera'; a.textContent = 'Probar en 3D'; $('m-final').after(a); }
  listo = true; const en = $('entrar'); en.removeAttribute('aria-disabled'); en.innerHTML = 'Entrar al showroom <span aria-hidden="true">→</span>';
  if (par.has('obra') || par.has('ver')) { estado = 'mundo'; museo.classList.add('recorrido'); const ver = par.has('ver'); cinta.coloca(obra); llega(obra); rotula(); if (ver) abre(obra, false); } else { estado = 'portada'; museo.classList.add('portada'); cinta.portada(pausado); }
  barra(1); $('velo').classList.add('fuera'); document.addEventListener('visibilitychange', () => { if (!document.hidden) cinta.pausa(pausado); });
  window.__museo = { estado: () => ({ cinta: true, estado, aqui: aqui + 1, obra: obra + 1, rumbo, vistas: [...vistas].map(k => k + 1), vista: vista.open, menu: menu.open, cierre: cierre.open, vivo, enFicha, pausado, videos: medios.obras.map(o => o.el ? (o.el.paused ? 'pausa' : 'marcha') : o.roto ? 'sin' : '-') }) };
}
async function inicia() {
  if (par.has('plano')) return sin3D('');
  if (par.has('cinta') || memoria('showroom-cinta')) return iniciaCinta(false);
  let gl = null, cartoon = par.has('cartoon') || caidas() > (par.has('calidad') ? 1 : 0) || memoria('showroom-cartoon') && !par.has('calidad'); const pedido = cartoon;
  if (!cartoon) { gl = await pideGrafica(); if (!gl || !par.has('calidad') && porPrograma(gl)) cartoon = true; }
  if (cartoon && gl) { const c = lienzo.cloneNode(); lienzo.replaceWith(c); lienzo = c; }   // un lienzo que ya dio WebGL no sirve para dibujar en 2D
  const ligera = par.get('calidad') === 'ligera'; if (ligera) tope = 1; if (par.get('calidad') === 'alta') { nivel = 3; fijo = true; }
  const cae = () => { caidas(caidas() + 1); location.reload(); }, sigueSin = e => { console.error(e); if (cartoon) { memoria('showroom-cinta', 1); location.reload(); } else if (gl.isContextLost()) cae(); else aCartoon(); };
  if (!cartoon) lienzo.addEventListener('webglcontextlost', e => { e.preventDefault(); if (mundo) cae(); });
  let M;
  try { M = await Promise.all(cartoon ? [import('three'), import('../mundo/dibujo.js'), import('../mundo/guia.js'), null, null, import('../mundo/agente3d.js')] : [import('three'), import('../mundo/mundo.js'), import('../mundo/guia.js'), import('../mundo/portada.js'), import('../mundo/piezas.js'), import('../mundo/agente3d.js'), import('three/addons/utils/SkeletonUtils.js')]); THREE = M[0]; }
  catch (e) { return sigueSin(e); }
  const [, { Mundo, conSonda, nuevaSonda, cargador, Dibujo, CuerpoDibujo, PortadaDibujo }, { Guia, Cuerpo, cargaGuia }, tP, tZ, { Agente3D }, tC] = M, clone = tC?.clone, conPortada = !par.has('obra') && !par.has('ver'); let pM = 0, pG = 0;
  const avance = () => barra(.05 + .75 * pM + .2 * pG); avance();
  try {
    if (!cartoon) { renderer = new THREE.WebGLRenderer({ canvas: lienzo, context: gl, antialias: true }); renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.06; renderer.autoClear = false; renderer.info.autoReset = true; }
    const chico = tactil.matches || navigator.deviceMemory < 4; const w = cartoon ? new Dibujo(lienzo) : new Mundo(renderer, { calidad: ligera || chico || par.get('calidad') === 'media' ? 'media' : 'alta' });
    const [, g] = await Promise.all([w.cargar(p => { pM = p; avance(); }), (cartoon ? Promise.resolve() : cargaGuia()).then(x => { pG = 1; avance(); return x; }), document.fonts.load('500 40px Outfit', 'Show').catch(() => { }), document.fonts.load('600 40px Outfit', '01').catch(() => { })]);
    mundo = w; medios = new Medios(cuelga); obra = numero(par.get('obra')); await medios.posters(() => { }, obra); cuelga(obra); mundo.rotula(OBRAS.map(o => o.corto));
    guia = new Guia(mundo, cartoon ? new CuerpoDibujo(mundo) : new Cuerpo(g, clone)); agente3d = new Agente3D(mundo); piezas = cartoon ? { avanzar() { } } : new tZ.Piezas(mundo);
    if (cartoon) { mundo.cuerpo = guia.c; mundo.guia3d = guia; mundo.agente = agente3d; for (const v of mundo.visitas) guia.cir.push([v.x, v.z, .38]); museo.classList.add('cartoon'); const a = (h, t) => { const e = document.createElement('a'); e.className = 'claro'; e.href = h; e.textContent = t; $('m-final').after(e); }; a('?cinta', 'Ver en video'); if (gl || pedido) a('?calidad=ligera', 'Probar en 3D completo'); }
    mapa = new Minimapa($('mapa').firstElementChild, mundo); creaMarcas();
    if (conPortada) { portada = cartoon ? new PortadaDibujo(mundo) : new tP.Portada(mundo, g, clone); const s = mundo.d.inicio; guia.coloca(s[0], s[1], Math.PI); guia.vuela(1e7); estado = 'portada'; museo.classList.add('portada'); }
    controles(); botonPausa(); cartoon ? mide() : ponNivel(nivel); if (!conPortada) directo(obra); else rotula();
    renderer?.compile(mundo.escena, mundo.camara); avanza(1 / 60); if (portada) { portada.avanzar(1 / 60, pausado); portada.dibujar(); } else { for (let i = 0; i < 90; i++) guia.camara(1 / 30, aqui, 0, calma); mundo.dibujar(); }
    listo = true; const en = $('entrar'); en.removeAttribute('aria-disabled'); en.innerHTML = 'Entrar al showroom <span aria-hidden="true">→</span>'; pideVideos();
  } catch (e) { return sigueSin(e); }
  barra(1);
  new ResizeObserver(mide).observe(lienzo);
  requestAnimationFrame(ms => { ultimo = ms; requestAnimationFrame(cuadro); $('velo').classList.add('fuera'); });
  if (par.has('ver') && !conPortada) abre(obra, false); if (par.has('noche')) alternaNoche();
  const calmo = window.requestIdleCallback || (f => setTimeout(f, 1500)); alSubir = () => { alSubir = null; if (!ligera && !cartoon) calmo(() => invita(clone, cargador, conSonda, nuevaSonda), { timeout: 3000 }); }; if (nivel >= 2 || tactil.matches) alSubir();
  calmo(async () => { if (!navigator.connection?.saveData) mundo?.cargarNoche().catch(() => { }); }, { timeout: 4000 });
  window.__museo = {
    estado: () => ({ estado, aqui: aqui + 1, obra: obra + 1, rumbo, vistas: [...vistas].map(k => k + 1), pos: guia.p.toArray().map(x => +x.toFixed(2)), giro: +guia.giro.toFixed(2), vel: +guia.vel?.toFixed(2), foco: +guia.cam.foco.toFixed(2), cerca, vista: vista.open, menu: menu.open, cierre: cierre.open, vivo, enFicha, pausado, noche, cartoon, nivel, tope, ligera, caidas: caidas(), escala: mundo.escala, reflejo: !mundo.sinReflejo, gente: gente?.length, dibujos: renderer?.info.render, videos: medios.obras.map(o => o.el ? (o.el.paused ? 'pausa' : 'marcha') + (o.listo ? '' : '?') : o.roto ? 'sin' : '-') }),
    corre: (s, paso = 1 / 30) => { for (let t = 0; t < s && estado === 'mundo'; t += paso) avanza(paso); sucio = true; }, mundo: () => mundo, guia: () => guia, portada: () => portada, avanza, ve, entra, vigila,
  };
}
inicia();
