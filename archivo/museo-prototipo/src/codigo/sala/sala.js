// La sala circular: muro, piso pulido, claraboya, banca y seis ventanas en el muro.
// La luz viene calculada de antemano en museo.bin (ver herramientas/luz/museo.c) en tres capas que aquí se
// regulan por separado: claraboya, foseado y brillo de las obras. Las medidas salen de ese mismo archivo.
import * as THREE from 'three';
import { TAU, N_OBRAS, ASPECTO, DUR, limita, mezcla, suave, color } from '../nucleo/base.js';
import { RUIDO, ENTRELAZADO } from '../nucleo/glsl.js';
import { particulas } from '../nucleo/particulas.js';
import { paseo } from './recorrido.js';

const PASO = TAU / N_OBRAS;
const CAPAS = ['muro', 'piso', 'techo', 'tiro', 'banca', 'jamba', 'dintel', 'alfeizar', 'canto'];

export function leerLuz(buf) {
  const h = new Float32Array(buf, 0, 64), n = h[16], mapas = {};
  if (h[0] !== 1 || n !== CAPAS.length) throw new Error('museo.bin no corresponde a esta versión de la sala');
  const [, R, H, HC, HS, RO, RC, W, AL, Y0, ZP, BI, BO, BH, BB, BR] = h;
  let o = 256;
  for (let i = 0; i < n; i++) {
    const w = h[17 + 2 * i], a = h[18 + 2 * i], t = new THREE.DataTexture(new Uint16Array(buf, o, w * a * 4), w, a, THREE.RGBAFormat, THREE.HalfFloatType);
    t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = THREE.MirroredRepeatWrapping; t.needsUpdate = true; mapas[CAPAS[i]] = t; o += w * a * 8;
  }
  return { m: { R, H, HC, HS, RO, RC, W, AL, Y0, ZP, BI, BO, BH, BB, BR }, mapas };
}

