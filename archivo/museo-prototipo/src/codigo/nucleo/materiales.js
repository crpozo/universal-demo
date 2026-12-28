// Los materiales de la serie. Todas las obras usan estos, para que parezcan hechas de lo mismo.
// El detalle fino (poros, cepillado, fibras) se calcula en el shader: no hay texturas que descargar.
import * as THREE from 'three';
import { color } from './base.js';
import { RUIDO } from './glsl.js';

// Agrega código propio a un material físico de three.js sin perder sus luces, sombras ni niebla.
// Dentro de cada fragmento están disponibles vObj (posición en el objeto) y las funciones de RUIDO.
let serie = 0;
export function detallar(mat, { uniforms = {}, vertPars = '', vert = '', normalVert = '', fragPars = '', color = '', rugosidad = '', relieve = '', luces = '', emision = '' }) {
  const clave = 'mf' + serie++;
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vObj;\n' + vertPars)
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + normalVert)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvObj = position;\n' + vert);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vObj;\n' + RUIDO + /* glsl */`
        vec3 mfRelieve( vec3 n, float h ) {
          vec3 p = - vViewPosition, dx = dFdx( p ), dy = dFdy( p );
          vec3 a = cross( dy, n ), b = cross( n, dx ); float d = dot( dx, a );
          vec3 g = sign( d ) * ( dFdx( h ) * a + dFdy( h ) * b );
          return normalize( abs( d ) * n - g );
        }` + fragPars)
      .replace('#include <color_fragment>', '#include <color_fragment>\n' + color)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + rugosidad)
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + (relieve ? `normal = mfRelieve( normal, ${relieve} );` : ''))
      .replace('#include <lights_fragment_begin>', '#include <lights_fragment_begin>\n' + luces)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + emision);
  };
  mat.customProgramCacheKey = () => clave;
  return mat;
}

const fisico = o => new THREE.MeshPhysicalMaterial(o);

export const porcelana = (o = {}) => detallar(fisico({
  color: color('porcelana').multiplyScalar(.86), roughness: .46, clearcoat: .22, clearcoatRoughness: .38, ...o,
}), {
  color: 'diffuseColor.rgb *= .985 + .03 * mfFbm( vObj * 3. );',
  rugosidad: 'roughnessFactor *= .92 + .16 * mfFbm( vObj * 9. );',
});

// Las líneas del cepillado siguen la coordenada u de la geometría.
export const aluminio = (o = {}) => detallar(fisico({
  color: 0xC6C9CD, metalness: 1, roughness: .34, anisotropy: .75, ...o,
}), {
  color: 'float mfVeta = mfRuido( vec3( vUv.y * 420., vUv.x * 5., 1. ) ) * .6 + mfRuido( vec3( vUv.y * 1100., vUv.x * 9., 4. ) ) * .4;\ndiffuseColor.rgb *= .9 + .16 * mfVeta;',
  rugosidad: 'roughnessFactor *= .82 + .36 * mfVeta;',
});

export const metalOscuro = (o = {}) => fisico({ color: color('grafito'), metalness: .85, roughness: .42, ...o });

export const vidrioOptico = (o = {}) => fisico({
  color: 0xffffff, transmission: 1, roughness: 0, ior: 1.52, thickness: 1, dispersion: .35,
  specularIntensity: 1, attenuationColor: new THREE.Color(0xEAF6FF), attenuationDistance: 6, ...o,
});

export const vidrioEsmerilado = (o = {}) => detallar(fisico({
  color: 0xF4F8FA, transmission: 1, roughness: .52, ior: 1.46, thickness: .12,
  attenuationColor: new THREE.Color(0xDCEBF2), attenuationDistance: 1.6, ...o,
}), { rugosidad: 'roughnessFactor *= .94 + .12 * mfRuido( vObj * 60. );' });

// Papel con fibras y algo de luz que pasa de un lado al otro. vert y normalVert permiten curvarlo en el shader.
export const papel = (o = {}, extra = {}) => detallar(fisico({
  color: color('porcelana').multiplyScalar(.88), roughness: .92, side: THREE.DoubleSide,
  sheen: .25, sheenRoughness: .8, sheenColor: new THREE.Color(0xffffff), ...o,
}), {
  color: 'float mfFibra = mfRuido( vObj * vec3( 46., 190., 40. ) ) * .5 + mfRuido( vObj.yxz * vec3( 60., 240., 50. ) ) * .5;\ndiffuseColor.rgb *= .955 + .08 * mfFibra;',
  luces: /* glsl */`
    #if NUM_POINT_LIGHTS > 0
    {
      IncidentLight mfL;
      #pragma unroll_loop_start
      for ( int i = 0; i < NUM_POINT_LIGHTS; i ++ ) {
        getPointLightInfo( pointLights[ i ], geometryPosition, mfL );
        reflectedLight.directDiffuse += mfL.color * saturate( dot( - geometryNormal, mfL.direction ) ) * BRDF_Lambert( diffuseColor.rgb ) * .42;
      }
      #pragma unroll_loop_end
    }
    #endif`,
  ...extra,
});
