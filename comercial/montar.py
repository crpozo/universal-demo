#!/usr/bin/env python3
"""Une cuadros, gráficos y sonido.
  montar.py --final        entrega/MindfulTech_Comercial_1080p.mp4, _WhatsApp.mp4 (1280x720, menos de 16 MB), _Silent.mp4 (con subtítulos en la imagen) y .srt; al final los mide
  montar.py --maqueta      maqueta.mp4 (960x540, con audio/mezcla.wav y las frases como subtítulos) y maqueta_con_texto.mp4 (con el plano y la frase debajo)"""
import argparse, json, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(f'{A}/tiempos.json')); FPS = T['fps']; N = round(T['duracion'] * FPS); G = f'{A}/graficos'
a = argparse.ArgumentParser(); a.add_argument('--mudo', type=float, nargs='*', help='cuadros sueltos de la versión muda, en tmp/mudo.jpg'); a.add_argument('--maqueta', action='store_true'); a.add_argument('--final', action='store_true'); a.add_argument('--corto', type=int, help='solo los primeros K cuadros, para ensayar; sale en tmp/ensayo'); O = a.parse_args()
VF = 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv'
def capa(x, k):
    """Pone los gráficos del cuadro k sobre la imagen (BGR)."""
    r = f'{G}/capa/{k:04d}.png'
    if not os.path.exists(r): return x
    q = cv2.imread(r, -1).astype(np.float32); al = q[..., 3:] / 255; q = np.dstack([q[..., :3] * al, al]); h, w = x.shape[:2]
    if w != 1920: q = cv2.resize(q, (w, h), interpolation=cv2.INTER_AREA)
    return np.clip(x * (1 - q[..., 3:]) + q[..., :3] + .5, 0, 255).astype(np.uint8)
F1, F2 = (ImageFont.truetype(f'{A}/letra/Outfit-{p}.ttf', s) for p, s in ((500, 22), (400, 20)))
def pie(k):
    """Franja de revisión: plano, segundo y frase."""
    t = k / FPS; n = [p for p, q in T['planos'] if t >= q - 1e-4][-1]; f = next((q['texto'] for q in T['frases'].values() if q['entra'] <= t <= q['sale']), ''); im = Image.new('RGB', (960, 80), (14, 13, 18)); d = ImageDraw.Draw(im); d.text((16, 10), f'{n}   {int(t // 60)}:{t % 60:04.1f}', font=F1, fill=(105, 199, 185))
    i = f.rfind(' ', 0, len(f) // 2 + 8); y = [f] if d.textlength(f, F2) < 760 else [f[:i], f[i + 1:]]; [d.text((180, 10 + 28 * j), r, font=F2, fill=(255, 255, 255)) for j, r in enumerate(y)]; return np.array(im)[..., ::-1]
def tubo(w, h, sal, *x): return subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(FPS), '-i', '-', '-vf', VF, *map(str, x), '-movflags', '+faststart', sal], stdin=subprocess.PIPE)
def subtitulos(largo=42):
    """Renglones de hasta 42 letras, cortados en la puntuación cuando se puede, con el momento de cada palabra."""
    o = []
    for f in T['frases'].values():
        P = f['texto'].split(); W = [q[1] for q in f['palabras']]; g = []; ini = 0; flojas = set('en de un una la el los las a al que y por con tu su te lo se es para mas más cada del'.split())
        while ini < len(P):
            fin_ = ini + 1
            while fin_ < len(P) and len(' '.join(P[ini:fin_ + 1])) <= largo and not (P[fin_ - 1][-1] in '.?…' or P[fin_ - 1].endswith('?»,') or P[fin_][0] in '«¿' or P[fin_ - 1][-1] in ',;:' and len(' '.join(P[ini:fin_])) > 22): fin_ += 1
            cierra = P[fin_ - 1][-1] in '.?…,;:' or fin_ < len(P) and P[fin_][0] in '«¿'
            while not cierra and fin_ < len(P) and fin_ - ini > 2 and P[fin_ - 1].lower() in flojas: fin_ -= 1       # no terminar un renglón en «de», «que», «la»...
            if not cierra and fin_ < len(P):
                nexo = [k for k in range(ini + 3, fin_ + 1) if k < len(P) and P[k].lower() in ('y', 'para', 'que', 'con') and P[k - 1].lower() not in flojas and len(' '.join(P[ini:k])) >= 16]; resto = next((k for k in range(fin_, len(P)) if P[k][-1] in '.?…,;:'), len(P) - 1) - fin_ + 1
                nexo += [k for k in range(ini + 3, fin_) if P[k - 1][-1] in ',;:' and len(' '.join(P[ini:k])) >= 16]
                if nexo: fin_ = max(nexo)                                              # mejor cortar en una coma o antes de «y», «para» o «que»
                elif resto == 1 and fin_ - ini > 4: fin_ -= 2                         # y no dejar una palabra sola
                while fin_ - ini > 2 and P[fin_ - 1].lower() in flojas: fin_ -= 1
            g.append((ini, fin_)); ini = fin_
        while len(g) > 1 and g[-1][1] - g[-1][0] == 1 and len(' '.join(P[g[-2][0]:g[-1][1]])) <= largo + 8: g[-2:] = [(g[-2][0], g[-1][1])]
        for k, (a, b) in enumerate(g): o.append([W[a] - .05, (W[b] - .06) if k + 1 < len(g) else f['sale'] + .25, ' '.join(P[a:b])])
    for x, y in zip(o, o[1:]): x[1] = min(x[1], y[0] - .04)
    return o
