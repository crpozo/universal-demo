// Tubería de imagen: escena, oclusión ambiental, lente (desenfoque), obturador (movimiento), destello y revelado.
// En vivo cada efecto es una aproximación de una pasada. Al exportar, la lente y el obturador se apagan
// y se reemplazan por el promedio de muchas submuestras (ver motor.js), que es el resultado físico real.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { ENTRELAZADO } from './glsl.js';

const VERT = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0., 1. ); }';
const pasada = (uniforms, fragmentShader, extra = {}) => new THREE.ShaderMaterial({
  uniforms: Object.fromEntries(Object.entries(uniforms).map(([k, v]) => [k, { value: v }])),
  vertexShader: VERT, fragmentShader: 'varying vec2 vUv;\n' + fragmentShader, depthTest: false, depthWrite: false, toneMapped: false, ...extra,
});
const lienzo = (o = {}) => new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false, ...o });
const V2 = () => new THREE.Vector2(), M4 = () => new THREE.Matrix4();

// Oclusión por horizontes (GTAO). Las normales salen de la profundidad, así que respeta la geometría curvada en el shader.
const OCLUSION = /* glsl */`
uniform sampler2D tZ; uniform mat4 uPi; uniform vec2 uPx; uniform float uRadio, uEsc;
${ENTRELAZADO}
vec3 pos( vec2 uv ) { vec2 n = vec2( textureSize( tZ, 0 ) ); uv = ( floor( uv * n ) + .5 ) / n; vec4 c = uPi * vec4( vec3( uv, texture2D( tZ, uv ).r ) * 2. - 1., 1. ); return c.xyz / c.w; }
void main() {
  if ( texture2D( tZ, vUv ).r >= 1. ) { gl_FragColor = vec4( 1. ); return; }
  vec3 P = pos( vUv );
  vec3 r = pos( vUv + vec2( uPx.x, 0. ) ) - P, l = P - pos( vUv - vec2( uPx.x, 0. ) ), u = pos( vUv + vec2( 0., uPx.y ) ) - P, d = P - pos( vUv - vec2( 0., uPx.y ) );
  vec3 N = normalize( cross( abs( r.z ) < abs( l.z ) ? r : l, abs( u.z ) < abs( d.z ) ? u : d ) ), V = normalize( - P );
  float px = min( uRadio * uEsc / - P.z, .22 ), giro = mfIgn( gl_FragCoord.xy ), sal = fract( giro * 7.37 ), ao = 0.;
  float nitido = smoothstep( 2., 9., px / uPx.y ); if ( nitido <= 0. ) { gl_FragColor = vec4( 1. ); return; }
  vec2 asp = vec2( uPx.x / uPx.y, 1. );
  for ( int s = 0; s < 3; s ++ ) {
    float f = ( float( s ) + giro ) * 1.0471976; vec2 w = vec2( cos( f ), sin( f ) );
    vec3 D = vec3( w, 0. ), O = D - dot( D, V ) * V, E = normalize( cross( O, V ) ), Q = N - E * dot( N, E );
    float lQ = max( length( Q ), 1e-4 ), cN = clamp( dot( Q, V ) / lQ, -1., 1. ), n = sign( dot( O, Q ) ) * acos( cN );
    float h1 = cos( n + 1.5707963 ), h2 = cos( n - 1.5707963 ), b1 = h1, b2 = h2;
    for ( int i = 0; i < 5; i ++ ) {
      float k = ( float( i ) + sal + .15 ) / 5.2; vec2 q = w * asp * px * k * k;
      vec3 a = pos( vUv + q ) - P, b = pos( vUv - q ) - P; float la = max( length( a ), 1e-5 ), lb = max( length( b ), 1e-5 );
      h1 = max( h1, mix( b1, dot( a / la, V ), clamp( 1.6 - 1.6 * la / uRadio, 0., 1. ) ) );
      h2 = max( h2, mix( b2, dot( b / lb, V ), clamp( 1.6 - 1.6 * lb / uRadio, 0., 1. ) ) );
    }
    float A = acos( clamp( h1, -1., 1. ) ), B = - acos( clamp( h2, -1., 1. ) );
    A = n + clamp( A - n, -1.5707963, 1.5707963 ); B = n + clamp( B - n, -1.5707963, 1.5707963 );
    ao += lQ * .25 * ( ( cN + 2. * A * sin( n ) - cos( 2. * A - n ) ) + ( cN + 2. * B * sin( n ) - cos( 2. * B - n ) ) );
  }
  gl_FragColor = vec4( mix( 1., clamp( ao / 3., 0., 1. ), nitido ), 0., 0., 1. );
}`;
const LIMPIA = /* glsl */`
uniform sampler2D tA, tZ; uniform vec2 uPx, uDir; uniform vec2 uPlanos;
float z( vec2 uv ) { return uPlanos.x * uPlanos.y / ( uPlanos.y - texture2D( tZ, uv ).r * ( uPlanos.y - uPlanos.x ) ); }
void main() {
  float c = z( vUv ), s = 0., n = 0.;
  for ( int i = -3; i <= 3; i ++ ) { vec2 q = vUv + uDir * uPx * float( i ); float w = exp( - abs( z( q ) - c ) / ( .02 * c ) ) * exp( - float( i * i ) * .11 ); s += texture2D( tA, q ).r * w; n += w; }
  gl_FragColor = vec4( s / n );
}`;
// Lente: el círculo de confusión crece con la distancia al plano de enfoque. Una sola pasada en espiral.
const LENTE = /* glsl */`
uniform sampler2D tC, tZ, tAO; uniform vec2 uPx, uPlanos; uniform float uAp, uFoco, uAO, uMax;
float z( vec2 uv ) { return uPlanos.x * uPlanos.y / ( uPlanos.y - texture2D( tZ, uv ).r * ( uPlanos.y - uPlanos.x ) ); }
float coc( float d ) { return min( uAp * abs( d - uFoco ) / d, uMax ) / uPx.y; }
vec3 luz( vec2 uv ) {
  vec3 c = min( texture2D( tC, uv ).rgb, vec3( 24. ) );
  float a = mix( 1., texture2D( tAO, uv ).r, uAO ); vec3 al = vec3( .72 );
  return c * max( vec3( a ), ( ( a * ( 2.0404 * al - .3324 ) + ( - 4.7951 * al + .6417 ) ) * a + ( 2.7552 * al + .6903 ) ) * a );
}
void main() {
  vec3 c = luz( vUv ); float d = z( vUv ), r0 = coc( d ), n = 1.; vec3 s = c;
  if ( uAp > 0. ) for ( int i = 1; i < 44; i ++ ) {
    float r = uMax / uPx.y * sqrt( float( i ) / 44. ), g = float( i ) * 2.3999632; vec2 q = vUv + vec2( cos( g ), sin( g ) ) * r * uPx;
    float dq = z( q ), k = coc( dq ); if ( dq > d ) k = min( k, r0 * 2. );
    s += mix( s / n, luz( q ), smoothstep( r - .75, r + .75, k ) ); n += 1.;
  }
  gl_FragColor = vec4( s / n, 1. );
}`;
// Obturador: arrastra cada punto entre la cámara de antes y la de ahora.
const OBTURADOR = /* glsl */`
uniform sampler2D tC, tZ; uniform mat4 uInv, uAntes; uniform float uCuanto;
${ENTRELAZADO}
void main() {
  vec4 w = uInv * vec4( vec3( vUv, texture2D( tZ, vUv ).r ) * 2. - 1., 1. ); w /= w.w;
  vec4 a = uAntes * w; vec2 v = ( vUv - ( a.xy / a.w * .5 + .5 ) ) * uCuanto; v *= min( 1., .035 / max( length( v ), 1e-6 ) );
  float g = mfIgn( gl_FragCoord.xy ) - .5; vec3 s = vec3( 0. );
  for ( int i = 0; i < 9; i ++ ) s += texture2D( tC, vUv + v * ( ( float( i ) + .5 + g ) / 9. - .5 ) ).rgb;
  gl_FragColor = vec4( s / 9., 1. );
}`;
const BAJA = /* glsl */`
uniform sampler2D tC; uniform vec2 uPx; uniform float uUmbral;
vec3 m( float x, float y ) { return min( texture2D( tC, vUv + vec2( x, y ) * uPx ).rgb, vec3( 12. ) ); }
void main() {
  vec3 c = m( 0., 0. ) * .125 + ( m( -1., -1. ) + m( 1., -1. ) + m( -1., 1. ) + m( 1., 1. ) ) * .125
    + ( m( -2., 0. ) + m( 2., 0. ) + m( 0., 2. ) + m( 0., -2. ) ) * .0625 + ( m( -2., -2. ) + m( 2., -2. ) + m( -2., 2. ) + m( 2., 2. ) ) * .03125;
  if ( uUmbral > 0. ) { float l = max( c.r, max( c.g, c.b ) ), k = clamp( l - uUmbral + .25, 0., .5 ); c *= max( k * k * 2., l - uUmbral ) / max( l, 1e-4 ); }
  gl_FragColor = vec4( c, 1. );
}`;
const SUBE = /* glsl */`
uniform sampler2D tC; uniform vec2 uPx;
void main() { vec3 c = vec3( 0. ); for ( int i = -1; i <= 1; i ++ ) for ( int j = -1; j <= 1; j ++ ) c += texture2D( tC, vUv + vec2( i, j ) * uPx * 1.2 ).rgb * float( ( 2 - abs( i ) ) * ( 2 - abs( j ) ) ); gl_FragColor = vec4( c / 16., 1. ); }`;
const UNE = 'uniform sampler2D tC, tB; uniform float uB, uPeso; void main() { gl_FragColor = vec4( ( texture2D( tC, vUv ).rgb + texture2D( tB, vUv ).rgb * uB ) * uPeso, uPeso ); }';
// Revelado: curva neutra (respeta los colores de marca y el blanco porcelana), viñeta leve y tramado contra las bandas.
const REVELA = /* glsl */`
uniform sampler2D tC; uniform float uExp, uVin;
${ENTRELAZADO}
vec3 neutra( vec3 c ) {
  float x = min( c.r, min( c.g, c.b ) ), o = x < .08 ? x - 6.25 * x * x : .04; c -= o;
  float p = max( c.r, max( c.g, c.b ) ); if ( p < .76 ) return c;
  float q = 1. - .0576 / ( p + .24 - .76 ); c *= q / p; return mix( vec3( q ), c, 1. / ( .15 * ( p - q ) + 1. ) );
}
void main() {
  vec2 d = vUv - .5; vec3 c = texture2D( tC, vUv ).rgb * uExp * ( 1. - uVin * smoothstep( .12, .62, dot( d, d ) * 1.25 ) );
  c = clamp( neutra( c ), 0., 1. ); c = mix( c, c * c * ( 3. - 2. * c ), .12 );
  c = mix( c * 12.92, 1.055 * pow( c, vec3( 1. / 2.4 ) ) - .055, step( .0031308, c ) );
  gl_FragColor = vec4( c + ( mfIgn( gl_FragCoord.xy ) - .5 ) / 255., 1. );
}`;

