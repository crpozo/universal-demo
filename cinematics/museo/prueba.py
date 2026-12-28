"""Imágenes de prueba y cielo de baja resolución para iluminar. El cielo sale de Poly Haven (CC0), ver FUENTES.md."""
import os, sys, numpy as np, cv2, OpenEXR
SAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'renders', 'museo'); os.makedirs(SAL, exist_ok=True)
S = sys.argv[1]
c = OpenEXR.File(S).channels(); a = c['RGB'].pixels if 'RGB' in c else np.stack([c[x].pixels for x in 'RGB'], -1); a = np.maximum(0, a[..., :3].astype(np.float32))
g = a.mean(-1, keepdims=True); a = a * np.minimum(1, 6 / np.maximum(g, 1e-4)); m = a[:80].mean((0, 1)); print('cielo alto', m); a = a / a[:80].mean() * 1.0
OpenEXR.File({'type': OpenEXR.scanlineimage, 'compression': OpenEXR.ZIP_COMPRESSION}, {'RGB': a.astype(np.float32)}).write(os.path.join(SAL, 'cielo_luz.exr'))
R = np.random.default_rng(4); h, w = 576, 1280; y, x = np.mgrid[0:h, 0:w].astype(np.float32); T = [(255, 170, 69), (41, 98, 255), (105, 220, 255), (255, 150, 60), (41, 98, 255), (120, 160, 255)]
for k in range(6):
    b = np.zeros((h, w, 3), np.float32) + np.array([(70, 60, 50), (90, 95, 105), (60, 66, 78), (50, 45, 48), (22, 26, 40), (110, 120, 140)][k], np.float32) * (.6 + .8 * (y / h)[..., None])
    for _ in range(160): s, t = R.integers(20, 130, 2); i, j = R.integers(0, w), R.integers(0, h); b[j:j + t, i:i + s] = b[j:j + t, i:i + s] * .4 + R.uniform(30, 215) * .6 * np.array([1.05, 1, .93])
    for q in range(3):
        f = h * (.3 + .2 * q) + 70 * np.sin(x / w * 6.3 * (1 + q * .5) + q * 2 + k); d = np.abs(y - f); b += np.exp(-(d / 5) ** 2)[..., None] * 255 + np.array(T[k], np.float32) * (np.exp(-(d / 34) ** 2) * .9)[..., None]
    cv2.imwrite(os.path.join(SAL, f'prueba{k}.png'), np.clip(b, 0, 255).astype(np.uint8)[..., ::-1])