CALLA = [('F2', None), ('F14', None), ('F21', None)]                                 # frases que ya están escritas en la pantalla
ARRIBA = {'1c': 60, '3c': 40, '5d': 48, '6a': 48}; ABAJO = {'2d': 974, '3b': 974}               # dónde va el subtítulo cuando su sitio normal está ocupado
def rotulos():
    """Subtítulos de la versión muda: los mismos del .srt, menos lo que la imagen ya dice."""
    F = T['frases']; q19 = [w for w in F['F20']['palabras'] if w[0] == 'cuanto'][0][1], [w for w in F['F20']['palabras'] if w[0] == 'tengas'][0][1]; o = []
    for a, b, r in subtitulos():
        m = (a + b) / 2
        if any(F[f]['entra'] - .1 <= m <= F[f]['sale'] + .3 for f, _ in CALLA) or q19[0] - .1 < m < q19[1] - .1: continue
        o.append((a, b, r.replace('«', '')))
    return o
F3 = ImageFont.truetype(f'{A}/letra/Outfit-500.ttf', 192); _r = {}
def rotulo(r):
    if r not in _r:
        an = F3.getlength(r) / 4; w, h = int(an + 64), 82; im = Image.new('RGBA', (w * 4, h * 4), (14, 13, 18, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), 48, fill=(14, 13, 18, 214)); d.text((128, h * 2 + 6), r, font=F3, fill=(255, 255, 255, 255), anchor='lm'); q = np.array(im.resize((w, h), Image.LANCZOS)).astype(np.float32); _r[r] = np.dstack([q[..., 2::-1], q[..., 3:] / 255])
    return _r[r]
def con_rotulo(x, k, L):
    t = k / FPS
    for a, b, r in L:
        if a <= t < b:
            n = [p for p, q in T['planos'] if t >= q - 1e-4][-1]; y = ARRIBA.get(n, ABAJO.get(n, 940)); q = rotulo(r); e = x.shape[1] / 1920; q = q if e == 1 else cv2.resize(q, None, fx=e, fy=e, interpolation=cv2.INTER_AREA); y = round(y * e); h, w = q.shape[:2]; x0 = x.shape[1] // 2 - w // 2; al = q[..., 3:] * min(1, (t - a + .04) / .1, (b - t) / .1); x = x.copy(); z = x[y:y + h, x0:x0 + w]; x[y:y + h, x0:x0 + w] = (z * (1 - al) + q[..., :3] * al + .5).astype(np.uint8)
    return x
