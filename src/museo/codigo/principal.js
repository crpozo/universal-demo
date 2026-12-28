// Arranque del museo, modos de vista y controles.
//   museo/                 la sala, con paseo automático
//   museo/?obra=3          una obra sola a pantalla completa
//   museo/?obra=3&limpia   lo mismo sin ningún control encima, para incrustar o grabar
//   museo/?exportar        panel para guardar video o cuadros
//   &q=0|1|2               fija la calidad; sin esto baja sola si el equipo va lento
import { DUR, N_OBRAS, vuelta, limita, suave } from './nucleo/base.js';
import { Motor } from './motor.js';
import { Sala } from './sala/sala.js';
import { general, frente, paseo, funde } from './sala/recorrido.js';

const $ = id => document.getElementById(id), par = new URLSearchParams(location.search), cuerpo = document.body, lienzo = $('lienzo');
const NIVEL = [{ px: 1280 * 720, alto: 540 }, { px: 1920 * 1080, alto: 720 }, { px: 2560 * 1440, alto: 900 }];
const exportando = par.has('exportar'), movil = matchMedia('(pointer:coarse)').matches;
const numero = s => { const n = parseInt(s, 10); return n >= 1 && n <= N_OBRAS ? n - 1 : -1; };

let motor, sala, q = par.has('q') ? limita(+par.get('q') | 0, 0, 2) : movil ? 0 : 1;
let T = 6, calma = matchMedia('(prefers-reduced-motion:reduce)').matches, corre = !calma, modo = 'general', foco = 0, salto = 0; // salto: obras que se adelanta el paseo
let mezclaD = null, mezclaT = 0, mezclaL = 1, poseA = general(T), vpA = null, desde = 6;
let giro = 0, giroV = 0, alza = 0, tirando = null, ultimoToque = -9, turno = 0, quieto = 0;

const avisa = t => { $('aviso').querySelector('p').textContent = t; $('aviso').hidden = false; $('velo').classList.add('fuera'); };
const carga = x => { $('velo').querySelector('b').style.transform = `scaleX(${x})`; };

function mide() {
  if (!motor || exportando) return;
  const c = lienzo.getBoundingClientRect(), d = Math.min(2, devicePixelRatio || 1), w = c.width * d, h = c.height * d, k = Math.min(1, Math.sqrt(NIVEL[q].px / Math.max(1, w * h)));
  motor.altoObra = NIVEL[q].alto; motor.tamano(Math.max(2, Math.round(w * k)), Math.max(2, Math.round(h * k))); vpA = null;
}
const poseDe = t => modo === 'general' ? general(t) : modo === 'frente' ? frente(foco, t) : paseo(t + salto * DUR);
// En qué obra va el paseo: durante el traslado ya cuenta la que viene.
const actual = () => modo === 'paseo' ? (((Math.floor(T / DUR) + salto) % N_OBRAS) + N_OBRAS) % N_OBRAS : modo === 'general' ? -1 : foco;

function cambia(m, seg = 2.6) { mezclaD = poseA; mezclaT = 0; mezclaL = calma ? .01 : seg; modo = m; if (m !== 'obra') cuerpo.classList.remove('obra'); pinta(); }
function ir(k) { k = (k + N_OBRAS) % N_OBRAS; const lejos = Math.abs(((k - foco + 9) % N_OBRAS) - 3); foco = k; if (modo === 'obra') return abre(k); cambia('frente', 2.6 + .5 * lejos); }
function sigue() { if (modo !== 'obra') { const k = actual(); salto = (k < 0 ? 0 : k) - Math.floor(T / DUR); cambia('paseo', 4); } }
function url(k) { const u = new URL(location.href); k < 0 ? u.searchParams.delete('obra') : u.searchParams.set('obra', k + 1); return u; }
function telon(fn) { lienzo.classList.add('fuera'); setTimeout(() => { fn(); mide(); requestAnimationFrame(() => lienzo.classList.remove('fuera')); }, 360); }
async function abre(k, historia = true) {
  foco = k; await motor.cargar(k);
  if (historia) history[modo === 'obra' ? 'replaceState' : 'pushState']({ k }, '', url(k));
  telon(() => { modo = 'obra'; cuerpo.classList.add('obra'); pinta(); });
}
async function cierra(historia = true) {
  if (historia) history.pushState({ k: -1 }, '', url(-1));
  await preparaSala(); telon(() => { modo = 'frente'; cuerpo.classList.remove('obra'); mezclaD = null; pinta(); });
}

