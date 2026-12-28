#!/usr/bin/env python3
"""Montaje y exportación: cuadros + letreros + sonido.

  montaje.py --previa            renders/promo/provisional.mp4, con los cuadros a media resolución (cuadros-050)
  montaje.py                     las tres entregas y los subtítulos, en promo/entrega/
  montaje.py --solo-audio        cambia el sonido de las entregas sin volver a codificar la imagen (después de mezcla.py)
  montaje.py --ver 6.5 17 58.8   cuadros sueltos con sus letreros, en renders/promo/ver.jpg (--mudo: con subtítulos)

Los letreros, la frase final y los subtítulos salen de linea.json; la letra es Outfit (licencia OFL, promo/tipografia)."""
import argparse, json, os, subprocess, sys, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
A = os.path.dirname(os.path.abspath(__file__)); REN = os.path.join(os.path.dirname(A), 'cinematics/renders/promo'); L = json.load(open(f'{A}/linea.json')); FPS, N = L['fps'], round(L['fps'] * L['duracion']); ENT = f'{A}/entrega'
a = argparse.ArgumentParser(); a.add_argument('--previa', action='store_true'); a.add_argument('--solo-audio', action='store_true'); a.add_argument('--ver', type=float, nargs='*'); a.add_argument('--mudo', action='store_true'); a.add_argument('--cuadros', help='otra carpeta de cuadros'); a.add_argument('--salida', help='otra carpeta de entrega, para ensayos'); a.add_argument('--sigue', action='store_true', help='retoma desde la segunda vuelta de WhatsApp'); a.add_argument('--corto', type=int, help='solo los primeros K cuadros, para medir'); O = a.parse_args(); ENT = O.salida or ENT; N = O.corto or N
GRAF, TINTA, SUAVE = (24, 28, 36), (14, 13, 18), (76, 74, 85)                     # tinta y gris de los lineamientos de marca
LOGO, ANCHO_LOGO = f'{A}/marca/logo.png', 460                                        # el logo oficial, tal cual; las letras vienen de un original pequeño: no más de 460 pixeles
s3 = lambda x: float(np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)))
_f = {}
def letra(p, t):
    if (p, t) not in _f: _f[p, t] = ImageFont.truetype(f'{A}/tipografia/Outfit-{p}.ttf', t)
    return _f[p, t]
def renglon(txt, peso, tam, col, espacio=-.012):
    """Imagen RGBA de un renglón, con el espaciado algo cerrado de la web."""
    f = letra(peso, tam); x = 0.; pos = []
    for i, c in enumerate(txt): pos.append(x); x += f.getlength(txt[i:i + 2]) - (f.getlength(txt[i + 1]) if i + 1 < len(txt) else 0) + tam * espacio
    im = Image.new('RGBA', (int(x + tam * .6), int(tam * 1.5)), col + (0,)); d = ImageDraw.Draw(im); [d.text((p + tam * .06, tam * .12), c, font=f, fill=col + (255,)) for p, c in zip(pos, txt)]; return np.array(im), x
def logo():
    """Logo oficial, recortado a su contenido y reducido con el alfa premultiplicado. Nunca se amplía."""
    im = cv2.imread(LOGO, cv2.IMREAD_UNCHANGED)[..., [2, 1, 0, 3]].astype(np.float32); y, x = np.nonzero(im[..., 3] > 8); im = im[y.min():y.max() + 1, x.min():x.max() + 1]; k = min(1., ANCHO_LOGO / im.shape[1]); a_ = im[..., 3:] / 255; p = cv2.resize(np.dstack([im[..., :3] * a_, im[..., 3]]), None, fx=k, fy=k, interpolation=cv2.INTER_AREA); return np.dstack([p[..., :3] / np.maximum(p[..., 3:] / 255, 1e-3), p[..., 3]]).clip(0, 255).astype(np.uint8)
_c = {}
def cache(k, f):
    if k not in _c: _c[k] = f()
    return _c[k]
def pegar(x, im, px, py, op=1., sombra=0.):
    """Mezcla RGBA en (px, py) con precisión de subpixel vertical."""
    y0, x0 = int(np.floor(py)), int(np.floor(px)); fy = py - y0; h, w = im.shape[:2]
    if fy > 1e-3: im = cv2.warpAffine(im, np.float32([[1, 0, 0], [0, 1, fy]]), (w, h + 1), flags=cv2.INTER_LINEAR); h += 1
    a0, b0, a1, b1 = max(0, y0), max(0, x0), min(1080, y0 + h), min(1920, x0 + w)
    if a1 <= a0 or b1 <= b0 or op <= 0: return x
    q = im[a0 - y0:a1 - y0, b0 - x0:b1 - x0].astype(np.float32); al = q[..., 3:] / 255 * op; z = x[a0:a1, b0:b1].astype(np.float32); x[a0:a1, b0:b1] = np.clip(z * (1 - al) + q[..., :3] * al + .5, 0, 255).astype(np.uint8); return x
