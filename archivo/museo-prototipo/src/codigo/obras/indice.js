// Las seis obras del museo, en orden de recorrido.
//
// Para montar una obra nueva: crear obras/obra-N.js y cambiar su línea aquí abajo.
// Cada archivo exporta una función crear(contexto) que devuelve:
//
//   escena            THREE.Scene. Lo normal es partir de estudio(renderer), que ya trae luz y fondo.
//   camara(t, c)      Coloca la cámara c (posición, lookAt y fov) para el segundo t.
//   actualizar(t, h)  Coloca todo lo que se mueve. h es el alto de la imagen en píxeles, para las partículas.
//   optica(t)         Opcional: { foco, apertura, ao, radio, destello, umbral, exposicion }.
//   luz               Opcional: la luz principal, para suavizar su sombra al exportar.
//
// contexto = { renderer, numero } con numero de 0 a 5.
//
// t va de 0 a 12 y todo debe calcularse a partir de él, sin guardar nada del cuadro anterior ni usar
// Math.random o el reloj. nucleo/base.js trae onda, tramo, pulso, deriva y azar, que ya cierran el bucle.

const enEspera = () => import('./espera.js');

export const OBRAS = [
  enEspera, // 1
  enEspera, // 2
  enEspera, // 3
  enEspera, // 4
  enEspera, // 5
  enEspera, // 6
];
