"""Texturas propias de la sala: concreto pulido, grano de yeso y detalle fino. Todo generado aquí.

  concreto.webp  2048², cubre los 14,4 m del piso sin repetirse. R mancha, G pulido, B temperatura
  detalle.webp   1024², repetible. R relieve del yeso, G grano del concreto, B ruido"""
import os, sys, numpy as np, cv2
AQUI = os.path.dirname(os.path.abspath(__file__)); DEST = os.path.join(os.path.dirname(os.path.dirname(AQUI)), 'src', 'museo', 'sala')
R = np.random.default_rng(11)
def norma(a): a = a - a.mean(); return a / a.std()
def ruido(n, bajo, alto, pend=1.0, sesgo=1.0):
    """Ruido repetible con energía entre dos frecuencias (ciclos por imagen) y caída pend. sesgo estira en x."""
    f = np.fft.fftfreq(n, 1 / n); fy, fx = np.meshgrid(f, f * sesgo, indexing='ij'); r = np.hypot(fx, fy) + 1e-6
    m = r ** -pend * np.exp(-(r / alto) ** 2) * (1 - np.exp(-(r / bajo) ** 2)); return norma(np.fft.ifft2(np.fft.fft2(R.standard_normal((n, n))) * m).real)
def torcer(a, k, n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32); u, v = ruido(n, 1, 9, 1.4), ruido(n, 1, 9, 1.4)
    return cv2.remap(a.astype(np.float32), (x + u.astype(np.float32) * k) % n, (y + v.astype(np.float32) * k) % n, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
def concreto(n=2048):
    nube = torcer(ruido(n, 3, 40, 1.25), n * .02, n); veta = torcer(ruido(n, 14, 160, 1.0), n * .012, n); fina = ruido(n, 90, 520, .5)
    # pasadas de la pulidora: arcos anchos, apenas visibles
    arco = np.zeros((n, n), np.float32)
    for _ in range(260):
        c = tuple(int(v) for v in R.integers(-n // 8, n * 9 // 8, 2)); r = int(R.uniform(.03, .10) * n); a = R.uniform(0, 360); cv2.ellipse(arco, c, (r, r), a, 0, R.uniform(70, 230), float(R.uniform(-1, 1)), int(R.uniform(8, 42)), cv2.LINE_AA)
    arco = norma(cv2.GaussianBlur(arco, (0, 0), 5))
    # manchas con borde: anillos de curado
    b = torcer(ruido(n, 4, 26, 1.1), n * .03, n); borde = np.exp(-((b - .9) / .10) ** 2) - .6 * np.exp(-((b + 1.1) / .16) ** 2)
    poros = np.zeros((n, n), np.float32); q = R.integers(0, n, (2600, 2)); poros[q[:, 0], q[:, 1]] = R.uniform(.3, 1, 2600); poros = cv2.GaussianBlur(poros, (0, 0), .9) * 5
    tono = .62 * nube + .52 * veta + .16 * fina + .30 * arco + .38 * borde - .55 * poros
    # dos fisuras finas
    fis = np.zeros((n, n), np.float32)
    for _ in range(3):
        p = R.uniform(.2, .8, 2) * n; g = R.uniform(0, 6.28); L = [p.copy()]
        for _ in range(140): g += R.normal(0, .16); p = p + 5 * np.array([np.cos(g), np.sin(g)]); L.append(p.copy())
        cv2.polylines(fis, [np.int32(np.array(L) * 16)], False, 1.0, 1, cv2.LINE_AA, 4)
    tono = norma(tono) - fis * 1.1
    liso = norma(.6 * torcer(ruido(n, 3, 24, 1.2), n * .02, n) + .5 * arco + .35 * veta + .25 * nube); temp = ruido(n, 2, 14, 1.2)
    return np.stack([.5 + tono * .115, .55 + liso * .17, .5 + temp * .17], -1)
def detalle(n=1024):
    grano = ruido(n, 45, 330, .55); llana = torcer(ruido(n, 5, 70, .9, 2.2), n * .015, n); yeso = norma(.85 * grano + .42 * llana)
    arena = ruido(n, 40, 500, .25); pun = ruido(n, 8, 60, .7); con = norma(.8 * arena + .6 * pun)
    return np.stack([.5 + yeso * .15, .5 + con * .15, .5 + ruido(n, 2, 30, 1.) * .15], -1)
def guardar(n, a, q):
    f = os.path.join(DEST, n); cv2.imwrite(f, np.clip(a[..., ::-1] * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q]); print(n, a.shape, os.path.getsize(f) // 1024, 'KB', 'desv', (a.std((0, 1)) * 255).round(1))
if __name__ == '__main__': guardar('concreto.webp', concreto(), 78); guardar('detalle.webp', detalle(), 74)
