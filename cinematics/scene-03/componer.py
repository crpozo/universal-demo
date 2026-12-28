"""Obra 03, Ve. Una lámina de luz azul recorre la mesa; lo que ya pasó queda entendido: puntos que siguen la superficie real,
contornos de cada cosa y las líneas de los documentos marcadas. Los datos por píxel (posición, normal, identidad) se sacaron
a través de la lente, así que el dibujo de luz también se refracta en el vidrio."""
import os, sys, json; AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, '..', 'shared'))
from comp import *; from comp import _J, _f; from placa import leer_exr
EXPOSICION = .35; D = os.path.join(RENDERS, 'scene-03'); SESGO = .16              # la lámina entra un poco girada
_r = os.path.join(D, 'placa.exr'); _r = _r if os.path.exists(_r) and not os.environ.get('PRUEBA') else os.path.join(D, 'placa-p.exr')
p = Placa(_r); H, W = p.alto, p.ancho; ids = json.load(open(f'{D}/datos-ids.json')); TR = sorted(n for n in p.nombres if n.startswith('azul_'))

def _datos():
    q = lambda m: next(v for v in leer_exr(f'{D}/datos-{m}.exr').values() if v.ndim == 3)[..., :3]
    P, Nn, I = q('pos') - 10, q('nor') - 2, q('ide'); vale = (np.abs(P).max(-1) < 9.9); h, w = vale.shape; k = np.rint(I[..., 0] * 100).astype(np.int32)
    Nn /= np.maximum(np.linalg.norm(Nn, axis=-1, keepdims=True), 1e-6); P[~vale] = 50; bien = lambda n: np.isin(k, [v for a, v in ids.items() if a.split('.')[0] == n])
    mesa, muro = bien('mesa'), bien('muro') | ~vale; papel = np.isin(k, [ids[n] for n in ('papel_a', 'papel_b', 'papel_c', 'plano')]); marco = np.isin(k, [v for a, v in ids.items() if a.split('.')[0] in ('aro', 'reten', 'base', 'vastago')])
    # huella del píxel en el mundo, para suavizar los puntos sin parpadeo
    hue = np.minimum(np.linalg.norm(P - np.roll(P, 1, 1), axis=-1), np.linalg.norm(P - np.roll(P, -1, 1), axis=-1)); hue = np.clip(hue, 1e-5, .004)
    eje = np.argmax(np.abs(Nn) * np.array([.92, .92, 1.1]), -1); u = np.where(eje == 0, P[..., 1], P[..., 0]); v = np.where(eje == 2, P[..., 1], P[..., 2]); g, r = .0125, .00175
    d = np.hypot(u - np.rint(u / g) * g, v - np.rint(v / g) * g); pt = np.clip((r - d) / np.maximum(hue * 1.4, 2e-4) + .5, 0, 1) * ~muro * ~marco
    # contornos: cambio de objeto, o arista viva
    G = np.where(np.isin(k, [v for a, v in ids.items() if a.startswith('maqueta')]), 900, k); G = np.where(marco, 901, np.where(muro, ids['mesa'], G)); fino = np.zeros((h, w), np.float32)
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        a, b = np.roll(G, (dy, dx), (0, 1)), G; e = (a != b) & (a != 901) & (b != 901); q2 = np.roll(k, (dy, dx), (0, 1)); ar = ((np.roll(Nn, (dy, dx), (0, 1)) * Nn).sum(-1) < .55) & (a == b) & (a != 901) & ~mesa & ~papel
        fino = np.maximum(fino, np.maximum(e, ar * .55))
    fino[:3] = fino[-3:] = 0; fino[:, :3] = fino[:, -3:] = 0; fino = cv2.dilate(fino.astype(np.float32), np.ones((3, 3), np.uint8)) if w > 3000 else fino.astype(np.float32)
    # el contorno toma la posición del objeto de encima, no la del fondo
    tinta = np.where(papel, np.clip(I[..., 2], 0, 1), 0); s = P[..., 0] + SESGO * P[..., 1]; arriba = np.clip(Nn[..., 2], 0, 1); luz = np.where(muro | marco, .0, .30 + .70 * arriba)
    esc = lambda a, i=cv2.INTER_AREA: _f(cv2.resize(a.astype(np.float32), (W, H), interpolation=i))
    # la lámina se evalúa a la resolución de los datos y luego se promedia: el filo no se dentella
    m = max(1, round(w / W)); s2, l2 = _f(cv2.resize(_f(s), (W * m, H * m), interpolation=cv2.INTER_NEAREST)), _f(cv2.resize(_f(luz), (W * m, H * m), interpolation=cv2.INTER_NEAREST)); hu = _f(cv2.resize(_f(hue), (W * m, H * m), interpolation=cv2.INTER_NEAREST))
    return dict(s=s2, luz=l2, hue=hu, m=m, sm=esc(np.minimum(s, 3), cv2.INTER_NEAREST), pt=esc(pt), fino=esc(fino), tinta=esc(tinta), papel=esc(papel), marco=esc(marco), z=esc(np.where(muro, 9, P[..., 2]), cv2.INTER_NEAREST), k=cv2.resize(G.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST))