function pinta() {
  const k = actual(), enObra = modo === 'obra';
  document.querySelectorAll('.punto').forEach((b, i) => { b.classList.toggle('act', i === k); b.setAttribute('aria-current', i === k ? 'true' : 'false'); if (i !== k) b.firstChild.style.setProperty('--p', 0); });
  $('abrir').hidden = enObra || modo !== 'frente'; $('volver').textContent = enObra ? 'Volver a la sala' : 'Volver a la oficina'; $('volver').href = enObra ? url(-1) : '../';
  const anda = corre && (modo === 'paseo' || modo === 'general' || enObra);
  $('jugar').setAttribute('aria-label', anda ? 'Pausar' : enObra ? 'Reproducir' : 'Seguir el paseo'); $('jugar').querySelector('path').setAttribute('d', anda ? 'M4 3h3v10H4zM9 3h3v10H9z' : 'M5 2.8v10.4L13.2 8z');
}
function alterna() { if (modo === 'frente') { corre = true; sigue(); } else { corre = !corre; if (corre && modo === 'general') desde = T; pinta(); } }

async function preparaSala() {
  if (sala) return sala;
  const b = await fetch(cuerpo.dataset.luz).then(r => { if (!r.ok) throw new Error('No se pudo leer la luz de la sala'); return r.arrayBuffer(); });
  return sala = new Sala(motor, b);
}
// Las obras se cargan de a una para no trabar la tarjeta gráfica; cada ventana se enciende cuando está lista.
async function preparaObras(primera) {
  for (const i of [0, 1, 5, 2, 4, 3]) { const k = (primera + i) % N_OBRAS; if (!motor.obras[k]) { await motor.cargar(k); motor.obras[k].ver = 0; await new Promise(r => setTimeout(r, 60)); } }
}

let ultimo = 0, lentos = 0, cuadros = 0, puntoK = -1;
function vigila(dt) { // si el equipo no alcanza, baja la calidad y no la vuelve a subir
  if (par.has('q') || dt > .4) return; cuadros++; if (dt > .025) lentos++;
  if (cuadros >= 60) { if (lentos > 40 && q > 0) { q--; mide(); } cuadros = lentos = 0; }
}
function cuadro(ms) {
  requestAnimationFrame(cuadro);
  const dt = limita((ms - ultimo) / 1000, 0, .1); vigila((ms - ultimo) / 1000); ultimo = ms;
  if (corre) T += dt;
  motor.r.info.reset();
  if (modo === 'obra') motor.obra(foco, T);
  else {
    if (modo === 'general' && corre && T - desde > 6) { salto = -Math.floor(T / DUR); if (vuelta(T) > 5) salto--; cambia('paseo', 5); }
    let p = poseDe(T); mezclaT += dt;
    if (mezclaD) { const k = suave(mezclaT / mezclaL); p = funde(mezclaD, p, k); if (k >= 1) mezclaD = null; }
    poseA = { ...p };
    if (!tirando && ms / 1000 - ultimoToque > 3) { giro *= Math.exp(-dt * 1.6); alza *= Math.exp(-dt * 1.6); } else if (!tirando) { giro = limita(giro + giroV * dt, -1.1, 1.1); giroV *= Math.exp(-dt * 4); }
    p.dx = Math.tan(giro) * (sala.m.R - p.r); p.dy = alza;
    sala.poner(p, motor.principal.w / motor.principal.h);
    // la obra de enfrente se redibuja siempre; las demás a la vista, de a una por cuadro
    const ver = motor.obras.map((o, k) => k).filter(k => motor.obras[k] && sala.visible(k)), k0 = actual() < 0 ? 0 : actual(), otras = ver.filter(k => k !== k0);
    if (ver.includes(k0)) motor.colgar(k0, T);
    if (otras.length && (q > 0 || turno % 2 === 0)) motor.colgar(otras[(turno >> (q > 0 ? 0 : 1)) % otras.length], T);
    turno++;
    motor.obras.forEach(o => { if (o && o.lienzo && o.ver < 1) o.ver = Math.min(1, o.ver + dt / .9); });
    sala.dibujar(T, { pose: p, antes: vpA }); vpA = sala.vp();
  }
  const k = actual(); if (k !== puntoK) { puntoK = k; pinta(); }
  if (k >= 0) document.querySelectorAll('.punto i')[k].style.setProperty('--p', (vuelta(T) / DUR).toFixed(3));
  if (modo === 'obra') { quieto += dt; cuerpo.classList.toggle('quieta', quieto > 2.6 && corre); } else cuerpo.classList.remove('quieta');
}

