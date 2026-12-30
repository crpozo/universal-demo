// Alternativa sin 3D: las seis obras en HTML, con sus videos y su relato.
import { OBRAS, APARTADOS, NOTA, etapa } from './relato.js';
import { leeMedios } from './medios.js';
import { TRABAJO } from './agente.js';

const crea = (tag, texto, attr = {}) => { const e = document.createElement(tag); if (texto) e.textContent = texto; for (const k in attr) e.setAttribute(k, attr[k]); return e; };

// En el recorrido sin 3D cada paso se lee al ritmo del visitante.
function simulacion(k) {
  const { pasos } = TRABAJO[k];
  const panel = crea('details'), resumen = crea('summary', k ? 'Ver al agente trabajar' : 'Ver la pantalla de Ana');
  const paso = crea('div', '', { 'aria-live': 'polite', 'aria-atomic': 'true' });
  const mandos = crea('div', '', { class: 'l-mandos' });
  const ant = crea('button', '← Anterior', { class: 'claro', 'aria-label': 'Paso anterior' });
  const sig = crea('button', 'Siguiente →', { class: 'claro', 'aria-label': 'Paso siguiente' });
  let actual = 0;
  function muestra(i) {
    actual = i;
    const [, titulo, fuente, detalle] = pasos[i];
    paso.replaceChildren(crea('p', `Paso ${i + 1} de ${pasos.length} · ${fuente}`, { class: 'l-fuente' }),
      crea('h3', titulo), crea('p', detalle));
    ant.disabled = !i;
    sig.disabled = i === pasos.length - 1;
  }
  ant.onclick = () => muestra(actual - 1);
  sig.onclick = () => muestra(actual + 1);
  muestra(0);
  mandos.append(ant, sig);
  panel.append(resumen, paso, mandos, crea('p', NOTA, { class: 'nota' }));
  return panel;
}

export function lista(motivo) {
  const par = new URLSearchParams(location.search);
  const estilos = crea('link', '', { rel: 'stylesheet', href: new URL('./lista.css', import.meta.url) });
  const pendientes = 'IntersectionObserver' in window && new IntersectionObserver(entradas => {
    for (const { target, isIntersecting } of entradas) if (isIntersecting) {
      target.poster = target.dataset.poster;
      pendientes.unobserve(target);
    }
  }, { rootMargin: '150px' });
  const c = document.getElementById('lista'), medios = leeMedios(), cab = crea('header'), marca = crea('p', '', { class: 'marca', role: 'img', 'aria-label': 'MindfulTech' });
  cab.append(marca, crea('h1', 'La empresa que aprende'), crea('p', par.has('plano') ? 'Recorrido sin 3D por las seis etapas.' : motivo), crea('a', 'Oficina', { href: '../', class: 'claro' }), crea('a', 'Showroom', { href: '../showroom/', class: 'claro' }));
  c.replaceChildren(cab);
  OBRAS.forEach((o, k) => {
    const s = crea('section', '', { id: `obra-${k + 1}` }), m = medios[k], dl = crea('dl');
    s.append(crea('p', `Etapa ${k + 1} de 6 · ${o.corto}`), crea('h2', o.titulo));
    if (m.video) {
      const v = crea('video', '', { controls: '', loop: '', playsinline: '', muted: '', preload: m.poster ? 'none' : 'metadata', 'aria-label': o.alt, src: m.video });
      v.muted = true;
      if (m.poster && pendientes) v.dataset.poster = m.poster;
      else if (m.poster) v.poster = m.poster;
      s.append(v);
    } else if (m.poster) s.append(crea('img', '', { src: m.poster, alt: o.alt, loading: 'lazy' }));
    else s.append(crea('p', o.alt));
    for (const [campo, nombre] of APARTADOS) dl.append(crea('dt', nombre), crea('dd', o[campo]));
    s.append(simulacion(k), dl, crea('a', 'Ver esta etapa en la oficina ↗', { href: etapa(k), class: 'boton' }));
    c.append(s);
  });
  c.append(crea('p', NOTA, { class: 'nota' }));
  c.hidden = false; document.body.classList.add('plano');
  // Primero sitúa el enlace directo en su obra para no descargar también el primer póster.
  const destino = document.getElementById('obra-' + (Number(par.get('obra')) || (par.has('ver') ? 1 : 0)));
  estilos.onload = estilos.onerror = () => {
    destino?.scrollIntoView();
    for (const v of c.querySelectorAll('video[data-poster]')) pendientes.observe(v);
  };
  document.head.append(estilos);
}