export class Tuberia {
  constructor(renderer, { msaa = 4 } = {}) {
    this.r = renderer; this.msaa = msaa; this.w = this.h = 0; this.q = new FullScreenQuad();
    this.color = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: msaa, depthTexture: new THREE.DepthTexture(1, 1, THREE.UnsignedIntType) });
    this.ao = lienzo({ format: THREE.RedFormat, type: THREE.UnsignedByteType }); this.ao2 = this.ao.clone();
    this.a = lienzo(); this.b = lienzo();
    this.brillo = Array.from({ length: 6 }, () => lienzo());
    const flotante = renderer.extensions.has('EXT_color_buffer_float') && renderer.extensions.has('EXT_float_blend');
    this.suma = lienzo({ type: flotante ? THREE.FloatType : THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
    this.m = {
      oclusion: pasada({ tZ: null, uPi: M4(), uPx: V2(), uRadio: .5, uEsc: 1 }, OCLUSION),
      limpia: pasada({ tA: null, tZ: null, uPx: V2(), uDir: V2(), uPlanos: V2() }, LIMPIA),
      lente: pasada({ tC: null, tZ: null, tAO: null, uPx: V2(), uPlanos: V2(), uAp: 0, uFoco: 5, uAO: 0, uMax: .011 }, LENTE),
      obturador: pasada({ tC: null, tZ: null, uInv: M4(), uAntes: M4(), uCuanto: 0 }, OBTURADOR),
      baja: pasada({ tC: null, uPx: V2(), uUmbral: 0 }, BAJA),
      sube: pasada({ tC: null, uPx: V2() }, SUBE, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true }),
      une: pasada({ tC: null, tB: null, uB: 0, uPeso: 1 }, UNE),
      acumula: pasada({ tC: null, tB: null, uB: 0, uPeso: 1 }, UNE, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true }),
      revela: pasada({ tC: null, uExp: 1, uVin: .14 }, REVELA),
    };
  }
  ajustar(w, h) {
    w = Math.max(2, Math.round(w)); h = Math.max(2, Math.round(h));
    if (w === this.w && h === this.h) return;
    this.w = w; this.h = h;
    for (const t of [this.color, this.a, this.b]) t.setSize(w, h);
    if (this.conSuma) this.suma.setSize(w, h);
    this.ao.setSize(w >> 1, h >> 1); this.ao2.setSize(w >> 1, h >> 1);
    // el destello parte siempre de unos 512 puntos de alto: así se ve igual de ancho en 720p que en 4K
    const b = Math.min(h / 2, 512); this.niveles = Math.max(2, Math.min(6, 1 + Math.floor(Math.log2(b / 14))));
    this.brillo.forEach((t, i) => { const k = b / 2 ** i; t.setSize(Math.max(1, Math.round(k * w / h)), Math.max(1, Math.round(k))); });
  }
  pasa(mat, destino, valores) {
    for (const k in valores) { const u = mat.uniforms[k], v = valores[k]; if (u.value && u.value.copy && v && !v.isTexture) u.value.copy(v); else u.value = v; }
    this.r.setRenderTarget(destino); this.q.material = mat; this.q.render(this.r);
  }
  // Dibuja la escena con todos los efectos. destino: un lienzo lineal, o null para revelar en la pantalla.
  dibujar(escena, camara, op = {}, destino = null) {
    const { r, m, w, h } = this, px = new THREE.Vector2(1 / w, 1 / h), z = this.color.depthTexture;
    const { ao = 0, radio = .6, apertura = 0, foco = 5, antes = null, obturador = .5, destello = .3, umbral = 1.1, exposicion = 1, vineta = .14, peso = 0 } = op;
    const auto = r.autoClear; r.autoClear = false;
    r.setRenderTarget(this.color); r.clear(); r.render(escena, camara);
    const planos = new THREE.Vector2(camara.near, camara.far);
    if (ao > 0) {
      const p2 = new THREE.Vector2(1 / this.ao.width, 1 / this.ao.height);
      this.pasa(m.oclusion, this.ao, { tZ: z, uPi: camara.projectionMatrixInverse, uPx: p2, uRadio: radio, uEsc: camara.projectionMatrix.elements[5] * .5 });
      this.pasa(m.limpia, this.ao2, { tA: this.ao.texture, tZ: z, uPx: p2, uDir: new THREE.Vector2(1, 0), uPlanos: planos });
      this.pasa(m.limpia, this.ao, { tA: this.ao2.texture, tZ: z, uPx: p2, uDir: new THREE.Vector2(0, 1), uPlanos: planos });
    }
    let c = this.color.texture;
    if (ao > 0 || apertura > 0) { this.pasa(m.lente, this.a, { tC: c, tZ: z, tAO: this.ao.texture, uPx: px, uPlanos: planos, uAp: apertura, uFoco: foco, uAO: ao }); c = this.a.texture; }
    if (antes) {
      const inv = new THREE.Matrix4().multiplyMatrices(camara.projectionMatrix, camara.matrixWorldInverse).invert();
      this.pasa(m.obturador, this.b, { tC: c, tZ: z, uInv: inv, uAntes: antes, uCuanto: obturador }); c = this.b.texture;
    }
    if (destello > 0) {
      let f = c, fw = w, fh = h;
      const cadena = this.brillo.slice(0, this.niveles);
      cadena.forEach((t, i) => { this.pasa(m.baja, t, { tC: f, uPx: new THREE.Vector2(1 / fw, 1 / fh), uUmbral: i ? 0 : umbral }); f = t.texture; fw = t.width; fh = t.height; });
      for (let i = cadena.length - 1; i > 0; i--) { const t = cadena[i]; this.pasa(m.sube, cadena[i - 1], { tC: t.texture, uPx: new THREE.Vector2(1 / t.width, 1 / t.height) }); }
    }
    const une = { tC: c, tB: this.brillo[0].texture, uB: destello / this.niveles };
    if (peso) this.pasa(m.acumula, this.suma, { ...une, uPeso: peso });
    else if (destino) this.pasa(m.une, destino, une);
    else { const s = c === this.a.texture ? this.b : this.a; this.pasa(m.une, s, une); this.revelar(s.texture, null, exposicion, vineta); }
    r.autoClear = auto;
  }
  revelar(textura, destino = null, exposicion = 1, vineta = .14) { this.pasa(this.m.revela, destino, { tC: textura, uExp: exposicion, uVin: vineta }); }
  empezarSuma() {
    if (!this.conSuma) { this.conSuma = true; this.suma.setSize(this.w, this.h); }
    const c = new THREE.Color(), a = this.r.getClearAlpha(); this.r.getClearColor(c);
    this.r.setRenderTarget(this.suma); this.r.setClearColor(0, 0); this.r.clear(); this.r.setClearColor(c, a);
  }
  liberar() { for (const t of [this.color, this.ao, this.ao2, this.a, this.b, this.suma, ...this.brillo]) t.dispose(); for (const k in this.m) this.m[k].dispose(); this.q.dispose(); }
}
