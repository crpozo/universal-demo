"""Papeles en vuelo para la obra 01, dibujados sobre la placa: hojas curvas de verdad, con sol, sombra propia, sombra sobre la
escena (mapa de profundidad visto desde el sol), oclusión contra la placa y movimiento borroso por acumulación."""
import numpy as np, numba as nb, math
TAU = 2 * math.pi
NX, NY = 7, 9                                   # nudos por hoja
AN, LA = .21 * 1.4, .297 * 1.4                # algo mayores que A4 para que se lean desde la cámara general

def _suave(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

class Vuelo:
    """rutas: lista de curvas n×3 (de una mesa a donde caen); cuantos: hojas por ruta. Cada hoja recorre su ruta una vez por bucle."""
    def __init__(s, rutas, cuantos, semilla=3, ancho=.12, abre=1., viajes=1):
        g = np.random.default_rng(semilla); s.rutas = [np.asarray(r, float) for r in rutas]; s.r = np.repeat(np.arange(len(rutas)), cuantos); n = s.n = len(s.r)
        k = np.concatenate([np.arange(c) / c for c in cuantos]); c = np.asarray(cuantos)[s.r]; s.f0 = (k + g.uniform(-.42, .42, n) / c + .012 * np.sin(TAU * k * 3)) % 1
        s.lat, s.alt = g.normal(0, ancho, n), g.normal(0, ancho * .7, n); s.az = g.uniform(0, TAU, n); s.q = g.uniform(0, TAU, (n, 6)); s.vel = g.integers(1, 4, (n, 3)); s.vol = g.choice([-2, -1, -1, 0, 1, 1, 2], n); s.vo2 = g.choice([-1, 0, 0, 1], n)
        s.kur = g.uniform(.8, 3.6, n) * g.choice([-1, 1], n); s.tor = g.uniform(-2.2, 2.2, n); s.esc = g.uniform(.85, 1.12, n); s.yf = g.uniform(-.7, .7, (n, 2)); s.tono = g.uniform(.9, 1.0, n); s.cara = g.random(n)
        x, y = np.meshgrid(np.linspace(-.5, .5, NX), np.linspace(-.5, .5, NY), indexing='ij'); s.gx, s.gy = x.ravel(), y.ravel(); s.uv = np.stack([s.gx + .5, s.gy + .5], 1).astype(np.float32)
        i, j = np.meshgrid(np.arange(NX - 1), np.arange(NY - 1), indexing='ij'); a = (i * NY + j).ravel(); s.abre = abre; s.viajes = viajes; s.tri = np.concatenate([np.stack([a, a + NY, a + NY + 1], 1), np.stack([a, a + NY + 1, a + 1], 1)]).astype(np.int32)

    def malla(s, f):
        """Vértices (n, m, 3), normales y opacidad por hoja en la fase f."""
        u = (s.f0 + s.viajes * f) % 1; v = np.clip(u / .88, 0, 1); v = v + (-.05 * np.sin(TAU * v) + .028 * np.sin(2 * TAU * v + s.q[:, 0]) - .028 * np.sin(s.q[:, 0])) * v ** .5 * (1 - v) * 1.6; v = np.clip(v, 0, 1)                                     # recorrido; el último tramo la hoja reposa
        P = np.empty((s.n, 3))
        for k, R in enumerate(s.rutas):
            m = s.r == k; t = v[m] * (len(R) - 1); i = np.minimum(t.astype(int), len(R) - 2); w = (t - i)[:, None]; P[m] = R[i] * (1 - w) + R[i + 1] * w
        T = np.empty_like(P)
        for k, R in enumerate(s.rutas): m = s.r == k; d = np.gradient(R, axis=0); T[m] = d[np.minimum((v[m] * (len(R) - 1)).astype(int), len(R) - 1)]
        S = np.stack([-T[:, 1], T[:, 0], 0 * T[:, 0]], 1); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9
        env = _suave(0, .16, v) * (1 - _suave(.86, 1, v)); ab = _suave(.0, .3, v); on = lambda j, k: np.sin(TAU * s.vel[:, j] * v + s.q[:, k])
        vai = TAU * s.vel[:, 0] * v + s.q[:, 0]; pl = env * (.6 + .6 * _suave(.45, .8, v))              # planeo de hoja que cae: al irse de lado se inclina, y en cada extremo sube un poco
        P = P + S * (s.lat * ab + .17 * np.sin(vai) * pl)[:, None]; P[:, 2] += s.alt * env - .07 * np.cos(2 * vai) * pl + .06 * on(1, 1) * env; piso = _suave(.80, 1, v) * s.abre; P[:, 0] += s.yf[:, 0] * piso; P[:, 1] += s.yf[:, 1] * piso
        lento = lambda k: np.sin(TAU * f + s.q[:, k]); P = P + S * (.20 * lento(4) * env * (s.viajes > 1))[:, None]; P[:, 2] += .13 * lento(5) * env * (s.viajes > 1)      # variación de 8 s: dos viajes por bucle no se repiten igual
        P[:, 2] = np.maximum(P[:, 2], .012 + .004 * (np.arange(s.n) % 5))
        yaw = s.az + 1.6 * on(2, 2) * env + 1.1 * np.sin(TAU * f + s.q[:, 3]) * env * (s.viajes > 1); g1 = env * (.40 * on(0, 3) + .30) + TAU * s.vol * _suave(.08, .92, v); g2 = pl * .72 * np.cos(vai) + TAU * s.vo2 * _suave(.15, .85, v)
        # hoja curvada: cilindro de curvatura variable más una torsión suave
        e = s.esc[:, None]; x, y = s.gx[None] * AN * e, s.gy[None] * LA * e; ku = (s.kur * (.12 + .88 * env) * (1 + .35 * on(2, 5)))[:, None]; ku = np.where(np.abs(ku) < .05, .05, ku); a = ku * y
        y2, z = np.sin(a) / ku, (1 - np.cos(a)) / ku; z = z + (s.tor * env)[:, None] * x * y * 1.4 + .10 * env[:, None] * np.sin(9 * x + s.q[:, 5:6]) * x; Q = np.stack([x, y2, z], -1)
        def rot(ang, k):
            c, n = np.cos(ang), np.sin(ang); M = np.zeros((s.n, 3, 3)); i, j = [(1, 2), (2, 0), (0, 1)][k]; M[:, k, k] = 1; M[:, i, i] = c; M[:, j, j] = c; M[:, i, j] = -n; M[:, j, i] = n; return M
        M = rot(yaw, 2) @ rot(g1, 0) @ rot(g2, 1); X = np.einsum('nij,nmj->nmi', M, Q); lo = X[..., 2].min(1); X = X + P[:, None]
        X[..., 2] += np.maximum(0, .006 - (P[:, 2] + lo))[:, None]; G = X.reshape(s.n, NX, NY, 3); N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=2)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12
        return X, N.reshape(s.n, -1, 3), (_suave(0, .02, u) * (1 - _suave(.955, .998, u)))

