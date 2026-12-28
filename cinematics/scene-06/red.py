"""Medidas y recorridos de la obra 06, comunes a Blender y a la composición. Metros; la sede está en el origen y su frente mira a -Y."""
import numpy as np, math
PISOS, ALTURA, PODIO = 3, 5.3, 1.0
AZOTEA = PODIO + PISOS * ALTURA
CENTRO = (.4, -3.6)                             # pabellón nuevo en la azotea
LOSAS, NIVEL = 4, 3.0                           # losas de porcelana del pabellón y altura entre ellas
BASE = AZOTEA + .35                             # nivel de la primera losa
GRUPOS = 3                                      # la corriente de los pisos avanza en tres fases
ESTADIO = (-2, 0)
RIO = [(-190, -20), (-120, -34), (-70, -46), (-30, -47), (8, -40), (38, -22), (56, 8), (66, 48), (98, 92), (160, 130), (260, 165), (420, 200)]
FRENTE = -13.0                                  # borde delantero de las losas; la oficina va corrida DY hacia el frente para verse mejor
DY = -2.6
TALLOS = (-4.5, 4.5)                            # columnas por donde sube la red
def piso(k): return PODIO + k * ALTURA
def losa(k):
    """Semiancho en x, semiancho en y, giro y corrimiento de la losa k del pabellón."""
    return ((7.4, 6.2, 0., 0., 0.), (6.5, 5.6, .09, .3, .1), (6.9, 5.0, -.06, -.4, .3), (5.6, 5.0, .12, .3, 0.))[k]
def borde(k, crece=0., n=96):
    """Contorno de la losa k (superelipse suave), n×2, en metros del mundo."""
    a, b, g, x, y = losa(k); t = np.linspace(0, 2 * np.pi, n, endpoint=False); e = 2 / 3.6; c, s = np.cos(t), np.sin(t); P = np.stack([np.sign(c) * np.abs(c) ** e * (a + crece), np.sign(s) * np.abs(s) ** e * (b + crece)], 1); q, w = math.cos(g), math.sin(g)
    return np.stack([CENTRO[0] + x + P[:, 0] * q - P[:, 1] * w, CENTRO[1] + y + P[:, 0] * w + P[:, 1] * q], 1)
def cota(k): return BASE + k * NIVEL
MESAS = [(-8.4, -7.6), (.4, -8.0), (8.4, -7.5)]  # islas del frente de cada piso, antes de correr DY
def suben():
    """Dos tallos continuos por delante de las columnas, del primer piso al pabellón, y en cada piso una rama por isla que nace en su mesa
    y se une al tallo más cercano. Devuelve (puntos, tramos, desfase, grosor); el desfase hace que el pulso siga de la rama al tallo."""
    f = FRENTE - .16; T = [(x, [(x, f, piso(0) + .5), (x, f, piso(1)), (x, f, piso(2)), (x, f, AZOTEA - .2), (x * .99, f + .1, AZOTEA + .62), (x * .90, f + 1.1, AZOTEA + .95), (x * .72 + .1, f + 2.4, AZOTEA + .62), (x * .60 + .2, CENTRO[1] - 6.35, cota(0) + .02)]) for x in TALLOS]; paso = 2.35; o = []
    L = [np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(P), axis=0), axis=1))][-1] for _, P in T]; J = [round(l / paso) for l in L]
    for (x, P), j in zip(T, J): o.append((P, j, 0, 1.0))
    for k in range(PISOS):
        z = piso(k) + .2
        for mx, my in MESAS:
            x = min(TALLOS, key=lambda t: abs(t - mx) + (.1 if t < 0 else 0)); g = np.sign(x - mx) or 1; y = my + DY; une = z + 2.7
            P = [(mx + g * .5, y - .55, z + .86), (mx + g * 1.1, y - 1.0, z + .40), (mx + (x - mx) * .55, FRENTE + .62, z + .10), (x - g * .55, FRENTE + .1, z + .34), (x, f, z + 1.35), (x, f, une)]; l = np.linalg.norm(np.diff(np.array(P), axis=0), axis=1).sum(); j = max(2, round(l / paso)); o.append((P, j, (round((une - piso(0) - .5) / paso) - j) % GRUPOS, .72))
    return o
def arco(a, b, alto, lado=0.):
    """Arco suave entre dos puntos, con comba hacia arriba y hacia un lado (metros en el centro)."""
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, 13)[:, None]; d = b - a; q = np.array([-d[1], d[0], 0]) / (np.hypot(d[0], d[1]) + 1e-9); return a + d * t + (np.array([0, 0, 1.]) * alto + q * lado) * 4 * t * (1 - t)
