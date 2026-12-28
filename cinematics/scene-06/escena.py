"""Obra 06, Toda la empresa. Uso: python escena.py [--modo gris|luz|placa] [--escala .3] [--m 16] [--cam a]
Maqueta al amanecer: la sede en corte con tres pisos de la oficina, ciudad de porcelana, red azul y una pieza nueva que crece en la azotea."""
import os, sys, math, json, random
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQ, os.path.join(os.path.dirname(AQ), 'scene-01')]
from comun import *
import placa, red, ciudad
from ciudad import Bloque, mat
D = carpeta('scene-06'); modo = arg('modo', 'luz'); esc = float(arg('escala', .3)); m = int(arg('m', 12)); suf = '' if esc >= 1 else '_p'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
techos = ciudad.construir(curva)
# ---------- sede ----------
def poner(d, p=(0, 0, 0), g=0): o = bpy.data.objects.new(d.name, d); o.location = p; o.rotation_euler = (0, 0, g); sc.collection.objects.link(o); return o
def canto(o, b=.05): x = o.modifiers.new('canto', 'BEVEL'); x.width = b; x.segments = 2; x.limit_method = 'ANGLE'; return o
porc = mat('porcelana_sede', (.78, .765, .74), .35, coat=.2); led = mat('led_piso', (1, .80, .58), .5, em=15)
mod, ofi = oficina(estado='orden', detalle=arg('detalle', 'medio'), luz=None)
planta = ofi['raiz']; sc.collection.children.unlink(planta)
def isla(k):
    """Copia suelta de una isla de la oficina, centrada en su origen, para poblar el frente de cada piso."""
    x, y, _ = ofi['islas'][k]['centro']; c = bpy.data.collections.new(f'isla{k}'); c.instance_offset = (x, y, 0)
    for n in ('muebles', 'personas', 'pantallas', 'plantas'):
        for o in ofi['objetos'][n].objects:
            q = o.matrix_world.translation if o.parent else o.matrix_basis.translation
            if abs(q.x - x) < 1.75 and abs(q.y - y) < 1.75: c.objects.link(o)
    return c
islas = [isla(k) for k in range(6)]
FRENTES = [((-8.4, -7.6, .06, 5), (8.3, -7.4, -.05, 4)), ((-7.6, -7.5, -.04, 3), (.4, -8.2, .03, 0), (8.6, -7.6, .05, 1)), ((-8.2, -7.7, .03, 4), (7.8, -7.6, .06, 5))]
b = Bloque(); b.caja(-14.2, 14.2, red.FRENTE - .5, 9.0, .3, red.PODIO - .3, porc); b.caja(-15.2, 15.2, red.FRENTE - 1.8, 9.8, .3, .62, porc); canto(poner(b.malla('podio')))
for k in range(red.PISOS + 1):
    z = red.piso(k); b = Bloque(); b.caja(-13.9, 13.9, red.FRENTE, 8.6, z - .46, z - .02 if k < red.PISOS else z, porc); canto(poner(b.malla(f'losa{k}')), .06)
    if k == red.PISOS: break
    o = bpy.data.objects.new(f'planta{k}', None); o.instance_type = 'COLLECTION'; o.instance_collection = planta; o.location = (0, red.DY, z + .2); sc.collection.objects.link(o)
    for x, y, g, q in FRENTES[k % 3]: o = bpy.data.objects.new(f'frente{k}', None); o.instance_type = 'COLLECTION'; o.instance_collection = islas[q]; o.location = (x, y + red.DY, z + .2); o.rotation_euler = (0, 0, g); sc.collection.objects.link(o)
    b = Bloque()
    for x in (-13.5, -4.5, 4.5, 13.5): b.caja(x - .17, x + .17, red.FRENTE + .3, red.FRENTE + .64, z, z + red.ALTURA - .44, porc)
    canto(poner(b.malla('columnas')), .04); b = Bloque()
    for y in (-11, -7, -3, 1, 5): b.caja(-12.6, 12.6, y - .09, y + .09, z + red.ALTURA - .50, z + red.ALTURA - .47, led)
    grupo_luz(poner(b.malla(f'luz_piso{k}')), f'piso_{k}')
