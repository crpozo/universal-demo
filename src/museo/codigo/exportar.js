// Exportación cuadro a cuadro. No graba la pantalla: dibuja cada cuadro con calma y a la resolución pedida,
// así que el resultado es el mismo en un equipo rápido o en uno lento.
import { N_OBRAS, ASPECTO } from './nucleo/base.js';

const TAM = { '3840': 2160, '2560': 1440, '1920': 1080, '1280': 720 };
const espera = ms => new Promise(r => setTimeout(r, ms));
const nombre = (que, w, fps) => `mindfultech-${que === 'sala' ? 'recorrido' : 'obra-' + (que + 1)}-${w}p${fps}`.replace(`${w}p`, `${TAM[w]}p`);

async function codificador(w, h, fps, sale, falla) {
  const { Muxer, ArrayBufferTarget } = await import('mp4-muxer');
  const tasa = Math.round(w * h * fps * .32); // unos 80 Mbps en 4K a 30 cuadros
  for (const [codec, corto] of [['avc1.640034', 'avc'], ['avc1.640033', 'avc'], ['vp09.00.51.08', 'vp9']]) {
    const c = { codec, width: w, height: h, bitrate: tasa, framerate: fps, latencyMode: 'quality', ...(corto === 'avc' ? { avc: { format: 'avc' } } : {}) };
    const ok = await VideoEncoder.isConfigSupported(c).catch(() => null); if (!ok || !ok.supported) continue;
    const mux = new Muxer({ target: new ArrayBufferTarget(), video: { codec: corto, width: w, height: h, frameRate: fps }, fastStart: 'in-memory' });
    const enc = new VideoEncoder({ output: (p, m) => mux.addVideoChunk(p, m), error: falla }); enc.configure(c);
    return { enc, codec: corto, cierra: async () => { await enc.flush(); enc.close(); mux.finalize(); sale(new Blob([mux.target.buffer], { type: 'video/mp4' })); } };
  }
  return null;
}

// Recorre todos los cuadros. alCuadro recibe el número de cuadro cuando el lienzo ya está listo.
export async function recorre(motor, { que, ancho, fps, muestras, alCuadro, sigue = () => true }) {
  const n = Math.round(motor.duracion(que) * fps); motor.tamano(ancho, Math.round(ancho / ASPECTO)); motor.altoObra = Math.min(1440, TAM[ancho] || 1080);
  for (let i = 0; i < n && sigue(); i++) { motor.fotograma(que, i / fps, { muestras, fps }); await alCuadro(i, n); }
}

