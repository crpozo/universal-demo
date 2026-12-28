"""Obra 03, Ve. Una lámina de luz azul recorre la mesa; lo que ya pasó queda entendido: puntos que siguen la superficie real,
contornos de cada cosa y las líneas de los documentos marcadas. Los datos por píxel (posición, normal, identidad) se sacaron
a través de la lente, así que el dibujo de luz también se refracta en el vidrio."""
import os, sys, json; AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, '..', 'shared'))
from comp import *; from comp import _J, _f; from placa import leer_exr
EXPOSICION = .55; POSTER = 76; D = os.path.join(RENDERS, 'scene-03'); SESGO = .16              # la lámina entra un poco girada
_r = os.path.join(D, 'placa.exr'); _r = _r if os.path.exists(_r) and not os.environ.get('PRUEBA') else os.path.join(D, 'placa-p.exr')
p = Placa(_r); H, W = p.alto, p.ancho; ids = json.load(open(f'{D}/datos-ids.json')); TR = sorted(n for n in p.nombres if n.startswith('azul_'))

def _costuras():
    """En la maqueta, columnas y viga comparten caras y Cycles las deja negras: se rellenan con la viga de al lado."""
    g = np.radians(-24); R = np.array(((np.cos(g), -np.sin(g), 0), (np.sin(g), np.cos(g), 0), (0, 0, 1))); T = lambda q: np.asarray(q, float) @ R.T + (.350, .235, 0); X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    for eje, u, w, lados in ((0, -.143, .014, (1,)), (0, -.052, .012, (-1, 1)), (0, .052, .012, (-1, 1)), (0, .143, .014, (-1,)), (1, .098, .014, (-1,)), (1, .020, .012, (-1, 1)), (1, -.045, .012, (1,))):
        q = (lambda a, s, z: (a, .102 + s, z)) if eje == 0 else (lambda a, s, z: (.146 + s, a, z)); a, b, f, t = u - w / 2 - .0006, u + w / 2 + .0006, -.0036, .0036; m = np.zeros((H, W), np.uint8)
        for c in ((q(a, f, .0875), q(b, f, .0875), q(b, f, .1022), q(a, f, .1022)), (q(a, f, .1018), q(b, f, .1018), q(b, t, .1022), q(a, t, .1022))) + (((q(-.0514, f, .0872), q(-.0514, t, .0872), q(-.0514, t, .1024), q(-.0514, f, .1024)),) if u == -.045 else ()): cv2.fillPoly(m, [np.int32(p.proyectar(T(c))[0] * 16)], 1, cv2.LINE_8, 4)
        m = cv2.dilate(m, np.ones((3, 3), np.uint8)); y, x = np.nonzero(m); k = p.proyectar(T([q(u, 0, .095), q(u + w * 1.45, 0, .095)]))[0]; d = k[1] - k[0]
        for L in [p.albedo, *p._L]:
            v = sum(cv2.remap(L, (x + s * d[0]).astype(np.float32)[None], (y + s * d[1]).astype(np.float32)[None], cv2.INTER_LINEAR)[0] for s in lados) / len(lados); L[y, x] = v
_costuras()
# dos caras superiores del muro lateral de la maqueta que siguen negras: toman el color de la viga, un poco más arriba (pixeles de la placa a 2000)
for x0, x1, y0, y1 in ((1838, 1860, 352, 374), (1812, 1844, 396, 440)):
    k = W / 2000; y0, y1, x0, x1 = (round(v * k) for v in (y0, y1, x0, x1)); m = np.zeros((H, W), np.uint8); tot = sum(L[y0:y1, x0:x1].mean(-1) for L in p._L); m[y0:y1, x0:x1] = tot < .16 * np.percentile(tot, 90); m = cv2.dilate(m, np.ones((3, 3), np.uint8)); y, x = np.nonzero(m); sy, sx = y.copy(), x.copy()
    for _ in range(12): q = m[sy, sx] > 0; sy[q] -= max(1, round(5 * k)); sx[q] += round(2 * k)
    for L in [p.albedo, *p._L]: L[y, x] = L[sy, sx]

