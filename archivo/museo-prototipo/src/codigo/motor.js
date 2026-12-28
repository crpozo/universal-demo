// Une todo: dibuja una obra o la sala en cualquier segundo y sabe hacerlo en calidad de exportación.
import * as THREE from 'three';
import { DUR, ASPECTO, N_OBRAS, vuelta, azar } from './nucleo/base.js';
import { activarSombras } from './nucleo/sombras.js';
import { Tuberia } from './nucleo/tuberia.js';
import { OBRAS } from './obras/indice.js';

export class Motor {
  constructor(lienzo, { msaa = 4, altoObra = 720, conservar = false } = {}) {
    const r = this.r = new THREE.WebGLRenderer({ canvas: lienzo, antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: conservar });
    r.toneMapping = THREE.NoToneMapping; r.setPixelRatio(1); r.info.autoReset = false;
    activarSombras(r);
    this.principal = new Tuberia(r, { msaa });
    this.estudio = new Tuberia(r, { msaa }); // compartida por las seis obras cuando se ven colgadas
    this.camObra = new THREE.PerspectiveCamera(30, ASPECTO, .5, 90);
    this.obras = Array(N_OBRAS).fill(null); this.cargas = Array(N_OBRAS).fill(null);
    this.altoObra = altoObra; this.sala = null; this._vp = new THREE.Matrix4();
  }
  // Prepara los shaders sin congelar la página y recién entonces deja la obra disponible.
  cargar(k) {
    return this.cargas[k] ||= OBRAS[k]().then(async m => {
      const o = m.crear({ renderer: this.r, numero: k }); o.lienzo = null; o.ver = 1; o.actualizar(0, 720); this._camara(o, 0);
      this.r.setRenderTarget(this.estudio.color); await this.r.compileAsync(o.escena, this.camObra); return this.obras[k] = o;
    });
  }
  lienzoDe(k) {
    const o = this.obras[k], h = this.altoObra, w = Math.round(h * ASPECTO);
    if (!o.lienzo) { o.lienzo = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); o.lienzo.texture.anisotropy = 8; }
    else if (o.lienzo.height !== h) o.lienzo.setSize(w, h);
    return o.lienzo;
  }
  // La cámara de una obra y dónde estaba un instante antes, para el desenfoque de movimiento.
  _camara(o, t, antes) { const c = this.camObra; c.aspect = ASPECTO; o.camara(vuelta(t), c); c.updateProjectionMatrix(); c.updateMatrixWorld(); if (antes) antes.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); return c; }
  // Obra en vivo. Con destino nulo se revela directo en la pantalla.
  obra(k, t, destino = null) {
    const o = this.obras[k], tub = destino ? this.estudio : this.principal, T = vuelta(t);
    if (destino) tub.ajustar(destino.width, destino.height);
    this._camara(o, t - 1 / 48, this._vp); const c = this._camara(o, t); o.actualizar(T, tub.h);
    tub.dibujar(o.escena, c, { ...(o.optica ? o.optica(T) : {}), antes: this._vp, obturador: 1 }, destino);
  }
  colgar(k, t) { if (this.obras[k]) this.obra(k, t, this.lienzoDe(k)); }

  tamano(w, h) { this.r.setSize(w, h, false); this.principal.ajustar(w, h); }

  // Cuadro final. Promedia submuestras con la cámara, la luz y el reloj apenas movidos: de ahí salen el borde
  // limpio, la profundidad de campo, la sombra blanda y el movimiento con obturador de 180 grados.
  // que: número de obra (0 a 5) o 'sala'. Siempre da la misma imagen para el mismo segundo.
  fotograma(que, t, { muestras = 16, fps = 30, obturador = .5 } = {}) {
    const tub = this.principal, abierto = obturador / fps; let exp = 1, vin = .14;
    if (que === 'sala') for (let k = 0; k < N_OBRAS; k++) if (this.sala.visible(k, t)) this.colgar(k, t);
    tub.empezarSuma();
    for (let i = 0; i < muestras; i++) {
      const u = (i + .5) / muestras, v = (i * .6180339887 + .5) % 1, x = (i * .7548776662 + .5) % 1 - .5, y = (i * .5698402910 + .5) % 1 - .5, ti = t + (u - .5) * abierto;
      if (que === 'sala') { this.sala.dibujar(ti, { peso: 1 / muestras, dx: x, dy: y }); exp = this.sala.exposicion; continue; }
      const o = this.obras[que], c = this._camara(o, ti), T = vuelta(ti), op = o.optica ? o.optica(T) : {}; o.actualizar(T, tub.h);
      const p = c.projectionMatrix.elements; p[8] += x * 2 / tub.w; p[9] += y * 2 / tub.h;
      if (op.apertura) { // disco de la lente: se mueve la cámara y se corrige el encuadre en el plano de foco
        const g = i * 2.3999632, r = Math.sqrt(v), tan = Math.tan(c.fov * Math.PI / 360), a = op.apertura * 2 * op.foco * tan, dx = Math.cos(g) * r * a, dy = Math.sin(g) * r * a;
        c.translateX(dx); c.translateY(dy); c.updateMatrixWorld(); p[8] -= dx / (op.foco * tan * ASPECTO); p[9] -= dy / (op.foco * tan);
      }
      c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
      const s = o.luz && o.luz.shadow, base = s && s.radius; if (s) s.radius = Math.floor(base) + azar(i) * .99;
      tub.dibujar(o.escena, c, { ...op, apertura: 0, peso: 1 / muestras });
      if (s) s.radius = base;
      exp = op.exposicion ?? 1; vin = op.vineta ?? .14;
    }
    tub.revelar(tub.suma.texture, null, exp, vin);
  }
  duracion(que) { return que === 'sala' ? DUR * N_OBRAS : DUR; }
}