z = red.AZOTEA; b = Bloque()                                                                          # azotea: pretil y jardín
for q in ((-13.9, 13.9, red.FRENTE, red.FRENTE + .3), (-13.9, 13.9, 8.3, 8.6), (-13.9, -13.6, red.FRENTE, 8.6), (13.6, 13.9, red.FRENTE, 8.6)): b.caja(*q, z, z + .55, porc)
canto(poner(b.malla('pretil')), .04); b = Bloque()
for q in ((-12.9, -8.6, -9.8, 7.4), (9.4, 12.9, -9.8, 7.4), (-7.9, 8.7, 4.8, 7.4)): b.caja(*q, z, z + .42, porc); b.caja(q[0] + .25, q[1] - .25, q[2] + .25, q[3] - .25, z + .4, z + .46, mat('pasto', (.13, .18, .08), .9))
canto(poner(b.malla('jardin_azotea')), .03); R = random.Random(4); arb = [d for d in bpy.data.meshes if d.name.startswith('arbol')]
for x0, x1, y0, y1, n in ((-12.2, -9.4, -8.8, 6.8, 9), (10, 12.2, -8.8, 6.8, 8), (-6.5, 7.5, 5.5, 6.8, 7)):
    for _ in range(n): o = poner(arb[R.randrange(len(arb))], (R.uniform(x0, x1), R.uniform(y0, y1), z + .4), R.uniform(0, 6)); o.scale = (R.uniform(.35, .55),) * 3
# ---------- la pieza nueva: placas de vidrio que giran y suben; su canto de luz se enciende nivel por nivel ----------
vid = bpy.data.materials.new('vidrio_nuevo'); vid.use_nodes = True; I = vid.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (.90, .96, 1, 1); I['Roughness'].default_value = .04; I['Transmission Weight'].default_value = 1; I['IOR'].default_value = 1.3
cx, cy = red.CENTRO; b = Bloque(); b.caja(-5.6, 5.6, -5.6, 5.6, 0, .45, porc); canto(poner(b.malla('base_nueva'), (cx, cy, z)), .06)
def contorno(l, r=.9, n=8):
    """Cuadrado de esquinas redondas."""
    p = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1): a = k * math.pi / 2 + i / n * math.pi / 2; p.append((sx * (l / 2 - r) + r * math.cos(a), sy * (l / 2 - r) + r * math.sin(a)))
    return p
nuevas = []
for k in range(red.NIVELES):
    t = k / (red.NIVELES - 1); l = 9.6 - 4.2 * t ** 1.2; g = .16 * k; zz = z + .9 + k * red.SALTO; P = contorno(l); n = len(P); d = bpy.data.meshes.new('placa_nueva'); d.from_pydata([(*p, -.11) for p in P] + [(*p, .11) for p in P], [], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); d.materials.append(vid); o = poner(d, (cx, cy, zz), g); canto(o, .03); nuevas.append(o)
    q, w = math.cos(g), math.sin(g); C = np.array([(cx + (x * q - y * w) * 1.012, cy + (x * w + y * q) * 1.012, zz) for x, y in P + P[:1]])
    grupo_luz(tubo(C, .055, tuple(np.array(estilo.AZUL) * .75 + np.array(estilo.CIAN) * .25), 8, nombre='canto_nuevo'), f'nuevo_{k}')
    if k < red.NIVELES - 1: grupo_luz(tubo(np.linspace((cx, cy, zz + .1), (cx, cy, zz + red.SALTO - .1), 12), .13 * (1 - .5 * t), (.30, .55, 1), 7, nombre='nucleo'), f'nuevo_{k}')
