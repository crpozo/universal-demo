// Dónde está la cámara de la sala. Cada pose es { az, r, y, my, fov }: hacia qué ángulo mira, a qué distancia
// del centro está en esa dirección (negativa: al otro lado), a qué altura, qué altura mira y su apertura.
import { DUR, N_OBRAS, TAU, suave, mezcla } from '../nucleo/base.js';

const PASO = TAU / N_OBRAS;
export const general = t => ({ az: .1 * Math.sin(t * TAU / 48), r: -8.9, y: 2.1, my: 2.85, fov: 50 });
export const frente = (k, t = 0) => ({ az: k * PASO, r: 2.7 + .2 * Math.sin(t * TAU / DUR), y: 1.6, my: 1.84, fov: 43 });

// Paseo de 72 segundos que cierra en bucle: 12 por obra, de los cuales unos 5 son el paso desde la anterior.
export function paseo(T) {
  const n = DUR * N_OBRAS, x = (((T % n) + n) % n) / DUR, k = Math.floor(x), f = x - k;
  const giro = suave(f / .42), medio = Math.sin(Math.PI * Math.min(1, f / .42)) ** 2, avance = suave((f - .2) / .8);
  return {
    az: (k - 1 + giro) * PASO,
    r: mezcla(mezcla(2.9, .9, suave(f / .3)), 2.9, avance) - 4.4 * medio,
    y: 1.6 + .4 * medio, my: 1.84 + .7 * medio, fov: 43 + 6 * medio,
  };
}
export const funde = (a, b, k) => {
  const d = ((b.az - a.az + Math.PI) % TAU + TAU) % TAU - Math.PI, o = { az: a.az + d * k };
  for (const c of ['r', 'y', 'my', 'fov']) o[c] = mezcla(a[c], b[c], k);
  return o;
};
