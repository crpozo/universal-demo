#!/usr/bin/env python3
"""Un cuadro definitivo por plano, con sus gráficos, en una hoja: hoja.jpg. hoja.py [plano ...] Sirve para revisar antes de que acaben los tramos."""
import json, os, sys
R = os.path.dirname(os.path.abspath(__file__)); os.chdir(R); T = json.load(open('tiempos.json')); P = T['planos'] + [['fin', T['duracion']]]; Q = [(n, a, b) for (n, a), (_, b) in zip(P, P[1:]) if len(sys.argv) < 2 or n in sys.argv[1:]]; ts = [a + (b - a) * (.86 if n not in ('1a', '4b') else .8) for n, a, b in Q]
sys.argv = [R + '/comercial.py', '--capa', '--procesos', '3']; sys.path.insert(0, R); import comercial as X, cv2, numpy as np
r = X.P.lote([round(t * 24) for t in ts], [None] * len(ts)); os.makedirs('tmp', exist_ok=True); f = []
for (n, *_), t in zip(Q, ts): x = r[round(t * 24)].copy(); [cv2.putText(x, f'{n}  {t:.1f}', (10, 350), 0, .6, c, g) for c, g in (((0, 0, 0), 4), ((255, 255, 255), 1))]; f.append(x[..., ::-1])
f += [f[0] * 0] * (-len(f) % 4); cv2.imwrite('hoja.jpg', np.vstack([np.hstack(f[i:i + 4]) for i in range(0, len(f), 4)]), [1, 91]); print('hoja.jpg', len(ts), 'planos')
