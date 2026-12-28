"""Placa PERCHAS de la película: percha de bodega llena y ordenada, vista en diagonal, con un hueco del ancho de una caja y una cámara en el riel.

  python escena.py --modo gris|luz [--escala .3] [--m 12]     prueba
  python escena.py --modo placa [--escala 1] [--m 32]          renders/promo/perchas.exr (sufijo _p si escala < 1) y perchas_camara.json
Grupos: clave, ambiente, falta (azul dentro del hueco), barrido_0 a barrido_6 (franja azul que recorre la fila y termina en el hueco). Máscara: falta."""
import os, sys, math
AQ = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(AQ, '..', '..', '..', 'cinematics'); sys.path[:0] = [os.path.join(C, 'shared'), os.path.join(C, 'scene-01')]
from comun import *
import placa, random, oficina as O, materiales as mt
from estilo import lin
D = carpeta('promo'); modo = arg('modo', 'luz'); esc = float(arg('escala', 1 if modo == 'placa' else .3)); m = int(arg('m', 32 if modo == 'placa' else 12)); suf = '' if esc >= 1 else '_p'
mt.RECETAS.update(acero=mt._liso(lin('#d9d8d4'), .38, .25, .05, 6), porcelana=mt._liso(lin('#eae8e3'), .38, var=.03, escala=5), arcilla=mt._liso(lin('#b98b6e'), .55, var=.06), salvia=mt._liso(lin('#8d9a86'), .5, var=.06), piedra=mt._liso(lin('#a9a59c'), .6, var=.08), frasco=mt._liso(lin('#5b4636'), .12, var=.05, brillo=.6), tapa=mt._liso(lin('#2c2e32'), .4), cinta=mt._liso(lin('#cdb083'), .3, var=.05), chapa=mt._liso(lin('#a8a6a1'), .5, .1, .05, 4), visor=mt._liso(lin('#0c0d10'), .06), azul=mt._emite(estilo.AZUL, 5.))
sc = bpy.context.scene; col = sc.collection
def pon(d, p=(0, 0, 0), g=0.): o = bpy.data.objects.new(d.name, d); o.location = p; o.rotation_euler[2] = g; col.objects.link(o); return o
# percha a lo largo de X, el frente mira a -Y; niveles en z
NIV = (.12, .74, 1.30, 1.88, 2.46); FONDO_P, PASO = .50, 1.30; X0, X1 = -1.95, 5.85; HUECO = (1.11, 1.49)          # x del hueco, a la altura de los ojos (nivel de 1,30)
p = O.Pieza(); n = round((X1 - X0) / PASO)
for i in range(n + 1):
    x = X0 + i * PASO
    for y in (-FONDO_P / 2, FONDO_P / 2): p.caja((x, y, 1.42), (.045, .045, 2.84), 'acero', .005)
    for k in range(9): p.tubo([(x, -FONDO_P / 2, .3 + k * .28), (x, FONDO_P / 2, .3 + (k + (1 if k % 2 else -1) * .0) * .28)], .007, 'acero', 8)
for z in NIV:
    p.caja(((X0 + X1) / 2, 0, z - .012), (X1 - X0, FONDO_P - .03, .018), 'acero', .003)
    for y in (-FONDO_P / 2, FONDO_P / 2): p.caja(((X0 + X1) / 2, y, z - .022), (X1 - X0, .032, .058), 'acero', .006)
pon(p.malla('percha'))
# productos: cada tramo repite un mismo artículo bien formado
def caja(w, d, h, m_, cinta=True):
    p = O.Pieza(); p.caja((0, 0, h / 2), (w, d, h), m_, .005, None, 3)
    if cinta: p.caja((0, -d / 2 - .0004, h / 2), (.045, .0016, h * .995), 'cinta', 0); p.caja((0, 0, h + .0004), (.045, d, .0016), 'cinta', 0)
    else: p.caja((0, -d / 2 - .0004, h * .5), (w * .62, .0014, h * .42), 'piedra' if m_ == 'porcelana' else 'porcelana', 0)
    return p.malla('producto')
