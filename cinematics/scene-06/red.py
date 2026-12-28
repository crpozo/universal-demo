"""Medidas y recorridos de la obra 06, comunes a Blender y a la composición. Metros; la sede está en el origen y su frente mira a -Y."""
import numpy as np
PISOS, ALTURA, PODIO = 3, 5.3, 1.0
AZOTEA = PODIO + PISOS * ALTURA
NIVELES, SALTO = 8, 2.0                        # placas de la pieza nueva que crece en la azotea
CENTRO = (0.5, -1.5)
GRUPOS = 10
RIO = [(-190, -20), (-120, -34), (-70, -46), (-30, -47), (8, -40), (38, -22), (56, 8), (66, 48), (98, 92), (160, 130), (260, 165), (420, 200)]
def piso(k): return PODIO + k * ALTURA
FRENTE = -13.0                                  # borde delantero de las losas; la oficina va corrida DY hacia el frente para verse mejor
DY = -2.6
def suben():
    """Un tallo vertical por frente y, en cada piso, una rama que sale de su isla y se le une. Al final, los tallos entran a la pieza nueva."""
    o = []; f = FRENTE - .35
    for n, (x, d) in enumerate(((-6.4, 0), (.6, 3), (6.9, 6))):
        o.append(([(x, f, piso(0) + 1.6), (x, f, piso(1)), (x, f, piso(2)), (x, f, AZOTEA - .3), (x, f + .5, AZOTEA + .75), (x + (CENTRO[0] - x) * .25, f + 3.2, AZOTEA + .85), (CENTRO[0] + (x - CENTRO[0]) * .35, CENTRO[1] - 4.4, AZOTEA + .8), (CENTRO[0], CENTRO[1] - .5, AZOTEA + .8)], d, 1.0))
        for k in range(PISOS): y = (-.5, -3.6, .2)[n] + DY - 1.6; z = piso(k) + .2; o.append(([(x, y + 1.2, z + 1.15), (x, y, z + .95), (x, y - 1.8, z + .30), (x, f + 1.2, z + .25), (x, f + .1, z + .9), (x, f, z + 2.0)], d + 2 * k + 5, .75))
    return o
def arco(a, b, alto, lado=0.):
    """Arco suave entre dos puntos, con comba hacia arriba y hacia un lado (metros en el centro)."""
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, 13)[:, None]; d = b - a; q = np.array([-d[1], d[0], 0]) / (np.hypot(d[0], d[1]) + 1e-9); return a + d * t + (np.array([0, 0, 1.]) * alto + q * lado) * 4 * t * (1 - t)
