#!/usr/bin/env python3
"""Exporta el video de una obra a partir de scene-0N/componer.py.

  exportar.py N            exports/obra-0N.mp4 (1920x1080), obra-0N-m.mp4 (1280x720) y obra-0N.webp (póster). En la cola: pesado.
  exportar.py N --previa   renders/scene-0N/previa.mp4 a 960x540, rápido
  exportar.py N --hoja     renders/scene-0N/hoja.jpg, un cuadro por segundo (con --previa, a media resolución: 10 s)
  exportar.py N --cuadro 40   renders/scene-0N/cuadro-040.png a tamaño completo
  exportar.py N --corto 48    igual que el final pero con 48 cuadros, a renders/scene-0N/; no toca exports/
  Opciones: --procesos 4, --crf 17, --franja (marca en la hoja el recorte 2,2:1 del museo)

componer.py define `cuadro(i)` (imagen lineal, o uint8 ya revelada), `EXPOSICION` y opcionalmente `POSTER` (número de cuadro).
Se importa una sola vez y se reparte entre procesos: carga las placas al importar, no dentro de cuadro()."""
import os, sys, time, subprocess, importlib.util, argparse
a = argparse.ArgumentParser(); a.add_argument('obra', type=int); a.add_argument('--previa', action='store_true'); a.add_argument('--hoja', action='store_true'); a.add_argument('--franja', action='store_true')
a.add_argument('--cuadro', type=int); a.add_argument('--corto', type=int, help='solo los primeros K cuadros, para medir'); a.add_argument('--procesos', type=int, default=4); a.add_argument('--crf', type=float, default=18); a.add_argument('--x264', default='aq-mode=3:aq-strength=0.9:deblock=-1,-1'); a.add_argument('--modulo', help='otro componer.py, para pruebas'); a.add_argument('--salida', help='otra carpeta de exports')
A = a.parse_args(); os.environ['COMP_ESCALA'] = '.5' if A.previa else '1'
os.environ['NUMBA_CACHE_DIR'] = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'renders', 'cache_numba')   # caché propia: la que dejan otros scripts puede no abrirse aquí
os.environ['NUMBA_THREADING_LAYER'] = 'workqueue'                          # OpenMP mata a los hijos si componer.py ya usó numba antes del fork
if A.procesos > 1: os.environ['NUMBA_NUM_THREADS'] = '1'                      # un hilo por proceso rinde más que cuatro hilos en uno
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, estilo, comp
if A.procesos > 1: cv2.setNumThreads(1)
from multiprocessing import get_context, shared_memory
NOM = f'obra-{A.obra:02d}'; ESC = os.path.join(estilo.RAIZ, f'scene-{A.obra:02d}'); REN = os.path.join(estilo.RENDERS, f'scene-{A.obra:02d}'); EXP = A.salida or (REN if A.corto else estilo.EXPORTS); TOTAL = min(A.corto or estilo.N, estilo.N)
W, H = comp.SALIDA

def cargar():
    r = A.modulo or os.path.join(ESC, 'componer.py'); sys.path.insert(0, os.path.dirname(os.path.abspath(r))); s = importlib.util.spec_from_file_location('componer', r); m = importlib.util.module_from_spec(s); sys.modules['componer'] = m; s.loader.exec_module(m); return m

def hacer(M, i):
    x = M.cuadro(i)
    if x.dtype != np.uint8:
        if not np.isfinite(x).all(): print(f'AVISO: cuadro {i} con valores no finitos', flush=True); x = np.nan_to_num(x, nan=0, posinf=100, neginf=0)
        x = comp.revelar(x, getattr(M, 'EXPOSICION', 0))
    return x if x.shape[:2] == (H, W) else cv2.resize(x, (W, H), interpolation=cv2.INTER_AREA)