class Sueltas:
    """Hojas que ya están sobre mesas o piso y que el aire levanta por una orilla. sitios: n×4 (x, y, z, giro)."""
    def __init__(s, sitios, semilla=8, alto=.055):
        g = np.random.default_rng(semilla); s.s = np.asarray(sitios, float); n = s.n = len(s.s); s.alto = alto * g.uniform(.3, 1.25, n); s.q = g.uniform(0, TAU, (n, 4)); s.vel = g.integers(1, 4, (n, 3)); s.tono, s.cara = g.uniform(.88, 1, n), g.random(n)
        x, y = np.meshgrid(np.linspace(-.5, .5, NX), np.linspace(-.5, .5, NY), indexing='ij'); s.gx, s.gy = x.ravel(), y.ravel(); b = Vuelo([[(0, 0, 0), (0, 0, 1)]], [1]); s.uv, s.tri = b.uv, b.tri
    def malla(s, f):
        on = lambda j, k, m=1: np.sin(TAU * s.vel[:, j] * m * f + s.q[:, k]); rafaga = np.clip(.45 + .55 * on(0, 0), 0, 1) ** 1.5 * (.75 + .25 * on(1, 1, 3)); x, y = s.gx[None] * .21 * 1.15, s.gy[None] * .297 * 1.15; t = np.clip(s.gy + .5, 0, 1)[None]; e = (s.gx + .5)[None]
        z = .003 + (s.alto * rafaga)[:, None] * t ** 2.2 * (.45 + .75 * e) + .004 * rafaga[:, None] * np.sin(5 * t * 3 - TAU * 4 * f + s.q[:, 2:3]) * t; y = y - (s.alto * rafaga)[:, None] ** 2 * t * 3; a = s.s[:, 3] + .03 * on(2, 3) * rafaga; c, n = np.cos(a)[:, None], np.sin(a)[:, None]
        X = np.stack([s.s[:, 0:1] + x * c - y * n, s.s[:, 1:2] + x * n + y * c, s.s[:, 2:3] + z], -1); G = X.reshape(s.n, NX, NY, 3); N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=2)); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12; return X, N.reshape(s.n, -1, 3), np.ones(s.n)

