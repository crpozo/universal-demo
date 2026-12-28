import sys, os; A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A]
import time, json, resource; import campo_render as c, numpy as np, estilo
cam = json.load(open(c.D + '/camara.json')); W, H = 1000, 562
u = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_utime
o = c.limpiar
def L(*a, **k): t, v = time.time(), u(); r = o(*a, **k); print(f'  limpiar {time.time() - t:.2f} s, cpu {u() - v:.2f}'); return r
c.limpiar = L; c.cuadro_campo(0, 64, 36, 2, cam)
for S in (4, 8):
    t, v = time.time(), u(); c.cuadro_campo(50, W, H, S, cam); print(S, f'{time.time() - t:.2f} s, cpu {u() - v:.2f}')
