// Partículas calculadas por completo en la tarjeta gráfica. No guardan estado: la posición de cada una
// es función de su semilla y del tiempo, y da un número entero de vueltas por bucle, así que cierran solas.
import * as THREE from 'three';
import { DUR, color, azar } from './base.js';

export function particulas({
  cantidad = 1200, tam = .012, periodo = DUR, opacidad = .5, tinte = color('porcelana'), semilla = 1,
  // GLSL: recibe s (cuatro azares fijos entre 0 y 1) y v (vida de 0 a 1) y devuelve la posición.
  camino = 'return vec3( ( s.x - .5 ) * 8., mix( 0., 4., v ), ( s.y - .5 ) * 8. );',
} = {}) {
  const g = new THREE.BufferGeometry(), a = new Float32Array(cantidad * 4);
  for (let i = 0; i < a.length; i++) a[i] = azar(i * 1.37 + semilla * 917.3);
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(cantidad * 3), 3));
  g.setAttribute('aS', new THREE.BufferAttribute(a, 4));
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { uF: { value: 0 }, uTam: { value: tam }, uAlto: { value: 1080 }, uOp: { value: opacidad }, uTinte: { value: tinte } },
    vertexShader: /* glsl */`
      attribute vec4 aS; uniform float uF, uTam, uAlto; varying float vA;
      vec3 camino( vec4 s, float v ) { ${camino} }
      void main() {
        float v = fract( aS.w + uF * ( 1. + floor( aS.z * 2. ) ) );
        vec3 p = camino( aS, v );
        p += .09 * vec3( sin( 6.2831853 * ( uF + aS.x ) ), sin( 6.2831853 * ( uF * 2. + aS.y ) ), cos( 6.2831853 * ( uF + aS.z ) ) );
        vec4 mv = modelViewMatrix * vec4( p, 1. );
        gl_Position = projectionMatrix * mv;
        float px = uTam * ( .5 + aS.y ) * projectionMatrix[ 1 ][ 1 ] * uAlto * .5 / - mv.z;
        gl_PointSize = max( px, 1.5 );
        vA = smoothstep( .8, 3., - mv.z ) * smoothstep( 0., .2, v ) * smoothstep( 1., .7, v ) * min( 1., px * px / 2.25 );
      }`,
    fragmentShader: /* glsl */`
      uniform vec3 uTinte; uniform float uOp; varying float vA;
      void main() { float d = length( gl_PointCoord - .5 ) * 2.; gl_FragColor = vec4( uTinte, uOp * vA * smoothstep( 1., .1, d ) ); }`,
  });
  const p = new THREE.Points(g, m);
  p.frustumCulled = false;
  p.userData.actualizar = (t, alto) => { m.uniforms.uF.value = (t % periodo) / periodo; if (alto) m.uniforms.uAlto.value = alto; };
  return p;
}