class Junto:
    """Varios grupos de hojas dibujados como uno solo."""
    def __init__(s, *v): s.v = v; s.uv, s.tri = v[0].uv, v[0].tri; s.tono, s.cara = (np.concatenate([getattr(x, k) for x in v]) for k in ('tono', 'cara'))
    def malla(s, f): return tuple(np.concatenate(k) for k in zip(*[x.malla(f) for x in s.v]))

class Camara:
    def __init__(s, d): s.V = np.array(d['vista']); s.P = np.array(d['proyeccion']); s.w, s.h = d['ancho'], d['alto']
    def pix(s, X):
        q = X.reshape(-1, 3); c = q @ s.V[:3, :3].T + s.V[:3, 3]; h = np.c_[c, np.ones(len(c))] @ s.P.T; return np.stack([(h[:, 0] / h[:, 3] * .5 + .5) * s.w, (.5 - h[:, 1] / h[:, 3] * .5) * s.h, -c[:, 2]], 1).reshape(X.shape)
    def mundo(s, z):
        """Posición en el mundo de cada pixel de la placa según su profundidad."""
        y, x = np.mgrid[0:s.h, 0:s.w].astype(np.float32); nx, ny = (x + .5) / s.w * 2 - 1, 1 - (y + .5) / s.h * 2; I = np.linalg.inv(s.V); a, b, e, f = s.P[0, 0], s.P[1, 1], s.P[0, 2], s.P[1, 2]
        c = np.stack([(nx + e) / a * z, (ny + f) / b * z, -z], -1); return (c @ I[:3, :3].T + I[:3, 3]).astype(np.float32)

@nb.njit(cache=True, fastmath=True)
def _tapa(px, tri, op, Z, C):
    """Mapa desde el sol: profundidad mínima de las hojas y cobertura."""
    H, W = Z.shape
    for n in range(px.shape[0]):
        if op[n] <= .01: continue
        for t in range(tri.shape[0]):
            a, b, c = px[n, tri[t, 0]], px[n, tri[t, 1]], px[n, tri[t, 2]]; ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(ar) < 1e-9: continue
            x0, x1 = max(0, int(math.floor(min(a[0], b[0], c[0]) - .5))), min(W - 1, int(math.ceil(max(a[0], b[0], c[0]) - .5))); y0, y1 = max(0, int(math.floor(min(a[1], b[1], c[1]) - .5))), min(H - 1, int(math.ceil(max(a[1], b[1], c[1]) - .5)))
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    qx, qy = x + .5, y + .5; w0 = ((b[0] - qx) * (c[1] - qy) - (b[1] - qy) * (c[0] - qx)) / ar; w1 = ((c[0] - qx) * (a[1] - qy) - (c[1] - qy) * (a[0] - qx)) / ar; w2 = 1 - w0 - w1
                    if w0 < -1e-4 or w1 < -1e-4 or w2 < -1e-4: continue
                    z = w0 * a[2] + w1 * b[2] + w2 * c[2]
                    if z < Z[y, x]: Z[y, x] = z
                    if op[n] > C[y, x]: C[y, x] = op[n]

