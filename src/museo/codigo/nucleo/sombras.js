// Sombras de contacto suaves: nítidas donde el objeto toca la superficie y difusas al alejarse.
// Reemplaza el filtro PCF de three.js. light.shadow.radius lleva dos datos: la parte entera es el tamaño
// de la luz y la decimal es el giro del muestreo, que cambia en cada submuestra al exportar.
import * as THREE from 'three';
import { ENTRELAZADO } from './glsl.js';

let listo = false;
export function activarSombras(renderer) {
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  if (listo) return;
  listo = true;
  const F = 'shadowmap_pars_fragment', ini = '#if defined( SHADOWMAP_TYPE_PCF )', fin = '#elif defined( SHADOWMAP_TYPE_PCF_SOFT )';
  let s = THREE.ShaderChunk[F];
  const a = s.indexOf(ini), b = s.indexOf(fin);
  if (a < 0 || b < 0) throw new Error('three.js cambió el código de sombras: revisar nucleo/sombras.js');
  s = s.slice(0, a) + ini + /* glsl */`
      vec2 paso = 1. / shadowMapSize;
      float luz = floor( shadowRadius ), giro = 6.2831853 * fract( mfIgn( gl_FragCoord.xy ) + fract( shadowRadius ) * 7.31 );
      float suma = 0., n = 0.;
      for ( int i = 0; i < 12; i ++ ) {
        float r = sqrt( ( float( i ) + .5 ) / 12. ), g = float( i ) * 2.3999632 + giro;
        float d = unpackRGBAToDepth( texture2D( shadowMap, shadowCoord.xy + vec2( cos( g ), sin( g ) ) * r * luz * paso ) );
        if ( d < shadowCoord.z ) { suma += d; n += 1.; }
      }
      if ( n > 0. ) {
        float ancho = clamp( ( shadowCoord.z - suma / n ) * 26., .06, 1. ) * luz;
        shadow = 0.;
        for ( int i = 0; i < 24; i ++ ) {
          float r = sqrt( ( float( i ) + .5 ) / 24. ), g = float( i ) * 2.3999632 + giro;
          shadow += texture2DCompare( shadowMap, shadowCoord.xy + vec2( cos( g ), sin( g ) ) * r * ancho * paso, shadowCoord.z );
        }
        shadow /= 24.;
      }
    ` + s.slice(b);
  THREE.ShaderChunk[F] = s.replace('#ifdef USE_SHADOWMAP', ENTRELAZADO + '\n#ifdef USE_SHADOWMAP');
}
