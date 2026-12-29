"""Texturas de madera del pabellón, a partir del roble de assets/modelos (Poly Haven, CC0).  texturas.py <carpeta con wall.oak-0.webp> <destino>
listones.webp: 1,2 x 1,2 m, doce listones; el canal alfa se guarda aparte como relieve en listones-n.webp. roble.webp: tabla lisa."""
import sys, numpy as np
from PIL import Image
o = np.asarray(Image.open(sys.argv[1] + '/wall.oak-0.webp').convert('RGB').resize((1024, 1024), Image.LANCZOS), np.float32) / 255; r = np.random.default_rng(4); n = 1024; k = 12; w = n / k; g = o.mean(-1); print('media', o.reshape(-1, 3).mean(0))
if np.abs(np.diff(g, axis=0)).mean() > np.abs(np.diff(g, axis=1)).mean(): o = o.transpose(1, 0, 2); g = g.T                    # veta vertical
x = (np.arange(n) + .5) / w; i = np.floor(x).astype(int); f = x - i; d = np.minimum(f, 1 - f) * 100                                # mm hasta el borde del listón
det = o / o.reshape(-1, 3).mean(0); s = np.zeros_like(o)
for q in range(k): m = i == q; c = np.nonzero(m)[0]; a = r.integers(0, n - len(c)); s[:, c] = np.roll(det[:, a:a + len(c)], r.integers(n), 0) * (.90 + .20 * r.random())
base = np.array([.80, .695, .575]); perfil = np.clip((d - 8) / 7, 0, 1); luz = .13 + .87 * perfil ** .7; s = np.clip(base * (1 + (s - 1) * 1.25) * luz[None, :, None], 0, 1); Image.fromarray((s * 255).astype(np.uint8)).save(sys.argv[2] + '/listones.webp', quality=86, method=6)
al = np.clip((d - 8) / 10, 0, 1); al = al * al * (3 - 2 * al); nx = -(np.roll(al, -1) - np.roll(al, 1)) * 2.2; nz = np.ones(n); l = np.hypot(nx, nz); N = np.stack([nx / l, 0 * nx, nz / l], -1) * .5 + .5; Image.fromarray((np.tile(N[None], (64, 1, 1)) * 255).astype(np.uint8)).save(sys.argv[2] + '/listones-n.webp', quality=95)
t = np.clip(np.array([.80, .70, .58]) * (1 + (det - 1) * 1.2), 0, 1); Image.fromarray((t * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(sys.argv[2] + '/roble.webp', quality=86, method=6)