def _datos():
    q = lambda m: next(v for v in leer_exr(f'{D}/datos-{m}.exr').values() if v.ndim == 3)[..., :3]
    P, Nn, I = q('pos') - 10, q('nor') - 2, q('ide'); vale = (np.abs(P).max(-1) < 9.9); h, w = vale.shape; k = np.rint(I[..., 0] * 100).astype(np.int32)
    Nn /= np.maximum(np.linalg.norm(Nn, axis=-1, keepdims=True), 1e-6); P[~vale] = 50; bien = lambda n: np.isin(k, [v for a, v in ids.items() if a.split('.')[0] == n])
    mesa, muro = bien('mesa'), bien('muro') | ~vale; papel = np.isin(k, [ids[n] for n in ('papel_a', 'papel_b', 'papel_c', 'plano')]); marco = np.isin(k, [v for a, v in ids.items() if a.split('.')[0] in ('aro', 'reten', 'base', 'vastago')])
    # huella del píxel en el mundo, para suavizar los puntos sin parpadeo
    hue = np.minimum(np.linalg.norm(P - np.roll(P, 1, 1), axis=-1), np.linalg.norm(P - np.roll(P, -1, 1), axis=-1)); hue = np.clip(hue, 1e-5, .004)
    eje = np.argmax(np.abs(Nn) * np.array([.92, .92, 1.1]), -1); u = np.where(eje == 0, P[..., 1], P[..., 0]); v = np.where(eje == 2, P[..., 1], P[..., 2]); g, r = .0125, .00175
    d = np.hypot(u - np.rint(u / g) * g, v - np.rint(v / g) * g); pt = np.clip((r - d) / np.maximum(hue * 1.4, 2e-4) + .5, 0, 1) * ~muro * ~marco; pt *= np.where(mesa, 0, 1)      # la mesa no se marca: lo entendido son las cosas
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
    ojo = np.linalg.inv(p.vista)[:3, 3]; cl = np.array((-.075, -.13, .172)); nl = (cl - ojo) / np.linalg.norm(cl - ojo); dl = esc((P - cl) @ nl)
    return dict(dl=dl, s=s2, luz=l2, hue=hu, m=m, sm=esc(np.minimum(s, 3), cv2.INTER_NEAREST), pt=esc(pt), fino=esc(fino), tinta=esc(tinta), papel=esc(papel), marco=esc(marco), z=esc(np.where(muro, 9, P[..., 2]), cv2.INTER_NEAREST), k=cv2.resize(G.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST))
def _guardados():
    """Los mapas se calculan una vez por tamaño y quedan en renders/: así cada proceso de exportación carga rápido."""
    f = f'{D}/mapas{W}.npz'; base = max(os.path.getmtime(f'{D}/datos-ide.exr'), os.path.getmtime(os.path.abspath(__file__)))
    if not os.path.exists(f) or os.path.getmtime(f) < base: q = _datos(); np.savez(f + f'.{os.getpid()}.npz', **q); os.replace(f + f'.{os.getpid()}.npz', f)
    d = np.load(f); return {k: (int(d[k]) if k == 'm' else d[k]) for k in d.files}
Q = _guardados()
ALB = _f(np.clip(p.albedo.mean(-1), .02, 1) ** .55 * .85); FONDO = {k: p.luces[k] for k in p.nombres}
# rayos de cámara para el velo de la lámina en el aire
_y, _x = np.mgrid[0:H, 0:W].astype(np.float32)
def _rayos(vista, P):
    """Por píxel: avance del rayo de cámara a través de la lámina y en altura, y el ojo en esas dos medidas."""
    i = np.linalg.inv(vista).astype(np.float32); vx = ((_x + .5) / W * 2 - 1 + np.float32(P[0, 2])) / np.float32(P[0, 0]); vy = (1 - (_y + .5) / H * 2 + np.float32(P[1, 2])) / np.float32(P[1, 1])
    q = lambda k: i[k, 0] * vx + i[k, 1] * vy - i[k, 2]; return _f(q(0) + SESGO * q(1)), _f(q(2)), float(i[0, 3] + SESGO * i[1, 3]), float(i[2, 3])


@nb.njit(parallel=True, **{**_J, 'cache': False})      # sin caché en disco: el nombre del módulo cambia según quién lo importe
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
                if t > .05 and t < Z[y, x] and z > 0 and z < .75: v = velo * min(3.5, .35 / abs(RS[y, x])) * np.exp(-z / .16) * (1 - marco[y, x])
            for c in range(3): o[y, x, c] += f * b * (a * (col[c] * .8 + nuc[c] * .45 * a) + g * .055 * col[c]) + v * col[c]

suave = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
def posicion(t):
    """Lugar de la lámina: va en 4 s, espera un instante a la derecha y vuelve en 3,5 s."""
    if t < .50: return -.80 + 1.68 * suave(t / .50) ** .92
    if t < .56: return .88
    return .88 - 1.68 * suave((t - .56) / .44)