if O.maqueta:
    d = f'{A}/cuadros-050'; falta = [k for k in range(0, N, 2) if not os.path.exists(f'{d}/{k:04d}.jpg')]
    if falta: sys.exit(f'faltan {len(falta)} cuadros, desde el {falta[0]}')
    # en la maqueta la imagen va a 12 por segundo y los gráficos, a 24
    cv2.setNumThreads(1); uno = lambda k: capa(cv2.imread(f'{d}/{k:04d}.jpg' if os.path.exists(f'{d}/{k:04d}.jpg') else f'{d}/{k - 1:04d}.jpg'), k); x = ('-c:v', 'libx264', '-preset', 'veryfast', '-crf', 23); p, q = tubo(960, 540, f'{A}/maqueta.mp4', *x), tubo(960, 620, f'{A}/maqueta_con_texto.mp4', *x); cola = []
    with ThreadPoolExecutor(4) as e:
        L = rotulos()
        def saca(): j, y = cola.pop(0); y = y.result(); p.stdin.write(con_rotulo(y, j, L).tobytes()); q.stdin.write(np.vstack([y, pie(j)]).tobytes())
        for k in range(N):
            cola.append((k, e.submit(uno, k)))
            if len(cola) >= 16: saca()
        while cola: saca()
    [z.stdin.close() for z in (p, q)]; assert not any([z.wait() for z in (p, q)]); [subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{A}/{n}.mp4', '-i', f'{A}/audio/mezcla.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-t', str(T['duracion']), '-movflags', '+faststart', f'{A}/tmp/{n}.mp4'], check=True) and os.replace(f'{A}/tmp/{n}.mp4', f'{A}/{n}.mp4') for n in ('maqueta', 'maqueta_con_texto')]; print('maqueta lista')

if O.final:
    N = O.corto or N; T['duracion'] = N / FPS if O.corto else T['duracion']; d = f'{A}/cuadros'; falta = [k for k in range(N) if not os.path.exists(f'{d}/{k:04d}.png')]; E = f'{A}/tmp/ensayo' if O.corto else f'{A}/entrega'; os.makedirs(E, exist_ok=True)
    if falta: sys.exit(f'faltan {len(falta)} cuadros, desde el {falta[0]}')
    h = lambda t: f'{int(t // 3600):02d}:{int(t // 60) % 60:02d}:{int(t) % 60:02d},{round(t % 1 * 1000) % 1000:03d}'; open(f'{E}/MindfulTech_Comercial.srt', 'w').write('\n'.join(f'{i + 1}\n{h(a_)} --> {h(b_)}\n{r}\n' for i, (a_, b_, r) in enumerate(subtitulos())))
    COL = ('-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv'); X = ('-c:v', 'libx264', '-profile:v', 'high', '-preset', 'medium', '-g', 48, '-bf', 3, '-x264-params', 'aq-mode=3:aq-strength=0.9:deblock=-1,-1', *COL); cv2.setNumThreads(1); cola = []
    p = tubo(1920, 1080, f'{A}/tmp/_p.mp4', *X, '-crf', 16, '-maxrate', '11M', '-bufsize', '16M'); m = tubo(1920, 1080, f'{A}/tmp/_s.mp4', *X, '-crf', 18, '-maxrate', '8M', '-bufsize', '12M'); L = rotulos(); [rotulo(r) for *_, r in L]
    def uno(k): x = capa(cv2.imread(f'{d}/{k:04d}.png'), k); return x.tobytes(), con_rotulo(x, k, L).tobytes()
    def saca(): x, y = cola.pop(0).result(); p.stdin.write(x); m.stdin.write(y)
    with ThreadPoolExecutor(4) as e:
        for k in range(N):
            cola.append(e.submit(uno, k))
            if len(cola) >= 12: saca()
        while cola: saca()
    [z.stdin.close() for z in (p, m)]; assert not any([z.wait() for z in (p, m)]), 'ffmpeg falló'
    ff = lambda *q: subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, q)], check=True); M = f'{A}/audio/mezcla.wav'; fin = ('-t', T['duracion'], '-metadata', 'title=MindfulTech', '-metadata:s:a:0', 'language=spa', '-movflags', '+faststart'); bv = int((15.2e6 * 8 / T['duracion'] - 192e3) / 1000)
    ff('-i', f'{A}/tmp/_p.mp4', '-i', M, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-ar', 48000, '-ac', 2, '-b:a', '256k', *fin, f'{E}/MindfulTech_Comercial_1080p.mp4'); w = ('-vf', 'scale=1280:720:flags=lanczos', *X, '-pix_fmt', 'yuv420p', '-b:v', f'{bv}k', '-maxrate', f'{bv * 3}k', '-bufsize', f'{bv * 4}k', '-passlogfile', f'{A}/tmp/_w')
    ff('-i', f'{A}/tmp/_p.mp4', *w, '-pass', 1, '-an', '-f', 'null', '-'); ff('-i', f'{A}/tmp/_p.mp4', '-i', M, '-map', '0:v', '-map', '1:a', *w, '-pass', 2, '-c:a', 'aac', '-ar', 48000, '-ac', 2, '-b:a', '192k', *fin, f'{E}/MindfulTech_Comercial_WhatsApp.mp4')
    ff('-i', f'{A}/tmp/_s.mp4', '-f', 'lavfi', '-t', T['duracion'], '-i', 'anullsrc=r=48000:cl=stereo', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '32k', *fin, f'{E}/MindfulTech_Comercial_Silent.mp4')
    for n in ('1080p', 'WhatsApp', 'Silent'):
        r = f'{E}/MindfulTech_Comercial_{n}.mp4'; q = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,width,height,nb_frames,duration', '-of', 'csv=p=0', r], capture_output=True, text=True).stdout.split(); s_ = subprocess.run(['ffmpeg', '-nostats', '-hide_banner', '-i', r, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; s_ = s_[s_.rindex('Summary'):]; print(n, f'{os.path.getsize(r) / 1e6:.1f} MB', q, 'LUFS', s_.split('I:')[1].split()[0], 'pico', s_.split('Peak:')[1].split()[0], 'mal: faltan cuadros' if str(N) not in q[0] else 'completo')
if O.mudo:
    L = rotulos(); f = [cv2.resize(con_rotulo(capa(cv2.imread(f'{A}/tmp/plano/{round(t * FPS):04d}.png') if os.path.exists(f'{A}/tmp/plano/{round(t * FPS):04d}.png') else np.full((1080, 1920, 3), 110, np.uint8), round(t * FPS)), round(t * FPS), L), (640, 360), interpolation=cv2.INTER_AREA) for t in O.mudo]; f += [f[0] * 0] * (-len(f) % 3); cv2.imwrite(f'{A}/tmp/mudo.jpg', np.vstack([np.hstack(f[i:i + 3]) for i in range(0, len(f), 3)]), [1, 90])
