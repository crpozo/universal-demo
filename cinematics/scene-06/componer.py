"""Obra 06, Toda la empresa: los pulsos convergen de la ciudad y los pisos hacia la azotea, donde una pieza nueva se enciende nivel por nivel."""
import os, sys, json
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(os.path.dirname(A), 'shared')]
from comp import *
import red
R = os.path.join(estilo.RENDERS, 'scene-06'); S = os.environ.get('PLACA', '' if os.path.exists(f'{R}/placa.exr') else '_p')
p = Placa(f'{R}/placa{S}.exr', f'{R}/camara{S}.json'); EXPOSICION = .1; POSTER = 118; TAU = 2 * np.pi; G = red.GRUPOS
MEZCLA = {'sol': 1.0, 'cielo': .9, 'ciudad': .8, 'pantallas': 1.0}
NIEBLA = 1 - np.exp(-np.clip(np.minimum(p.z, 1500) - 135, 0, None) / 420); NIEBLA = np.clip(NIEBLA, 0, .80)[..., None].astype(np.float32); BRUMA = np.array([.62, .50, .46], np.float32)
escalon = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
g = np.random.default_rng(6); n = 70; ch = dict(a=g.uniform(0, TAU, n), r=g.uniform(2.2, 4.6, n), t=g.uniform(0, 1, n), v=g.integers(1, 3, n), s=g.uniform(.5, 1, n))

NODOS = np.array(json.load(open(f'{R}/nodos.json'))['nodos'], float)
def crece(f, k): return escalon(.14 + .05 * k, .22 + .05 * k, f) * (1 - escalon(.84 + .010 * (red.NIVELES - k), .93 + .008 * (red.NIVELES - k), f))

def pesos(f):
    w = {}
    for j in range(G):
        x = (2 * f - j / G) % 1; c = max(np.exp(-((x - .16) / (.10 if x < .16 else .24)) ** 2), np.exp(-((x - 1.16) / .10) ** 2)); w[f'flujo_{j:02d}'] = .22 + 1.2 * c
    for k in range(red.NIVELES): w[f'nuevo_{k}'] = .03 + crece(f, k) * (1.05 + .18 * np.sin(TAU * (2 * f - k / red.NIVELES)))
    for k in range(red.PISOS): w[f'piso_{k}'] = 1 + .22 * np.exp(-(((2 * f - .30 - k * .14 + .5) % 1 - .5) / .13) ** 2)
    return w

def cuadro(i):
    f = fase(i); lin = p.mezcla({**MEZCLA, **pesos(f), 'sol': MEZCLA['sol'] * (1 + .05 * np.sin(TAU * f - 1))})
    lin *= 1 - NIEBLA; lin += NIEBLA * BRUMA
    w = pesos(f); puntos(lin, p, NODOS[:, :3], AZUL, .55, [9 * w[f'flujo_{int(q):02d}'] for q in NODOS[:, 3]], cubre=.4)
    t = (ch['t'] + ch['v'] * f) % 1; a = ch['a'] + TAU * .35 * t; rr = ch['r'] * (1 - .45 * t); alto = red.NIVELES * red.SALTO + 1.5; viva = np.interp(f, [0, .12, .3, .82, .95, 1], [0, 0, 1, 1, 0, 0])
    puntos(lin, p, np.stack([red.CENTRO[0] + rr * np.cos(a), red.CENTRO[1] + rr * np.sin(a), red.AZOTEA + .8 + t * alto], 1), CIAN, .055, 5 * ch['s'] * np.sin(np.pi * t) ** .7 * viva)
    destello(lin, 1.3, .07); return encuadre(lin, dx=12 * np.sin(TAU * f), dy=-4 * np.cos(TAU * f), zoom=1.014)

if __name__ == '__main__':
    for i in sys.argv[1:] or ['0', '110']: ver(cuadro(int(i)), f'{R}/cuadro_{i}.jpg', EXPOSICION)
