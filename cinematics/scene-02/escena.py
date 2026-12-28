"""Obra 02, Conectada. Uso: python escena.py [--modo gris|luz|placa] [--escala .3] [--m 16] [--cam a]
Oficina en orden, de mañana, cámara detrás de una persona. Las corrientes azules son tubos emisores por grupos de luz."""
import os, sys, math
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQ, os.path.join(os.path.dirname(AQ), 'scene-01')]
from comun import *
import placa, flujos
D = carpeta('scene-02'); modo = arg('modo', 'luz'); esc = float(arg('escala', .3)); m = int(arg('m', 12)); suf = '' if esc >= 1 else '_p'
mod, ofi = oficina(estado='orden', detalle='alto', luz='manana', cerrado=True); sc = bpy.context.scene
CAMS = {'a': ((-1.35, -6.9, 1.62), (1.6, 1.2, .98), 35, 3.0), 'b': ((-1.9, -6.6, 1.95), (1.9, 1.0, .75), 35, 3.6), 'c': ((-2.6, -6.2, 1.8), (2.6, .6, .8), 33, 3.6), 'd': ((2.6, -7.2, 2.0), (-1.0, 1.0, .75), 34, 3.8), 'e': ((-1.6, -7.0, 2.1), (.2, 1.0, .75), 35, 3.4), 'h': ((.15, -7.35, 1.95), (1.05, 1.5, .86), 34, 3.3), 'k': ((0, -6.6, 1.74), (2.5, 1.0, .84), 35, 2.65), 'l': ((.15, -6.45, 1.95), (2.2, .6, .72), 33, 2.3), 'g': ((0, -7.4, 2.15), (.9, 1.5, .75), 33, 3.6)}
p, q, l, foco = CAMS[arg('cam', 'k')]; cam = camara(p, q, l, foco, float(arg('f', 3.4)))
for j in (0, 1, 2):                                        # deja un solo protagonista en la isla del frente y quita caras que miran a cámara
    o = ofi['islas'][5]['puestos'][j]['persona']
    if o: bpy.data.objects.remove(o)
for o in ofi['objetos']['personas'].objects:                # la pareja que conversa queda de perfil, no de frente
    if abs(o.location.x - 1.55) < .05 and abs(o.location.y - 1.95) < .05: o.rotation_euler.z += 1.35
# ---------- mañana: sol rasante por el ventanal y cielo grande entrando por las dos fachadas de vidrio ----------
s = next(o for o in ofi['luces'].objects if o.type == 'LIGHT' and o.data.type == 'SUN'); e, a = math.radians(float(arg('elev', 14))), math.radians(float(arg('azim', 24)))
s.rotation_euler = V((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))).to_track_quat('Z', 'Y').to_euler(); s.data.color = (1, .84, .66); s.data.energy = 17; s.data.angle = math.radians(1.0)
b = s.copy(); b.data = s.data.copy(); e, a = math.radians(float(arg('elev', 14)) + .5), math.radians(float(arg('azim', 24)) + 1.5); b.rotation_euler = V((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(b); grupo_luz(s, 'sol_a'); grupo_luz(b, 'sol_b')
for o in ofi['objetos']['pantallas'].objects:               # tres familias de monitores que cambian por separado
    q = o.matrix_basis.translation; k = min(range(6), key=lambda i: math.dist(ofi['islas'][i]['centro'][:2], q[:2])); grupo_luz(o, 'pantallas_a' if k == 5 and q.x > .5 else 'pantallas_b' if k == 5 else 'pantallas_c')
for o in (area((12.8, 0, 2.3), (0, 0, 1.4), 19.5, 1500, (.86, .93, 1), 'ventanal', 3.4), area((8.4, 9.8, 2.3), (6, 0, 1.4), 9, 700, (.86, .93, 1), 'ventanal', 3.4), area((-1, -9.6, 3.6), (1, 0, .8), 9, 260, (1, .97, .93), 'relleno', 1.6)): o.visible_camera = o.visible_glossy = o.visible_transmission = False
CRISTAL = [o for o in ofi['objetos']['vidrios'].objects if o.data.name.startswith(('of_cristales', 'of_ventanas'))]      # los perfiles sí cuentan en la profundidad
estilo.preparar(sc, m, esc)
if modo == 'gris': gris()
else:
    for k, (P, des, grueso) in enumerate(flujos.rutas(ofi)):
        C = curva(P, 460); s = np.linspace(0, 1, len(C)); br = np.clip(s / .03, 0, 1) * np.clip((1 - s) / .03, 0, 1); F = float(arg('fuerza', 2.3)); com = dict(desfase=des, brillo=br, tramos=flujos.TRAMOS, prefijo='flujo')
        corriente(C, flujos.GRUPOS, radio=.0062 * grueso, color=estilo.AZUL, fuerza=F, hilos=3, abre=.032 * grueso, vueltas=3, resplandor=F * 5.5, ancho_res=.035, **com)
        corriente(C, flujos.GRUPOS, radio=.0042 * grueso, color=(.12, .55, 1), fuerza=F * 1.3, hilos=1, **com)
if modo in ('gris', 'luz'): sacar(f"{D}/{modo}_{arg('cam', 'k')}.png")
else:
    placa.esquinas_pantallas([o for o in ofi['objetos']['pantallas'].objects if o.lightgroup != 'pantallas_c'], f'{D}/pantallas.npy'); mapa_sol(sc, f'{D}/sol{suf}.npz', CRISTAL, lado=30, pix=1500)
    placa.sacar(sc, cam, f'{D}/placa{suf}.exr', transparentes=CRISTAL, mascaras={n: [ofi['objetos'][n]] for n in ('plantas', 'pantallas')}, camara=f'{D}/camara{suf}.json')