# la hoja que el aire levanta cuando el barrido ya se fue: su recuadro reemplaza a la placa entre dos reposos
VN = os.path.join(D, 'vuelo' if not _r.endswith('-p.exr') else 'vuelo-p'); NV = len([f for f in os.listdir(VN) if f.endswith('.exr') and f[0] != 'm']) if os.path.isdir(VN) else 0; V0 = 176; MEDIOS = os.path.exists(f'{VN}/m{NV:02d}.exr'); CADA = 2 if NV > 8 else 12
Y0, Y1, X0_, X1_ = round(H * .44), round(H * .90), 0, round(W * .285); _by, _bx = np.arange(Y1 - Y0), np.arange(X1_ - X0_); BV = _f(np.clip(np.minimum(_by, _by[::-1]) / (W * .012), 0, 1)[:, None] * np.clip((X1_ - X0_ - 1 - _bx) / (W * .012), 0, 1)[None])[..., None]; _cv = {}
def _hoja(j, w, base):
    """Recuadro con la hoja en el paso j (0 y NV + 1: en reposo), mezclado con los mismos pesos de luz."""
    if j <= 0 or j >= NV + 1: return base
    if j not in _cv:
        if len(_cv) > 2: _cv.pop(next(iter(_cv)))
        e = leer_exr(f'{VN}/{int(j) - 1:02d}.exr' if j == int(j) else f'{VN}/m{int(j):02d}.exr'); _cv[j] = {k: cv2.resize(e[k][..., :3], (X1_ - X0_, Y1 - Y0), interpolation=cv2.INTER_CUBIC) for k in p.nombres if k in e}
    return _f(np.maximum(sum(np.asarray(w.get(k, 1.), np.float32) * v for k, v in _cv[j].items()), 0))
def _con_alfa(a): return np.dstack([a, np.ones(a.shape[:2], np.float32)])

# lo que se ve dentro de la lente es una imagen virtual más lejana que el aro: con esa profundidad, al mover la cámara
# el fondo se desplaza al revés que el aro, como en una lente real
def _z_lente():
    c, r, n = np.array((-.075, -.13, .172)), .132 - .0055, np.array(p.ojo) - (-.075, -.13, .172); inc = np.radians(24); g = np.radians(-4); Rz = np.array(((np.cos(g), -np.sin(g), 0), (np.sin(g), np.cos(g), 0), (0, 0, 1))); an = np.pi / 2 - inc; Rx = np.array(((1, 0, 0), (0, np.cos(an), -np.sin(an)), (0, np.sin(an), np.cos(an)))); a = np.linspace(0, 2 * np.pi, 200)
    q, z0 = p.proyectar(c + (np.stack([r * np.cos(a), r * np.sin(a), 0 * a + .0172], 1) @ (Rz @ Rx).T)); m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(q * 16)], 1, cv2.LINE_8, 4); d = np.clip(cv2.resize(Q['dl'], (W, H), interpolation=cv2.INTER_LINEAR), .02, .30); v = cv2.GaussianBlur(d * .43 / (.43 - d), (0, 0), W / 60)
    global LENTE_M; LENTE_M = _f(cv2.GaussianBlur(m.astype(np.float32), (0, 0), W / 2000)); z = p.z.copy(); z[m > 0] = float(p.proyectar(c)[1][0]) + v[m > 0]; return _f(z)
p.z = _z_lente(); REC = p.recorrido(.7)

ORDEN = [('papel_a', 'papel_b'), ('sobre', 'papel_c'), ('producto', 'producto2'), ('caja',), ('plano',), (900,)]

_m = np.random.default_rng(8); M0 = np.stack([_m.uniform(-.72, .72, 1500), _m.uniform(-.45, .75, 1500), _m.uniform(.01, .46, 1500)], 1); MF = _m.uniform(0, 1, (1500, 3)); MK = _m.integers(1, 3, (1500, 3)); MB = .3 + 1.2 * _m.random(1500) ** 3
def motas(i): return M0 + np.array((.022, .018, .014)) * np.sin(2 * np.pi * (MK * (i % N) / N + MF))

LUZ_L = _f(cv2.resize(Q['luz'], (W, H), interpolation=cv2.INTER_AREA) * (1 - .55 * LENTE_M)); HUE1 = _f(cv2.resize(Q['hue'], (W, H), interpolation=cv2.INTER_AREA)); MESA = _f(Q['k'] == ids['mesa'])      # la lente ensancha la línea al ampliarla: reparte la misma luz