@nb.njit(cache=True, fastmath=True)
def _bil(M, x, y):
    H, W = M.shape; x -= .5; y -= .5; i, j = int(math.floor(x)), int(math.floor(y))
    if i < 0 or j < 0 or i >= W - 1 or j >= H - 1: return 0.
    a, b = x - i, y - j; return (M[j, i] * (1 - a) + M[j, i + 1] * a) * (1 - b) + (M[j + 1, i] * (1 - a) + M[j + 1, i + 1] * a) * b

@nb.njit(cache=True, fastmath=True)
def _libre(M, x, y, z, bias):
    """Fracción de sol que llega: compara con el mapa de profundidad en 4 vecinos."""
    H, W = M.shape; x -= .5; y -= .5; i, j = int(math.floor(x)), int(math.floor(y))
    if i < 0 or j < 0 or i >= W - 1 or j >= H - 1: return 1.
    a, b = x - i, y - j; r = 0.
    if M[j, i] > z - bias: r += (1 - a) * (1 - b)
    if M[j, i + 1] > z - bias: r += a * (1 - b)
    if M[j + 1, i] > z - bias: r += (1 - a) * b
    if M[j + 1, i + 1] > z - bias: r += a * b
    return r

@nb.njit(cache=True, fastmath=True)
def _pinta(px, X, N, uv, tri, op, tono, cara, Zp, Zg, jx, jy, zb, idb, acc, sm, SP, dsol, esol, aup, adn, ojo, extra, trans):
    """Una pasada: z-buffer y sombreado por pixel. acc acumula color premultiplicado y opacidad."""
    H, W = Zp.shape; mS = SP
    for n in range(px.shape[0]):
        if op[n] <= .003: continue
        for t in range(tri.shape[0]):
            i0, i1, i2 = tri[t, 0], tri[t, 1], tri[t, 2]; ax, ay, az = px[n, i0, 0] + jx, px[n, i0, 1] + jy, px[n, i0, 2]; bx, by, bz = px[n, i1, 0] + jx, px[n, i1, 1] + jy, px[n, i1, 2]; cx, cy, cz = px[n, i2, 0] + jx, px[n, i2, 1] + jy, px[n, i2, 2]
            ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if abs(ar) < 1e-9: continue
            x0, x1 = max(0, int(math.floor(min(ax, bx, cx) - .5))), min(W - 1, int(math.ceil(max(ax, bx, cx) - .5))); y0, y1 = max(0, int(math.floor(min(ay, by, cy) - .5))), min(H - 1, int(math.ceil(max(ay, by, cy) - .5)))
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    qx, qy = x + .5, y + .5; w0 = ((bx - qx) * (cy - qy) - (by - qy) * (cx - qx)) / ar; w1 = ((cx - qx) * (ay - qy) - (cy - qy) * (ax - qx)) / ar; w2 = 1 - w0 - w1
                    if w0 < -1e-5 or w1 < -1e-5 or w2 < -1e-5: continue
                    z = w0 * az + w1 * bz + w2 * cz
                    if z >= zb[y, x] or z > Zp[y, x] + .015: continue
                    p0 = w0 * X[n, i0, 0] + w1 * X[n, i1, 0] + w2 * X[n, i2, 0]; p1 = w0 * X[n, i0, 1] + w1 * X[n, i1, 1] + w2 * X[n, i2, 1]; p2 = w0 * X[n, i0, 2] + w1 * X[n, i1, 2] + w2 * X[n, i2, 2]
                    n0 = w0 * N[n, i0, 0] + w1 * N[n, i1, 0] + w2 * N[n, i2, 0]; n1 = w0 * N[n, i0, 1] + w1 * N[n, i1, 1] + w2 * N[n, i2, 1]; n2 = w0 * N[n, i0, 2] + w1 * N[n, i1, 2] + w2 * N[n, i2, 2]; l = 1 / math.sqrt(n0 * n0 + n1 * n1 + n2 * n2 + 1e-12)
                    vis = (ojo[0] - p0) * n0 + (ojo[1] - p1) * n1 + (ojo[2] - p2) * n2; sg = l if vis >= 0 else -l; n0 *= sg; n1 *= sg; n2 *= sg
                    sx = mS[0, 0] * p0 + mS[0, 1] * p1 + mS[0, 2] * p2 + mS[0, 3]; sy = mS[1, 0] * p0 + mS[1, 1] * p1 + mS[1, 2] * p2 + mS[1, 3]; sz = mS[2, 0] * p0 + mS[2, 1] * p1 + mS[2, 2] * p2 + mS[2, 3]
                    lib = _libre(sm, sx, sy, sz, .05); nl = -(n0 * dsol[0] + n1 * dsol[1] + n2 * dsol[2]); d = nl if nl > 0 else 0.; tr = -nl if nl < 0 else 0.
                    # renglones y bloques tenues, sin letras: solo en una cara
                    u = w0 * uv[i0, 0] + w1 * uv[i1, 0] + w2 * uv[i2, 0]; v = w0 * uv[i0, 1] + w1 * uv[i1, 1] + w2 * uv[i2, 1]; al = .82 * tono[n]
                    if (vis >= 0) == (cara[n] < .7) and .13 < u < .87 and .1 < v < .9:
                        if cara[n] < .35 and v > .62: al *= .80 if u < .5 else .93
                        elif cara[n] > .8 and .3 < v < .6: al *= .84
                        else:
                            q = v * 13; q -= math.floor(q)
                            if q < .42 and u < .62 + .25 * math.sin(math.floor(v * 13) * 2.4 + cara[n] * 40): al *= .84
                    h = .5 + .5 * n2; cr = d * lib; ct = trans * tr * lib
                    for k in range(3):
                        cb = al * (esol[k] * cr + aup[k] * h + adn[k] * (1 - h) + extra[k] * (1 - h)) + esol[k] * ct * (.95, .86, .70)[k]
                        idb[y, x, k] = cb
                    idb[y, x, 3] = op[n]; zb[y, x] = z
                    if Zg[y, x] < z: idb[y, x, 3] = -op[n]
    for y in range(H):
        for x in range(W):
            if zb[y, x] < 1e8:
                o = idb[y, x, 3]; g = 1.
                if o < 0: o = -o; g = .86                                          # detrás de un vidrio
                for k in range(3): acc[y, x, k] += idb[y, x, k] * o * g
                acc[y, x, 3] += o; zb[y, x] = 1e9