def obrero(M, nom, cuadros, ini, fin, hueco):
    m = shared_memory.SharedMemory(nom); B = np.ndarray((hueco, H, W, 3), np.uint8, m.buf)
    try:
        while True:
            t = cuadros.get()
            if t is None: break
            i, k = t; B[k] = hacer(M, i); fin.put((i, k, None))
    except BaseException:
        import traceback; fin.put((-1, 0, traceback.format_exc()))
    del B; m.close(); fin.close(); fin.join_thread(); os._exit(0)

def recorrer(M, lista):
    """Genera (i, imagen) en orden, con memoria acotada. fork comparte las placas ya cargadas entre procesos."""
    if A.procesos <= 1 or len(lista) < 3:
        for i in lista: yield i, hacer(M, i)
        return
    c = get_context('fork'); n = A.procesos; hueco = n * 3; m = shared_memory.SharedMemory(create=True, size=hueco * H * W * 3); B = np.ndarray((hueco, H, W, 3), np.uint8, m.buf); cu, fi = c.Queue(), c.Queue()
    ps = [c.Process(target=obrero, args=(M, m.name, cu, None, fi, hueco), daemon=True) for _ in range(n)]; [p.start() for p in ps]
    try:
        pend = list(lista); listos = {}; libres = list(range(hueco)); sig = 0
        while sig < len(lista):
            while libres and pend: cu.put((pend.pop(0), libres.pop()))
            while lista[sig] not in listos:
                try: i, k, e = fi.get(timeout=5)
                except Exception:
                    if any(p.exitcode not in (None, 0) for p in ps): raise SystemExit('un proceso murió (¿memoria?): prueba con --procesos 2')
                    continue
                if e: raise SystemExit(e)
                listos[i] = k
            k = listos.pop(lista[sig]); yield lista[sig], B[k].copy(); libres.append(k); sig += 1
        [cu.put(None) for _ in ps]
    finally:
        for p in ps: p.terminate()
        del B; m.close(); m.unlink()

COL = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
def codificar(maestro, sal, crf, maxr, w):
    """H.264 desde el maestro sin pérdida. Codifica un segundo de más antes y después (el bucle repetido) y luego recorta por cuadros clave:
    así x264 trata el cierre como cualquier otro corte, en lugar de gastar menos en el final, que nadie referencia."""
    G = estilo.FPS; vueltas = '2' if TOTAL == estilo.N else '0'; ini, n = (TOTAL - G, TOTAL + 2 * G) if TOTAL == estilo.N else (0, TOTAL); tmp = sal + '.tmp.mp4'
    vf = f'trim=start_frame={ini}:end_frame={ini + n},setpts=N/({G}*TB),scale={w}:-2:flags=lanczos+accurate_rnd+full_chroma_int:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv'
    def corre(*a):
        p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', *a]); _, e, u = os.wait4(p.pid, 0); p.returncode = os.waitstatus_to_exitcode(e)
        if p.returncode: raise SystemExit('ffmpeg falló')
        return u.ru_utime + u.ru_stime
    t = time.time(); cpu = corre('-stream_loop', vueltas, '-i', maestro, '-vf', vf, '-r', str(G), '-an', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', str(crf), '-maxrate', f'{maxr}M', '-bufsize', f'{maxr * 1.5:.0f}M',
        '-g', str(G), '-keyint_min', str(G), '-sc_threshold', '0', '-bf', '3', '-x264-params', A.x264, *COL, tmp)
    if TOTAL == estilo.N: corre('-ss', '1', '-i', tmp, '-map', '0:v', '-c', 'copy', '-frames:v', str(estilo.N), *COL, '-movflags', '+faststart', tmp + '2.mp4'); os.remove(tmp); os.replace(tmp + '2.mp4', sal)
    else: corre('-i', tmp, '-c', 'copy', '-movflags', '+faststart', tmp + '2.mp4'); os.remove(tmp); os.replace(tmp + '2.mp4', sal)
    q = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=profile,width,height,pix_fmt,color_range,color_space,color_transfer,color_primaries,nb_frames,start_time,duration,bit_rate', '-of', 'default=nk=0:nw=1', sal], capture_output=True, text=True).stdout.split()
    print(os.path.relpath(sal, estilo.RAIZ), f'{os.path.getsize(sal) / 1e6:.1f} MB, {time.time() - t:.0f} s de reloj, {cpu:.0f} s de CPU |', *q, flush=True)

