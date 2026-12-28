"""Placa FUTURO de la película: la oficina nueva a contraluz. Dos brazos asientan la última pieza junto a dos personas; detrás, siluetas.

  python escena.py --modo gris|luz [--escala .3] [--m 12] [--t 27]      prueba con los brazos puestos
  python escena.py --modo placa [--escala 1] [--m 32]                    renders/promo/futuro.exr (sufijo _p si escala < 1), sin los brazos de delante
  python escena.py --modo brazos [--desde 0 --hasta 36] [--m 16] [--ancho 1000]     renders/promo/brazos/0000.exr ... RGBA con la escena como máscara
Sin niebla: la composición la pone por profundidad."""
import os, sys, math
AQ = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(AQ, '..', '..', '..', 'cinematics'); sys.path[:0] = [AQ, os.path.join(C, 'shared'), os.path.join(C, 'scene-01'), os.path.join(C, 'scene-05')]
from comun import *
import placa, forma, bmesh, random, oficina as O, materiales as mt
from mathutils import Euler
from brazo import Brazo
D = carpeta('promo'); modo = arg('modo', 'luz'); esc = float(arg('escala', 1 if modo in ('placa', 'brazos') else .3)); m = int(arg('m', 32 if modo == 'placa' else 16 if modo == 'brazos' else 12)); suf = '' if esc >= 1 else '_p'; NC = 36
sc = bpy.context.scene; sc.cycles.transparent_max_bounces = 24; col = {n: bpy.data.collections.new(n) for n in ('sala', 'fondo', 'mesa', 'personas', 'pieza', 'moviles')}
for c in col.values(): sc.collection.children.link(c)
def pon(d, c, p=(0, 0, 0), g=0., s=1., r=(0, 0)): o = bpy.data.objects.new(d.name, d); o.location = p; o.rotation_euler = (*r, g); o.scale = (s,) * 3; col[c].objects.link(o); return o

# ---------- sala: piso pulido, techo alto con vigas y un ventanal entero al fondo ----------
FONDO, ANCHO, ALTO = 15., 9.5, 6.2
p = O.Pieza(); p.caja((0, 4, -.1), (2 * ANCHO + .4, 26, .2), 'piso', 0); pon(p.malla('piso'), 'sala')
p = O.Pieza(); p.caja((-ANCHO - .12, 4, ALTO / 2), (.24, 26, ALTO), 'muro', .006); p.caja((0, 4, ALTO + .1), (2 * ANCHO + .4, 26, .2), 'muro_liso', 0); p.caja((0, -9.1, ALTO / 2), (2 * ANCHO, .2, ALTO), 'muro_liso', 0)
for i in range(6): p.caja((0, -6 + i * 4, ALTO - .22), (2 * ANCHO, .22, .44), 'muro_liso', .01)
for x0, x1, eje, f in ((-ANCHO, ANCHO, 0, FONDO), (-2., FONDO, 1, ANCHO)):
    T = lambda a, z: (a, f, z) if eje == 0 else (f, a, z); Dm = lambda a, b, h: (a, b, h) if eje == 0 else (b, a, h); n = round((x1 - x0) / 1.9); c = (x0 + x1) / 2
    for i in range(n + 1): p.caja(T(x0 + (x1 - x0) * i / n, ALTO / 2), Dm(.07, .16, ALTO), 'grafito', .005)
    for z in (.06, 3.1, ALTO - .06): p.caja(T(c, z), Dm(x1 - x0, .12, .06), 'grafito', .004)
p.caja((ANCHO + .1, -5.5, ALTO / 2), (.24, 7, ALTO), 'muro', .006); pon(p.malla('estructura'), 'sala')
p = O.Pieza(); p.lamina((-ANCHO, FONDO), (ANCHO, FONDO), .05, ALTO, 'ventana'); p.lamina((ANCHO, -2.), (ANCHO, FONDO), .05, ALTO, 'ventana'); vidrio = pon(p.malla('ventanas'), 'sala')

