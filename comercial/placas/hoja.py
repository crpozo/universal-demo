"""Hoja de prueba: python hoja.py <placa> nombre=grupo:peso,grupo:peso ...   (lo no nombrado vale 0; 'resto' incluido)   deja <placa>_hoja.jpg"""
import sys, os; AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQ, '..', '..', '..', 'shared')); from comp import *
S = os.path.join(AQ, '..'); n = sys.argv[1]; f = f'{S}/{n}_p.exr' if '--final' not in sys.argv else f'{S}/{n}.exr'; p = Placa(f, f.replace(n, n + '_camara').replace('.exr', '.json')); H = []; print(sorted(p.luces), {k: round(float(v.max()), 2) for k, v in p.mascaras.items()})
for a in sys.argv[2:]:
    if '=' not in a: continue
    t, q = a.split('='); pe = {k: 0. for k in p.luces}
    for x in q.split(','): k, v = x.split(':'); t_ = None; k, *c = k.split('/'); v = tuple(float(v) * int(c[0][i:i + 2], 16) / 255 for i in (0, 2, 4)) if c else float(v); pe |= {g: v for g in p.luces if g == k or k == '*'}
    v = revelar(encuadre(p.mezcla(pe, resto=0).astype(np.float32))); print(t, 'quemado %.1f%%' % (100 * (v.min(-1) > 250).mean())); H.append(cv2.resize(cv2.cvtColor(v, cv2.COLOR_RGB2BGR), (960, 540), interpolation=cv2.INTER_AREA))
if len(H) % 2: H.append(np.zeros_like(H[0]))
cv2.imwrite(f'{S}/{n}_hoja.jpg', np.vstack([np.hstack(H[i:i + 2]) for i in range(0, len(H), 2)]), [1, 90])
