"""Limpia los mapas horneados y los guarda para el navegador: raíz cuadrada de la luz entre 0 y ESC.  luz.py <carpeta de trabajo> <carpeta destino>"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shared')); from placa import limpiar
ESC = 3.2
for n in ('dia-suelo', 'dia-casa', 'noche-suelo', 'noche-casa'):
    f = f'{sys.argv[1]}/{n}.npy'
    if not os.path.exists(f): print('falta', n); continue
    a = np.nan_to_num(np.load(f).astype(np.float32)); c, hay = a[..., :3], a[..., 3] > .5
    if n.endswith('suelo'): hay &= c.sum(-1) > 0
    i = nd.distance_transform_edt(~hay, return_distances=False, return_indices=True); c = c[tuple(i)]                 # rellena los márgenes con el texel válido más cercano
    d = limpiar(np.clip(c, 0, 12))
    if n.endswith('casa'):                                                                                         # quita manchas: techo y muro a lo largo del arco, lo demás parejo
        f = int(.44 * len(d)); h = hay[..., None].astype(np.float32); g = lambda z, s: nd.gaussian_filter(z, (*s, 0)); s1, s2 = (.7, 7), (1.5, 1.5); d = np.concatenate([g(d[:f] * h[:f], s1) / np.maximum(g(h[:f], s1), 1e-3), g(d[f:] * h[f:], s2) / np.maximum(g(h[f:], s2), 1e-3)])
    d = np.where(hay[..., None], d, d[tuple(i)]); x = np.sqrt(np.clip(d / ESC, 0, 1))[::-1] * 255 + np.random.default_rng(1).uniform(0, 1, d.shape); im = Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)); im.save(f'{sys.argv[2]}/luz-{n}.webp', quality=88, method=6); print(n, 'media', d[hay].mean(0).round(3), 'p99', np.percentile(d[hay], 99).round(2), os.path.getsize(f'{sys.argv[2]}/luz-{n}.webp') // 1024, 'KB')
