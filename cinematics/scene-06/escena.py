"""Obra 06, Toda la empresa. Uso: python escena.py [--modo gris|luz|placa] [--escala .3] [--m 16] [--cam a]
Maqueta al amanecer: la sede en corte con tres pisos de la oficina, ciudad de porcelana, red azul y un pabellón nuevo de vidrio y porcelana en la azotea."""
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
FRENTES = [tuple((*red.MESAS[i], g, q) for i, (g, q) in enumerate(F)) for F in (((.06, 5), (-.03, 1), (-.05, 4)), ((-.04, 3), (.03, 0), (.05, 1)), ((.03, 4), (.05, 2), (.06, 5)))]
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
    grupo_luz(poner(b.malla(f'luz_piso{k}')), 'pisos')
z = red.AZOTEA; b = Bloque()                                                                          # azotea: pretil y jardín
for q in ((-13.9, 13.9, red.FRENTE, red.FRENTE + .3), (-13.9, 13.9, 8.3, 8.6), (-13.9, -13.6, red.FRENTE, 8.6), (13.6, 13.9, red.FRENTE, 8.6)): b.caja(*q, z, z + .55, porc)
canto(poner(b.malla('pretil')), .04); b = Bloque()
for q in ((-12.9, -9.2, -9.8, 7.4), (9.8, 12.9, -9.8, 7.4), (-8.4, 9.0, 4.9, 7.4)): b.caja(*q, z, z + .42, porc); b.caja(q[0] + .25, q[1] - .25, q[2] + .25, q[3] - .25, z + .4, z + .46, mat('pasto', (.13, .18, .08), .9))
canto(poner(b.malla('jardin_azotea')), .03); R = random.Random(4); arb = [d for d in bpy.data.meshes if d.name.startswith('arbol')]
for x0, x1, y0, y1, n in ((-12.2, -9.4, -8.8, 6.8, 9), (10, 12.2, -8.8, 6.8, 8), (-6.5, 7.5, 5.5, 6.8, 7)):
    for _ in range(n): o = poner(arb[R.randrange(len(arb))], (R.uniform(x0, x1), R.uniform(y0, y1), z + .4), R.uniform(0, 6)); o.scale = (R.uniform(.35, .55),) * 3
# ---------- el pabellón nuevo: losas de porcelana corridas entre sí, vidrio remetido, techo cálido y un filo azul en el canto ----------
vid = mod.mt.dar('vidrio'); porp = mat('porcelana_nueva', (.84, .83, .81), .28, coat=.5); calido = mat('techo_calido', (1, .74, .48), .5, em=9); madera = mat('piso_madera', (.42, .27, .15), .45); pers = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n.startswith('pie_')]
def prisma(n, P, z0, z1, m, bisel=.05): b = Bloque(); b.prisma([tuple(p) for p in P], z0, z1, m); return canto(poner(b.malla(n)), bisel)
gu = random.Random(8); perfiles = Bloque(); cristales = []
for k in range(red.LOSAS):
    z = red.cota(k); techo = k == red.LOSAS - 1; prisma(f'losa_nueva{k}', red.borde(k), z - .32, z, porp, .07)
    filo = np.c_[red.borde(k, .035), np.full(96, z - .16)]; grupo_luz(tubo(np.vstack([filo, filo[:2]]), .036, tuple(np.array(estilo.AZUL) * .85 + np.array(estilo.CIAN) * .15), 9, nombre='filo_nuevo'), 'filo_a' if k < 2 else 'filo_b')
    if techo: break
    z1 = red.cota(k + 1) - .32; prisma(f'piso_nuevo{k}', red.borde(k, -.9), z, z + .03, madera, .005); P = np.minimum(1, 1) * red.borde(k, -1.05, 40) * .5 + red.borde(k + 1, -1.05, 40) * .5; b = Bloque()
    for i in range(40): (x0, y0), (x1, y1) = P[i], P[(i + 1) % 40]; b.cara([(x0, y0, z), (x1, y1, z), (x1, y1, z1), (x0, y0, z1)], vid)
    o = poner(b.malla(f'cristal_nuevo{k}')); cristales.append(o)
    for i in range(0, 40, 2): x, y = P[i]; perfiles.caja(x - .035, x + .035, y - .035, y + .035, z, z1, mat('perfil', (.35, .34, .33), .35, .8))
    for i in range(12):
        x, y = (red.borde(k, -.55, 12) * .5 + red.borde(k + 1, -.55, 12) * .5)[i]; prisma('columna_nueva', [(x + .13 * math.cos(t / 12 * math.tau), y + .13 * math.sin(t / 12 * math.tau)) for t in range(12)], z, z1, porp, .01)
    b = Bloque()                                             # techo luminoso en tiras y una mesa larga
    for i in range(-3, 4): b.caja(red.CENTRO[0] - 4.4, red.CENTRO[0] + 4.4, red.CENTRO[1] + i * 1.15 - .10, red.CENTRO[1] + i * 1.15 + .10, z1 - .05, z1 - .02, calido)
    grupo_luz(poner(b.malla(f'luz_pabellon{k}')), 'pabellon'); b = Bloque(); b.caja(-1.9, 1.9, -.5, .5, .70, .76, porp); b.caja(-1.5, -1.4, -.4, .4, 0, .7, porp); b.caja(1.4, 1.5, -.4, .4, 0, .7, porp); poner(b.malla('mesa_nueva'), (red.CENTRO[0] + (-1.6, 1.4, 0)[k], red.CENTRO[1] - 1.9, z + .03), (-.1, .12, 0)[k])
    if pers:
        for _ in range(5): o = poner(pers[gu.randrange(len(pers))].data, (red.CENTRO[0] + gu.uniform(-4.6, 4.6), red.CENTRO[1] + gu.uniform(-3.9, -1.0), z + .03), gu.uniform(0, 6))
