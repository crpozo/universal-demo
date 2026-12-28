#!/usr/bin/env python3
"""Revisión de los cuadros definitivos: que estén todos, sin parpadeos, sin cuadros repetidos ni vacíos. Los cortes entre planos se listan aparte."""
import cv2, json, os, numpy as np
from concurrent.futures import ThreadPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(f'{A}/tiempos.json')); N = round(T['duracion'] * 24); PL = [round(t * 24) for _, t in T['planos']]
def f(k): a = cv2.imread(f'{A}/cuadros/{k:04d}.png', cv2.IMREAD_REDUCED_COLOR_4); return None if a is None else (cv2.resize(a, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32), float((a.min(-1) > 250).mean()), float((a.max(-1) < 4).mean()), a.shape)
with ThreadPoolExecutor(3) as e: r = list(e.map(f, range(N)))
falta = [k for k, x in enumerate(r) if x is None]; print('faltan', len(falta), falta[:5])
if not falta:
    v = [x[0] for x in r]; d = np.array([np.abs(v[i + 1] - v[i]).mean() for i in range(N - 1)]); m = np.array([np.median(d[max(0, i - 6):i + 7]) for i in range(N - 1)]); print('tamaños', {x[3] for x in r})
    print('saltos fuera de un corte:', [(i + 1, round((i + 1) / 24, 2), round(float(d[i]), 1)) for i in range(N - 1) if d[i] > 3 * m[i] + 3 and min(abs(i + 1 - p) for p in PL) > 1])
    print('parpadeos:', [(k, round(k / 24, 2)) for k in range(1, N - 1) if min(d[k - 1], d[k]) > 2 * np.abs(v[k + 1] - v[k - 1]).mean() + 1.2]); print('repetidos:', [k for k in range(N - 1) if d[k] < .004][:10]); q = np.array([x[1] for x in r]); n = np.array([x[2] for x in r]); print(f'quemado máx {q.max():.3f} en {q.argmax()}, negro máx {n.max():.2f} en {n.argmax()}')