CAMS = {'a': ((38, -78, 40), (1, 0, 11.5), 46), 'b': ((30, -72, 32), (2, 0, 13.0), 44), 'c': ((46, -92, 52), (0, 4, 11), 46), 'd': ((58, -101, 50), (1.5, 0, 14.5), 46), 'e': ((50, -92, 44), (4, 2, 15), 44)}
p, q, l = CAMS[arg('cam', 'd')]; cam = camara(p, q, l, math.dist(p, (cx, cy, red.AZOTEA)), float(arg('f', .16)))
# ---------- red ----------
if modo != 'gris':
    az = tuple(estilo.AZUL)
    F = float(arg('fuerza', 4.5))
    for P, des, gr in red.suben(): corriente(curva(P, 360), red.GRUPOS, desfase=des, radio=.04 * gr, color=az, fuerza=F, tramos=10, prefijo='flujo', hilos=2, abre=.07, vueltas=4)
    # Pocos nodos, repartidos en abanico: cada uno llega a la sede con un arco de doble comba y algunos se enlazan entre sí.
    from bpy_extras.object_utils import world_to_camera_view as vista
    sc.render.resolution_x, sc.render.resolution_y = estilo.PLACA; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ojo = cam.matrix_world.translation; nodos = []; gn = []; R = random.Random(5)
    def seve(t):
        q = V((*t[:2], t[2] + 3.6)); d = q - ojo; return not sc.ray_cast(dg, ojo, d.normalized(), distance=d.length - .5)[0]
    cand = [(t, vista(sc, cam, V((*t[:2], t[2] + 3.2)))) for t in techos if t[1] > -8]; cand = [(t, q.x, 1 - q.y) for t, q in cand if .05 < q.x < .95 and .13 < 1 - q.y < .50 and q.z > 0]; cand = [c for c in cand if seve(c[0])]
    for mx, my in ((.10, .36), (.25, .17), (.36, .15), (.60, .14), (.74, .22), (.90, .30), (.70, .30)):      # nodos en azoteas que la cámara ve, repartidos en abanico
        libres = [c for c in cand if c[0] not in nodos]
        if libres: nodos.append(min(libres, key=lambda c: math.hypot(c[1] - mx, (c[2] - my) * .6))[0])
    print('nodos', [tuple(round(v) for v in t) for t in nodos])
    esq = [(-13.4, 8.2), (13.4, 8.2), (13.4, red.FRENTE + .3), (-13.4, red.FRENTE + .3)]; llega = [3, 0, 0, 1, 1, 2, 1]
    arcos = []                                             # los dibuja la composición: así tienen paralaje exacto y pulso continuo; en la placa queda el mástil
    for k, t in enumerate(nodos):
        r = math.hypot(t[0], t[1]); e = esq[llega[k]]; A = curva(red.arco((*t[:2], t[2] + 3.2), (*e, red.AZOTEA + 1.0), 3 + r * .055, (-1) ** k * r * .10), 260); arcos.append(dict(p=A.round(3).tolist(), fase=k * .29 % 1, grosor=.055 + r * .0004, llega=True))
        for q, h in (((*t[:2], t[2] - .5), 3.5), ((*e, red.AZOTEA), .9)): b = Bloque(); b.caja(-.07, .07, -.07, .07, 0, h, porc); poner(b.malla('mastil'), q)
    for a, b in ((0, 1), (1, 2), (3, 4), (4, 5)):
        if max(a, b) >= len(nodos): continue
        a, b = nodos[a], nodos[b]; r = math.dist(a[:2], b[:2]); arcos.append(dict(p=curva(red.arco((*a[:2], a[2] + 3.2), (*b[:2], b[2] + 3.2), 2 + r * .05, r * .10), 220).round(3).tolist(), fase=R.random(), grosor=.05, llega=False))
    json.dump({'nodos': [(*t[:2], t[2] + 3.2) for t in nodos], 'esquinas': [(*esq[k], red.AZOTEA + 1.0) for k in sorted(set(llega[:len(nodos)]))], 'arcos': arcos}, open(f'{D}/nodos.json', 'w'))
# ---------- luz ----------
for g, da in (('sol_a', 0), ('sol_b', 1.8)):                 # dos soles casi iguales: la composición los funde y las sombras se mueven
    e, a = math.radians(float(arg('elev', 14)) + da * .4), math.radians(float(arg('azim', -12)) + da); sol(hacia=-V((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))), fuerza=9.0, angulo=.02, color=(1, .66, .40), grupo=g)
w = cielo((.5, .6, .8), 1); T = w.node_tree; co = T.nodes.new('ShaderNodeTexCoord'); sx = T.nodes.new('ShaderNodeSeparateXYZ'); ra = T.nodes.new('ShaderNodeValToRGB'); T.links.new(co.outputs['Generated'], sx.inputs[0]); T.links.new(sx.outputs[2], ra.inputs[0]); T.links.new(ra.outputs[0], T.nodes['Background'].inputs[0]); T.nodes['Background'].inputs[1].default_value = 1.0
c = ra.color_ramp; c.elements[0].position = 0; c.elements[0].color = (1.0, .70, .50, 1); c.elements[1].position = 1; c.elements[1].color = (.24, .36, .58, 1); k = c.elements.new(.16); k.color = (.86, .72, .66, 1); k = c.elements.new(.45); k.color = (.46, .54, .70, 1)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.name.startswith('edificio'): grupo_luz(o, 'ciudad')
    elif o.type == 'MESH' and o.lightgroup == 'pantallas': grupo_luz(o, 'pantallas')
estilo.preparar(sc, m, esc); sc.cycles.transparent_max_bounces = 32
if modo == 'gris': gris()
if modo in ('gris', 'luz'): sacar(f"{D}/{modo}_{arg('cam', 'd')}.png")
else:
    mapa_sol(sc, f'{D}/sol{suf}.npz', nuevas + [ofi['objetos']['vidrios']], lado=200, pix=2400, centro=(0, 25, 0))
    placa.sacar(sc, cam, f'{D}/placa{suf}.exr', transparentes=[ofi['objetos']['vidrios']], mascaras={'agua': [o for o in bpy.data.objects if o.name.startswith('rio')], 'arboles': [o for o in bpy.data.objects if o.name.startswith('arbol')]}, camara=f'{D}/camara{suf}.json')