poner(perfiles.malla('perfiles_nuevos')); nuevas = cristales
if pers:                                                  # gente en la terraza y en la plaza: da escala
    for x, y in ((-8.0, -10.2), (-7.4, -9.7), (7.9, -10.6), (8.6, -10.1), (8.7, -6.0), (-8.3, -2.0)): poner(pers[gu.randrange(len(pers))].data, (x, y, red.AZOTEA + .01), gu.uniform(0, 6))
    for _ in range(26): poner(pers[gu.randrange(len(pers))].data, (gu.uniform(-15, 17), gu.uniform(-25, -16), .31), gu.uniform(0, 6))
cx, cy = red.CENTRO
CAMS = {'a': ((38, -78, 40), (1, 0, 11.5), 46), 'b': ((30, -72, 32), (2, 0, 13.0), 44), 'c': ((46, -92, 52), (0, 4, 11), 46), 'd': ((58, -101, 50), (1.5, 0, 14.5), 46), 'e': ((50, -92, 44), (4, 2, 15), 44), 'f': ((55, -98, 47), (-1.5, 0, 14.0), 55), 'g': ((57, -100, 50), (0.5, 4, 16.0), 42)}
p, q, l = CAMS[arg('cam', 'g')]; cam = camara(p, q, l, math.dist(p, (cx, cy, red.AZOTEA)), float(arg('f', .42)))
# ---------- red ----------
if modo != 'gris':
    az = tuple(estilo.AZUL)
    F = float(arg('fuerza', 6))
    for P, tr, des, gr in red.suben(): corriente(curva(P, 420), red.GRUPOS, desfase=des, radio=.058 * gr, color=az, fuerza=F, tramos=tr, prefijo='flujo')
    # Nodos en azoteas que la cámara ve, repartidos en el cuadro, unidos entre sí por un árbol mínimo que converge en el pabellón.
    from bpy_extras.object_utils import world_to_camera_view as vista
    sc.render.resolution_x, sc.render.resolution_y = estilo.PLACA; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ojo = cam.matrix_world.translation; MASTIL = 4.6
    def seve(t): q = V((*t[:2], t[2] + MASTIL)); d = q - ojo; return not sc.ray_cast(dg, ojo, d.normalized(), distance=d.length - .5)[0]
    cand = [(t, vista(sc, cam, V((*t[:2], t[2] + MASTIL)))) for t in techos]; cand = [(t, q.x, 1 - q.y) for t, q in cand if -.0 < q.x - .04 < .92 and .125 < 1 - q.y < .60 and q.z > 0]; cand = [c for c in cand if seve(c[0])]
    ide = [(.27, .30), (.67, .36), (.10, .20), (.90, .22), (.36, .18), (.76, .19), (.20, .15), (.62, .17), (.48, .18)]; nodos = []; pan = []
    for mx, my in ide:
        libres = [c for c in cand if all(math.hypot(c[1] - x, (c[2] - y) * .56) > .070 for x, y in pan)]
        if libres: e = min(libres, key=lambda c: math.hypot(c[1] - mx, (c[2] - my) * .56)); nodos.append(e[0]); pan.append(e[1:])
    print('nodos', len(cand), [(round(x, 2), round(y, 2)) for x, y in pan])
    zt = red.cota(red.LOSAS - 1); B0 = red.borde(red.LOSAS - 1, .02, 8); llega = [(*B0[i], zt - .1) for i in range(8)]; punta = [(*t[:2], t[2] + MASTIL) for t in nodos]; dentro = {}; arcos = []; falta = set(range(len(nodos))); usados = []
    while falta:                                              # Prim: primero lo más corto; el pabellón cuenta como raíz
        k, h = min(((i, j) for i in falta for j in [-1] + list(dentro)), key=lambda e: math.dist(punta[e[0]], (cx, cy, zt) if e[1] < 0 else punta[e[1]]) * (.43 if e[1] < 0 else 1.0)); falta.discard(k)
        if h < 0: q = min((p for p in llega), key=lambda p: math.dist(p, punta[k]) + 40 * usados.count(p)); usados.append(q); fa = len(usados) * .37 % 1
        else: q = punta[h]; fa = dentro[h]
        dentro[k] = fa; r = math.dist(punta[k], q); A = curva(red.arco(punta[k], q, 2.2 + r * .10, (-1) ** k * r * .09), 260); arcos.append(dict(p=A.round(3).tolist(), fase=fa, grosor=.062 + math.dist(punta[k], ojo) * .00022, llega=h < 0))
    for k, t in enumerate(nodos): b = Bloque(); b.caja(-.10, .10, -.10, .10, 0, MASTIL + .4, porc); b.caja(-.7, .7, -.7, .7, 0, .35, porc); poner(b.malla('mastil'), (*t[:2], t[2] - .4 - .1))
    json.dump({'nodos': punta, 'fases': [dentro[k] for k in range(len(nodos))], 'llegadas': usados, 'arcos': arcos}, open(f'{D}/nodos.json', 'w'))
