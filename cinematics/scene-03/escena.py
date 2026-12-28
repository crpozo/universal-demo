"""Obra 03, Ve. Mesa de estudio en macro: documentos, producto y maqueta tras una lente de vidrio óptico.
Uso: escena.py prueba [escala] [muestras] | gris | placa [muestras] | datos"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas import *
SAL = os.path.join(RAIZ, 'renders', 'scene-03'); os.makedirs(SAL, exist_ok=True); R = np.random.default_rng(3)
TRAMOS = 10; X0, X1 = -.62, .62                       # recorrido de la lámina azul sobre la mesa (m)
LENTE = dict(c=(-.075, -.13, .172), r=.132, inc=math.radians(24))

VENTANA = (0, .285, .10, .56)                         # recuadro (x0, x1, y0, y1 desde abajo) donde vive la hoja que se levanta
def alza_hoja(u):
    """Cuánto se levanta la esquina (0..1) a lo largo del soplo: sube rápido, duda y cae despacio."""
    return math.sin(math.pi * u ** .62) ** 1.5 * (1 + .16 * math.sin(u * 15))

def hoja_dibujo(tipo, w=1024, h=1448):
    """Dibujo de un documento sin letras: barras, tablas y planos. Alfa 1 donde hay tinta que 'leer'."""
    import cv2
    a = np.ones((h, w, 4), np.float32); a[..., :3] = (.80, .795, .775); a[..., 3] = 0; r = np.random.default_rng(tipo)
    def barra(x, y, l, g=15, c=(.10, .11, .13), leer=1): cv2.rectangle(a, (int(x), int(y)), (int(x + l), int(y + g)), (*c, leer), -1, cv2.LINE_AA)
    if tipo in (1, 2, 5):
        barra(90, 100, 250, 46, (.13, .15, .19)); [barra(90, 180 + 34 * i, l, 12, (.33, .34, .36)) for i, l in enumerate((300, 240, 270))]
        [barra(650, 110 + 36 * i, l, 13) for i, l in enumerate((280, 210, 250, 170))]
        y = 380; barra(90, y, w - 180, 40, (.20, .22, .27))
        for i in range(11 if tipo == 1 else 8):
            y += 58; barra(110, y, r.uniform(180, 380), 15); barra(600, y, r.uniform(40, 80), 15); barra(w - 110 - (q := r.uniform(90, 170)), y, q, 15); cv2.line(a, (90, y + 36), (w - 90, y + 36), (.6, .6, .59, 0), 2, cv2.LINE_AA)
        barra(620, y + 90, 300, 52, (.13, .15, .19)); y += 210
        if tipo == 1:
            t = np.linspace(0, 1, 160); p = np.stack([120 + 330 * t + 26 * np.sin(t * 23), y + 40 - 45 * np.sin(t * 34) * np.exp(-1.6 * t)], 1)
            cv2.polylines(a, [np.int32(p * 16)], False, (.07, .10, .22, 1), 6, cv2.LINE_AA, 4)
        else: [barra(90, y + 36 * i, r.uniform(500, 830), 13, (.33, .34, .36)) for i in range(7)]
    if tipo == 3:                                       # plano de un espacio
        c = (.12, .14, .18, 1); q = lambda x0, y0, x1, y1, g=9: cv2.rectangle(a, (x0, y0), (x1, y1), c, g, cv2.LINE_AA)
        q(110, 140, 914, 1120, 14); q(110, 140, 520, 560); q(520, 140, 914, 430); q(110, 760, 420, 1120); q(600, 700, 914, 1120)
        for (x, y, b, z) in ((250, 556, 90, 12), (640, 426, 100, 12), (416, 880, 12, 110), (596, 820, 12, 110)): cv2.rectangle(a, (x, y), (x + b, y + z), (.80, .795, .775, 0), -1)
        for x, y in ((250, 330), (700, 285), (755, 900), (265, 940), (500, 660)):
            cv2.rectangle(a, (x - 60, y - 34), (x + 60, y + 34), c, 4, cv2.LINE_AA); [cv2.circle(a, (x + dx, y + dy), 17, c, 4, cv2.LINE_AA) for dx in (-34, 34) for dy in (-62, 62)]
        for i in range(9): cv2.line(a, (430 + 18 * i, 990), (430 + 18 * i, 1118), c, 3, cv2.LINE_AA)
        [barra(110, 1200 + 40 * i, l, 14, (.33, .34, .36)) for i, l in enumerate((420, 330, 380))]
    if tipo == 4: a[..., :3] = (.74, .735, .715)
    f = r.normal(0, 1, (h // 2, w // 2)).astype(np.float32); f = cv2.resize(cv2.GaussianBlur(f, (0, 0), 1.2), (w, h)); a[..., :3] *= (1 + .035 * f)[..., None]
    im = bpy.data.images.new(f'dibujo{tipo}', w, h, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(a[::-1].ravel()); im.pack(); return im

def papel(n, tipo, p, giro, alza=(.004, .002), z=0, w=.21, h=.297, vuelo=None):
    i, j = np.meshgrid(np.linspace(0, 1, 49), np.linspace(0, 1, 69), indexing='ij'); x, y = (i - .5) * w, (j - .5) * h
    e = np.clip(np.abs(i - .5) * 2, 0, 1) ** 5 * alza[0] * (1 + .8 * np.sin(j * 5 + tipo)) + np.clip(j * 2 - 1, 0, 1) ** 4 * alza[1] * (1 + i * 2) + .0006 * np.sin(i * 7 + tipo) * np.sin(j * 9)
    v = np.stack([x, y, e - e.min()], -1).reshape(-1, 3)
    if vuelo:                                           # aire bajo la esquina: la hoja se dobla sobre un eje diagonal sin estirarse
        d = np.array((-.80, -.60)); q = v[:, :2] @ d; s = np.maximum(q - .005, 0); k = max(vuelo, 1e-4) * 4.6; an = np.minimum(s * k, 2.2); L = np.maximum(s, 1e-6); av = np.sin(an) / k; al = (1 - np.cos(an)) / k; v[:, :2] += (av - s)[:, None] * d; v[:, 2] += al
    v = v; k = np.arange(48)[:, None] * 69 + np.arange(68)[None]; f = np.stack([k, k + 69, k + 70, k + 1], -1).reshape(-1, 4).tolist()
    m = mat(n, (.8, .8, .78), .72, var=.05, img=hoja_dibujo(tipo), brillo=.3); d = malla(n, v, f, m, uv=np.stack([i, j], -1).reshape(-1, 2)); o = pon(d, (*p, z), (0, 0, math.radians(giro))); s = o.modifiers.new('g', 'SOLIDIFY'); s.thickness = .0003; s.offset = -1; return o

def lente():
    c, r, inc = LENTE['c'], LENTE['r'], LENTE['inc']; sag, borde = .021, .006
    Rr = (r * r + sag * sag) / (2 * sag); arco = [(Rr * math.sin(t), borde / 2 + sag - Rr * (1 - math.cos(t))) for t in np.linspace(0, math.asin(r / Rr), 40)]
    per = arco + [(q, -z) for q, z in arco[::-1]]; vid = mat('vidrio_lente', (1, 1, 1), 0, trans=1, ior=1.5, var=0)
    rot = (math.pi / 2 - inc, 0, math.radians(-4)); pon(torno(per, vid, 192, nombre='lente', angulo=30), c, rot)
    alu = mat('aluminio', (.80, .81, .83), .26, 1, var=.05, esc=40, aniso=.6); neg = mat('anodizado', (.022, .024, .028), .38, .6, var=.06, esc=30)
    a = .0165; aro = redondear([(r - .003, -a), (r + .009, -a), (r + .0125, -a + .0035), (r + .0125, a - .0035), (r + .009, a), (r - .003, a)], .0012); aro = [(r - .0025, -a + .002)] + aro + [(r - .0025, a - .002)]
    pon(torno(aro, alu, 192, True, 'aro'), c, rot); pon(torno([(r - .0055, .0135), (r + .003, .0135), (r + .003, .0172), (r - .0055, .0172)], neg, 192, True, 'reten'), c, rot)
    M = Matrix.Translation(c) @ __import__('mathutils').Euler(rot).to_matrix().to_4x4(); b = M @ V((0, -(r + .012), 0)); base = (b.x, b.y + .012, 0)
    pon(torno(redondear([(0, 0), (.062, 0), (.062, .013), (.020, .016), (0, .016)], .003), alu, 128, nombre='base'), base); L = math.dist(b, (base[0], base[1], .012)); vv = V(b) - V((base[0], base[1], .012))
    o = pon(torno(redondear([(0, 0), (.0085, 0), (.0085, L + .004), (0, L + .004)], .001), neg, 48, nombre='vastago'), (base[0], base[1], .012)); o.rotation_euler = vv.to_track_quat('Z', 'Y').to_euler()

def maqueta(p, giro):
    """Maqueta de estudio de una oficina en yeso blanco: muros bajos con ventanas, puestos con silla y pantalla, sofá, planta y escalera."""
    m = mat('yeso', (.76, .75, .73), .82, var=.05, grano=.10, esc_grano=900); md = mat('yeso_gris', (.42, .41, .40), .8, var=.05); ve = mat('musgo', (.16, .24, .12), .9, var=.05, grano=.4, esc_grano=1500); g = bpy.data.objects.new('maqueta', None); bpy.context.scene.collection.objects.link(g); g.location = (*p, 0); g.rotation_euler = (0, 0, math.radians(giro))
    def b(x, y, z, w, d, h, q=m, r=0, bi=.0008): o = pon(caja(w, d, h, q, bi, 2, 'maqueta'), (x, y, z), (0, 0, r), padre=g); return o
    b(0, 0, 0, .30, .215, .010)
    # muro del fondo con tres ventanas y muro lateral con dos
    for x, w in ((-.143, .014), (-.052, .012), (.052, .012), (.143, .014)): b(x, .102, .010, w, .007, .092)
    b(0, .102, .010, .30, .007, .024); b(0, .102, .088, .30, .007, .014)
    for y, w in ((.098, .014), (.02, .012), (-.045, .012)): b(.146, y, .010, .007, w, .092)
    b(.146, .027, .010, .007, .156, .024); b(.146, .027, .088, .007, .156, .014); b(-.040, .045, .010, .005, .110, .050)
    def puesto(x, y, r):
        q = bpy.data.objects.new('puesto', None); bpy.context.scene.collection.objects.link(q); q.parent = g; q.location = (x, y, .010); q.rotation_euler = (0, 0, r); P = lambda d, l: pon(d, l, padre=q)
        P(caja(.052, .025, .0022, m, .0006, 2, 'maqueta'), (0, 0, .0205)); [P(caja(.002, .022, .0205, m, .0004, 2, 'maqueta'), (s * .0235, 0, 0)) for s in (-1, 1)]; P(caja(.020, .0016, .0125, md, .0004, 2, 'maqueta'), (0, .004, .0262)); P(caja(.004, .004, .004, md, .0004, 2, 'maqueta'), (0, .005, .0225))
        P(caja(.0155, .0150, .0026, md, .001, 2, 'maqueta'), (0, -.022, .0125)); P(caja(.0155, .0024, .0165, md, .001, 2, 'maqueta'), (0, -.0295, .0145)); P(torno([(0, 0), (.0016, 0), (.0016, .0125), (0, .0125)], md, 16, nombre='maqueta'), (0, -.022, 0)); P(torno([(0, 0), (.0072, 0), (.0072, .0012), (0, .0012)], md, 24, nombre='maqueta'), (0, -.022, 0))
    for x, y, r in ((.012, .068, 0), (.085, .068, 0), (.012, -.004, math.pi), (.085, -.004, math.pi)): puesto(x, y, r)
    # sala de estar a la izquierda, planta y escalera
    b(-.095, .078, .010, .062, .024, .010, md, 0, .002); b(-.095, .089, .018, .062, .006, .013, md, 0, .002); b(-.095, .040, .010, .034, .018, .010, m)
    for i in range(8): b(-.137 + .0098 * i, -.072, .010, .0098, .036, .0062 * (i + 1))
    b(-.050, -.072, .010, .018, .036, .0555)
    for x, y in ((-.128, .030), (.125, -.060), (.050, -.075)):
        pon(torno(redondear([(0, 0), (.0062, 0), (.0075, .013), (0, .013)], .0008), m, 32, nombre='maqueta'), (x, y, .010), padre=g); r = np.random.default_rng(int(abs(x) * 1e4)); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.0135)
        for v in bm.verts: v.co *= 1 + .20 * math.sin(v.co.x * 900 + x * 99) * math.sin(v.co.y * 800) * math.cos(v.co.z * 850)
        d = bpy.data.meshes.new('maqueta'); bm.to_mesh(d); bm.free(); d.materials.append(ve); d.shade_smooth(); pon(d, (x, y, .034), padre=g)
    return g

def roble():
    """Roble pálido aceitado: veta larga, poro fino y tablas de tono apenas distinto."""
    m = mat('mesa', (.6, .47, .34), .48, var=0, brillo=.4); T = m.node_tree; b = T.nodes['Principled BSDF']; N = T.nodes.new; L = T.links.new; co = T.nodes['Texture Coordinate']
    def ruido(e, d, dis=0): mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = e; z = N('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = 1; z.inputs['Detail'].default_value = d; z.inputs['Distortion'].default_value = dis; L(co.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], z.inputs[0]); return z.outputs[0]
    v, f = ruido((1.6, 30, 1), 8, .9), ruido((9, 420, 1), 3); cr = N('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position, e[1].position = .30, .72; e[0].color, e[1].color = (.545, .41, .285, 1), (.665, .54, .405, 1); L(v, cr.inputs[0])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = .30; c2 = N('ShaderNodeValToRGB'); q = c2.color_ramp.elements; q[0].position, q[1].position = .36, .52; q[0].color = (.55, .48, .42, 1); L(f, c2.inputs[0]); L(cr.outputs[0], mx.inputs[6]); L(c2.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs['Base Color'])
    r = N('ShaderNodeMapRange'); r.inputs[3].default_value, r.inputs[4].default_value = .38, .60; L(v, r.inputs[0]); L(r.outputs[0], b.inputs['Roughness']); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .10; bp.inputs['Distance'].default_value = .0006; L(f, bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m

def escena(vuelo=None):
    sc = nueva(); mundo(sc, (.86, .92, 1), .34, 'cielo')
    mesa = roble(); pon(caja(3.4, 2.2, .04, mesa, .004, 3, 'mesa'), (0, .55, -.04))
    pon(caja(7, .1, 3, mat('muro', (.74, .71, .67), .9), 0, n='muro'), (0, 2.7, -1))
    papel('papel_a', 1, (-.085, .075), 5, z=.0030); papel('papel_b', 2, (-.285, -.035), -14, z=.0004, vuelo=vuelo); papel('papel_c', 5, (-.40, .335), 32, z=.0001)
    papel('plano', 3, (.225, -.068), -9, (.006, .003), z=.0004, w=.30, h=.424 * .72)
    kraft = mat('kraft', (.47, .33, .20), .82, var=.06, grano=.22, esc_grano=700)
    # sobre con solapa
    sb = mat('sobre', (.70, .67, .60), .78, var=.05, grano=.1); e = pon(caja(.235, .125, .0045, sb, .0016, 3, 'sobre'), (-.475, .135, .0005), (0, 0, math.radians(28)))
    pon(malla('sobre', [(-.1165, .0615, .0050), (.1165, .0615, .0050), (.012, -.012, .0064), (-.012, -.012, .0064)], [(0, 3, 2, 1)], sb), padre=e)
    pon(torno(redondear([(0, 0), (.0125, 0), (.0125, .0022), (0, .0026)], .0008), mat('lacre', (.022, .024, .028), .35), 48, nombre='sobre'), (0, -.008, .0062), padre=e)
    # caja de envío y producto de porcelana
    cj = pon(caja(.150, .120, .100, kraft, .0022, 3, 'caja'), (.085, .335, 0), (0, 0, math.radians(-13))); pon(caja(.030, .1206, .1004, mat('cinta', (.60, .49, .35), .35, var=.05), .0022, 3, 'caja'), (0, 0, 0), padre=cj)
    por = mat('porcelana', (.80, .795, .775), .24, capa=.5, rug_capa=.08, var=.05, esc=14, sss=.05); alu = bpy.data.materials.get('aluminio')
    r = [(0, 0), (.036, 0), (.043, .004), (.0455, .030), (.0445, .070), (.038, .102), (.026, .122), (.0175, .131), (.0165, .140)]
    from scipy.interpolate import PchipInterpolator, CubicSpline
    t = np.linspace(0, 1, len(r[2:])); q = CubicSpline(t, np.array(r[2:]))(np.linspace(0, 1, 60)); per = [(0, 0), (.036, 0), (.040, .0012)] + [tuple(x) for x in q] + [(.0, .1405)]
    pon(torno(per, por, 128, nombre='producto', angulo=60), (.118, .165, 0)); lente(); alu = bpy.data.materials['aluminio']
    pon(torno(redondear([(0, .139), (.0185, .139), (.0185, .172), (0, .172)], .002), alu, 96, nombre='producto'), (.118, .165, 0))
    pon(torno(per, por, 128, nombre='producto2', angulo=60), (.045, .215, 0), s=.68); pon(torno(redondear([(0, .139), (.0185, .139), (.0185, .172), (0, .172)], .002), alu, 96, nombre='producto2'), (.045, .215, 0), s=.68)
    maqueta((.350, .235), -24)
    # lápiz de aluminio
    pz = redondear([(0, 0), (.0007, .001), (.0036, .014), (.0036, .135), (.0030, .138), (0, .138)], .0005); pon(torno(pz, alu, 32, nombre='lapiz'), (.115, -.215, .0040), (math.pi / 2, 0, math.radians(-58)))
    # luces: ventana grande a la izquierda, contra tenue atrás; la lámina azul por tramos
    # sol cálido de ventana lateral, en dos posiciones cercanas: al fundirse, las sombras de los parteluces se mueven
    for n, d in (('clave_a', (-1.0, .52, .60)), ('clave_b', (-.92, .66, .66))):
        l = bpy.data.lights.new(n, 'SUN'); l.energy = 8.2; l.angle = .045; l.color = (1, .86, .69); o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = (-V(d)).to_track_quat('-Z', 'Y').to_euler(); o.lightgroup = n
    neg = mat('parteluz', (.6, .6, .6), .8, var=0)
    for k in range(5): o = pon(caja(.055, .02, 3.2, neg, 0), (-1.75, -.62 + .62 * k + .35, -.6)); o.visible_camera = o.visible_glossy = o.visible_diffuse = o.visible_transmission = False
    for z in (.55, 1.22): o = pon(caja(.02, 4.2, .035, neg, 0), (-1.75, .9, z)); o.visible_camera = o.visible_glossy = o.visible_diffuse = o.visible_transmission = False
    area('ventana', (-1.6, .7, 1.0), (0, .1, 0), (1.5, 1.2), 14, (.93, .96, 1), 'contra'); area('contra', (.9, 1.9, 1.2), (.1, .1, 0), (1.4, .5), 7, (1, .95, .88), 'contra')
    metal = bpy.data.collections.new('metales'); [metal.objects.link(o) for o in sc.objects if o.type == 'MESH' and o.name.split('.')[0] in ('aro', 'base', 'vastago', 'reten', 'producto', 'producto2', 'lapiz')]
    # cuatro franjas que solo se ven reflejadas: encendidas en orden, un brillo recorre el aro, la lente y los metales
    for k, (x, y, z) in enumerate(((-.95, -.35, .95), (-.42, -.95, 1.25), (.35, -.98, 1.25), (.95, -.30, .95))): o = area(f'brillo_{k}', (x, y, z), LENTE['c'], (.10, .9), 7, (1, .98, .95), f'brillo_{k}'); o.visible_diffuse = False; o.light_linking.receiver_collection = metal
    area('frente', (.8, -1.2, 1.1), (0, 0, 0), (1.2, 1.2), 1.7, (.9, .95, 1), 'cielo')
    L = (X1 - X0) / TRAMOS; az = mat('az', estilo.AZUL, 1, emis=.6, var=0, brillo=0); az.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
    for k in range(TRAMOS): o = pon(malla(f'tramo{k}', [(-L / 2, -.42, 0), (L / 2, -.42, 0), (L / 2, .42, 0), (-L / 2, .42, 0)], [(0, 1, 2, 3)], az, False), (X0 + L * (k + .5), .05, .0085)); o.visible_camera = False; o.visible_shadow = False; o.visible_transmission = False; o.lightgroup = f'azul_{k:02d}'
    camara((.02, -1.13, .73), (.010, .052, .050), 48, foco=(-.03, .03, .05), f=11); return sc

if __name__ == '__main__':
    a = sys.argv[1:] or ['prueba']; sc = escena(.8 if 'alzada' in a else None)
    if a[0] == 'dia': [setattr(o, 'hide_render', True) for o in sc.objects if o.name.startswith('tramo')]; prueba(sc, f'{SAL}/dia.png', .4, 24)
    if a[0] == 'gris': bpy.context.view_layer.material_override = mat('gris', (.5, .5, .5), .8); prueba(sc, f'{SAL}/gris.png', .4, 12)
    if a[0] == 'prueba': prueba(sc, f'{SAL}/prueba.png', float(a[1]) if len(a) > 1 else .4, int(a[2]) if len(a) > 2 else 24)
    if a[0] == 'placa': esc = float(a[2]) if len(a) > 2 else 1; sacar(sc, f'renders/scene-03/placa{"" if esc == 1 else "-p"}.exr', int(a[1]) if len(a) > 1 else 128, esc, transparentes=[bpy.data.objects['lente']])
    if a[0] == 'vuelo':                                 # la hoja que se levanta: solo su recuadro, con los mismos grupos de luz
        import placa; n, mu, esc = int(a[1]), int(a[2]), float(a[3]) if len(a) > 3 else 1
        t0 = time.time(); medios = 'medios' in a          # 'medios': los pasos intermedios; se detiene a los 75 s y sigue en la próxima llamada
        for k in range(n + medios):
            r = f'renders/scene-03/vuelo{"" if esc > .5 else "-p"}/{"m" if medios else ""}{k:02d}.exr'
            if os.path.exists(os.path.join(RAIZ, r)): continue
            if medios and time.time() - t0 > 75: break
            sc = escena(alza_hoja((k + (.5 if medios else 1)) / (n + 1))); q = sc.render; q.use_border = q.use_crop_to_border = True; q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = VENTANA; sacar(sc, r, mu, esc, transparentes=[bpy.data.objects['lente']], calidad=5, semilla=3)
    if a[0] == 'datos': datos(sc, f'{SAL}/datos', float(a[1]) if len(a) > 1 else 2.0, [o for o in sc.objects if o.name.startswith('tramo')], [bpy.data.materials['vidrio_lente']])
