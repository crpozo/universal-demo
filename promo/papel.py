"""Hojas de primer plano a resolución completa: curvas, con impresión abstracta (sin una sola letra), contraluz que las atraviesa,
desenfoque de movimiento por acumulación y desenfoque de lente por hoja. Tapan la falta de detalle de la placa en los acercamientos.

Espacio de cámara en metros: x derecha, y arriba, z hacia adelante. Una hoja es {'P': f(t) -> (x, y, z), 'giro': (yaw, cabeceo, alabeo)
en radianes, 'vel': velocidades de giro, 'curva': 1/m, 'doc': número de impreso, 'alto': metros}."""
import numpy as np, cv2, numba as nb
NX, NY, TAU = 13, 19, 2 * np.pi
_J = dict(cache=True, fastmath=True, nogil=True)

def impresos(n=7, w=420, h=594):
    """Páginas con renglones partidos en palabras, cuadros, tablas y barras: se reconocen como documentos sin decir nada."""
    g = np.random.default_rng(31); o = []
    for k in range(n):
        a = np.ones((h * 2, w * 2), np.float32); W, H = w * 2, h * 2; m = int(W * .11)
        def ren(x0, x1, y, al=9, tono=.42):
            x = x0
            while x < x1 - 18: l = min(int(g.uniform(20, 92)), x1 - x); cv2.rectangle(a, (x, y), (x + l, y + al), tono + float(g.uniform(-.05, .08)), -1, cv2.LINE_AA); x += l + 11
        cv2.rectangle(a, (m, 70), (m + int(W * g.uniform(.25, .45)), 96), .22, -1); ren(m, m + 240, 118, 7, .55); y = 190
        if k % 7 in (1, 4):                                                # tabla
            c = np.linspace(m, W - m, 6).astype(int); cv2.rectangle(a, (m, y), (W - m, y + 34), .72, -1)
            for f in range(15):
                yy = y + 34 + f * 38; cv2.line(a, (m, yy), (W - m, yy), .74, 2)
                for q in range(5): x0 = c[q] + 10; cv2.rectangle(a, (x0, yy + 14), (x0 + int(g.uniform(.3, .8) * (c[1] - c[0] - 22)), yy + 24), .45, -1)
            y += 34 + 15 * 38 + 40
        elif k % 7 in (2, 5):                                              # gráfico de barras
            cv2.line(a, (m, y + 260), (W - m, y + 260), .4, 3); n_ = 11
            for q in range(n_): x0 = m + 16 + q * (W - 2 * m - 20) // n_; cv2.rectangle(a, (x0, y + 260 - int(g.uniform(50, 235))), (x0 + 36, y + 260), .50 if q % 3 else .30, -1)
            y += 320
        elif k % 7 == 3: cv2.rectangle(a, (m, y), (W // 2 - 20, y + 220), .78, -1); [ren(W // 2 + 10, W - m, y + 12 + f * 30) for f in range(7)]; y += 260
        while y < H - 210:
            for f in range(int(g.integers(3, 7))):
                if y > H - 210: break
                ren(m, W - m - (int(g.uniform(80, 360)) if g.random() < .2 else 0), y); y += 29
            y += 26
        t = np.linspace(0, 1, 60); cv2.polylines(a, [np.stack([W - m - 260 + 220 * t, H - 130 + 24 * np.sin(t * 19 + k) * (1 - t * .5) + 10 * np.sin(t * 47)], 1).astype(np.int32)], False, .28, 4, cv2.LINE_AA); a = cv2.GaussianBlur(a, (0, 0), 1.1); o.append(cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA))
    return [np.ascontiguousarray(np.stack([cv2.resize(q, (w // d, h // d), interpolation=cv2.INTER_AREA) for q in o]).astype(np.float32)) for d in (1, 2, 4)]
DOC = None

@nb.njit(**_J)
def _pinta(px, py, iz, uv, nr, tri, T, zb, acc, jx, jy, es, dsol, au, ad, ex, tr, cara):
    H, W, _ = acc.shape; th, tw = T.shape; TI = (1., .88, .70)
    for t in range(tri.shape[0]):
        a, b, c = tri[t, 0], tri[t, 1], tri[t, 2]; ax, ay, bx, by, cx, cy = px[a] + jx, py[a] + jy, px[b] + jx, py[b] + jy, px[c] + jx, py[c] + jy; ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(ar) < 1e-6: continue
        x0, x1 = max(0, int(np.floor(min(ax, bx, cx) - .5))), min(W - 1, int(np.ceil(max(ax, bx, cx) - .5))); y0, y1 = max(0, int(np.floor(min(ay, by, cy) - .5))), min(H - 1, int(np.ceil(max(ay, by, cy) - .5)))
        for y in range(y0, y1 + 1):
            qy = y + .5
            for x in range(x0, x1 + 1):
                qx = x + .5; w0 = ((bx - qx) * (cy - qy) - (by - qy) * (cx - qx)) / ar; w1 = ((cx - qx) * (ay - qy) - (cy - qy) * (ax - qx)) / ar; w2 = 1 - w0 - w1
                if w0 < -1e-5 or w1 < -1e-5 or w2 < -1e-5: continue
                i = w0 * iz[a] + w1 * iz[b] + w2 * iz[c]
                if i <= zb[y, x]: continue
                zb[y, x] = i; k0, k1, k2 = w0 * iz[a] / i, w1 * iz[b] / i, w2 * iz[c] / i
                n0 = k0 * nr[a, 0] + k1 * nr[b, 0] + k2 * nr[c, 0]; n1 = k0 * nr[a, 1] + k1 * nr[b, 1] + k2 * nr[c, 1]; n2 = k0 * nr[a, 2] + k1 * nr[b, 2] + k2 * nr[c, 2]; l = 1 / np.sqrt(n0 * n0 + n1 * n1 + n2 * n2 + 1e-12); n0 *= l; n1 *= l; n2 *= l
                f = -1. if n2 > 0 else 1.; n0 *= f; n1 *= f; n2 *= f                                            # la normal mira a la cámara
                u = k0 * uv[a, 0] + k1 * uv[b, 0] + k2 * uv[c, 0]; v = k0 * uv[a, 1] + k1 * uv[b, 1] + k2 * uv[c, 1]; U = min(max(u * tw - .5, 0.), tw - 1.01); V = min(max(v * th - .5, 0.), th - 1.01); iu, iv = int(U), int(V); fu, fv = U - iu, V - iv
                tx = (T[iv, iu] * (1 - fu) + T[iv, iu + 1] * fu) * (1 - fv) + (T[iv + 1, iu] * (1 - fu) + T[iv + 1, iu + 1] * fu) * fv
                frente = (f > 0) == (cara > 0); tinta = tx if frente else 1 - (1 - tx) * .16                    # por detrás la tinta apenas se trasluce
                d = n0 * dsol[0] + n1 * dsol[1] + n2 * dsol[2]; di = d if d > 0 else 0.; de = -d if d < 0 else 0.; h = .5 + .5 * n1; pasa = tr * de * (1 - (1 - tx) * .75)
                acc[y, x, 0] = .84 * tinta * (es[0] * di + au[0] * h + ad[0] * (1 - h) + ex[0]) + es[0] * pasa * TI[0]; acc[y, x, 1] = .84 * tinta * (es[1] * di + au[1] * h + ad[1] * (1 - h) + ex[1]) + es[1] * pasa * TI[1]; acc[y, x, 2] = .84 * tinta * (es[2] * di + au[2] * h + ad[2] * (1 - h) + ex[2]) + es[2] * pasa * TI[2]; acc[y, x, 3] = 1.

_x, _y = np.meshgrid(np.linspace(-.5, .5, NX), np.linspace(-.5, .5, NY), indexing='ij'); GX, GY = _x.ravel(), _y.ravel(); UV = np.stack([GX + .5, .5 - GY], 1).astype(np.float32)
_i, _j = np.meshgrid(np.arange(NX - 1), np.arange(NY - 1), indexing='ij'); _a = (_i * NY + _j).ravel(); TRI = np.concatenate([np.stack([_a, _a + NY, _a + NY + 1], 1), np.stack([_a, _a + NY + 1, _a + 1], 1)]).astype(np.int32)
def _rot(a, k): c, s = np.cos(a), np.sin(a); i, j = ((1, 2), (2, 0), (0, 1))[k]; M = np.eye(3); M[i, i] = M[j, j] = c; M[i, j] = -s; M[j, i] = s; return M
def malla(h, t):
    al = h.get('alto', .30); an = al / 1.414; k = h.get('curva', 2.) * (1 + .35 * np.sin(TAU * h.get('late', .5) * t + h.get('q', 0))); k = k if abs(k) > .05 else .05; x, y = GX * an, GY * al; a = k * y; Y, Z = np.sin(a) / k, (1 - np.cos(a)) / k
    Z = Z + h.get('tuerce', 1.) * x * y * 2.2 + .012 * al / .3 * np.sin(4.2 * x / al + TAU * 1.1 * t + h.get('q', 0)) * (GX + .5); g, v = h['giro'], h.get('vel', (0, 0, 0)); M = _rot(g[0] + v[0] * t, 1) @ _rot(g[1] + v[1] * t, 0) @ _rot(g[2] + v[2] * t, 2); X = np.stack([x, Y, Z], 1) @ M.T + np.asarray(h['P'](t), float)
    G = X.reshape(NX, NY, 3); return X, np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)).reshape(-1, 3)

LUZ = {'sol': (3.4, 2.35, 1.35), 'hacia': (.42, .50, .76), 'arriba': (.42, .38, .36), 'abajo': (.20, .15, .11), 'extra': (.0, .0, .0), 'trans': .50}       # 'hacia': de dónde viene el sol; z positivo es a contraluz
def disco(r):
    n = int(np.ceil(r)) * 2 + 1; y, x = np.mgrid[:n, :n] - n // 2; k = np.clip(r - np.hypot(x, y) + .5, 0, 1).astype(np.float32); return k / k.sum()
def pintar(lin, hojas, t, focal, foco=1.6, apertura=.010, luz=None, dt=.5 / 24, pasadas=14, detras=None):
    """Pone las hojas sobre lin (HxWx3 lineal), de atrás hacia adelante. focal en anchos de cuadro; foco y apertura en metros.
    detras: solo las hojas más lejanas que esa distancia (número negativo: solo las más cercanas)."""
    global DOC
    if DOC is None: DOC = impresos()
    L = {**LUZ, **(luz or {})}; H, W = lin.shape[:2]; F = focal * W; A = lambda q: np.asarray(L[q], np.float64); ds = A('hacia'); ds = ds / np.linalg.norm(ds); cola = []
    for h in hojas:
        t0, t1 = h.get('vive', (-99, 99))
        if t < t0 or t > t1: continue
        P = np.asarray(h['P'](t), float); al = h.get('alto', .30)
        if P[2] < .06 or P[2] > 30 or (detras is not None and (P[2] < detras if detras > 0 else P[2] >= -detras)): continue
        R = al * .62 * F / max(P[2] - al * .5, .05); x, y = P[0] / P[2] * F + W / 2, H / 2 - P[1] / P[2] * F
        if x + R < 0 or x - R > W or y + R < 0 or y - R > H: continue
        cola.append((P[2], h))
    for z, h in sorted(cola, key=lambda q: -q[0]):
        coc = min(apertura / 2 * abs(z - foco) / z * F / foco, W * .05); e = 1 if coc < 3.5 else 2 if coc < 8 else 4; w_, h_ = (W + e - 1) // e, (H + e - 1) // e; n = pasadas if e == 1 else max(6, pasadas // e); q = []; al = h.get('alto', .30)
        for k in range(n): X, N = malla(h, t + ((k + .5) / n - .5) * dt); Z = np.maximum(X[:, 2], .03); q.append(((X[:, 0] / Z * F + W / 2) / e, (H / 2 - X[:, 1] / Z * F) / e, 1 / Z, N))
        px, py = np.concatenate([a[0] for a in q]), np.concatenate([a[1] for a in q]); m = int(coc / e * 1.2) + 3                     # con margen: el desenfoque necesita lo que queda fuera del cuadro
        X0, X1, Y0, Y1 = max(-m, int(px.min()) - m), min(w_ + m, int(px.max()) + m + 1), max(-m, int(py.min()) - m), min(h_ + m, int(py.max()) + m + 1); x0, x1, y0, y1 = max(0, X0), min(w_, X1), max(0, Y0), min(h_, Y1)
        if x1 - x0 < 2 or y1 - y0 < 2: continue
        tam = al * F / z / e; T = DOC[0 if tam > 380 else 1 if tam > 170 else 2][h.get('doc', 0) % 7]; acc = np.zeros((Y1 - Y0, X1 - X0, 4), np.float32); una = np.empty_like(acc); zb = np.empty(acc.shape[:2], np.float32)
        for k, (a, b, c, N) in enumerate(q): una[:] = 0; zb[:] = 0; _pinta((a - X0).astype(np.float32), (b - Y0).astype(np.float32), c.astype(np.float32), UV, N.astype(np.float32), TRI, T, zb, una, ((k * .7548777) % 1) - .5, ((k * .5698403 + .25) % 1) - .5, A('sol'), ds, A('arriba'), A('abajo'), A('extra'), float(L['trans']), h.get('cara', 1)); acc += una
        acc /= n
        if coc / e > .6: acc = cv2.filter2D(acc, -1, disco(coc / e), borderType=cv2.BORDER_CONSTANT)
        c = acc[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0]
        if e > 1: X_, Y_ = min(W, x1 * e), min(H, y1 * e); c = cv2.resize(c, ((x1 - x0) * e, (y1 - y0) * e), interpolation=cv2.INTER_LINEAR)[:Y_ - y0 * e, :X_ - x0 * e]; s = np.s_[y0 * e:Y_, x0 * e:X_]
        else: s = np.s_[y0:y1, x0:x1]
        o = h.get('op', 1.); o = o(t) if callable(o) else o; lin[s] = lin[s] * (1 - c[..., 3:] * o) + c[..., :3] * o
    return lin

def tormenta(n, semilla, viento=(-1.6, .1, -.35), caja=((-3, 3), (-1.4, 1.5), (.7, 5.5)), alto=(.26, .34)):
    """Hojas que cruzan con el viento y remolinos; cada una vuelve a entrar por el otro lado cuando sale de la caja."""
    g = np.random.default_rng(semilla); o = []; c = np.array(caja, float); T = c[:, 1] - c[:, 0]
    for k in range(n):
        p0 = c[:, 0] + T * g.random(3); p0[2] = c[2, 0] + T[2] * (k + g.random()) / n; v = np.array(viento) * g.uniform(.6, 1.35, 3); q = g.uniform(0, TAU, 6); f = g.uniform(.25, .7, 3)
        def P(t, p0=p0, v=v, q=q, f=f): x = p0 + v * t + np.array((.16 * np.sin(TAU * f[0] * t + q[0]), .15 * np.sin(TAU * f[1] * t + q[1]) + .06 * np.sin(TAU * 2 * f[1] * t + q[3]), .10 * np.sin(TAU * f[2] * t + q[2]))); x[:2] = c[:2, 0] + (x[:2] - c[:2, 0]) % T[:2]; return x
        o.append(dict(P=P, giro=tuple(g.uniform(0, TAU, 3)), vel=tuple(g.normal(0, 1, 3) * (1.5, 2.2, 1.2)), curva=g.uniform(1, 5.5) * g.choice((-1, 1)), tuerce=g.uniform(-2, 2), late=g.uniform(.3, .9), q=q[5], doc=int(g.integers(0, 7)), cara=int(g.choice((-1, 1))), alto=g.uniform(*alto)))
    return o
