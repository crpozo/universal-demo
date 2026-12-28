// Pieza provisional mientras llegan las descripciones de las seis escenas.
// Es un estudio de los materiales de la serie: una corona de papel, vidrio óptico, vidrio esmerilado,
// aluminio cepillado y porcelana. Las hojas pasan una por una y la abertura da una vuelta cada 12 segundos.
// Las seis ventanas miran la misma pieza desde seis lados, así que la abertura va pasando de una a otra.
import * as THREE from 'three';
import { TAU, N_OBRAS, color, fase, onda, azar } from '../nucleo/base.js';
import { estudio } from '../nucleo/estudio.js';
import { porcelana, aluminio, metalOscuro, vidrioOptico, vidrioEsmerilado, papel } from '../nucleo/materiales.js';
import { particulas } from '../nucleo/particulas.js';

const HOJAS = 96, R1 = 1.02, R2 = 1.98, ALTO = 1.18, BASE = .24;

// Curva cada hoja en el shader. Lo usan por igual el material visible y el de las sombras.
const CURVA = /* glsl */`
attribute vec4 aHoja; uniform float uGiro;
void hoja( vec3 p, out vec3 pos, out vec3 nor ) {
  float q = mod( aHoja.x - uGiro + 3.14159265, 6.2831853 ) - 3.14159265, r = mix( ${R1.toFixed(3)}, ${R2.toFixed(3)}, p.x );
  float paso = 1. / cosh( clamp( q * 4.2, -20., 20. ) ), lado = tanh( q * 4.2 ) * cos( q * .5 );
  float a0 = lado * ( .82 + aHoja.y * .05 ), a1 = lado * .5 + paso * .85 * ( .8 + .4 * p.x ) + aHoja.z * .05;
  if ( abs( a1 ) < .002 ) a1 = .002;
  float h = ${ALTO.toFixed(3)} * ( 1. + aHoja.w * .02 ), an = a0 + a1 * p.y;
  float tx = h * ( cos( a0 ) - cos( an ) ) / a1, ty = h * ( sin( an ) - sin( a0 ) ) / a1;
  vec3 R = vec3( sin( aHoja.x ), 0., cos( aHoja.x ) ), T = vec3( cos( aHoja.x ), 0., - sin( aHoja.x ) );
  pos = R * r + T * tx + vec3( 0., ty + ${BASE.toFixed(3)}, 0. ); nor = T * cos( an ) - vec3( 0., sin( an ), 0. );
}`;