def frasco(r, h, m_, tapa='tapa'):
    p = O.Pieza(); p.torno([(0, 0), (r * .92, 0), (r, .006), (r, h * .70), (r * .93, h * .77), (r * .5, h * .83), (r * .46, h * .86)], m_, n=32); p.torno([(r * .50, h * .85), (r * .56, h * .86), (r * .56, h * .98), (r * .52, h), (0, h)], tapa, n=28); p.torno([(r * 1.004, h * .18), (r * 1.004, h * .58)], 'porcelana', n=32); return p.malla('producto')
def lata(r, h, m_): p = O.Pieza(); p.torno([(0, 0), (r * .96, 0), (r, .005), (r, h - .005), (r * .97, h), (r * .93, h - .004), (0, h - .004)], 'acero', n=32); p.torno([(r * 1.003, .012), (r * 1.003, h - .012)], m_, n=32); return p.malla('producto')
K = {'caja_g': (caja(.36, .40, .34, 'carton'), .37, .0, 1, 1), 'caja_m': (caja(.27, .38, .22, 'carton'), .28, .0, 1, 2), 'blanca': (caja(.24, .36, .30, 'porcelana', False), .25, .0, 1, 1), 'arcilla': (caja(.18, .32, .24, 'arcilla', False), .187, .0, 1, 1), 'salvia': (caja(.20, .34, .19, 'salvia', False), .207, .0, 1, 2),
     'frasco': (frasco(.047, .25, 'frasco'), .105, .115, 4, 1), 'lata': (lata(.052, .135, 'piedra'), .110, .115, 4, 2), 'lata2': (lata(.052, .135, 'salvia'), .110, .115, 4, 3), 'botella': (frasco(.040, .31, 'porcelana'), .092, .105, 4, 1)}
ALT = {'caja_g': .34, 'caja_m': .22, 'blanca': .30, 'arcilla': .24, 'salvia': .19, 'frasco': .25, 'lata': .135, 'lata2': .135, 'botella': .31}
ORD = [['caja_g', 'caja_m', 'caja_g', 'caja_m', 'caja_g', 'caja_g'], ['blanca', 'caja_m', 'lata', 'arcilla', 'caja_m', 'blanca'], ['CAJA', 'CAJA', 'CAJA', 'CAJA', 'lata2', 'arcilla'], ['caja_m', 'lata2', 'blanca', 'botella', 'caja_m', 'lata'], ['caja_g', 'blanca', 'caja_m', 'caja_g', 'caja_m', 'caja_g']]
R = random.Random(12); unidad = caja(.385, .27, .33, 'carton', False)
for j, z in enumerate(NIV):
    for i in range(n):
        a = X0 + i * PASO + .035; b = a + PASO - .07; t = ORD[j][i % 6]
        if t == 'CAJA':                                          # la fila del hueco: cajas iguales y, donde falta una, nada
            for k in range(3):
                x = a + (k + .5) * (b - a) / 3
                if not HUECO[0] < x < HUECO[1]: pon(unidad, (x, -.085 + R.gauss(0, .003), z), R.gauss(0, .006))
            continue
        d, w, dy, filas, capas = K[t]; q = int((b - a) / w); mar = (b - a - q * w) / 2
        for k in range(q):
            for f in range(filas):
                for c in range(capas): pon(d, (a + mar + (k + .5) * w + R.gauss(0, .0015), -.17 + f * dy if filas > 1 else R.gauss(0, .003), z + c * (ALT[t] + .0015)), R.gauss(0, .010 if filas == 1 else .5))