_yy, _xx = np.mgrid[0:1080, 0:1920].astype(np.float32); FRANJA = (np.clip(1 - _yy / 330, 0, 1) ** 1.3 * np.clip(1.15 - _xx / 2400, 0, 1))[..., None]; PIE = np.clip((_yy - 760) / 320, 0, 1)[..., None] ** 1.4
def oscurece(x, m, k): return x if k <= 0 else (x * (1 - m * k)).astype(np.uint8)
def entra(t, a, b, sube=.42, baja=.35): return s3((t - a) / sube) * (1 - s3((t - b + baja) / baja))
def letreros(x, t):
    for q in L['letreros']:
        a_, b_ = q['desde'], q['hasta']
        if not a_ - .05 < t < b_: continue
        im, an = cache(('l', q['texto']), lambda: renglon(q['texto'], 500, 72, (255, 255, 255))); x = oscurece(x, FRANJA, .62 * entra(t, a_ - .05, b_, .5)); pegar(x, im, 92, 52 + 16 * (1 - s3((t - a_) / .5)), entra(t, a_, b_))
    F = L['final']
    if t >= F['frase'][0]:
        for k, (t0, r), y, tam, col, esp in (('a', F['frase'], 280, 60, SUAVE, -.012), ('b', F['pregunta'], 360, 150, TINTA, -.025)):
            im, an = cache(k, lambda: renglon(r, 500, tam, col, esp)); pegar(x, im, 960 - an / 2 - tam * .06, y + 22 * (1 - s3((t - t0) / .55)), s3((t - t0) / .45))
        t0, _ = F['marca']; im = cache('logo', logo); e = s3((t - t0) / .5); pegar(x, im, 960 - im.shape[1] / 2, 652 + 14 * (1 - e), e)
    return x
def titulos():
    """Subtítulos (desde, hasta, texto) de toda la película."""
    return [tuple(q) for f in L['frases'] for q in f['subtitulos']]
def subtitulo(x, t):
    for a_, b_, r in titulos():
        if a_ - .04 <= t < b_ and not t >= L['final']['frase'][0]:                # al final la propia pantalla dice la frase
            def caja():
                im, an = renglon(r, 500, 60, (255, 255, 255), -.004); w, h = int(an + 76), 104; q = Image.new('RGBA', (w * 4, h * 4), GRAF + (0,)); ImageDraw.Draw(q).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), 30 * 4, fill=GRAF + (212,)); q = q.resize((w, h), Image.LANCZOS); q.alpha_composite(Image.fromarray(im[:h - 8]), (36, 7)); return np.array(q)
            im = cache(('s', r), caja); e = min(1, (t - a_ + .04) / .10) * min(1, (b_ - t) / .10); pegar(x, im, 960 - im.shape[1] / 2, 922, e)
    return x
def lee(d, k):
    for e in ('png', 'jpg'):
        r = f'{d}/{k:04d}.{e}'
        if os.path.exists(r): x = cv2.imread(r)[..., ::-1]; return x.copy() if x.shape[1] == 1920 else cv2.resize(x, (1920, 1080), interpolation=cv2.INTER_CUBIC)
    return np.full((1080, 1920, 3), 40, np.uint8)
def compone(d, k, mudo=False): x = letreros(lee(d, k), k / FPS); return subtitulo(x, k / FPS) if mudo else x
def srt():
    f = lambda t: f'{int(t // 3600):02d}:{int(t // 60) % 60:02d}:{int(t) % 60:02d},{round(t % 1 * 1000):03d}'; T = titulos(); open(f'{ENT}/MindfulTech_Promo.srt', 'w').write('\n'.join(f'{i + 1}\n{f(a_)} --> {f(min(b_, T[i + 1][0] - .04) if i + 1 < len(T) else b_)}\n{r}\n' for i, (a_, b_, r) in enumerate(T)))
COL = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']; VF = 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv'
def ff(*q): subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, q)], check=True)
def cuadros(d, mudas=(False,)):
    """Cuadros compuestos en orden, uno por versión pedida. Se leen una sola vez, varios a la vez."""
    from concurrent.futures import ThreadPoolExecutor
    def uno(k): x = letreros(lee(d, k), k / FPS); return [subtitulo(x.copy() if len(mudas) > 1 else x, k / FPS).tobytes() if m else x.tobytes() for m in mudas]
    uno(0); [subtitulo(np.zeros((1080, 1920, 3), np.uint8), (a_ + b_) / 2) for a_, b_, _ in titulos()]                    # deja hechos los letreros antes de repartir
    with ThreadPoolExecutor(4) as e:
        cola = []
        for k in range(N):
            cola.append(e.submit(uno, k))
            if len(cola) >= 12: yield cola.pop(0).result()
        while cola: yield cola.pop(0).result()