let pieza = null; // las seis ventanas comparten una sola pieza
function construir(renderer) {
  const { escena, clave } = estudio(renderer, { suelo: 0x5d6269, luz: 3.3, ambiente: .46, desde: [-4.6, 6.6, 2.4], alcance: 3.4 });
  const pon = (g, m, y = 0, sombra = true) => { const o = new THREE.Mesh(g, m); o.position.y = y; o.castShadow = sombra; o.receiveShadow = true; escena.add(o); return o; };
  const torno = (pts, n = 160) => new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(...p)), n);
  const canto = (r, y, b, signo) => Array.from({ length: 7 }, (_, i) => { const a = i / 6 * Math.PI / 2; return signo > 0 ? [r - b + b * Math.cos(a), y - b + b * Math.sin(a)] : [r - b + b * Math.sin(a), y + b - b * Math.cos(a)]; });

  // base de porcelana con dos guías de aluminio
  pon(torno([[0, .04], ...canto(2.62, .04, .03, -1), ...canto(2.62, .2, .05, 1), [0, .2]]), porcelana());
  pon(torno([[2.4, 0], [2.4, .05]]), metalOscuro({ side: THREE.DoubleSide }));
  const guia = r => pon(torno([[r - .025, .19], [r - .025, .235], [r + .025, .235], [r + .025, .19]]), aluminio(), 0);
  guia(R1 - .03); guia(R2 + .04);

  // corona de papel
  const g = new THREE.InstancedBufferGeometry(), plano = new THREE.PlaneGeometry(1, 1, 6, 18); plano.translate(.5, .5, 0);
  g.index = plano.index; for (const k of ['position', 'normal', 'uv']) g.setAttribute(k, plano.getAttribute(k));
  const datos = new Float32Array(HOJAS * 4);
  for (let i = 0; i < HOJAS; i++) datos.set([i / HOJAS * TAU, azar(i) * 2 - 1, azar(i + 99) * 2 - 1, azar(i + 199) * 2 - 1], i * 4);
  g.setAttribute('aHoja', new THREE.InstancedBufferAttribute(datos, 4)); g.instanceCount = HOJAS;
  const uGiro = { value: 0 };
  const m = papel({}, {
    uniforms: { uGiro }, vertPars: CURVA,
    normalVert: 'vec3 mfP, mfN; hoja( position, mfP, mfN ); objectNormal = mfN;', vert: 'vObj = vec3( position.xy, aHoja.y ); transformed = mfP;',
  });
  const hojas = new THREE.Mesh(g, m); hojas.frustumCulled = false; hojas.castShadow = hojas.receiveShadow = true; escena.add(hojas);
  const prof = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
  prof.onBeforeCompile = s => { s.uniforms.uGiro = uGiro; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + CURVA).replace('#include <begin_vertex>', 'vec3 transformed, mfN; hoja( position, transformed, mfN );'); };
  hojas.customDepthMaterial = prof;

  // centro: esfera de vidrio óptico dentro de un anillo de aluminio
  pon(torno([[.16, .2], [.16, .3], [.2, .34], [.34, .36], [.34, .4], [.3, .4], [.2, .37]]), aluminio({ side: THREE.DoubleSide }));
  const esfera = pon(new THREE.SphereGeometry(.56, 96, 64), vidrioOptico({ thickness: .95 }), .94, false);
  const banda = new THREE.Group(); banda.position.y = .94; escena.add(banda);
  const aro = new THREE.Mesh(torno([[.7, -.045], [.735, -.055], [.77, -.045], [.77, .045], [.735, .055], [.7, .045], [.7, -.045]]), aluminio()); aro.castShadow = aro.receiveShadow = true; banda.add(aro);

  // cuello bajo de vidrio esmerilado
  pon(torno([...canto(2.36, .2, .012, -1), ...canto(2.36, .62, .012, 1), [2.325, .62], [2.325, .2]]), vidrioEsmerilado({ thickness: .06 }), 0, false);

  // ámbar donde las hojas siguen apretadas, azul en la abertura
  const azul = new THREE.PointLight(color('azul').lerp(color('cian'), .3), 9, 5, 1.8), ambar = new THREE.PointLight(color('ambar'), 4.6, 5, 1.8);
  const nucleo = new THREE.Mesh(new THREE.SphereGeometry(.05, 24, 16), new THREE.MeshBasicMaterial({ color: color('cian').multiplyScalar(2.2) }));
  escena.add(azul, ambar, nucleo);
  const polvo = particulas({ cantidad: 90, tam: .008, opacidad: .3, tinte: color('cian').lerp(color('porcelana'), .5), camino: 'float a = s.x * 6.2831853, r = mix( .3, 1.9, sqrt( s.y ) ); return vec3( sin( a ) * r, mix( .5, 2.1, v ), cos( a ) * r );' });
  escena.add(polvo);
  return { escena, clave, uGiro, banda, esfera, azul, ambar, nucleo, polvo };
}

export function crear({ renderer, numero }) {
  const p = pieza ||= construir(renderer), lado = numero / N_OBRAS;
  const mira = new THREE.Vector3(0, .62, 0);
  return {
    escena: p.escena, luz: p.clave,
    actualizar(t, alto) {
      const f = fase(t), a = f * TAU;
      p.uGiro.value = a;
      p.azul.position.set(Math.sin(a) * .8, .62, Math.cos(a) * .8); p.nucleo.position.copy(p.azul.position);
      p.ambar.position.set(-Math.sin(a) * .8, .5, -Math.cos(a) * .8);
      p.banda.rotation.set(.38 + .12 * onda(t, 1, .1), a, 0, 'YXZ');
      p.polvo.userData.actualizar(t, alto);
    },
    camara(t, c) {
      const a = (lado + .5 / N_OBRAS) * TAU + .16 * onda(t, 1), d = 8.7 - .7 * onda(t, 1, .2);
      c.position.set(Math.sin(a) * d, 2.75 + .22 * onda(t, 1, .55), Math.cos(a) * d); c.fov = 26; c.lookAt(mira);
    },
    optica: t => ({ foco: 8.3 - .7 * onda(t, 1, .2), apertura: .016, ao: 1, radio: .55, destello: .26, umbral: 1.15 }),
  };
}