const VERT = /* glsl */`
attribute vec2 aLuz; varying vec3 vP, vN; varying vec2 vL; varying vec4 vE; uniform mat4 uEspejo;
void main() { vP = ( modelMatrix * vec4( position, 1. ) ).xyz; vN = normalize( mat3( modelMatrix ) * normal ); vL = aLuz; vE = uEspejo * vec4( vP, 1. ); gl_Position = projectionMatrix * viewMatrix * vec4( vP, 1. ); }`;
const LUZ = /* glsl */`
varying vec3 vP, vN; varying vec2 vL; varying vec4 vE;
uniform sampler2D uMapa, uBrillos; uniform vec2 uTam; uniform vec3 uCielo, uFose, uTinta, uAire; uniform float uObra;
${RUIDO}
vec3 capas( vec2 uv ) { // interpolación cúbica: el mapa es pequeño y así no se notan sus celdas
  vec2 p = uv * uTam - .5, i = floor( p ), f = p - i, g = 1. - f;
  vec2 w0 = g * g * g / 6., w1 = ( 4. - 3. * f * f * ( 2. - f ) ) / 6., w3 = f * f * f / 6., w2 = 1. - w0 - w1 - w3, s0 = w0 + w1, s1 = w2 + w3;
  vec2 a = ( i - .5 + w1 / s0 ) / uTam, b = ( i + 1.5 + w3 / s1 ) / uTam;
  return ( texture2D( uMapa, a ).rgb * s0.x + texture2D( uMapa, vec2( b.x, a.y ) ).rgb * s1.x ) * s0.y + ( texture2D( uMapa, vec2( a.x, b.y ) ).rgb * s0.x + texture2D( uMapa, b ).rgb * s1.x ) * s1.y;
}
vec3 luz( vec2 uv ) {
  vec3 c = capas( uv ); float s = atan( vP.x, - vP.z ) / ${TAU.toFixed(7)} * 6.;
  return c.r * uCielo + c.g * uFose + c.b * uObra * texture2D( uBrillos, vec2( ( s + .5 ) / 6., .5 ) ).rgb;
}
vec3 aire( vec3 c ) { return mix( uAire, c, exp( - length( vP - cameraPosition ) * .006 ) ); }
`;
const MURO = LUZ + /* glsl */`
void main() {
  vec3 c = uTinta * ( .992 + .016 * mfFbm( vP * 2.2 ) ) * luz( vL );
  gl_FragColor = vec4( aire( c ), clamp( vP.y / 8., 0., 1. ) );
}`;
const BANCA = LUZ + /* glsl */`
uniform float uAlto, uRadio;
void main() {
  vec3 V = normalize( cameraPosition - vP ), N = normalize( vN ), D = reflect( - V, N ), c = uTinta * luz( vL );
  float f = .04 + .96 * pow( 1. - max( dot( N, V ), 0. ), 5. );
  if ( D.y > 0. ) { vec3 q = vP + D * ( uAlto - vP.y ) / D.y; c += f * .55 * mix( vec3( .32 ) * uCielo * .12, uCielo * .2, smoothstep( uRadio + .9, uRadio - .9, length( q.xz ) ) ); }
  gl_FragColor = vec4( aire( c ), clamp( vP.y / 8., 0., 1. ) );
}`;
const PISO = LUZ + /* glsl */`
uniform sampler2D tEspejo; uniform vec2 uPxE; uniform float uR;
${ENTRELAZADO}
float junta( float d, float w ) { float a = fwidth( d ); return smoothstep( w + a, w, abs( d ) ) * min( 1., w * 2.5 / a ); }
void main() {
  float r = length( vP.xz ), an = atan( vP.x, - vP.z ), u = an / 6.2831853 * 12.;
  vec3 V = normalize( cameraPosition - vP ); float poro = mfFbm( vec3( vP.xz * .7, 1. ) ), fino = mfFbm( vec3( vP.xz * 9., 2. ) );
  vec3 base = uTinta * ( .955 + .06 * poro + .02 * fino ) * luz( vec2( u, min( r / uR, .995 ) ) );
  // juntas del piso: dos anillos y doce radios
  float rad = abs( fract( u ) - .5 ) / 12. * 6.2831853 * r, j = max( max( junta( r - 3.6, .0035 ), junta( r - 7.6, .0035 ) ), r > 3.6 ? junta( rad, .0035 ) : 0. );
  base *= 1. - .42 * j;
  // reflejo: más borroso cuanto más alto está lo reflejado, y estirado en vertical como en un piso pulido
  vec2 e = vE.xy / vE.w; float alto = textureLod( tEspejo, e, 4. ).a * 8., via = alto / max( V.y, .05 ), k = via / ( via + length( cameraPosition - vP ) );
  float ru = .03 * ( .75 + .5 * poro ), lod = log2( 1. + k * ru / uPxE.y * .55 ), g = mfIgn( gl_FragCoord.xy ) - .5; vec3 s = vec3( 0. ); float n = 0.;
  for ( int i = -4; i <= 4; i ++ ) { float y = ( float( i ) + g ) / 4., w = exp( - y * y * 1.6 ); s += min( textureLod( tEspejo, e + vec2( 0., y * k * ru * 2.4 ), lod ).rgb, vec3( 1.3 ) ) * w; n += w; }
  float f = ( .045 + .955 * pow( 1. - max( V.y, 0. ), 5. ) ) * ( 1. - .5 * j );
  gl_FragColor = vec4( aire( mix( base, s / n, clamp( f * .92, 0., 1. ) ) ), 1. );
}`;

