"""Recorridos de la obra 01, en metros. Los usan Blender (trazos) y la composición (papeles)."""
import numpy as np
A, B, C, D, E, F = (-7, 5), (-6.5, -.5), (0, 3.2), (5.5, 6), (6.5, .2), (.5, -3.6)
# Papeles: salen de una mesa, vuelan en arco, se cruzan sobre el centro y caen al piso sin llegar.
PAPELES = [
    ([(-6.6, 5.2, .82), (-6.3, 5.2, 1.6), (-5.2, 4.8, 2.7), (-3.6, 3.9, 3.15), (-2.1, 2.4, 2.7), (-1.5, .9, 1.6), (-1.5, -.1, .6), (-1.6, -.4, .02)], 38),
    ([(5.2, 6.2, .82), (4.8, 6.3, 1.7), (3.6, 6.2, 2.9), (1.9, 5.3, 3.4), (.4, 3.6, 3.2), (.1, 1.8, 2.4), (.7, .5, 1.1), (1.0, .1, .02)], 40),
    ([(6.2, .4, .82), (6.0, .1, 1.6), (5.2, -1.2, 2.6), (3.9, -2.4, 2.8), (2.9, -2.9, 2.0), (2.6, -3.5, .9), (2.7, -4.1, .02)], 30),
    ([(-6.1, -.7, .82), (-5.8, -1.0, 1.5), (-4.9, -2.4, 2.4), (-3.5, -3.7, 2.6), (-2.2, -4.2, 1.9), (-1.6, -4.7, .8), (-1.6, -5.3, .02)], 30),
    ([(.9, -3.3, .82), (.9, -2.9, 1.7), (1.4, -1.6, 2.8), (2.6, .3, 3.3), (4.0, 2.0, 2.9), (4.7, 3.1, 1.6), (4.6, 3.8, .02)], 36),
]
# Unas pocas hojas pasan junto a la cámara, fuera de foco, por la orilla inferior del cuadro.
CERCA = ([(8.01, -8.0, 5.64), (7.54, -8.23, 5.17), (6.64, -8.37, 4.68), (5.34, -8.61, 4.27), (3.78, -9.03, 4.1), (2.19, -9.68, 4.35), (0.83, -10.3, 4.91), (-0.65, -10.93, 5.51)], 6)
# Algunas no llegan al piso: caen sobre otra mesa y se deslizan un poco antes de quedarse quietas.
RESBALAN = [
    ([(-5.9, .1, .82), (-5.2, .2, 1.6), (-3.6, 1.0, 2.9), (-1.9, 2.0, 2.5), (-1.0, 2.55, 1.2), (-.62, 2.72, .79), (-.30, 2.80, .775), (-.18, 2.82, .775)], 5),
    ([(5.9, -.3, .82), (5.4, -.9, 1.7), (4.2, -2.0, 2.9), (2.9, -2.9, 2.3), (1.9, -3.3, 1.2), (1.5, -3.42, .79), (1.2, -3.46, .775), (1.05, -3.47, .775)], 5),
]
def sueltas(semilla=12):
    """Hojas sobre las mesas y el piso que el aire mueve: (x, y, z, giro)."""
    g = np.random.default_rng(semilla); o = []
    for (x, y), r in zip((A, B, C, D, E, F), (.1, .05, 0, .08, -.1, .05)):
        for sx in (-1, 1):
            for lado in (-1, 1):
                for _ in range(2): u, v = g.uniform(-.55, .55), g.uniform(.36, .66); a, b = sx * .757 + (u if lado < 0 else -u), lado * (1.033 - v); o.append((x + a * np.cos(r) - b * np.sin(r), y + a * np.sin(r) + b * np.cos(r), .762, g.uniform(0, 6.28)))
    # en el piso, lejos de los vidrios y de los trazos: encima de ellos una hoja quieta parecía flotar
    T = np.vstack([np.array(t)[:, :2] for t in TRAZOS]); T = np.vstack([a + (b - a) * k for t in TRAZOS for a, b in zip(np.array(t)[:-1, :2], np.array(t)[1:, :2]) for k in (0, .33, .66)] + [T]).reshape(-1, 2)
    def muro(x, y): return min(np.hypot(x - min(max(x, min(a, c)), max(a, c)), y - min(max(y, min(b, d)), max(b, d))) for a, b, c, d in ((-3.4, 8, -3.4, -1.5), (-3.4, 1.2, 3.1, 1.2), (3.1, 7.6, 3.1, -1.6), (3.1, -1.6, 9.1, -1.6)))
    while len(o) < 48 + 22:
        x, y, q = g.uniform(-5.5, 5.5), g.uniform(-5.6, 1.0), g.uniform(0, 6.28)
        if muro(x, y) > .9 and np.hypot(*(T - (x, y)).T).min() > .55 and all(np.hypot(x - a, y - b) > 1.5 for a, b in (B, F)): o.append((x, y, .006, q))
    return o
def nudo(c, r, vueltas, fase0, alto, n=10, sale=1.0):
    """Lazo que se enreda: vueltas que se abren y cambian de altura."""
    t = np.linspace(0, 1, int(n * vueltas)); a = fase0 + 2 * np.pi * vueltas * t; q = r * (.65 + .35 * np.sin(2 * np.pi * t * 1.5 + fase0)); return [(c[0] + q[i] * np.cos(a[i]) * 1.25, c[1] + q[i] * np.sin(a[i]), c[2] + alto * np.sin(a[i] * 1.5 + 1) * .5 + .3 * t[i]) for i in range(len(t))]
# Trazos ámbar: arrancan con decisión, se enredan y se apagan antes de llegar.
TRAZOS = [
    [(-6.2, 4.6, .8), (-5.0, 3.6, .7), (-4.2, 2.4, .55)] + nudo((-1.2, .0, .8), .85, 2.4, 2.6, .5) + [(.9, .7, .9), (1.7, 1.5, .9)],
    [(-5.8, -.9, .8), (-4.6, -2.2, .4), (-3.0, -4.6, .25), (-.4, -6.0, .22), (2.2, -5.7, .3), (3.4, -4.2, .5)] + nudo((3.9, -2.9, .7), .55, 1.7, -1.4, .4) + [(4.6, -1.7, .8)],
    [(4.6, 5.6, .8), (3.9, 4.2, .6), (3.6, 2.6, .5), (2.6, .6, .5)] + nudo((1.2, -.8, .9), .7, 2.0, .6, .5) + [(-.4, -1.6, .8), (-1.4, -2.0, .75)],
    [(7.2, -.3, .8), (7.6, -2.0, .4), (6.4, -4.2, .25), (3.8, -5.2, .25), (1.2, -5.4, .3), (-1.6, -4.4, .35), (-2.8, -2.6, .5)] + nudo((-3.4, -1.0, .8), .6, 1.8, -.9, .4),
]
GRUPOS = 10
APAGA = [.62, 1.0, .50, .92]                     # dónde muere cada trazo (fracción de su largo): dos se quedan a medio camino