# ---------- mesa y pieza (la de la obra 05, a escala 1,6) ----------
MESA, PZ, KE = .90, V((.25, -.04, .90)), 1.6
p = O.Pieza(); p.caja((.24, .02, MESA - .022), (1.62, .86, .044), 'porcelana', .008, None, 3); p.caja((.24, .02, MESA - .06), (1.50, .74, .034), 'grafito', .003)
for x in (-.42, .90):
    for y in (-.28, .32): p.tubo([(x, y, MESA - .06), (x + (.05 if x > 0 else -.05), y * 1.12, .0)], [.026, .018], 'grafito', 16)
p.caja((.24, .02, .22), (1.34, .035, .035), 'grafito', .005)
pon(p.malla('mesa'), 'mesa'); tab = O.Pieza(); tab.caja((0, 0, .004), (.24, .17, .008), 'negro', .003, None, 3); pon(tab.malla('tableta'), 'mesa', (.80, -.24, MESA), .35); pon(O.m_taza('ceramica'), 'mesa', (.93, .16, MESA), .6)
def m_vidrio():
    M = bpy.data.materials.new('vidrio_pieza'); M.use_nodes = True; I = M.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (.955, .980, 1, 1); I['Roughness'].default_value = .015; I['IOR'].default_value = 1.5; I['Transmission Weight'].default_value = 1; return M
VID = m_vidrio()
def prisma(k):
    d = bpy.data.meshes.new(f'prisma{k}'); d.from_pydata(forma.prisma(k).tolist(), [], forma.CARAS); bm = bmesh.new(); bm.from_mesh(d); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.0022, segments=2, affect='EDGES', profile=.5); bm.to_mesh(d); bm.free(); d.materials.append(VID); d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(16)); return d
ULT = 0                                                               # el último prisma: el más alto, atrás
fijos = [pon(prisma(k), 'pieza', PZ, 0, KE) for k in range(6) if k != ULT]; ultimo = pon(prisma(ULT), 'moviles', PZ, 0, KE)
p = O.Pieza(); p.torno([(0, .0008), (.070, .0008)], 'anillo', n=64); nuc = pon(p.malla('nucleo'), 'pieza', PZ, 0, KE); nuc.lightgroup = 'pieza'

# ---------- brazos de delante: trayectorias por cuadro (0 a 35; llegan en el 27) ----------
A, B = Brazo('A', (-.42, .93, 0), col['moviles'], 'pieza'), Brazo('B', (1.22, .98, 0), col['moviles'], 'pieza')
u = lambda k: V((*forma._v(forma.ANG[k]), 0)); eje = lambda k: (-math.sin(forma.ANG[k]), math.cos(forma.ANG[k])); agarre = lambda k, h: PZ + (V((*forma.CEN, 0)) + u(k) * .058) * KE + V((0, 0, forma.ALTOS[k] * KE * h))
MIT = .5 * (np.linalg.norm(forma.prisma(ULT)[1, :2] - forma.prisma(ULT)[3, :2]) * .97) * KE + .001
GA, GB = agarre(ULT, .84), PZ + V((.176, 0, .13))                       # el segundo brazo apoya la pinza cerrada contra el costado de la pieza: la sostiene
CA = curva([(-.98, .76, 1.36), (-.84, .52, 1.60), (-.50, .28, 1.79), (-.04, .10, 1.87), (GA.x - .02, GA.y, GA.z + .45), (GA.x, GA.y, GA.z + .20), tuple(GA)], 400); CB = curva([(1.74, .84, 1.24), (1.58, .58, 1.55), (1.20, .28, 1.70), (.78, .08, 1.55), (GB.x + .05, GB.y, GB.z + .22), tuple(GB)], 400)
mj = lambda x: (lambda q: q ** 3 * (q * (q * 6 - 15) + 10))(min(max(x, 0.), 1.))
def en(C, s): i = min(max(s, 0), 1) * (len(C) - 1); j = min(int(i), len(C) - 2); return V(C[j] + (C[j + 1] - C[j]) * (i - j))
def avance(f, fin):
    """Parte ya en movimiento, frena largo y se posa: nada de golpes al llegar."""
    x = min(max(f / fin, 0), 1); return .72 * (1 - (1 - x) ** 2.6) + .28 * mj(x)
