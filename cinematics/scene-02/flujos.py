"""Recorridos de las corrientes de la obra 02: salen de las pantallas, bajan de la mesa, cruzan el piso y suben a la isla siguiente."""
import numpy as np
GRUPOS, TRAMOS = 10, 10
def rutas(o):
    I = [[np.array(q['pantalla']) for q in i['puestos']] for i in o['islas']]
    A, B, C, D, E, F = range(6); s = lambda q, z=None, dx=0, dy=0: (q[0] + dx, q[1] + dy, q[2] if z is None else z)
    # (puntos, grupo en que empieza, grosor)
    f2, f3, f0, f1 = I[F][2], I[F][3], I[F][0], I[F][1]; M = .79                  # M: apenas sobre la mesa
    return [
        # nace en el puesto vecino, cruza el escritorio por delante de los equipos y se va por la derecha a la isla E en una curva larga
        ([(f2[0] - .1, f2[1] - .06, .80), (f2[0] + .22, f2[1] - .27, M), (f3[0] - .60, f3[1] - .24, M), (f3[0] - .05, f3[1] - .17, M), (f3[0] + .55, f3[1] - .16, M), (2.45, f3[1] + .02, .72), (3.25, -3.45, .58), (4.05, -2.85, .44), (4.8, -2.1, .40), (5.35, -1.4, .52), s(I[E][2], M + .02, -.25, -.25), s(I[E][2], .84, 0, -.05)], 0, 1.0),
        # del equipo del protagonista, por el fondo de la mesa, a la isla C
        ([(f3[0] + .05, f3[1] - .04, .81), (f3[0] - .30, f3[1] + .26, M + .01), (.72, -2.95, .80), (.38, -2.35, .70), (.18, -1.5, .46), (.22, -.4, .32), (.30, .8, .32), (.30, 1.6, .46), s(I[C][3], M, -.35, -.45), s(I[C][3], .84, 0, -.05)], 3, 1.0),
        # cruce del centro: de C a E y de E a D
        ([s(I[C][3], .84, .1, -.05), (1.7, 2.0, .62), (2.4, .9, .30), (3.3, .2, .28), (4.4, .3, .40), s(I[E][0], M, -.4, .1), s(I[E][0], .84)], 6, .95),
        ([s(I[E][0], .84, .1, 0), (5.7, 1.6, .55), (4.9, 2.9, .28), (4.9, 4.2, .34), s(I[D][2], M, -.2, -.3), s(I[D][2], .84)], 8, .95),
        ([s(I[C][1], .84), (1.7, 4.4, .6), (2.8, 5.0, .34), (3.9, 5.3, .5), s(I[D][2], .86, -.1, 0)], 5, .9),
    ]