function controles() {
  for (let k = 0; k < N_OBRAS; k++) { const b = document.createElement('button'); b.className = 'punto'; b.setAttribute('aria-label', 'Obra ' + (k + 1)); b.append(document.createElement('i')); b.onclick = () => ir(k); $('puntos').append(b); }
  $('ant').onclick = () => ir((actual() < 0 ? 0 : actual()) - 1); $('sig').onclick = () => ir(actual() + 1);
  $('jugar').onclick = alterna; $('abrir').onclick = () => abre(foco);
  $('volver').onclick = e => { if (modo === 'obra') { e.preventDefault(); cierra(); } };
  const xy = e => { const c = lienzo.getBoundingClientRect(); return [(e.clientX - c.left) / c.width * 2 - 1, 1 - (e.clientY - c.top) / c.height * 2]; };
  lienzo.addEventListener('pointerdown', e => { if (modo === 'obra') return; tirando = { x: e.clientX, y: e.clientY, g: giro, a: alza, lejos: 0, t: performance.now() }; giroV = 0; lienzo.setPointerCapture(e.pointerId); lienzo.classList.add('gira'); });
  lienzo.addEventListener('pointermove', e => {
    quieto = 0; if (modo === 'obra') return;
    if (!tirando) { if (e.pointerType === 'mouse') lienzo.classList.toggle('toca', sala.tocada(...xy(e)) >= 0); return; }
    const dx = e.clientX - tirando.x, dy = e.clientY - tirando.y, n = performance.now(), g = limita(tirando.g - dx / innerHeight * 1.1, -1.1, 1.1);
    tirando.lejos = Math.max(tirando.lejos, Math.hypot(dx, dy)); giroV = (g - giro) / Math.max(.008, (n - tirando.t) / 1000); tirando.t = n; giro = g; alza = limita(tirando.a + dy / innerHeight * 7, -2.6, 4.5);
  });
  const suelta = e => {
    if (!tirando) return; const lejos = tirando.lejos; tirando = null; ultimoToque = performance.now() / 1000; lienzo.classList.remove('gira');
    if (e.type === 'pointerup' && lejos < 6) { giroV = 0; const k = sala.tocada(...xy(e)); if (k >= 0) modo === 'frente' && k === foco ? abre(k) : ir(k); }
  };
  lienzo.addEventListener('pointerup', suelta); lienzo.addEventListener('pointercancel', suelta);
  addEventListener('keydown', e => {
    quieto = 0; if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === 'ArrowRight') $('sig').click(); else if (e.key === 'ArrowLeft') $('ant').click();
    else if (e.key === ' ' && e.target === cuerpo) { e.preventDefault(); alterna(); } else if (e.key === 'Escape') { if (modo === 'obra') cierra(); else if (modo !== 'general') { desde = T; cambia('general', 3); } }
  });
  addEventListener('popstate', () => { const k = numero(new URLSearchParams(location.search).get('obra')); if (k >= 0) abre(k, false); else if (modo === 'obra') cierra(false); });
  new ResizeObserver(mide).observe(lienzo);
}

async function inicia() {
  const p = document.createElement('canvas').getContext('webgl2'); if (!p) return avisa('Este navegador no puede mostrar la sala en 3D.'); p.getExtension('WEBGL_lose_context')?.loseContext();
  const k = numero(par.get('obra')); foco = Math.max(0, k); cuerpo.classList.toggle('limpia', par.has('limpia') || exportando);
  if (k >= 0) { modo = 'obra'; cuerpo.classList.add('obra'); }
  motor = new Motor(lienzo, { altoObra: NIVEL[q].alto, conservar: exportando });
  lienzo.addEventListener('webglcontextlost', e => { e.preventDefault(); avisa('La tarjeta gráfica detuvo la vista 3D. Vuelve a cargar la página para seguir.'); });
  carga(.2);
  window.__museo = { motor, avanza: s => { T += s; mezclaT += s; }, fotograma: (que, t, o) => motor.fotograma(que, t, o), estado: () => ({ T, modo, foco: actual(), q, corre, llamadas: motor.r.info.render.calls, triangulos: motor.r.info.render.triangles, texturas: motor.r.info.memory.textures }) };
  if (exportando) { await (await import('./exportar.js')).panel({ motor, preparaSala, obra: Math.max(0, k) }); $('velo').classList.add('fuera'); return; }
  if (modo === 'obra') await motor.cargar(foco); else { await preparaSala(); carga(.6); await motor.cargar(0); }
  carga(1); controles(); mide(); pinta(); requestAnimationFrame(ms => { ultimo = ms; cuadro(ms); $('velo').classList.add('fuera'); });
  if (modo !== 'obra') preparaObras(0); else preparaObras(foco);
}
inicia().catch(e => { console.error(e); avisa('No se pudo cargar el museo. Revisa la conexión y vuelve a cargar la página.'); });
