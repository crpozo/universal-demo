// Reglas comunes a todas las obras: duración, formato, paleta y funciones de tiempo.
import * as THREE from 'three';

export const DUR = 12;               // segundos que dura cada obra; el último cuadro enlaza con el primero
export const ASPECTO = 16 / 9;
export const N_OBRAS = 6;
export const TAU = Math.PI * 2;

export const PALETA = {
  porcelana: 0xF5F5F3,
  grafito: 0x20242B,
  azul: 0x2962FF,    // inteligencia y conexión
  cian: 0x69DCFF,
  ambar: 0xFFAA45,   // fricción y procesos sin resolver
};
export const color = nombre => new THREE.Color(PALETA[nombre]);

// Todo movimiento sale de estas funciones, que dependen solo de t. Nada se acumula entre cuadros:
// así cualquier segundo se puede dibujar suelto, en cualquier orden, y siempre da la misma imagen.
export const vuelta = t => ((t % DUR) + DUR) % DUR;
export const fase = t => vuelta(t) / DUR;
export const limita = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mezcla = (a, b, k) => a + (b - a) * k;
export const suave = x => { x = limita(x); return x * x * x * (x * (x * 6 - 15) + 10); };
// Seno que cierra el bucle. ciclos debe ser entero.
export const onda = (t, ciclos = 1, desfase = 0) => Math.sin(TAU * (Math.round(ciclos) * fase(t) + desfase));
// 0 antes de a, 1 después de b.
export const tramo = (t, a, b) => suave((vuelta(t) - a) / (b - a));
// Sube entre a y b, baja entre c y d. Con d menor o igual que DUR el bucle cierra solo.
export const pulso = (t, a, b, c, d) => tramo(t, a, b) * (1 - tramo(t, c, d));
// Número pseudoaleatorio fijo para cada semilla.
export const azar = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453123; return s - Math.floor(s); };
// Movimiento orgánico que también cierra el bucle: suma de armónicos enteros. Va de -1 a 1.
export const deriva = (t, semilla = 0) =>
  (onda(t, 1, azar(semilla)) * .55 + onda(t, 2, azar(semilla + 1)) * .3 + onda(t, 3, azar(semilla + 2)) * .15);
