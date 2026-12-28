// Sustituto mínimo de la sala, con la interfaz del contrato: seis paneles en hexágono, sin adornos.
import * as THREE from 'three';

const PASO = Math.PI / 3, R = 6.1, ANCHO = 6.4, ALTO = 2.95, OJO = 1.46, Y = .31 + ALTO / 2;

export class Sala {
  constructor(renderer) { this.renderer = renderer; this.escena = new THREE.Scene(); this.camara = new THREE.PerspectiveCamera(60, 16 / 9, .1, 80); this.paneles = []; }
  async cargar(progreso = () => {}) {
    this.escena.background = new THREE.Color(0xd9d7d4);
    const piso = new THREE.Mesh(new THREE.CircleGeometry(12, 64), new THREE.MeshBasicMaterial({ color: 0xc4c2bf })); piso.rotation.x = -Math.PI / 2; this.escena.add(piso);
    for (let k = 0; k < 6; k++) {
      const g = new THREE.Group(), a = k * PASO;
      g.position.set(Math.sin(a) * R, Y, -Math.cos(a) * R); g.rotation.y = -a;
      const marco = new THREE.Mesh(new THREE.PlaneGeometry(ANCHO + .1, ALTO + .1), new THREE.MeshBasicMaterial({ color: 0x14161a }));
      const tela = new THREE.Mesh(new THREE.PlaneGeometry(ANCHO, ALTO), new THREE.MeshBasicMaterial({ color: 0x2b2f37, toneMapped: false }));
      marco.position.z = -.01; g.add(marco, tela); g.userData = { k, tela }; this.escena.add(g); this.paneles.push(g);
    }
    this.poner({ giro: 0, activo: 0, acercar: 0 }); progreso(1);
  }
  poner({ giro = 0, acercar = 0 }) {
    const a = giro * PASO, d = acercar * 2.6;
    this.camara.position.set(Math.sin(a) * d, OJO + acercar * (Y - OJO), -Math.cos(a) * d);
    this.camara.rotation.set(0, -a, 0);
  }
  pantalla(k, tex) {
    const m = this.paneles[k].userData.tela.material, i = tex.image, r = (i.videoWidth || i.width) / (i.videoHeight || i.height), q = ANCHO / ALTO;
    tex.repeat.set(Math.min(1, q / r), Math.min(1, r / q)); tex.offset.set((1 - tex.repeat.x) / 2, (1 - tex.repeat.y) / 2);
    m.map = tex; m.color.set(0xffffff); m.needsUpdate = true;
  }
  tocada(x, y) {
    const rayo = new THREE.Raycaster(); this.camara.updateMatrixWorld(); rayo.setFromCamera(new THREE.Vector2(x, y), this.camara);
    const h = rayo.intersectObjects(this.paneles.map(p => p.userData.tela))[0]; return h ? h.object.parent.userData.k : -1;
  }
  dibujar() { this.renderer.render(this.escena, this.camara); }
  tamano(w, h, dpr) {
    this.renderer.setPixelRatio(dpr); this.renderer.setSize(w, h, false);
    const a = w / h, horizontal = a > 1.5 ? 91 : a > 1 ? 80 : 56;
    this.camara.aspect = a; this.camara.fov = 2 * Math.atan(Math.tan(horizontal * Math.PI / 360) / a) * 180 / Math.PI;
    this.camara.updateProjectionMatrix();
  }
}