if modo == 'nodos': sys.exit()
# ---------- luz ----------
for g, da in (('sol_a', 0), ('sol_b', 1.8)):                 # dos soles casi iguales: la composición los funde y las sombras se mueven
    e, a = math.radians(float(arg('elev', 14)) + da * .4), math.radians(float(arg('azim', -12)) + da); sol(hacia=-V((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))), fuerza=9.0, angulo=.02, color=(1, .66, .40), grupo=g)
w = cielo((.5, .6, .8), 1); T = w.node_tree; co = T.nodes.new('ShaderNodeTexCoord'); sx = T.nodes.new('ShaderNodeSeparateXYZ'); ra = T.nodes.new('ShaderNodeValToRGB'); T.links.new(co.outputs['Generated'], sx.inputs[0]); T.links.new(sx.outputs[2], ra.inputs[0]); T.links.new(ra.outputs[0], T.nodes['Background'].inputs[0]); T.nodes['Background'].inputs[1].default_value = 1.0
c = ra.color_ramp; c.elements[0].position = 0; c.elements[0].color = (1.0, .70, .50, 1); c.elements[1].position = 1; c.elements[1].color = (.24, .36, .58, 1); k = c.elements.new(.16); k.color = (.86, .72, .66, 1); k = c.elements.new(.45); k.color = (.46, .54, .70, 1)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.name.startswith('ventanas'): grupo_luz(o, 'ciudad')
    elif o.type == 'MESH' and o.lightgroup == 'pantallas': grupo_luz(o, 'pantallas')
CRISTAL = [o for o in ofi['objetos']['vidrios'].objects if o.data.name.startswith(('of_cristales', 'of_ventanas'))]      # los perfiles sí cuentan en la profundidad
estilo.preparar(sc, m, esc); sc.cycles.transparent_max_bounces = 32
if modo == 'gris': gris()
if arg('borde'):                                          # recorte para mirar de cerca: --borde x0,x1,y0,y1 (0..1, y hacia arriba)
    r = sc.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, arg('borde').split(',')); bpy.data.objects['sol'].data.energy = 13; bpy.data.objects['sol.001'].data.energy = 0
if modo in ('gris', 'luz'): sacar(f"{D}/{modo}_{arg('cam', 'g')}.png")
else:
    sc.render.use_persistent_data = False
    def pico(n):                                             # memoria máxima desde la última vez que se preguntó
        try: print('memoria pico', n, open('/proc/self/status').read().split('VmHWM:')[1].split('kB')[0].strip(), 'KB', flush=True); open('/proc/self/clear_refs', 'w').write('5')
        except Exception as e: print('sin medida de memoria', e)
    mapa_sol(sc, f'{D}/sol{suf}.npz', nuevas + CRISTAL, lado=200, pix=2400, centro=(0, 25, 0)); pico('mapa del sol')
    print('memoria antes de renderizar', open('/proc/self/status').read().split('VmRSS:')[1].split('kB')[0].strip(), 'KB; objetos', len(bpy.data.objects)); placa.sacar(sc, cam, f'{D}/placa{suf}.exr', transparentes=CRISTAL + cristales, mascaras={'agua': [o for o in bpy.data.objects if o.name.startswith('rio')], 'arboles': [o for o in bpy.data.objects if o.name.startswith('arbol')]}, camara=f'{D}/camara{suf}.json'); pico('placa')