def cuadro(f):
    sa, sb = avance(f, 27), avance(f, 24); pa, pb = en(CA, sa), en(CB, sb); A.poner(pa, eje(ULT), MIT); B.poner(pb, (0, 1), .010 + .035 * (1 - mj((f - 12) / 11))); ultimo.location = PZ + (pa - GA); bpy.context.view_layer.update()

# ---------- personas ----------
with bpy.data.libraries.load(os.path.join(AQ, 'personas.blend')) as (a, b): b.objects = list(a.objects)
gente = {o.name.split('_')[0]: o.data for o in b.objects}
_d = gente['coloca']; _bm = bmesh.new(); _bm.from_mesh(_d); _bl = {i for i, x in enumerate(_d.materials) if x and 'blouse' in x.name.lower()}      # faldón de la blusa: asomaba bajo la cintura del pantalón
bmesh.ops.delete(_bm, geom=[f for f in _bm.faces if f.material_index in _bl and f.calc_center_median().z < .975], context='FACES'); _bm.to_mesh(_d); _bm.free()
def mirando(x, y, a): return math.atan2(a[1] - y, a[0] - x) - math.pi / 2
pon(gente['coloca'], 'personas', (-.93, -.22, 0), mirando(-.93, -.22, (.10, .0))); q = pon(gente['tableta'], 'personas', (1.42, -.26, 0), mirando(1.42, -.26, (.95, .55)))
t2 = O.Pieza(); t2.caja((0, 0, 0), (.185, .255, .008), 'negro', .003, None, 3); t2.caja((0, 0, .0045), (.170, .240, .001), 'negro_brillo', 0); ta = pon(t2.malla('tableta2'), 'personas'); ta.matrix_world = q.matrix_basis @ Matrix.Translation((-.03, .385, 1.135)) @ Euler((.42, 0, 0)).to_matrix().to_4x4()

# ---------- fondo: otros brazos, dos carros autónomos y unas palmas ----------
R = random.Random(9)
for i, (x, y, obj, h) in enumerate(((-3.3, 5.0, (-2.55, 4.3), 1.45), (2.9, 4.6, (2.15, 3.9), 1.25), (-1.35, 8.2, (-.55, 7.5), 1.7), (4.9, 8.6, (3.95, 8.1), 1.2), (1.35, 11.8, (.45, 11.1), 1.5), (-5.6, 10.4, (-4.8, 9.6), 1.35))):
    b = Brazo(f'F{i}', (x, y, 0), col['fondo'], 'artificial'); b.poner((*obj, h), (math.cos(i), math.sin(i)), .05); p = O.Pieza(); p.caja((*obj, .43), (1.3, .8, .86), 'porcelana', .012); p.caja((*obj, .03), (1.24, .74, .06), 'grafito', 0)
    if i % 2: p.caja((obj[0] + .1, obj[1], .99), (.34, .30, .26), 'porcelana', .01)
    pon(p.malla('banco'), 'fondo')
for x, y, g in ((-2.2, 6.6, .3), (3.2, 10.2, -.5)):
    p = O.Pieza(); p.caja((0, 0, .20), (1.15, .72, .24), 'porcelana', .07, None, 5); p.caja((0, 0, .08), (1.0, .64, .10), 'grafito', .02); p.caja((0, 0, .335), (.98, .60, .03), 'grafito', .008)
    for k in range(3): p.caja((-.24 + .24 * k * 1.0, 0, .35 + .13), (.22, .46, .26), 'porcelana' if k != 1 else 'carton', .012)
    pon(p.malla('carro'), 'fondo', (x, y, 0), g)
gr = O._traer('personas/personas.blend', ['pie_3_paul_m', 'pie_1_sofia_m']); pon(gr['pie_3_paul_m'], 'fondo', (-3.35, 3.55, 0), .9 - math.pi / 2); pon(gr['pie_1_sofia_m'], 'fondo', (3.4, 7.2, 0), .6)
for i, (x, y, s) in enumerate(((-6.4, 5.6, 1.3), (6.3, 6.0, 1.25), (-3.9, 12.9, 1.4), (6.9, 12.6, 1.3))): pon(O._una(f'palma{i % 2}', O.m_palma, i % 2 + 1, 46, 1.45), 'fondo', (x, y, 0), R.uniform(0, 6), s)