def leer(r, w, h):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', r, '-vf', f'scale={w}:{h}:flags=area:in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE); o = []
    while len(b := p.stdout.read(w * h * 3)) == w * h * 3: o.append(np.frombuffer(b, np.uint8).reshape(h, w, 3))
    p.wait(); return o

def saltos(r, mini):
    """Cuánto cambia el ERROR de compresión de un cuadro al siguiente: aísla el golpe de nitidez de los cuadros clave del movimiento real."""
    v = leer(r, 480, 270)
    if len(v) != len(mini): print(f'AVISO: {os.path.basename(r)} tiene {len(v)} cuadros'); return
    e = [a.astype(np.float32) - b for a, b in zip(v, mini)]; d = [float(np.abs(e[i] - e[(i + 1) % len(e)]).mean()) for i in range(len(e))]; k = [d[i] for i in range(estilo.FPS - 1, len(e) - 1, estilo.FPS)]
    print(f'golpe de compresión: cierre {d[-1]:.2f}, otros cuadros clave {np.mean(k) if k else 0:.2f}, resto {np.median(d):.2f}')

def verificar(r, refs):
    """Decodifica los cuadros de referencia como lo hace un navegador (bt709, rango limitado) y los compara con los que salieron de revelar()."""
    for i, a in refs.items():
        h, w = a.shape[:2]; q = subprocess.run(['ffmpeg', '-v', 'error', '-i', r, '-vf', f'select=eq(n\\,{i}),scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=rgb24', '-frames:v', '1', '-f', 'rawvideo', '-'], capture_output=True).stdout
        if len(q) != h * w * 3: print(f'AVISO: no pude leer el cuadro {i} de {r}'); continue
        d = np.frombuffer(q, np.uint8).reshape(h, w, 3).astype(np.float32) - a; print(f'color cuadro {i}: sesgo RGB {np.round(d.mean((0, 1)), 2)}, error medio {np.abs(d).mean():.2f}, PSNR {10 * np.log10(255 ** 2 / max((d ** 2).mean(), 1e-9)):.1f} dB')

