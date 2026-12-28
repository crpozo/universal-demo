"""Hoja rápida para revisar: mirar.py <obra> <cuadro,cuadro,...> [columnas] [ancho]. Deja renders/scene-0N/mira.jpg"""
import sys, os, time, importlib.util
A = os.path.dirname(os.path.abspath(__file__)); n = int(sys.argv[1]); q = [int(x) for x in sys.argv[2].split(',')]; col = int(sys.argv[3]) if len(sys.argv) > 3 else 2; an = int(sys.argv[4]) if len(sys.argv) > 4 else 960
sys.path.insert(0, os.path.join(A, '..', 'shared')); import comp, cv2, numpy as np
s = importlib.util.spec_from_file_location('c', os.path.join(A, '..', f'scene-0{n}', 'componer.py')); m = importlib.util.module_from_spec(s); sys.modules['c'] = m; t = time.time(); s.loader.exec_module(m); print(f'carga {time.time() - t:.1f} s')
f = []
for i in q: t = time.time(); a = comp.revelar(m.cuadro(i), m.EXPOSICION); print(i, f'{time.time() - t:.2f} s', 'quemado %.2f%%' % (100 * (a.max(-1) > 250).mean())); f.append(cv2.resize(a, (an, round(an * a.shape[0] / a.shape[1])), interpolation=cv2.INTER_AREA))
while len(f) % col: f.append(np.zeros_like(f[0]))
cv2.imwrite(os.path.join(comp.RENDERS, f'scene-0{n}', 'mira.jpg'), np.vstack([np.hstack(f[i:i + col]) for i in range(0, len(f), col)])[..., ::-1], [1, 92])
