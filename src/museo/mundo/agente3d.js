// El agente de MindfulTech, el mismo de la oficina: acompaña a la guía y gana una capacidad en cada estación.
import * as THREE from 'three';
import { conSonda, nuevaSonda } from './mundo.js';
const { PI, sin, cos, min, atan2 } = Math, V = (...a) => new THREE.Vector3(...a);
const COLOR = [0x9aa6b5, 0x2fc4aa, 0x4f86e8, 0xe8a33a, 0x9a7bea, 0x2fc4aa];

export class Agente3D {
  constructor(mundo) {
    this.m = mundo; this.s = nuevaSonda(); this.g = new THREE.Group(); this.g.scale.setScalar(1.35); this.p = V(0, 1.6, 0); this.v = V(); const est = o => conSonda(new THREE.MeshPhysicalMaterial(o), this.s);
    const bl = est({ color: 0xf7f9f8, roughness: .22, clearcoat: 1, clearcoatRoughness: .1 }), vis = est({ color: 0x0c1212, roughness: .08, clearcoat: 1 }), osc = est({ color: 0x1b1f26, roughness: .4 }); this.luz = new THREE.MeshBasicMaterial({ color: COLOR[0], toneMapped: false }); this.col = est({ color: COLOR[0], roughness: .35, clearcoat: .6 });
    const pon = (geo, m, x, y, z, en = this.g) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); en.add(o); return o; };
    this.cab = new THREE.Group(); this.g.add(this.cab); pon(new THREE.SphereGeometry(.15, 36, 24), bl, 0, .13, 0, this.cab).scale.set(1, .9, .95); const vz = pon(new THREE.SphereGeometry(.125, 30, 16, 0, PI * 2, 0, PI * .5), vis, 0, .135, .045, this.cab); vz.rotation.x = PI / 2; vz.scale.set(1, .85, .72);
    pon(new THREE.LatheGeometry([[0, -.27], [.035, -.26], [.075, -.2], [.1, -.12], [.105, -.06], [.085, -.02], [.04, 0]].map(p => new THREE.Vector2(...p)), 32), bl, 0, 0, 0); pon(new THREE.TorusGeometry(.099, .011, 8, 36), this.col, 0, -.1, 0).rotation.x = PI / 2;
    this.ojos = new THREE.Group(); this.cab.add(this.ojos); for (const s of [-1, 1]) pon(new THREE.CapsuleGeometry(.011, .02, 6, 12), this.luz, s * .042, .145, .138, this.ojos);
    for (const s of [-1, 1]) { const e = pon(new THREE.CylinderGeometry(.045, .045, .03, 24), bl, s * .15, .13, 0, this.cab); e.rotation.z = PI / 2; pon(new THREE.TorusGeometry(.036, .006, 8, 26), this.luz, s * .167, .13, 0, this.cab).rotation.y = PI / 2; }
    // capacidades: manos, vista, voz e ideas
    this.cap = [new THREE.Group(), new THREE.Group(), new THREE.Group(), new THREE.Group()]; this.g.add(this.cap[0]); this.cab.add(this.cap[1], this.cap[2], this.cap[3]);
    for (const s of [-1, 1]) { const a = pon(new THREE.CapsuleGeometry(.02, .09, 6, 12), bl, s * .135, -.09, .03, this.cap[0]); a.rotation.set(-.5, 0, s * .35); pon(new THREE.SphereGeometry(.026, 14, 10), this.col, s * .155, -.145, .065, this.cap[0]); }
    pon(new THREE.TorusGeometry(.034, .006, 10, 28), this.luz, .042, .145, .142, this.cap[1]); pon(new THREE.CylinderGeometry(.012, .012, .05, 10), this.col, .11, .25, 0, this.cap[1]);
    pon(new THREE.TorusGeometry(.16, .007, 8, 30, PI), osc, 0, .13, 0, this.cap[2]); const b = pon(new THREE.CylinderGeometry(.004, .004, .12, 8), osc, -.12, .07, .09, this.cap[2]); b.rotation.set(PI / 2, 0, .5); pon(new THREE.SphereGeometry(.014, 10, 8), osc, -.08, .06, .15, this.cap[2]);
    pon(new THREE.CylinderGeometry(.005, .005, .09, 8), osc, 0, .30, 0, this.cap[3]); pon(new THREE.SphereGeometry(.018, 12, 10), this.luz, 0, .35, 0, this.cap[3]); this.nivel(0); mundo.escena.add(this.g);
  }
  /** n: estaciones recorridas en orden, de 0 a 6. */
  nivel(n) { this.n = n; this.cap.forEach((c, i) => { c.visible = n >= i + 2; }); this.meta = new THREE.Color(COLOR[Math.max(0, Math.min(5, n - 1))]); this.brinco = 1; }
  coloca(p) { this.p.copy(p); this.v.set(0, 0, 0); }
  avanzar(dt, h, meta, mira) {
    const k = 22, c = 7.5, a = this.tA ||= V(); a.copy(meta).sub(this.p).multiplyScalar(k).addScaledVector(this.v, -c); this.v.addScaledVector(a, dt); this.p.addScaledVector(this.v, dt); if (this.p.distanceTo(meta) > 9) this.coloca(meta);
    this.brinco = Math.max(0, this.brinco - dt * .9); this.g.position.copy(this.p); this.g.position.y += sin(h * 1.9) * .05 + sin(this.brinco * PI) * .28; const g = atan2(mira.x - this.p.x, mira.z - this.p.z); let d = ((g - this.g.rotation.y + PI) % (PI * 2) + PI * 2) % (PI * 2) - PI; this.g.rotation.y += d * min(1, dt * 5) + this.brinco * dt * 6.5; this.g.rotation.z = -this.v.x * .03; this.g.rotation.x = min(.3, Math.hypot(this.v.x, this.v.z) * .05);
    this.cab.rotation.x = Math.max(-.4, Math.min(.35, (this.p.y - mira.y) * .22)); const f = (h * .31) % 1; this.ojos.scale.y = f > .97 ? .15 : 1; this.luz.color.lerp(this.meta, min(1, dt * 4)); this.col.color.copy(this.luz.color); this.m.sondea(this.p.x, this.p.z, this.s, dt * 6);
  }
}