def main():
    t0 = time.time(); M = cargar(); os.makedirs(REN, exist_ok=True); os.makedirs(EXP, exist_ok=True); t1 = time.time(); print(f'placas y módulo: {t1 - t0:.1f} s', flush=True)
    if A.cuadro is not None:
        r = os.path.join(REN, f'cuadro-{A.cuadro:03d}.png'); cv2.imwrite(r, hacer(M, A.cuadro)[..., ::-1]); print(r, f'{time.time() - t1:.1f} s'); return
    if A.hoja:
        fs = []
        for i, x in recorrer(M, list(range(0, estilo.N, estilo.FPS))):
            x = cv2.resize(x, (960, 540), interpolation=cv2.INTER_AREA).copy()
            if A.franja: q = round((540 - 960 / 2.2) / 2); x[q - 1:q + 1] = x[539 - q:541 - q] = (255, 60, 60)
            fs.append(x)
        r = os.path.join(REN, 'hoja.jpg'); cv2.imwrite(r, np.vstack([np.hstack(fs[k:k + 2]) for k in range(0, 8, 2)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); print(r, f'{time.time() - t1:.1f} s'); return
    r1 = os.path.join(REN, 'previa.mp4') if A.previa else os.path.join(EXP, NOM + '.mp4'); r2 = os.path.join(EXP, NOM + '-m.mp4'); mae = os.path.join(REN, 'maestro-previa.mkv' if A.previa else 'maestro.mkv')
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(estilo.FPS), '-i', '-', '-c:v', 'libx264rgb', '-qp', '0', '-preset', 'ultrafast', '-g', '24', mae + '.tmp.mkv'], stdin=subprocess.PIPE); minis = []
    pos = getattr(M, 'POSTER', 0) % estilo.N; mini = lambda x: cv2.resize(x, (480, 270), interpolation=cv2.INTER_AREA).astype(np.float32); ant = pri = None; dif = []; quem = 0; refs = {}
    for i, x in recorrer(M, list(range(TOTAL))):
        ff.stdin.write(x.tobytes()); y = mini(x); minis.append(y); quem = max(quem, float((x.min(-1) > 250).mean()))
        if ant is None: pri = y
        else: dif.append(float(np.abs(y - ant).mean()))
        ant = y
        if i in (0, TOTAL // 2, TOTAL - 1): refs[i] = x.copy(); cv2.imwrite(os.path.join(REN, f'ref-{i:03d}.png'), x[..., ::-1])
        if i == pos and not A.previa:
            q = os.path.join(EXP, NOM + '.png'); cv2.imwrite(q, x[..., ::-1]); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', q, '-c:v', 'libwebp', '-quality', '86', '-compression_level', '6', '-preset', 'photo', os.path.join(EXP, NOM + '.webp')], check=True); os.remove(q)
        if i % 48 == 47: print(f'cuadro {i + 1}/{TOTAL}, {(time.time() - t1) / (i + 1):.2f} s por cuadro', flush=True)
    ff.stdin.close()
    if ff.wait(): raise SystemExit('ffmpeg falló')
    os.replace(mae + '.tmp.mkv', mae); print(f'{TOTAL} cuadros compuestos en {time.time() - t1:.0f} s de reloj; maestro sin pérdida {os.path.getsize(mae) / 1e6:.0f} MB', flush=True)
    if A.previa: codificar(mae, r1, 20, 5, W)
    else:
        codificar(mae, r1, A.crf, 9, W); mb = os.path.getsize(r1) * 8 / 1e6 / (TOTAL / estilo.FPS)
        if mb < 5 and TOTAL == estilo.N:                                       # escena sencilla: sube la calidad hasta entrar en los 5 a 10 Mbps del contrato
            q = max(8, A.crf - max(1, 6 * np.log2(6 / max(mb, .5)))); print(f'{mb:.1f} Mbps: por debajo de 5, repito con crf {q:.1f}'); codificar(mae, r1, round(float(q), 1), 9, W)
        codificar(mae, r2, A.crf + 3.5, 4, 1280)
    saltos(r1, minis)
    verificar(r1, refs)
    if TOTAL < estilo.N: print(f'clip corto: no se mide el cierre del bucle; total {time.time() - t0:.0f} s'); return
    # Por bloques de 30x30 (120 px reales): un apagón local se pierde en el promedio del cuadro entero
    blo = lambda a, b: np.abs((a - b).reshape(9, 30, 16, 30, 3).mean((1, 3, 4))).max(); lo = [float(blo(minis[i], minis[(i + 1) % TOTAL])) for i in range(TOTAL)]; o = sorted(range(TOTAL), key=lambda i: -lo[i])[:3]
    print(f'salto local (el peor bloque): cierre {lo[-1]:.1f}, mediana {np.median(lo):.1f}; mayores: ' + ', '.join(f'{i}→{(i + 1) % TOTAL} {lo[i]:.1f}' for i in o) + ('  ← REVISAR: parpadeo' if lo[o[0]] > 3 * np.median(lo) + 1 else ''))
    c = float(np.abs(ant - pri).mean()); med, mx = float(np.median(dif)), max(dif); print(f'bucle: 191→0 = {c:.3f}; cuadros seguidos: mediana {med:.3f}, máximo {mx:.3f} (en {int(np.argmax(dif))}) → {"cierra bien" if c <= max(mx, med * 1.6) + .02 else "SALTO EN EL CIERRE"}')
    if mx > max(6 * med, .5): print(f'AVISO: cambio brusco entre los cuadros {int(np.argmax(dif))} y {int(np.argmax(dif)) + 1}')
    print(f'píxeles por encima de 250: {quem * 100:.2f} % en el peor cuadro{" (límite 1 %)" if quem > .01 else ""}; total {time.time() - t0:.0f} s')
if __name__ == '__main__': main()
