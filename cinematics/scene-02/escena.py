"""Obra 02, Conectada. Uso: python escena.py [--modo gris|luz|placa] [--escala .3] [--m 16] [--cam a]
Oficina en orden, de mañana, cámara detrás de una persona. Las corrientes azules son tubos emisores por grupos de luz."""
import os, sys, math
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQ, os.path.join(os.path.dirname(AQ), 'scene-01')]
from comun import *
import placa, flujos
D = carpeta('scene-02'); modo = arg('modo', 'luz'); esc = float(arg('escala', .3)); m = int(arg('m', 12)); suf = '' if esc >= 1 else '_p'
mod, ofi = oficina(estado='orden', detalle='alto', luz='manana', cerrado=True); sc = bpy.context.scene
CAMS = {'a': ((-1.35, -6.9, 1.62), (1.6, 1.2, .98), 35, 3.0), 'b': ((-1.9, -6.6, 1.95), (1.9, 1.0, .75), 35, 3.6), 'c': ((-2.6, -6.2, 1.8), (2.6, .6, .8), 33, 3.6), 'd': ((2.6, -7.2, 2.0), (-1.0, 1.0, .75), 34, 3.8), 'e': ((-1.6, -7.0, 2.1), (.2, 1.0, .75), 35, 3.4), 'h': ((.15, -7.35, 1.95), (1.05, 1.5, .86), 34, 3.3), 'g': ((0, -7.4, 2.15), (.9, 1.5, .75), 33, 3.6)}
p, q, l, foco = CAMS[arg('cam', 'h')]; cam = camara(p, q, l, foco, float(arg('f', 2.0)))
estilo.preparar(sc, m, esc)
if modo == 'gris': gris()
else:
    for k, (P, des, grueso) in enumerate(flujos.rutas(ofi)):
        C = curva(P, 460); s = np.linspace(0, 1, len(C)); br = np.clip(s / .03, 0, 1) * np.clip((1 - s) / .03, 0, 1)
        corriente(C, flujos.GRUPOS, desfase=des, radio=.0075 * grueso, color=estilo.AZUL, fuerza=float(arg('fuerza', 7)), brillo=br, tramos=flujos.TRAMOS, prefijo='flujo', hilos=3, abre=.035 * grueso, vueltas=3)
if modo in ('gris', 'luz'): sacar(f"{D}/{modo}_{arg('cam', 'h')}.png")
else: placa.sacar(sc, cam, f'{D}/placa{suf}.exr', transparentes=[ofi['objetos']['vidrios']], camara=f'{D}/camara{suf}.json')