# ---------- luz de amanecer, a contraluz ----------
sol(hacia=(.30, -.93, -.27), fuerza=9, angulo=math.radians(2.2), color=(1, .70, .44), grupo='contraluz')
o = area((0, FONDO - .3, 3.1), (0, 0, 1.6), 18, 2700, (1, .86, .72), 'contraluz', 5.8); o.visible_camera = False
cielo((1, .90, .80), 1.55, 'cielo'); o = area((ANCHO - .3, 5.5, 3.0), (0, 3, 1.2), 16, 560, (.84, .91, 1), 'cielo', 5.4); o.visible_camera = False
for pos, mir, t, e, ty in (((-3.4, -4.6, 3.6), (0, 0, 1.0), 3.4, 95, 2.2), ((3.2, -5.0, 2.8), (.4, 0, 1.0), 2.6, 45, 2.2)): o = area(pos, mir, t, e, (1, .95, .90), 'artificial', ty); o.visible_camera = o.visible_glossy = False
o = area((0, 1.5, ALTO - .6), (0, 1.4, 0), 6, 160, (1, .95, .88), 'artificial', .5); o.visible_camera = False
l = bpy.data.lights.new('pieza', 'POINT'); l.energy = 5; l.color = (.07, .25, 1); l.shadow_soft_size = .08; o = bpy.data.objects.new('pieza', l); o.location = PZ + V((0, -.02, .16)); sc.collection.objects.link(o); grupo_luz(o, 'pieza'); o.visible_camera = o.visible_glossy = o.visible_transmission = False
for x in [x for c in col.values() for x in c.objects if x.lightgroup]: grupo_luz(x, x.lightgroup)
cam = camara((.02, -4.05, 1.45), (.09, 0, 1.30), 35, 4.0, 4.0); estilo.preparar(sc, m, esc); sc.cycles.transmission_bounces = 9; sc.cycles.max_bounces = 9
f0 = float(arg('t', 27))
if modo == 'revisa':                                                   # recorre los cuadros sin renderizar: alcance de los brazos y separación entre pinzas
    for f in range(NC):
        cuadro(f); a, b = (x.p['pinza'].matrix_world.translation for x in (A, B)); print(f, 'A', [round(v, 2) for v in a], 'B', [round(v, 2) for v in b], 'separación', round((a - b).length, 2))
    sys.exit()
if modo in ('gris', 'luz'):
    cuadro(f0)
    if modo == 'gris': gris()
    sacar(f'{D}/futuro_{modo}{arg("sal", "")}.png')
elif modo == 'placa':
    # los brazos de delante no se ven, pero en su pose final dejan sombra, reflejo y refracción: así la capa se apoya en la escena
    cuadro(27)
    for o in col['moviles'].objects: o.visible_camera = False
    placa.sacar(sc, cam, f'{D}/futuro{suf}.exr', mascaras={'personas': [col['personas']], 'pieza': [o for o in fijos]}, transparentes=[vidrio, *fijos], camara=f'{D}/futuro_camara{suf}.json')
else:
    W = int(arg('ancho', 1000)); r = sc.render; r.resolution_x, r.resolution_y = W, round(W * .5625); r.film_transparent = True; r.use_persistent_data = True; c = sc.cycles; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 6, 2, 2, 6; c.adaptive_threshold = .04; c.denoising_prefilter = 'FAST'
    for k, x in col.items():
        if k != 'moviles':
            for o in x.objects: o.is_holdout = True
    im = r.image_settings
    try: im.media_type = 'IMAGE'
    except Exception: pass
    im.file_format = 'OPEN_EXR'; im.color_mode = 'RGBA'; im.color_depth = '16'; im.exr_codec = 'ZIP'; os.makedirs(f'{D}/brazos{suf}', exist_ok=True); t0 = time.time()
    for f in range(int(arg('desde', 0)), int(arg('hasta', NC)), int(arg('cada', 1))):
        cuadro(f); r.filepath = f'{D}/brazos{suf}/{f:04d}.exr'; r.use_file_extension = False; bpy.ops.render.render(write_still=True); print(f'BRAZOS {f} {time.time() - t0:.1f} s', flush=True)