export class Sala {
  constructor(motor, buf) {
    this.motor = motor; this.r = motor.r; motor.sala = this;
    const { m, mapas } = leerLuz(buf); this.m = m; this.exposicion = 1;
    this.escena = new THREE.Scene(); this.escena.background = new THREE.Color(0xdfe1e2);
    this.cam = new THREE.PerspectiveCamera(40, 1, .1, 60); this.camE = this.cam.clone();
    this.espejo = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, samples: 0 });
    this.brillos = new THREE.WebGLRenderTarget(N_OBRAS, 1, { type: THREE.HalfFloatType, depthBuffer: false }); this.brillos.texture.wrapS = THREE.RepeatWrapping;
    this.u = {
      uBrillos: { value: this.brillos.texture }, uCielo: { value: new THREE.Color() }, uFose: { value: new THREE.Color() }, uObra: { value: 1 },
      uAire: { value: new THREE.Color(0xd9dee2) }, uEspejo: { value: new THREE.Matrix4() }, tEspejo: { value: this.espejo.texture }, uPxE: { value: new THREE.Vector2() },
    };
    this.construir(m, mapas);
  }
  material(mapa, frag, tinta, extra = {}, o = {}) {
    return new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: frag, uniforms: { ...this.u, uMapa: { value: mapa }, uTam: { value: new THREE.Vector2(mapa.image.width, mapa.image.height) }, uTinta: { value: new THREE.Color(tinta) }, ...extra }, ...o });
  }
  construir(m, mapas) {
    const { R, H, HC, HS, RO, RC, W, AL, Y0, ZP, BI, BO, BH, BB, BR } = m, S = this.escena, blanco = 0xEDEDEB;
    const pon = (g, mat) => { const o = new THREE.Mesh(g, mat); o.frustumCulled = false; S.add(o); return o; };
    // superficie a partir de una rejilla: f(i,j) devuelve posición, normal y lugar en el mapa de luz
    const malla = () => ({ p: [], n: [], l: [], i: [] });
    const rejilla = (g, nu, nv, f, alReves) => {
      const b = g.p.length / 3;
      for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const [p, n, l] = f(i / nu, j / nv); g.p.push(...p); g.n.push(...n); g.l.push(...l); }
      for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = b + j * (nu + 1) + i, c = a + nu + 1; alReves ? g.i.push(a, a + 1, c, a + 1, c + 1, c) : g.i.push(a, c, a + 1, a + 1, c, c + 1); }
    };
    const hecha = g => { const b = new THREE.BufferGeometry(); b.setAttribute('position', new THREE.Float32BufferAttribute(g.p, 3)); b.setAttribute('normal', new THREE.Float32BufferAttribute(g.n, 3)); b.setAttribute('aLuz', new THREE.Float32BufferAttribute(g.l, 2)); b.setIndex(g.i); return b; };
    const DOS = { side: THREE.DoubleSide }, u30 = a => Math.abs(a) / (Math.PI / 6);

    // muro con seis aberturas
    const te = Math.asin(W / 2 / R), muro = malla(), zc = x => Math.sqrt(R * R - x * x);
    for (let k = 0; k < N_OBRAS; k++) {
      const c = k * PASO, tira = (a0, a1, y0, y1, nu) => rejilla(muro, nu, 1, (u, v) => {
        const a = mezcla(a0, a1, u), y = mezcla(y0, y1, v), s = Math.sin(c + a), q = -Math.cos(c + a);
        return [[s * R, y, q * R], [-s, 0, -q], [u30(a), y / (H + HC)]];
      });
      for (const s of [-1, 1]) tira(s * PASO / 2, s * te, 0, H + HC, 10);
      for (const [y0, y1] of [[0, Y0], [Y0 + AL, H + HC]]) for (const s of [-1, 1]) tira(0, s * te, y0, y1, 12);
    }
    pon(hecha(muro), this.material(mapas.muro, MURO, blanco, {}, DOS));

    // hueco de cada ventana y marco de aluminio
    const jamba = malla(), dintel = malla(), alfeizar = malla(), z0 = zc(W / 2), marcos = [];
    this.paneles = [];
    for (let k = 0; k < N_OBRAS; k++) {
      const s = Math.sin(k * PASO), c = Math.cos(k * PASO), al = (x, y, z) => [x * c + z * s, y, x * s - z * c]; // local a mundo
      for (const d of [-1, 1]) {
        rejilla(jamba, 4, 1, (u, v) => [al(d * W / 2, Y0 + v * AL, mezcla(z0, ZP, u)), al(-d, 0, 0), [u, v]]);
        for (const [g, y, n] of [[dintel, Y0 + AL, -1], [alfeizar, Y0, 1]]) rejilla(g, 16, 1, (u, v) => { const x = d * u * W / 2; return [al(x, y, mezcla(zc(x), ZP, v)), [0, n, 0], [u, v]]; });
      }
      const p = new THREE.Mesh(new THREE.PlaneGeometry(W, AL), new THREE.ShaderMaterial({
        uniforms: { t: { value: null }, uOn: { value: 0 } }, vertexShader: 'varying vec2 vUv; varying float vY; void main() { vUv = uv; vec4 w = modelMatrix * vec4( position, 1. ); vY = w.y; gl_Position = projectionMatrix * viewMatrix * w; }',
        fragmentShader: 'uniform sampler2D t; uniform float uOn; varying vec2 vUv; varying float vY; void main() { gl_FragColor = vec4( mix( vec3( .02, .022, .026 ), texture2D( t, vUv ).rgb, uOn ), vY / 8. ); }',
      }));
      p.position.set(...al(0, Y0 + AL / 2, ZP)); p.rotation.y = -k * PASO; p.userData.obra = k; S.add(p); this.paneles.push(p);
      for (const [x, y, w, h] of [[0, AL / 2 - .018, W, .036], [0, -AL / 2 + .018, W, .036], [-W / 2 + .018, 0, .036, AL], [W / 2 - .018, 0, .036, AL]]) marcos.push([k, x, y, w, h]);
    }
    const nicho = mapa => this.material(mapa, MURO, blanco, {}, DOS);
    pon(hecha(jamba), nicho(mapas.jamba)); pon(hecha(dintel), nicho(mapas.dintel)); pon(hecha(alfeizar), nicho(mapas.alfeizar));
    const metal = new THREE.ShaderMaterial({
      uniforms: this.u, vertexShader: 'varying vec3 vP, vN; void main() { vP = ( modelMatrix * vec4( position, 1. ) ).xyz; vN = mat3( modelMatrix ) * normal; gl_Position = projectionMatrix * viewMatrix * vec4( vP, 1. ); }',
      fragmentShader: `varying vec3 vP, vN; uniform vec3 uCielo, uFose; ${RUIDO} void main() { vec3 D = reflect( normalize( vP - cameraPosition ), normalize( vN ) ); float v = mfRuido( vP * vec3( 260., 8., 260. ) ); vec3 c = ( uCielo * .055 * smoothstep( -.4, .9, D.y ) + uCielo * .02 + uFose * .03 ) * ( .8 + .35 * v ); gl_FragColor = vec4( c, vP.y / 8. ); }`,
    });
    for (const [k, x, y, w, h] of marcos) { const o = new THREE.Mesh(new THREE.BoxGeometry(w + .001, h + .001, .05), metal), p = this.paneles[k]; o.position.copy(p.localToWorld(new THREE.Vector3(x, y, .02))); o.rotation.copy(p.rotation); S.add(o); }
    this.paneles.forEach(p => p.updateMatrixWorld());

    // techo, tiro de la claraboya y ranura de luz junto al muro
    const anillo = (r0, r1, y, n) => { const g = malla(); for (let k = 0; k < 12; k++) { const a0 = k * PASO / 2; rejilla(g, 12, 6, (u, v) => { const a = a0 + u * PASO / 2, r = mezcla(r0, r1, v); return [[Math.sin(a) * r, y, -Math.cos(a) * r], [0, n, 0], [k % 2 ? 1 - u : u, v]]; }); } return hecha(g); };
    const cilindro = (r, y0, y1, n) => { const g = malla(); for (let k = 0; k < 12; k++) { const a0 = k * PASO / 2; rejilla(g, 12, 1, (u, v) => { const a = a0 + u * PASO / 2, s = Math.sin(a), c = -Math.cos(a); return [[s * r, mezcla(y0, y1, v), c * r], [s * n, 0, c * n], [k % 2 ? 1 - u : u, v]]; }); } return hecha(g); };
    pon(anillo(RO, RC, H, -1), this.material(mapas.techo, MURO, blanco, {}, DOS));
    pon(cilindro(RO, H, H + HS, -1), this.material(mapas.tiro, MURO, blanco, {}, DOS));
    pon(cilindro(RC, H, H + HC, 1), this.material(mapas.canto, MURO, blanco, {}, DOS));
    const lampara = (que, g, y) => { const o = pon(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: this.u, vertexShader: 'varying vec3 vP; void main() { vP = ( modelMatrix * vec4( position, 1. ) ).xyz; gl_Position = projectionMatrix * viewMatrix * vec4( vP, 1. ); }', fragmentShader: `varying vec3 vP; uniform vec3 ${que}; void main() { gl_FragColor = vec4( ${que} * ${que === 'uCielo' ? '.21 * ( 1. - .1 * smoothstep( 0., ' + RO.toFixed(2) + ', length( vP.xz ) ) )' : '.16'}, 1. ); }` })); o.rotation.x = Math.PI / 2; o.position.y = y; };
    lampara('uCielo', new THREE.CircleGeometry(RO, 96), H + HS); lampara('uFose', new THREE.RingGeometry(RC - .02, R + .02, 96), H + HC);

    // banca: anillo con cantos redondeados que flota sobre una base oscura
    const perfil = [], b = .055, arco = (cx, cy, a0, s0, s1) => { for (let i = 0; i <= 6; i++) { const a = a0 + i / 6 * Math.PI / 2; perfil.push([cx + b * Math.cos(a), cy + b * Math.sin(a), Math.cos(a), Math.sin(a), mezcla(s0, s1, i / 6)]); } };
    const e = b / (BH - BB), f = b / (BO - BI);
    perfil.push([BO, BB, 1, 0, 0]); arco(BO - b, BH - b, 0, 1 - e, 1 + f); arco(BI + b, BH - b, Math.PI / 2, 2 - f, 2 + e); perfil.push([BI, BB, -1, 0, 3]);
    const banca = malla();
    for (let k = 0; k < 12; k++) for (let j = 0; j + 1 < perfil.length; j++) rejilla(banca, 14, 1, (u, v) => { const a = (k + u) * PASO / 2, s = Math.sin(a), c = -Math.cos(a), [r, y, nr, ny, l] = perfil[j + v]; return [[s * r, y, c * r], [s * nr, ny, c * nr], [k % 2 ? 1 - u : u, l / 3]]; });
    pon(hecha(banca), this.material(mapas.banca, BANCA, blanco, { uAlto: { value: H + HS }, uRadio: { value: RO } }, DOS));
    const oscuro = new THREE.MeshBasicMaterial({ color: color('grafito').multiplyScalar(.5), side: THREE.DoubleSide });
    for (const r of [BO - BR, BI + BR]) { const o = pon(new THREE.CylinderGeometry(r, r, BB + .02, 96, 1, true), oscuro); o.position.y = BB / 2; }

    // piso
    const piso = new THREE.CircleGeometry(R + .25, 160); piso.setAttribute('aLuz', piso.getAttribute('uv').clone());
    this.piso = pon(piso, this.material(mapas.piso, PISO, 0xC9CBCC, { uR: { value: R } })); this.piso.rotation.x = -Math.PI / 2;

    this.polvo = particulas({ cantidad: 260, tam: .008, periodo: DUR * N_OBRAS, opacidad: .35, tinte: new THREE.Color(0xffffff), semilla: 5, camino: `float a = s.x * 6.2831853, r = ${RO.toFixed(1)} * sqrt( s.y ) * 1.1; return vec3( sin( a ) * r, mix( ${(H + .6).toFixed(1)}, .4, v ), cos( a ) * r );` });
    S.add(this.polvo);

    // promedio de color de cada obra, para teñir la sala con ella
    this.medidor = new THREE.ShaderMaterial({ depthTest: false, uniforms: Object.fromEntries(this.paneles.map((_, k) => ['t' + k, { value: null }])), vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4( position.xy, 0., 1. ); }',
      fragmentShader: this.paneles.map((_, k) => `uniform sampler2D t${k};`).join('') + 'varying vec2 vUv; void main() { int k = int( vUv.x * 6. ); vec3 c = vec3( 0. ); vec2 m = vec2( .5 );' + this.paneles.map((_, k) => `if ( k == ${k} ) c = textureLod( t${k}, m, 12. ).rgb;`).join('') + 'gl_FragColor = vec4( c, 1. ); }' });
  }
  // Pone la cámara. En pantallas angostas abre el lente para que la obra siempre quepa de frente.
  poner(p, aspecto, cam = this.cam) {
    const s = Math.sin(p.az), c = -Math.cos(p.az), d = this.m.ZP - Math.max(p.r, 0);
    const cabe = Math.atan(this.m.W * .56 / Math.min(d, 9) / aspecto) * 360 / Math.PI;
    cam.position.set(s * p.r, p.y, c * p.r); cam.up.set(0, 1, 0); cam.lookAt(s * this.m.R + (p.dx || 0) * c, p.my + (p.dy || 0), c * this.m.R - (p.dx || 0) * s);
    cam.aspect = aspecto; cam.fov = Math.min(82, Math.max(p.fov, cabe)); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); return cam;
  }
  visible(k, t) {
    if (t !== undefined) this.poner(paseo(t), this.motor.principal.w / this.motor.principal.h);
    const f = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(this.cam.projectionMatrix, this.cam.matrixWorldInverse));
    return [-1, -.5, 0, .5, 1].some(x => [-.5, .5].some(y => f.containsPoint(this.paneles[k].localToWorld(new THREE.Vector3(x * this.m.W / 2, y * this.m.AL, 0)))));
  }
  // Las luces de la sala bajan al acercarse a una obra y suben al alejarse.
  luces(p) {
    const c = suave((p.r + 1.5) / 4.6);
    this.u.uCielo.value.setRGB(1, .985, .96).multiplyScalar(mezcla(6.6, 5.6, c)); this.u.uFose.value.setRGB(1, .97, .93).multiplyScalar(mezcla(6.2, 5.2, c)); this.u.uObra.value = mezcla(1.4, 1.9, c);
    this.exposicion = mezcla(.92, 1.08, c);
  }
  dibujar(T, { pose = paseo(T), antes = null, obturador = .5, peso = 0, dx = 0, dy = 0 } = {}) {
    const { r, motor, escena, cam } = this, tub = motor.principal;
    this.poner(pose, tub.w / tub.h); this.luces(pose);
    if (peso) { const e = cam.projectionMatrix.elements; e[8] += dx * 2 / tub.w; e[9] += dy * 2 / tub.h; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); }
    this.polvo.userData.actualizar(((T % 72) + 72) % 72, tub.h);
    motor.obras.forEach((o, k) => { const t = o && o.lienzo ? o.lienzo.texture : null, u = this.paneles[k].material.uniforms; u.t.value = t; u.uOn.value = t ? o.ver : 0; this.medidor.uniforms['t' + k].value = t; });
    tub.pasa(this.medidor, this.brillos, {});
    // reflejo del piso: la misma sala vista desde debajo del suelo
    const e = this.camE, w = Math.max(2, tub.w >> 1), h = Math.max(2, tub.h >> 1); if (this.espejo.width !== w || this.espejo.height !== h) { this.espejo.setSize(w, h); this.u.uPxE.value.set(1 / w, 1 / h); }
    const a = new THREE.Vector3(0, 0, -1).applyQuaternion(cam.quaternion).add(cam.position), up = new THREE.Vector3(0, 1, 0).applyQuaternion(cam.quaternion);
    e.position.set(cam.position.x, -cam.position.y, cam.position.z); e.up.set(up.x, -up.y, up.z); e.lookAt(a.x, -a.y, a.z); e.updateMatrixWorld(); e.projectionMatrix.copy(cam.projectionMatrix); e.projectionMatrixInverse.copy(cam.projectionMatrixInverse);
    this.u.uEspejo.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(e.projectionMatrix).multiply(e.matrixWorldInverse);
    this.piso.visible = this.polvo.visible = false; r.setRenderTarget(this.espejo); r.render(escena, e); this.piso.visible = this.polvo.visible = true;
    tub.dibujar(escena, cam, { antes: peso ? null : antes, obturador, destello: .3, umbral: 1.1, exposicion: this.exposicion, vineta: .1, peso });
  }
  vp() { return new THREE.Matrix4().multiplyMatrices(this.cam.projectionMatrix, this.cam.matrixWorldInverse); }
  tocada(x, y) { const c = new THREE.Raycaster(); c.setFromCamera(new THREE.Vector2(x, y), this.cam); const h = c.intersectObjects(this.paneles)[0]; return h ? h.object.userData.obra : -1; }
}