def cuadro(i):
    t = fase(i); X = posicion(t); L = 1.24 / len(TR); w = {}
    for n in TR: d = (X - (-.62 + L * (int(n[-2:]) + .5))) / (L * 1.25); w[n] = tuple(np.array((.9, 1, 1)) * .20 * np.exp(-d * d))
    nube = .5 - .5 * np.cos(2 * np.pi * t); tot = (1 + .10 * np.sin(4 * np.pi * t + 1)) * (1 - .30 * np.clip((X + .80) / .3, 0, 1) * np.clip((.98 - X) / .3, 0, 1)); w.update(clave_a=tot * (1 - nube), clave_b=tot * nube, contra=1 - .10 * np.sin(2 * np.pi * t), cielo=.9 + .15 * nube)      # la ventana baja un poco mientras pasa la lámina
    for k in range(4): d = (t - k / 4 + .5) % 1 - .5; w[f'brillo_{k}'] = .85 * np.exp(-(d / .17) ** 2)       # un brillo da la vuelta al aro
    w = {k: v for k, v in w.items() if k in p.luces}; o = p.mezcla(w); iv = (i - V0) % N
    if NV and iv < CADA * (NV + 1):
        j, q = divmod(iv, CADA); base = o[Y0:Y1, X0_:X1_].copy(); h0 = _hoja(j if q == 0 or not MEDIOS else j + .5, w, base); h0 = h0 if q == 0 or MEDIOS else interpolar(_con_alfa(h0), _con_alfa(_hoja(j + 1, w, base)), q / CADA)[..., :3]; o[Y0:Y1, X0_:X1_] = base * (1 - BV) + h0 * BV
    a = X - Q['sm']; ve = suave(a / .035 + .5); nuevo = np.exp(-np.maximum(a, 0) / .09) * ve; ve = np.maximum(ve, LENTE_M * .92); calma = .42 + .58 * np.exp(-np.maximum(a, 0) / .45); calma = np.maximum(calma, LENTE_M)      # dentro de la lente todo está siempre entendido; fuera, los puntos se calman tras la lámina
    # lo entendido: puntos, contornos y tinta. Primero tapa un poco el fondo para que el azul no se lave sobre el papel.
    lat = np.zeros((H, W), np.float32)
    for j, g in enumerate(ORDEN):                      # al final del recorrido cada cosa se reconoce, una tras otra
        q = np.exp(-(((t - .44 - .030 * j) / .032) ** 2))
        if q > .01: lat += q * np.isin(Q['k'], [n if isinstance(n, int) else ids[n] for n in g] + [v for a_, v in ids.items() if '.' in a_ and a_.split('.')[0] in g])
    pt = Q['pt'] * ve * calma * (.75 + 1.5 * nuevo + .55 * lat); fi = Q['fino'] * ve * (.70 + 1.1 * nuevo + 1.1 * cv2.dilate(lat, np.ones((3, 3), np.uint8))); ti = Q['tinta'] * ve * (.75 + 1.3 * nuevo + .35 * lat)
    tapa = np.clip(Q['pt'] * ve * calma * .8 + Q['fino'] * ve * .7 + Q['tinta'] * ve * .55, 0, .85)[..., None]; o *= 1 - tapa
    A, C = np.array(AZUL, np.float32), np.array(CIAN, np.float32); o += (pt * ALB)[..., None] * (A * 1.15 + C * .10) + (fi * (.35 + .65 * ALB))[..., None] * (A * 1.1 + C * .16) + ti[..., None] * (A * .95 + C * .06)
    f = 2 * np.pi * t; o, c = camara_viva(o, p, dx=REC * np.sin(f), dy=REC * .35 * np.sin(f + .9), dz=REC * .6 * (1 - np.cos(f)) / 2, foco_z=1.12)
    # la lámina se traza ya en la vista movida: sobre la mesa es un plano exacto, así que la línea queda recta junto a los objetos
    rs, rz, es, ez = _rayos(c.vista, c.proy); v = lambda q: c.mover(q, True); mz = v(MESA) > .5; sn = _f(np.where(mz, es - ez / np.minimum(rz, -1e-4) * rs, v(Q['sm']))); _lamina(o, sn, _f(c.mover(LUZ_L)), HUE1, 1, X, .0017, rs, rz, c.z, es, ez, _f(c.mover(ALB)), _f(c.mover(np.maximum(Q['marco'], LENTE_M))), _f(A), _f(C), 5.0, .075)
    # polvo suspendido: casi invisible en la luz de la ventana, se enciende al cruzar la lámina
    g = motas(i); s = g[:, 0] + SESGO * g[:, 1]; en = np.exp(-((s - X) / .011) ** 2)[:, None]; fz = (.10 * MB + 5.5 * en[:, 0] * MB); cl = (np.array((1, .94, .86)) * .10 + (A * 1.1 + C * .35) * 5.5 * en) / (.10 + 5.5 * en); puntos(o, c, g, cl, .00042, fz, foco=(1.12, .0086), antes=motas(i - 1), despues=motas(i + 1)); destello(o, 1.4, .05); return encuadre(o)