Q = _datos()
ALB = _f(np.clip(p.albedo.mean(-1), .02, 1) ** .55 * .85); FONDO = {k: p.luces[k] for k in p.nombres}
# rayos de cámara para el velo de la lámina en el aire
_y, _x = np.mgrid[0:H, 0:W].astype(np.float32); _P = p.proy; _v = np.stack([((_x + .5) / W * 2 - 1 + _P[0, 2]) / _P[0, 0], (1 - (_y + .5) / H * 2 + _P[1, 2]) / _P[1, 1], -np.ones_like(_x)], -1) @ np.linalg.inv(p.vista)[:3, :3].T.astype(np.float32)
RS, RZ = _f(_v[..., 0] + SESGO * _v[..., 1]), _f(_v[..., 2]); OS, OZ = float(p.ojo[0] + SESGO * p.ojo[1]), float(p.ojo[2])

@nb.njit(parallel=True, **_J)
def _lamina(o, s, luz, hue, m, X, sig, RS, RZ, Z, OS, OZ, alb, marco, col, nuc, f, velo):
    H, W, _ = o.shape
    for y in nb.prange(H):
        for x in range(W):
            a = 0.0; g = 0.0
            for j in range(m):
                for i in range(m):
                    d = s[y * m + j, x * m + i] - X; q = sig + hue[y * m + j, x * m + i] * .5; e = d * d / (q * q)
                    if e < 9: a += np.exp(-e) * luz[y * m + j, x * m + i] * sig / q
                    e = d * d / (.016 * .016)
                    if e < 9: g += np.exp(-e) * luz[y * m + j, x * m + i]
            a /= m * m; g /= m * m; b = alb[y, x]; v = 0.0
            if abs(RS[y, x]) > 1e-5:
                t = (X - OS) / RS[y, x]; z = OZ + t * RZ[y, x]
                if t > .05 and t < Z[y, x] and z > 0 and z < .75: v = velo * min(4.0, .35 / abs(RS[y, x])) * np.exp(-z / .16) * (1 - marco[y, x])
            for c in range(3): o[y, x, c] += f * b * (a * (col[c] * .8 + nuc[c] * .45 * a) + g * .055 * col[c]) + v * col[c]

suave = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
def posicion(t):
    """Lugar de la lámina: va en 4,3 s, espera un momento a la derecha y vuelve en 2,6 s."""
    if t < .54: return -.80 + 1.68 * suave(t / .54) ** .92
    if t < .64: return .88
    return .88 - 1.68 * suave((t - .64) / .36)
ORDEN = [('papel_a', 'papel_b'), ('sobre', 'papel_c'), ('producto', 'producto2'), ('caja',), ('plano',), (900,)]

def cuadro(i):
    t = fase(i); X = posicion(t); L = 1.24 / len(TR); w = {}
    for n in TR: d = (X - (-.62 + L * (int(n[-2:]) + .5))) / (L * 1.25); w[n] = tuple(np.array((.9, 1, 1)) * .20 * np.exp(-d * d))
    o = p.mezcla(w); a = X - Q['sm']; ve = suave(a / .035 + .5); nuevo = np.exp(-np.maximum(a, 0) / .07) * ve
    # lo entendido: puntos, contornos y tinta. Primero tapa un poco el fondo para que el azul no se lave sobre el papel.
    lat = np.zeros((H, W), np.float32)
    for j, g in enumerate(ORDEN):                      # al final del recorrido cada cosa se reconoce, una tras otra
        q = np.exp(-(((t - .50 - .030 * j) / .032) ** 2))
        if q > .01: lat += q * np.isin(Q['k'], [n if isinstance(n, int) else ids[n] for n in g] + [v for a_, v in ids.items() if '.' in a_ and a_.split('.')[0] in g])
    pt = Q['pt'] * ve * (.62 + 1.5 * nuevo + .55 * lat); fi = Q['fino'] * ve * (.70 + 1.1 * nuevo + 1.1 * cv2.dilate(lat, np.ones((3, 3), np.uint8))); ti = Q['tinta'] * ve * (.75 + 1.3 * nuevo + .35 * lat)
    tapa = np.clip(Q['pt'] * ve * .75 + Q['fino'] * ve * .7 + Q['tinta'] * ve * .55, 0, .85)[..., None]; o *= 1 - tapa
    A, C = np.array(AZUL, np.float32), np.array(CIAN, np.float32); o += (pt * ALB)[..., None] * (A * 1.15 + C * .10) + (fi * (.35 + .65 * ALB))[..., None] * (A * 1.1 + C * .16) + ti[..., None] * (A * .95 + C * .06)
    _lamina(o, Q['s'], Q['luz'], Q['hue'], Q['m'], X, .0017, RS, RZ, p.z, OS, OZ, ALB, Q['marco'], _f(A), _f(C), 5.0, .055)
    destello(o, 1.4, .05); f = 2 * np.pi * t; return encuadre(o, 9 * np.sin(f), 4 * np.sin(f + .8), 1.012 - .008 * np.cos(f))
