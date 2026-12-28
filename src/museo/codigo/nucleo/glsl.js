// Funciones GLSL que comparten materiales, partículas y tubería de imagen.
export const RUIDO = /* glsl */`
float mfHash(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float mfRuido(vec3 p){
  vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(mix(mfHash(i), mfHash(i + vec3(1,0,0)), f.x), mix(mfHash(i + vec3(0,1,0)), mfHash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(mfHash(i + vec3(0,0,1)), mfHash(i + vec3(1,0,1)), f.x), mix(mfHash(i + vec3(0,1,1)), mfHash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float mfFbm(vec3 p){ return mfRuido(p) * .5 + mfRuido(p * 2.03 + 7.1) * .3 + mfRuido(p * 4.1 + 3.7) * .2; }
`;
// Ruido de gradiente entrelazado: reparte el error de muestreo sin dibujar patrones.
export const ENTRELAZADO = /* glsl */`
float mfIgn(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
`;
