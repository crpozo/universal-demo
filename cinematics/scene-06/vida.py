"""Vida secundaria de la obra 06: autos que circulan (cajas dibujadas con el pintor de la 01) y agua que se mueve."""
import numpy as np, cv2
TAU = 2 * np.pi
# Los carriles esquivan los autos estacionados de la placa (renders/scene-06/choques.py lo comprueba) y empiezan y terminan donde no se ven:
# detrás de la sede o fuera de cuadro. Ojo: al cerrar el bucle desaparecen los autos de los últimos `espacios * separación` metros y nacen otros
# tantos al inicio, así que esos dos extremos tienen que quedar ocultos.
CARRILES = [([(-44, 55.2), (170, 55.2)], 2, 27.0), ([(-39, 49.5), (-41.8, 42), (-42.2, 27), (-48.2, 11), (-48.8, -1), (-52, -10.8), (-60, -10.8), (-88, -10.8)], 1, 31.0),
            ([(-150, 88.2), (160, 88.2)], 1, 24.0), ([(160, 84.8), (-150, 84.8)], 1, 29.0)]   # (puntos, espacios por bucle, separación en metros)

def _via(P):
    from scipy.interpolate import splprep, splev
    P = np.array(P, float)
    if len(P) == 2: C = P[0] + (P[1] - P[0]) * np.linspace(0, 1, 400)[:, None]
    else:
        C = np.vstack([a + (b - a) * np.linspace(0, 1, 60, endpoint=False)[:, None] for a, b in zip(P, P[1:])] + [P[-1:]]); k = np.hanning(41); k /= k.sum(); d = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; s = np.linspace(0, d[-1], 900); C = np.stack([np.interp(s, d, C[:, i]) for i in (0, 1)], 1); D = np.pad(C, ((20, 20), (0, 0)), 'edge'); C = np.stack([np.convolve(D[:, i], k, 'valid') for i in (0, 1)], 1)
    return C, np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]

class Autos:
    """parte: 0 carrocería, 1 cabina. Cada auto toma, al cerrar el bucle, el lugar del que lleva delante; por eso los de un carril son iguales."""
    trans = 0.
    def __init__(s, parte):
        x0, x1, w, z0, z1, m = ((-2.0, 2.0, .86, .24, .86, .10), (-1.15, 1.0, .74, .80, 1.36, .42))[parte]; v = []; n = []
        base = np.array([(x0, -w, z0), (x1, -w, z0), (x1, w, z0), (x0, w, z0), (x0 + m, -w + .06, z1), (x1 - m, -w + .06, z1), (x1 - m, w - .06, z1), (x0 + m, w - .06, z1)])
        for q in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): a = base[list(q)]; k = np.cross(a[1] - a[0], a[3] - a[0]); k /= np.linalg.norm(k); v.append(a); n += [k] * 4
        s.V, s.N = np.vstack(v), np.array(n); s.tri = np.array([t for i in range(5) for t in ((4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3))], np.int32); s.uv = np.zeros((20, 2), np.float32)
        s.car = [(*_via(P), k, sep, i) for i, (P, k, sep) in enumerate(CARRILES)]; s.tono = np.concatenate([np.full(len(np.arange(0, L[-1] - sep * k, sep)), (.92, .16, .62, .92)[i] if parte == 0 else .07) for C, L, k, sep, i in s.car]); s.cara = np.zeros(len(s.tono))
    def sitio(s, f):
        o = []
        for C, L, k, sep, i in s.car:
            d = np.arange(0, L[-1] - sep * k, sep) + f * k * sep; a = lambda q: np.stack([np.interp(q, L, C[:, j]) for j in (0, 1)], 1); P = a(d); T = a(np.minimum(d + 1.2, L[-1])) - a(np.maximum(d - 1.2, 0)); o.append(np.c_[P, T / (np.linalg.norm(T, axis=1, keepdims=True) + 1e-9), np.clip(d / 12, 0, 1) * np.clip((L[-1] - d) / 12, 0, 1)])
        return np.vstack(o)
    def malla(s, f):
        q = s.sitio(f); t, l = q[:, 2:4], np.stack([-q[:, 3], q[:, 2]], 1); g = lambda W: np.concatenate([t[:, None] * W[None, :, 0:1] + l[:, None] * W[None, :, 1:2], np.broadcast_to(W[None, :, 2:], (len(q), len(W), 1))], -1); X = g(s.V); X[..., :2] += q[:, None, :2]; return X, g(s.N), q[:, 4]
    def faros(s, f):
        """(blancos, rojos) en metros."""
        q = s.sitio(f); t, l = q[:, 2:4], np.stack([-q[:, 3], q[:, 2]], 1); p = lambda a, b: np.c_[q[:, :2] + t * a + l * b, np.full(len(q), .62)]; return np.vstack([p(2.05, .6), p(2.05, -.6)]), np.vstack([p(-2.05, .62), p(-2.05, -.62)])

class Agua:
    """Rizos que recorren el río: desplazan el reflejo uno o dos pixeles, en ciclos enteros."""
    def __init__(s, p, mascara):
        s.m = cv2.erode(mascara, np.ones((3, 3), np.uint8)); y, x = np.nonzero(s.m > .02); s.caja = (y.min(), y.max() + 1, x.min(), x.max() + 1) if len(y) else None
        if s.caja: a, b, c, d = s.caja; s.X = p.mundo[a:b, c:d, :2]; s.k = p.ancho / 2000; s.Y, s.H = np.mgrid[0:b - a, 0:d - c].astype(np.float32); s.z = np.clip(110 / p.z[a:b, c:d], .2, 1.2); s.mm = s.m[a:b, c:d, None]
    def __call__(s, lin, f):
        if not s.caja: return lin
        a, b, c, d = s.caja; x, y = s.X[..., 0], s.X[..., 1]; o = lambda u, v, n, q: np.sin(u * x + v * y + TAU * n * f + q); h = (o(.9, .5, 2, 0) + o(-.6, 1.3, 3, 1) + .7 * o(2.1, -.8, 4, 2) + .5 * o(-1.7, -2.6, 5, 4)) * s.z * s.k; w = o(.35, -1.1, 2, 3) * s.z * s.k; q = lin[a:b, c:d]
        r = cv2.remap(q, s.H + (.9 * w).astype(np.float32), s.Y + (1.5 * h).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * (1 + .10 * o(1.4, .9, 3, 5) * o(-.5, 1.9, 2, 1))[..., None]; lin[a:b, c:d] = q + (r - q) * s.mm; return lin