export async function panel({ motor, preparaSala, obra }) {
  const f = document.createElement('form'); f.id = 'exportar';
  const op = (id, et, xs, v) => `<label>${et}<select name="${id}">${xs.map(([a, b]) => `<option value="${a}"${String(a) === String(v) ? ' selected' : ''}>${b}</option>`).join('')}</select></label>`;
  f.innerHTML = '<h2>Exportar</h2>' + op('que', 'Contenido', [...Array.from({ length: N_OBRAS }, (_, k) => [k, 'Obra ' + (k + 1)]), ['sala', 'Paseo por la sala']], obra)
    + op('ancho', 'Resolución', [[3840, '4K, 3840 × 2160'], [2560, '2560 × 1440'], [1920, '1920 × 1080'], [1280, '1280 × 720']], 3840) + op('fps', 'Cuadros por segundo', [[24, 24], [30, 30], [60, 60]], 30)
    + op('muestras', 'Muestras por cuadro', [[8, '8, rápido'], [16, '16'], [32, '32, final'], [64, '64']], 32)
    + '<div class="f"><button type="button" class="p" data-a="video">Guardar video</button><button type="button" data-a="png">Guardar PNG</button></div><button type="button" data-a="cancelar" hidden>Cancelar</button><progress max="1" value="0" hidden></progress><output></output>';
  document.body.append(f); f.onsubmit = e => e.preventDefault();
  const b = Object.fromEntries([...f.querySelectorAll('button')].map(x => [x.dataset.a, x])), out = f.querySelector('output'), pro = f.querySelector('progress'), L = motor.r.domElement;
  const lee = () => ({ que: f.que.value === 'sala' ? 'sala' : +f.que.value, ancho: +f.ancho.value, fps: +f.fps.value, muestras: +f.muestras.value });
  L.style.cssText = 'width:min(100vw,177.78vh);height:auto;aspect-ratio:16/9;cursor:default';
  let vivo = false, t0 = 0;
  const listo = async que => { if (que === 'sala') { await preparaSala(); for (let k = 0; k < N_OBRAS; k++) await motor.cargar(k); } else await motor.cargar(que); };
  const muestra = async () => { const o = lee(); await listo(o.que); motor.tamano(1280, 720); motor.altoObra = 720; motor.fotograma(o.que, 3, { muestras: 8, fps: o.fps }); };
  const avance = async (i, n) => { const s = (performance.now() - t0) / 1000, r = s / (i + 1) * (n - i - 1); pro.value = (i + 1) / n; out.textContent = `Cuadro ${i + 1} de ${n}, ${r > 90 ? 'quedan ' + Math.round(r / 60) + ' min' : 'quedan ' + Math.round(r) + ' s'}`; await espera(0); };
  const baja = (blob, n) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = n; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); };
  const corre = async tarea => {
    vivo = true; t0 = performance.now(); pro.hidden = b.cancelar.hidden = false; b.video.disabled = b.png.disabled = true; f.querySelectorAll('select').forEach(s => s.disabled = true);
    try { const o = lee(); await listo(o.que); out.textContent = await tarea(o) } catch (e) { if (e.name !== 'AbortError') { console.error(e); out.textContent = 'No se pudo exportar: ' + e.message; } else out.textContent = ''; }
    vivo = false; pro.hidden = b.cancelar.hidden = true; b.video.disabled = !('VideoEncoder' in window); b.png.disabled = !window.showDirectoryPicker; f.querySelectorAll('select').forEach(s => s.disabled = false);
  };
  b.cancelar.onclick = () => { vivo = false; };
  b.video.onclick = () => corre(async o => {
    let blob, err; const c = await codificador(o.ancho, TAM[o.ancho], o.fps, x => blob = x, e => err = e);
    if (!c) throw new Error('este navegador no puede codificar video a esa resolución. Prueba con una menor o guarda PNG.');
    await recorre(motor, { ...o, sigue: () => vivo && !err, alCuadro: async (i, n) => {
      const v = new VideoFrame(L, { timestamp: Math.round(i * 1e6 / o.fps), duration: Math.round(1e6 / o.fps) }); c.enc.encode(v, { keyFrame: i % o.fps === 0 }); v.close();
      while (c.enc.encodeQueueSize > 3 && !err) await espera(4); await avance(i, n);
    } });
    if (err) throw err; if (!vivo) { c.enc.close(); return 'Exportación cancelada.'; }
    await c.cierra(); baja(blob, nombre(o.que, o.ancho, o.fps) + '.mp4'); return `Video listo, ${(blob.size / 1e6).toFixed(0)} MB.`;
  });
  b.png.onclick = () => corre(async o => {
    const dir = await window.showDirectoryPicker({ mode: 'readwrite' }), sub = await dir.getDirectoryHandle(nombre(o.que, o.ancho, o.fps), { create: true }); t0 = performance.now(); let hechos = 0;
    await recorre(motor, { ...o, sigue: () => vivo, alCuadro: async (i, n) => {
      const p = await new Promise(r => L.toBlob(r, 'image/png')), h = await sub.getFileHandle(String(i).padStart(5, '0') + '.png', { create: true }), w = await h.createWritable(); await w.write(p); await w.close(); hechos++; await avance(i, n);
    } });
    return vivo ? `${hechos} cuadros guardados.` : 'Exportación cancelada.';
  });
  b.video.disabled = !('VideoEncoder' in window); b.png.disabled = !window.showDirectoryPicker;
  if (b.png.disabled) b.png.title = 'Disponible en Chrome y Edge de escritorio';
  f.que.onchange = () => { if (!vivo) muestra(); };
  window.__museo.recorre = o => recorre(motor, o); window.__museo.listo = listo;
  await muestra();
}
