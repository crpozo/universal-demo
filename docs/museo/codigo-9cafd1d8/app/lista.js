// Alternativa sin 3D: las seis obras en HTML, con sus videos y su relato.
import { OBRAS, APARTADOS, NOTA, etapa } from './relato.js';
import { leeMedios } from './medios.js';

const crea = (tag, texto, attr = {}) => { const e = document.createElement(tag); if (texto) e.textContent = texto; for (const k in attr) e.setAttribute(k, attr[k]); return e; };

export function lista(motivo) {
  const c = document.getElementById('lista'), medios = leeMedios(), cab = crea('header'), marca = crea('p', '', { class: 'marca', role: 'img', 'aria-label': 'MindfulTech' });
  marca.append(crea('i', '', { 'aria-hidden': 'true' }));
  cab.append(marca, crea('h1', 'La empresa que aprende'), crea('p', motivo), crea('a', 'Volver a la oficina', { href: '../', class: 'claro' }));
  c.replaceChildren(cab);
  OBRAS.forEach((o, k) => {
    const s = crea('section'), m = medios[k], dl = crea('dl');
    s.append(crea('p', `Etapa ${k + 1} de 6 · ${o.corto}`), crea('h2', o.titulo));
    if (m.video) {
      const v = crea('video', '', { controls: '', loop: '', playsinline: '', muted: '', preload: m.poster ? 'none' : 'metadata', 'aria-label': o.alt, src: m.video });
      v.muted = true; if (m.poster) v.poster = m.poster; s.append(v);
    } else if (m.poster) s.append(crea('img', '', { src: m.poster, alt: o.alt, loading: 'lazy' }));
    else s.append(crea('p', o.alt));
    for (const [campo, nombre] of APARTADOS) dl.append(crea('dt', nombre), crea('dd', o[campo]));
    s.append(dl, crea('a', 'Ver esta etapa en la oficina ↗', { href: etapa(k), class: 'boton' }));
    c.append(s);
  });
  c.append(crea('p', NOTA, { class: 'nota' }));
  c.hidden = false; document.body.classList.add('plano');
}
