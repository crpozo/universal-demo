"""Recorridos de las corrientes de la obra 02: salen de las pantallas, bajan de la mesa, cruzan el piso y suben a la isla siguiente."""
import numpy as np
GRUPOS, TRAMOS = 10, 10
def rutas(o):
    I = [[np.array(q['pantalla']) for q in i['puestos']] for i in o['islas']]
    A, B, C, D, E, F = range(6); s = lambda q, z=None, dx=0, dy=0: (q[0] + dx, q[1] + dy, q[2] if z is None else z)
    # (puntos, grupo en que empieza, grosor)
    f2, f3, f0, f1 = I[F][2], I[F][3], I[F][0], I[F][1]
    return [
        # del puesto en primer plano, por el pasillo izquierdo, a la isla B
        ([s(f2, .93), s(f2, .84, -.45, .30), (-1.55, -3.1, .80), (-2.6, -2.7, .42), (-3.9, -2.1, .34), (-4.9, -1.2, .55), s(I[B][3], .92, .1, -.1)], 0, 1.0),
        # entre los dos monitores, cruza la mesa y sube a la isla C
        ([s(f2, .93), s(f2, .80, .45, -.12), (.52, -3.3, .80), (.48, -2.3, .78), (.15, -1.2, .42), (-.35, .2, .34), (-.7, 1.3, .45), s(I[C][2], .84, -.1, -.6), s(I[C][2], .93)], 2, 1.0),
        # del segundo puesto, por la derecha, a la isla E
        ([s(f3, .93), s(f3, .82, .5, .05), (2.55, -3.1, .74), (3.3, -2.5, .42), (4.3, -1.7, .36), (5.2, -1.2, .55), s(I[E][2], .84, 0, -.5), s(I[E][2], .93)], 4, 1.0),
        # C con D por el pasillo del fondo, E con D, y el cruce del centro
        ([s(I[C][3], .93), (1.6, 2.6, .80), (2.5, 3.2, .5), (3.4, 4.2, .5), (4.2, 5.0, .7), s(I[D][2], .93)], 9, .95),
        ([s(I[E][0], .93), (5.2, 1.6, .75), (4.5, 2.8, .45), (4.4, 4.2, .5), (4.9, 5.0, .8), s(I[D][2], .93, .1, 0)], 7, .95),
        ([(.30, -1.75, .60), (1.3, -.9, .38), (2.6, -.3, .34), (4.0, -.3, .42), (5.0, -.4, .7), s(I[E][2], .90, -.1, .05)], 4, .9),
    ]
