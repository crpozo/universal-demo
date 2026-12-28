"""Obra 05: la pieza. Seis prismas de vidrio óptico tallado, distintos entre sí, que encajan en un solo cuerpo: seis departamentos, una idea."""
import numpy as np
ALTO = .345                                              # el más alto (m)
ANG = np.radians((90, 30, 150, 210, 330, 270)); ALTOS = np.array((.345, .275, .305, .212, .172, .118)); CAIDA = np.array((.40, .62, .50, .66, .58, .46))      # detrás altos, delante bajos: se ven los seis
CEN = np.array((.006, -.004)); HOLGURA = .0011
_v = lambda g: np.stack([np.cos(g), np.sin(g)], -1)
_esq = {round(np.degrees(a)): _v(a) * r for a, r in zip(ANG, (.094, .101, .092, .098, .095, .104))}
_med = {g: _v(np.radians(g + d)) * r for g, d, r in ((0, 5, .083), (60, -4, .086), (120, 6, .084), (180, -3, .085), (240, 4, .087), (300, -5, .084))}
def prisma(k):
    """Vértices (abajo 4, arriba 4) del prisma k, con la tapa inclinada hacia afuera."""
    g = round(np.degrees(ANG[k])); P = np.array([CEN, _med[(g - 30) % 360], _esq[g], _med[(g + 30) % 360]]); c = P.mean(0); q = []
    for i in range(4):                                  # holgura pareja hacia adentro
        a, b, d = P[i - 1], P[i], P[(i + 1) % 4]; n1, n2 = (np.array((-(b - a)[1], (b - a)[0])) / np.linalg.norm(b - a)), (np.array((-(d - b)[1], (d - b)[0])) / np.linalg.norm(d - b)); q.append(b + (n1 + n2) / (1 + n1 @ n2) * HOLGURA)
    q = np.array(q); u = _v(ANG[k]); s = c + (q - c) * .965; t = (s - CEN) @ u; z = ALTOS[k] - CAIDA[k] * t; return np.concatenate([np.c_[q, np.full(4, .0006)], np.c_[s, z]])
CARAS = [(0, 3, 2, 1), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
ARISTAS = [(i, (i + 1) % 4) for i in range(4)] + [(i + 4, (i + 1) % 4 + 4) for i in range(4)] + [(i, i + 4) for i in range(4)]
def puntos(n, r):
    """n puntos sobre los prismas: más de la mitad en las aristas, para que las partículas los dibujen. Devuelve posición y prisma."""
    V = [prisma(k) for k in range(6)]; E = [(k, V[k][a], V[k][b]) for k in range(6) for a, b in ARISTAS]; L = np.array([np.linalg.norm(b - a) * (1 if a[2] > .01 or b[2] > .01 else .5) for _, a, b in E]); m = int(n * .56); i = r.choice(len(E), m, p=L / L.sum()); t = r.random((m, 1))
    A = np.array([e[1] for e in E])[i]; B = np.array([e[2] for e in E])[i]; X = [A + (B - A) * t]; K = [np.array([e[0] for e in E])[i]]
    F = [(k, V[k][list(c)]) for k in range(6) for c in CARAS[1:]]; ar = np.array([np.linalg.norm(np.cross(f[2] - f[0], f[3] - f[1])) for _, f in F]); i = r.choice(len(F), n - m, p=ar / ar.sum()); u, v = r.random((2, n - m, 1)); Q = np.array([f for _, f in F])[i]
    X.append((Q[:, 0] * (1 - u) + Q[:, 1] * u) * (1 - v) + (Q[:, 3] * (1 - u) + Q[:, 2] * u) * v); K.append(np.array([f[0] for f in F])[i]); return np.concatenate(X), np.concatenate(K)
