"""Cielo de la claraboya: nubes volumétricas trazadas aquí (numba). Mapa acimutal: centro = cenit, borde = horizonte.

  cielo.py [lado] [pasos]     traza y guarda renders/museo/nubes.npy; el color final lo pone cielo_color.py"""
import os, sys, time, numpy as np, numba as nb
AQUI = os.path.dirname(os.path.abspath(__file__)); SAL = os.path.join(os.path.dirname(AQUI), 'renders', 'museo'); nb.set_num_threads(3)
J = nb.njit(fastmath=True, inline='always')
@J
def h3(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffffff) / 16777215.
@nb.njit(fastmath=True)
def valor(x, y, z, s):
    i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); f, g, h = x - i, y - j, z - k; f, g, h = f * f * (3 - 2 * f), g * g * (3 - 2 * g), h * h * (3 - 2 * h)
    a = (h3(i, j, k, s) * (1 - f) + h3(i + 1, j, k, s) * f) * (1 - g) + (h3(i, j + 1, k, s) * (1 - f) + h3(i + 1, j + 1, k, s) * f) * g
    b = (h3(i, j, k + 1, s) * (1 - f) + h3(i + 1, j, k + 1, s) * f) * (1 - g) + (h3(i, j + 1, k + 1, s) * (1 - f) + h3(i + 1, j + 1, k + 1, s) * f) * g
    return a * (1 - h) + b * h
@nb.njit(fastmath=True)
def fbm(x, y, z, n, s):
    a, t, c = .5, 0., 0.
    for o in range(n): t += a * valor(x, y, z, s + o); c += a; a *= .5; x, y, z = x * 1.72 + y * 1.05 + 3.1, y * 1.72 - x * 1.05 + 9.2, z * 2.07 + 1.3
    return t / c
B0, B1 = 1.5, 2.3                    # base y tope de las nubes, km
@nb.njit(fastmath=True)
def denso(x, y, z, fino):
    h = (z - B0) / (B1 - B0)
    if h <= 0 or h >= 1: return 0.
    forma = min(1., h / .12) * (1 - h) ** .5; c = fbm(x * .75 + 3.1, y * .75 - 1.3, z * .5, 3, 5); d = (c - .528) * 5.0 - (1 - forma) * .75
    if d <= -.45: return 0.
    q = fbm(x * 3.4, y * 3.4, z * 3.4, 3, 21); d += (abs(q * 2 - 1) * 2.2 - .42) * .55
    if fino and d > -.25: d += (fbm(x * 14, y * 14, z * 14, 3, 40) - .54) * .75
    return max(0., min(1., d * 1.6))
@nb.njit(parallel=True, fastmath=True)
def traza(n, pasos, sol):
    o = np.zeros((n, n, 4), np.float32)
    for j in nb.prange(n):
        for i in range(n):
            u, v = (i + .5) / n * 2 - 1, (j + .5) / n * 2 - 1; r = np.sqrt(u * u + v * v)
            if r > .82: continue
            t = r * np.pi / 2; dz = np.cos(t); dx, dy = np.sin(t) * u / max(r, 1e-6), np.sin(t) * v / max(r, 1e-6); a, b = B0 / dz, B1 / dz; ds = (b - a) / pasos; T, L, A = 1., 0., 0.; mu = dx * sol[0] + dy * sol[1] + dz * sol[2]
            f = .24 * (1 - .49) / (1 + .49 - 1.4 * mu) ** 1.5 + .62; s = a + ds * h3(i, j, 3, 9)
            for k in range(pasos):
                x, y, z = dx * s, dy * s, dz * s; d = denso(x, y, z, True)
                if d > 0:
                    m = 0.; q = .04
                    for l in range(5): m += denso(x + sol[0] * q, y + sol[1] * q, z + sol[2] * q, l < 1) * .05 * (1 + l); q += .05 * (1 + l)
                    e = np.exp(-m * 11.) + .40 * np.exp(-m * 2.4) + .18 * np.exp(-m * .6); h = (z - B0) / (B1 - B0); w = np.exp(-d * ds * 14.)
                    L += T * (1 - w) * e * f; A += T * (1 - w) * (.45 + .55 * h); T *= w
                    if T < .01: break
                s += ds
            o[j, i, 0], o[j, i, 1], o[j, i, 2], o[j, i, 3] = L, A, 1 - T, mu
    return o
if __name__ == '__main__':
    n, p = int(sys.argv[1]), int(sys.argv[2]); s = np.array([.42, .38, .82]); s /= np.linalg.norm(s); t = time.time(); o = traza(n, p, s); print('trazado', round(time.time() - t), 's', 'cobertura', o[..., 2].mean().round(2)); np.save(os.path.join(SAL, 'nubes.npy'), o)
