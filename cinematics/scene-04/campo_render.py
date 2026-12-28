"""Render del campo de varillas de la obra 04: campo_render.py [escala] [muestras] [cuadros a,b,c | todos]
Deja renders/scene-04/campo<escala>/0000.npz (color, cobertura) ya sin ruido."""
import sys, os, time, json; A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, '..', 'shared')]
import numpy as np, estilo, campo; from placa import limpiar
from campo import *
D = os.path.join(estilo.RENDERS, 'scene-04')
# figuras simples que dan sombra: copas, diadema, soporte, micrófono y al final la esfera
def figuras():
    g = np.radians(24); q = lambda x, y, z: (A_[0] + x * np.cos(g) - y * np.sin(g), A_[1] + x * np.sin(g) + y * np.cos(g), z); an, zc = .079, .150; K = [(*q(s * an - .008, 0, zc), *q(s * an + .008, 0, zc), .034) for s in (-1, 1)]
    a = np.linspace(-.16, np.pi + .16, 9); p = [q(an * np.cos(t), 0, zc + .028 + .098 * np.sin(t)) for t in a]; K += [(*u, *v, .009) for u, v in zip(p, p[1:])]; K += [(*q(0, 0, 0), *q(0, 0, zc + .08), .006), (*q(-an - .01, -.04, zc - .02), *q(-an + .066, -.104, zc - .069), .005)]
    K += [(B_[0], B_[1], .084, B_[0], B_[1], .084, .060)]; return np.array(K, np.float64)
COL = np.array([np.array(estilo.lin('#FF9A2E')) * 2.7, np.array(estilo.AZUL) * 2.6 + np.array(estilo.CIAN) * .10])
def _luz(c, a, tam, w, col):
    c, a = np.array(c, float), np.array(a, float); f = a - c; f /= np.linalg.norm(f); u = np.cross(f, (0, 0, 1.)); u /= np.linalg.norm(u); v = np.cross(u, f); return np.stack([c, u * tam[0], v * tam[1], np.array(col) * w])
_clave = lambda q, I: _luz((-1.62 + .42 * q, .66 + .52 * q, 1.30 + .10 * q), (0, .1, 0), (.8, .62), 7.8 * I, (1, .945, .88))
LUZ = np.stack([_clave(0, 1), _luz((1.3, 1.9, 1.0), (.1, .1, 0), (1.6, .4), 6.5, (1, .78, .55))])
def fondo_z(W, H):
    import cv2; from placa import leer_exr; r = next((r for r in (f'{D}/placa.exr', f'{D}/placa-p.exr') if os.path.exists(r)), None)
    if not r: return np.full((H, W), 1e6, np.float32)
    z = leer_exr(r, lambda n: n == 'z')['z']; return cv2.resize(np.where(z > 0, z, 1e6).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
def cuadro_campo(i, W, H, S, cam, ZO=None):
    ZO = fondo_z(W, H) if ZO is None else ZO
    T = i / 24 % 8; V0 = np.array(cam['vista']); vi, P = np.linalg.inv(camara_en(T, V0)), np.array(cam['proyeccion']); import cv2; ZO = mover(ZO, planos(W, H, V0, P, T), cv2.INTER_NEAREST, 1e6).astype(np.float32); q, I = luz_en(T); L = LUZ.copy(); L[0] = _clave(q, I); foco = cam.get('foco', 1.27); e = [estado((i + (s + .5) / S * .5) / 24 % 8) for s in range(S)]; orb = []
    for s in range(S): a, b = nucleo((i + .25) / 24 % 8); orb.append(np.array(estilo.AZUL) * (.35 + 5.5 * b) + np.array(estilo.lin('#FF9A2E')) * .5 * a)
    HS = np.stack([x[0] for x in e]); G = 8; R, AL, NO, CO, FR = dibuja(W, H, vi, P, foco, cam.get('apertura', .004), HS, np.stack([x[1] for x in e]), np.stack([x[2] for x in e]), figuras(), np.array(orb), COL, L, S, 9781, arranque(W, H, vi, P, HS, G), G, ZO)
    return limpiar(R, AL, NO, 5), CO, FR
if __name__ == '__main__':
    a = sys.argv[1:]; esc = float(a[0]) if a else .5; S = int(a[1]) if len(a) > 1 else 6; W, H = round(estilo.PLACA[0] * esc / 2) * 2, round(estilo.PLACA[1] * esc); cam = json.load(open(f'{D}/camara.json')); q = range(192) if len(a) < 3 or a[2] == 'todos' else [int(x) for x in a[2].split(',')]; s = f'{D}/campo{H}'; os.makedirs(s, exist_ok=True); ZO = fondo_z(W, H); t0 = time.time()
    for n, i in enumerate(q):
        r = f'{s}/{i:04d}.npz'
        if os.path.exists(r) and 'todos' in a: continue
        t = time.time(); R, CO, FR = cuadro_campo(i, W, H, S, cam, ZO); np.savez(r + '.tmp.npz', c=R.astype(np.float16), a=(CO * 255).astype(np.uint8), d=(FR * 255).astype(np.uint8)); os.replace(r + '.tmp.npz', r)
        if n < 4 or n % 24 == 0: print(f'cuadro {i}: {time.time() - t:.2f} s; van {time.time() - t0:.0f} s', flush=True)