# sala: piso, muro y otra percha enfrentada al fondo del pasillo
p = O.Pieza(); p.caja((2, 0, -.05), (16, 14, .1), 'piso', 0); p.caja((2, .75, 2.2), (16, .1, 4.6), 'muro', 0); p.caja((9.2, -2, 2.2), (.1, 9, 4.6), 'muro_liso', 0); pon(p.malla('sala'))
# riel con la cámara: carcasa de porcelana, lente oscura y un punto azul
CX, CY, CZ = 1.72, -.44, 1.93
p = O.Pieza(); p.caja((2, CY, 2.06), (9, .040, .030), 'tapa', .004); p.caja((CX, CY, 2.022), (.12, .055, .05), 'tapa', .008); p.tubo([(CX, CY, 2.0), (CX, CY, 1.95)], .010, 'acero', 14)
for i in range(n + 1): p.caja((X0 + i * PASO, (CY - FONDO_P / 2) / 2, 2.085), (.03, abs(CY + FONDO_P / 2) + .02, .022), 'acero', .004)
pon(p.malla('riel')); c0 = V((CX, CY, CZ)); q = (V((HUECO[0] + .19, -.05, 1.47)) - c0).to_track_quat('Y', 'Z')
p = O.Pieza(); p.caja((0, 0, 0), (.080, .16, .075), 'porcelana', .022, None, 5); p.tubo([(0, .075, 0), (0, .112, 0)], [.032, .030], 'tapa', 28); p.tubo([(0, .106, 0), (0, .115, 0)], [.023, .022], 'visor', 28); cm = pon(p.malla('camara'), c0); cm.rotation_mode = 'QUATERNION'; cm.rotation_quaternion = q
p = O.Pieza(); p.caja((.027, .0802, .024), (.007, .003, .007), 'azul', 0); l = pon(p.malla('testigo'), c0); l.rotation_mode = 'QUATERNION'; l.rotation_quaternion = q; grupo_luz(l, 'ambiente')
# paredes del hueco: tres láminas finísimas que solo sirven de máscara y de superficie para el azul
hx, hw = (HUECO[0] + HUECO[1]) / 2, HUECO[1] - HUECO[0]; z0 = NIV[2]; T0, T1 = HUECO[0] - .05, HUECO[1] + .42       # la chapa del fondo que se ve por el hueco en diagonal
p = O.Pieza()
for a_, b_, za, zb in ((X0, X1, .05, z0), (X0, T0, z0, NIV[3] - .03), (T1, X1, z0, NIV[3] - .03), (X0, X1, NIV[3] - .03, 2.84)): p.caja(((a_ + b_) / 2, .262, (za + zb) / 2), (b_ - a_, .004, zb - za), 'chapa', 0)
pon(p.malla('chapa')); p = O.Pieza(); p.caja(((T0 + T1) / 2, .262, (z0 + NIV[3] - .03) / 2), (T1 - T0, .004, NIV[3] - .03 - z0), 'chapa', 0); p.caja((hx, -.02, z0 - .0015), (hw + .02, .44, .004), 'acero', 0); falta = pon(p.malla('falta'))
# ---------- luces ----------
def tira(x, w, e, g, z=None): o = area((x, -.20, z0 + .485), (x, .06, z0), w, e, estilo.AZUL, g, .05); o.visible_camera = o.visible_glossy = False; return o
tira(hx, hw * .85, 3.2, 'falta'); o = area((hx, .20, z0 + .30), (hx, -.2, z0 + .10), hw * .7, 1.3, (.10, .36, 1), 'falta', .3); o.visible_camera = o.visible_glossy = False
S = 7; xs = np.linspace(-.55, hx, S)
for k, x in enumerate(xs):                                       # franja vertical suave por tramo: ancho algo mayor que el paso, así funden sin costura
    o = area((x, -1.05, 1.52), (x, 0, 1.52), .10, 5.5, estilo.AZUL, f'barrido_{k}', 1.0); o.data.spread = math.radians(34); o.visible_camera = o.visible_glossy = False
o = area((-2.6, -2.7, 3.1), (1.4, 0, 1.3), 1.9, 190, (1, .88, .74), 'clave', 1.5); o.visible_camera = False
o = area((2.4, -1.9, 3.9), (2.2, -.2, 1.0), 6.5, 95, (1, .95, .89), 'ambiente', 1.2); o.visible_camera = False
cielo((.92, .94, 1), .22, 'ambiente')
cam = camara((-.35, -1.85, 1.5), (.86, 0, 1.47), 35, 2.42, 2.8); estilo.preparar(sc, m, esc)
if modo == 'gris': gris()
if modo == 'luz' and not arg('barrido'):
    for o in bpy.data.objects: o.hide_render = o.hide_render or o.lightgroup.startswith('barrido')
if modo in ('gris', 'luz'): sacar(f'{D}/perchas_{modo}.png')
else: placa.sacar(sc, cam, f'{D}/perchas{suf}.exr', mascaras={'falta': [falta]}, camara=f'{D}/perchas_camara{suf}.json')