@nb.njit(parallel=True, cache=True, fastmath=True)
def _sombra(sxyz, libre, C, Z, o):
    H, W = o.shape
    for y in nb.prange(H):
        for x in range(W):
            l = libre[y, x]
            if l <= .01: o[y, x] = 0; continue
            a, b, z = sxyz[y, x, 0], sxyz[y, x, 1], sxyz[y, x, 2]; i, j = int(a), int(b)
            if i < 1 or j < 1 or i >= C.shape[1] - 1 or j >= C.shape[0] - 1: o[y, x] = 0; continue
            o[y, x] = l * _bil(C, a, b) if Z[j, i] < z - .02 else 0.

@nb.njit(parallel=True, cache=True, fastmath=True)
def _libres(sxyz, M, o):
    for y in nb.prange(o.shape[0]):
        for x in range(o.shape[1]): o[y, x] = _libre(M, sxyz[y, x, 0], sxyz[y, x, 1], sxyz[y, x, 2], .14)

class Pintor:
    """cam: dict de camara.json; z: profundidad sin vidrios; zg: profundidad con vidrios (o None); sol: dict con 'matriz' 3×4
    (mundo a pixel del mapa y distancia), 'z' mapa de profundidad visto desde el sol y 'dir' hacia donde viaja la luz."""
    def __init__(s, vuelo, cam, z, zg, sol):
        import cv2; s.cv2 = cv2; s.v = vuelo; s.c = Camara(cam); s.z = z.astype(np.float32); s.zg = (zg if zg is not None else np.full_like(z, 1e9)).astype(np.float32); s.sm = sol['z'].astype(np.float32); s.M = np.asarray(sol['matriz'], float); s.d = np.asarray(sol['dir'], float)
        X = s.c.mundo(np.minimum(s.z, 500)); s.sxyz = (X @ s.M[:, :3].T + s.M[:, 3]).astype(np.float32); s.libre = np.empty_like(s.z); _libres(s.sxyz, s.sm, s.libre); s.ojo = np.linalg.inv(s.c.V)[:3, 3]
        h, w = z.shape; s.zb = np.full((h, w), 1e9, np.float32); s.idb = np.zeros((h, w, 4), np.float32); s.X = X; s.luz((1, .8, .6), (.3, .3, .3), (.1, .1, .1))
    def luz(s, sol, arriba, abajo, extra=(0, 0, 0)): s.es, s.au, s.ad, s.ex = (np.asarray(k, float) for k in (sol, arriba, abajo, extra))
    def calibrar(s, sol, resto, albedo):
        """Deduce la luz que recibe una hoja a partir del piso de la propia placa."""
        a = np.maximum(albedo.mean(-1), .05); m = (np.abs(s.X[..., 2]) < .004) & (albedo.mean(-1) > .12); l = m & (s.libre > .98); f = m & (s.libre < .02)
        med = lambda im, q: np.array([np.median(im[..., k][q] / a[q]) if q.sum() > 50 else 0 for k in range(3)]); k = med(sol, l) if l.sum() > 50 else med(sol, m) * 1.5; ind = med(sol, f) if f.sum() > 200 else k * .12; cos = max(.15, -s.d[2]); s.luz(np.maximum(k - ind, 0) / cos, med(resto, m) + ind * .8, np.array([np.median((sol + resto)[..., c][m]) for c in range(3)])); return s.es, s.au, s.ad
    def sombra(s, f, dt=.5 / 192):
        """Sombra 0..1 de las hojas sobre la placa quieta, en la fase f. Guarda el mapa para que las hojas se sombreen entre sí."""
        H, W = s.sm.shape; C = np.zeros((H, W), np.float32); Zs = np.full((H, W), 1e9, np.float32)
        for t in (-.33, 0, .33):
            X, N, op = s.v.malla((f + t * dt) % 1); q = (X.reshape(-1, 3) @ s.M[:, :3].T + s.M[:, 3]).reshape(X.shape); c = np.zeros((H, W), np.float32); _tapa(q, s.v.tri, op, Zs, c); C += c / 3
        s.mm = np.minimum(s.sm, Zs); C = s.cv2.GaussianBlur(C, (0, 0), 1.9); Zs = s.cv2.erode(Zs, np.ones((13, 13), np.uint8)); o = np.empty_like(s.z); _sombra(s.sxyz, s.libre, C, Zs, o); return o
    def capa(s, f, vista=None, zg=None, dt=.5 / 192, pasadas=8, extra=None):
        """RGBA premultiplicado en la fase f, con el obturador abierto dt (180 grados). vista: la cámara movida de camara_viva; zg: vidrios vistos desde ella."""
        if extra is not None: s.ex = np.asarray(extra, float)
        cam, z = (s.c, s.z) if vista is None else (Camara({'vista': vista.vista, 'proyeccion': vista.proy, 'ancho': vista.ancho, 'alto': vista.alto}), vista.z); zg = s.zg if zg is None else zg; acc = np.zeros((*z.shape, 4), np.float32); ojo = np.linalg.inv(cam.V)[:3, 3]; sm = getattr(s, 'mm', s.sm)
        zs = [z] if not hasattr(vista, 'z_pasada') else [vista.z_pasada(j, 8) for j in range(8)]           # cobertura parcial en los bordes de lo que tapa a las hojas
        for k in range(pasadas):
            X, N, op = s.v.malla((f + ((k + .5) / pasadas - .5) * dt) % 1); _pinta(cam.pix(X), X, N, s.v.uv, s.v.tri, op, s.v.tono, s.v.cara, zs[k * 5 % len(zs)], zg, ((k * .7548777) % 1) - .5, ((k * .5698403 + .25) % 1) - .5, s.zb, s.idb, acc, sm, s.M, s.d, s.es, s.au, s.ad, ojo, s.ex, getattr(s.v, 'trans', .42))
        return acc / pasadas
