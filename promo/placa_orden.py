"""Placa propia de la película: la oficina en orden, de mañana, con EXACTAMENTE la cámara de la obra 01 y corrientes azules limpias
que nacen donde nacían los trazos ámbar. Permite el plano central: un frente de luz recorre la oficina y detrás todo queda resuelto.

  python placa_orden.py --escala 1 --m 48     renders/promo/placa.exr (sufijo _p si escala < 1). Solo con visto bueno de dirección."""
import os, sys, math
AQ = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(os.path.dirname(AQ), 'cinematics'); sys.path[:0] = [os.path.join(C, 'scene-01')]
from comun import *
import placa
D = carpeta('promo'); esc = float(arg('escala', .2)); m = int(arg('m', 8)); suf = '' if esc >= 1 else '_p'
mod, ofi = oficina(estado='orden', detalle='alto', luz='manana'); sc = bpy.context.scene; cam = camara((6, -15.8, 11.2), (.1, .7, .3), 40)
for o in ofi['luces'].objects: grupo_luz(o, o.lightgroup or 'artificial')
RUTAS = [
    ([(-6.2, 4.6, .8), (-5.4, 3.3, .42), (-4.9, 1.2, .25), (-5.0, -1.6, .22), (-4.0, -3.9, .22), (-2.2, -4.7, .24), (-.9, -4.2, .5), (-.35, -3.85, .8)], 0, 1.0),
    ([(-5.8, -.9, .8), (-5.3, -2.6, .3), (-3.2, -5.3, .22), (.4, -6.3, .22), (4.0, -5.6, .22), (6.7, -3.9, .25), (7.7, -1.9, .4), (7.25, -.4, .8)], 3, 1.0),
    ([(.1, 2.7, .8), (.5, 1.7, .38), (.9, .2, .25), (.6, -1.4, .3), (.55, -2.8, .8)], 6, .9),
    ([(4.6, 5.6, .8), (3.9, 4.3, .4), (4.3, 2.6, .25), (5.2, 1.4, .3), (5.9, .55, .8)], 8, .9),
    ([(-5.7, -.2, .8), (-4.5, .3, .32), (-2.7, .8, .25), (-1.3, 1.9, .4), (-.7, 2.85, .8)], 5, .9)]
estilo.preparar(sc, m, esc)
for P, des, g in RUTAS:
    K = curva(P, 420); s = np.linspace(0, 1, len(K)); br = np.clip(s / .04, 0, 1) * np.clip((1 - s) / .04, 0, 1); com = dict(desfase=des, brillo=br, tramos=10, prefijo='flujo')
    corriente(K, 10, radio=.0115 * g, color=estilo.AZUL, fuerza=9, hilos=3, abre=.05 * g, vueltas=3, resplandor=15, ancho_res=.04, **com); corriente(K, 10, radio=.008 * g, color=(.12, .55, 1), fuerza=8, hilos=1, **com)
CRISTAL = [o for o in ofi['objetos']['vidrios'].objects if o.data.name.startswith(('of_cristales', 'of_ventanas'))]
if arg('modo') == 'luz': sacar(f'{D}/orden_luz.png')
else: placa.sacar(sc, cam, f'{D}/placa{suf}.exr', transparentes=CRISTAL, camara=f'{D}/camara{suf}.json')