def tuberia(*sal): return subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(FPS), '-i', '-', *map(str, sal)], stdin=subprocess.PIPE)
def cierra(*ps):
    for p in ps: p.stdin.close()
    assert not any([p.wait() for p in ps]), 'ffmpeg falló'
MEZ = f'{REN}/audio/mezcla.wav'; AAC = ['-c:a', 'aac', '-ar', '48000', '-ac', '2']; META = ['-metadata', 'title=MindfulTech', '-metadata:s:a:0', 'language=spa', '-movflags', '+faststart']
X264 = 'aq-mode=3:aq-strength=0.9:deblock=-1,-1'
if __name__ == '__main__':
    os.makedirs(ENT, exist_ok=True); d = O.cuadros or (f'{REN}/cuadros-050' if O.previa else f'{REN}/cuadros')
    if O.ver is not None:
        f = [cv2.resize(compone(d, round(t * FPS), O.mudo), (960, 540), interpolation=cv2.INTER_AREA) for t in O.ver]; f += [f[0] * 0] * (len(f) % 2); cv2.imwrite(f'{REN}/ver.jpg', np.vstack([np.hstack(f[i:i + 2]) for i in range(0, len(f), 2)])[..., ::-1], [1, 92]); sys.exit()
    if O.previa:
        p = tuberia('-vf', 'scale=960:-2:flags=area,' + VF, '-c:v', 'libx264', '-crf', 23, '-preset', 'veryfast', *COL, f'{REN}/_v.mp4'); [p.stdin.write(x) for x, in cuadros(d)]; cierra(p); ff('-i', f'{REN}/_v.mp4', '-i', MEZ, '-c:v', 'copy', *AAC, '-b:a', '160k', '-shortest', *META, f'{REN}/provisional.mp4'); print(f'{REN}/provisional.mp4'); sys.exit()
    P, W_, M_ = (f'{ENT}/MindfulTech_Promo_{n}.mp4' for n in ('1080p', 'WhatsApp', 'Silent')); nulo = ['-f', 'lavfi', '-t', L['duracion'], '-i', 'anullsrc=r=48000:cl=stereo']
    if not O.solo_audio:
        falta = [k for k in range(N) if not any(os.path.exists(f'{d}/{k:04d}.{e}') for e in (('png', 'jpg') if O.cuadros else ('png',)))]
        if falta: sys.exit(f'faltan {len(falta)} cuadros, desde el {falta[0]}')
        t0 = time.time(); mide = lambda q: print(f'{q}: {time.time() - t0:.0f} s', flush=True); srt(); m = f'{REN}/maestro.mkv'; base = ['-vf', VF, '-r', FPS, '-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-preset', 'medium', '-g', 48, '-bf', 3, '-x264-params', X264, *COL]; what = ['-b:v', '1830k', '-maxrate', '4500k', '-bufsize', '6000k', '-passlogfile', f'{REN}/_w']
        if not O.sigue:
            # una sola lectura: de la versión limpia salen la de 1080p, la primera vuelta de WhatsApp y un maestro sin pérdida; de la otra, la muda
            a_ = tuberia(*base, '-crf', 16, '-maxrate', '11M', '-bufsize', '16M', f'{REN}/_p.mp4', *base, *what, '-pass', 1, '-an', '-f', 'null', '-', '-c:v', 'libx264rgb', '-crf', 0, '-preset', 'ultrafast', '-g', 48, m); b_ = tuberia(*base, '-crf', 18, '-maxrate', '8M', '-bufsize', '12M', f'{REN}/_s.mp4')
            for x, y in cuadros(d, (False, True)): a_.stdin.write(x); b_.stdin.write(y)
            cierra(a_, b_); mide('1080p, muda, primera vuelta de WhatsApp y maestro')
            for e in ('.log', '.log.mbtree'): os.replace(f'{REN}/_w-1{e}', f'{REN}/_w-0{e}')          # ffmpeg numera las notas por salida: en la primera vuelta era la segunda
        ff('-i', m, *base, *what, '-pass', 2, f'{REN}/_w.mp4'); mide('segunda vuelta de WhatsApp')
    ff('-i', f'{REN}/_p.mp4', '-i', MEZ, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', *AAC, '-b:a', '256k', '-t', L['duracion'], *META, P); ff('-i', f'{REN}/_w.mp4', '-i', MEZ, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', *AAC, '-b:a', '128k', '-t', L['duracion'], *META, W_)
    ff('-i', f'{REN}/_s.mp4', *nulo, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', *AAC, '-b:a', '32k', '-t', L['duracion'], *META, M_)
    for r in (P, W_, M_): print(os.path.basename(r), f'{os.path.getsize(r) / 1e6:.1f} MB', subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_name,width,height,r_frame_rate,nb_frames', '-of', 'csv=p=0', r], capture_output=True, text=True).stdout.split())
