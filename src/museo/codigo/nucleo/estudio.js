// Set de fotografía común: mismo fondo, mismos difusores y misma luz principal en todas las obras.
import * as THREE from 'three';
import { color } from './base.js';
import { RUIDO } from './glsl.js';

const entornos = new WeakMap();
// Reflejos: un cuarto oscuro con un difusor grande arriba y dos cajas de luz a los lados.
export function entorno(renderer) {
  if (entornos.has(renderer)) return entornos.get(renderer);
  const s = new THREE.Scene(), caja = (w, h, x, y, z, i, c = 0xffffff) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m);
  };
  s.add(new THREE.Mesh(new THREE.SphereGeometry(20, 24, 16), new THREE.MeshBasicMaterial({ color: 0x3d424a, side: THREE.BackSide })));
  const piso = new THREE.Mesh(new THREE.CircleGeometry(18, 32), new THREE.MeshBasicMaterial({ color: 0x7d8186 })); piso.rotation.x = -Math.PI / 2; piso.position.y = -3; s.add(piso);
  caja(9, 6, 0, 8, 0, 6.5); caja(2.2, 8, -9, 3, 3, 5.5); caja(1.2, 7, 9, 2.4, -4, 4.2, 0xEAF4FF); caja(7, 1.1, 2, 3.4, 10, 2.6);
  const p = new THREE.PMREMGenerator(renderer), t = p.fromScene(s, .02).texture; p.dispose();
  entornos.set(renderer, t); return t;
}

export function estudio(renderer, { suelo = 0x5d6269, niebla = .035, ambiente = .55, luz = 2.6, desde = [-4.2, 7.4, 3.2], alcance = 4.2, tamLuz = 26 } = {}) {
  const escena = new THREE.Scene(), fondo = new THREE.Color(0x343941);
  escena.environment = entorno(renderer); escena.environmentIntensity = ambiente;
  escena.fog = new THREE.FogExp2(fondo, niebla);
  const clave = new THREE.DirectionalLight(0xfffaf3, luz); clave.position.set(...desde); clave.castShadow = true;
  const c = clave.shadow.camera; c.left = c.bottom = -alcance; c.right = c.top = alcance; c.near = .5; c.far = 22;
  clave.shadow.mapSize.set(2048, 2048); clave.shadow.bias = -.0006; clave.shadow.normalBias = .035; clave.shadow.radius = tamLuz;
  escena.add(clave, clave.target);
  const contra = new THREE.DirectionalLight(0xdcecff, luz * .32); contra.position.set(5, 3.2, -6); escena.add(contra);
  // Ciclorama: el suelo se funde con el fondo sin línea de horizonte.
  const pisoM = new THREE.MeshPhysicalMaterial({ color: suelo, roughness: .62, clearcoat: .15, clearcoatRoughness: .5 });
  const piso = new THREE.Mesh(new THREE.CircleGeometry(60, 96), pisoM); piso.rotation.x = -Math.PI / 2; piso.receiveShadow = true; escena.add(piso);
  const cielo = new THREE.Mesh(new THREE.SphereGeometry(58, 48, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: { a: { value: fondo }, b: { value: color('grafito').multiplyScalar(.55) } },
    vertexShader: 'varying vec3 vD; void main() { vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1. ); }',
    fragmentShader: `varying vec3 vD; uniform vec3 a, b; ${RUIDO} void main() { float h = normalize( vD ).y; gl_FragColor = vec4( mix( a, b, smoothstep( .0, .42, h ) ) * ( .98 + .04 * mfRuido( vD * .2 ) ), 1. ); }`,
  }));
  cielo.renderOrder = -1; escena.add(cielo);
  return { escena, clave, contra, piso };
}
