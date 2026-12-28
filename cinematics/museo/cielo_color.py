"""Color final del cielo a partir de las nubes trazadas. Separado para ajustar el tono sin volver a trazar."""
import os, numpy as np, cv2
AQUI = os.path.dirname(os.path.abspath(__file__)); DEST = os.path.join(os.path.dirname(os.path.dirname(AQUI)), 'src', 'museo', 'sala'); SAL = os.path.join(os.path.dirname(AQUI), 'renders', 'museo')
o = np.load(os.path.join(SAL, 'nubes.npy')); n = len(o); v, u = np.mgrid[0:n, 0:n]; u, v = (u + .5) / n * 2 - 1, (v + .5) / n * 2 - 1; r = np.hypot(u, v)[..., None]
L, A, a = (cv2.GaussianBlur(o[..., i], (0, 0), .8 * max(1, n / 1536)) for i in range(3)); q = r[..., 0]; ex = np.maximum(q, 1e-6); sol = np.array([.42, .38, .82]); sol /= np.linalg.norm(sol)
mu = np.sin(q * np.pi / 2) * (u * sol[0] + v * sol[1]) / ex + np.cos(np.minimum(q, 1) * np.pi / 2) * sol[2]; mu = mu[..., None]; h = np.clip(r, 0, 1) ** 2
azul = np.array([.31, .52, .90]) * (1 - h) + np.array([.60, .76, .92]) * h + np.exp((mu - 1) * 20) * np.array([.35, .32, .22]) + np.exp((mu - 1) * 4) * .05
c = azul * (1 - a[..., None]) + L[..., None] * np.array([.80, .785, .75]) + A[..., None] * np.array([.80, .815, .87]); c = np.where(c > .7, .7 + .23 * (1 - np.exp(-(c - .7) / .23)), c); c = np.clip(c, 0, 1)
s = np.where(c > .0031308, 1.055 * c ** (1 / 2.4) - .055, c * 12.92).astype(np.float32); f = os.path.join(DEST, 'cielo.webp'); m = s if n == 1536 else cv2.resize(s, (1536, 1536), interpolation=cv2.INTER_CUBIC); m = np.clip(m, 0, 1)
cv2.imwrite(f, (m[::-1, :, ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90]); print('cielo.webp', os.path.getsize(f) // 1024, 'KB', 'máx', m.max(), 'cobertura', a.mean())
cv2.imwrite(os.path.join(SAL, 'ver_cielo_final.jpg'), (cv2.resize(m, (800, 800), interpolation=cv2.INTER_AREA)[:, :, ::-1] * 255).astype(np.uint8))
