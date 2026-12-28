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
    """Maqueta de estudio de un espacio: niveles, escalera, columnas y arcos en yeso blanco."""
    m = mat('yeso', (.74, .735, .72), .82, var=.05, grano=.12, esc_grano=900); g = bpy.data.objects.new('maqueta', None); bpy.context.scene.collection.objects.link(g); g.location = (*p, 0); g.rotation_euler = (0, 0, math.radians(giro))
    def b(x, y, z, w, d, h): pon(caja(w, d, h, m, .0009, 2, 'maqueta'), (x, y, z), padre=g)
    b(0, 0, 0, .30, .21, .010); b(-.10, .055, .010, .10, .10, .055); b(-.10, .055, .065, .112, .112, .005); b(0, .100, .010, .30, .008, .150); b(.146, .02, .010, .008, .165, .150)
    for i in range(9): b(-.040 + .0098 * i + .005, .055, .010, .0098, .060, .055 * (8 - i) / 9 + .006)
    for i in range(4): pon(torno(redondear([(0, 0), (.0052, 0), (.0052, .100), (0, .100)], .0006), m, 32, nombre='maqueta'), (-.135 + .087 * i, -.082, .010), padre=g)
    b(-.002, -.082, .110, .296, .020, .010); b(.075, .045, .100, .145, .115, .006); b(.09, -.02, .010, .040, .026, .018); b(.03, -.03, .010, .026, .026, .012)
    # muro con arcos
    from math import pi
    y0 = -.004; w = .060; arc = [(-w / 2, 0), (w / 2, 0), (w / 2, .1)] ; return g

def escena(vuelo=None):
    sc = nueva(); mundo(sc, (.80, .88, 1), .10, 'cielo')
    mesa = mat('mesa', (.052, .057, .066), .46, var=.09, esc=9, grano=.10, esc_grano=1400); pon(caja(3.4, 2.2, .04, mesa, .004, 3, 'mesa'), (0, .55, -.04))
    pon(caja(7, .1, 3, mat('muro', (.33, .34, .36), .9), 0, n='muro'), (0, 2.7, -1))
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
    # dos claves con ángulos cercanos: al fundirse mueven sombras y brillos, como si la ventana se nublara y despejara
    area('clave_a', (-1.36, .58, .88), (0, .05, 0), (.50, .48), 33, (1, .950, .885), 'clave_a'); area('clave_b', (-1.08, 1.02, 1.06), (0, .05, 0), (.50, .48), 33, (1, .935, .86), 'clave_b'); area('contra', (.9, 1.7, .9), (.1, .1, 0), (1.4, .35), 9, (.86, .92, 1), 'contra')
    # cuatro franjas que solo se ven reflejadas: encendidas en orden, un brillo recorre el aro, la lente y los metales
    for k, (x, y, z) in enumerate(((-.95, -.35, .95), (-.42, -.95, 1.25), (.35, -.98, 1.25), (.95, -.30, .95))): o = area(f'brillo_{k}', (x, y, z), LENTE['c'], (.10, .9), 7, (1, .98, .95), f'brillo_{k}'); o.visible_diffuse = False
    area('frente', (.8, -1.2, 1.1), (0, 0, 0), (1.2, 1.2), 1.7, (.9, .95, 1), 'cielo')
    L = (X1 - X0) / TRAMOS; az = mat('az', estilo.AZUL, 1, emis=.6, var=0, brillo=0); az.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
    for k in range(TRAMOS): o = pon(malla(f'tramo{k}', [(-L / 2, -.42, 0), (L / 2, -.42, 0), (L / 2, .42, 0), (-L / 2, .42, 0)], [(0, 1, 2, 3)], az, False), (X0 + L * (k + .5), .05, .0085)); o.visible_camera = False; o.visible_shadow = False; o.visible_transmission = False; o.lightgroup = f'azul_{k:02d}'
    camara((.02, -1.13, .73), (.010, .052, .050), 48, foco=(-.03, .03, .05), f=5.6); return sc

if __name__ == '__main__':
    a = sys.argv[1:] or ['prueba']; sc = escena(.8 if 'alzada' in a else None)
    if a[0] == 'dia': [setattr(o, 'hide_render', True) for o in sc.objects if o.name.startswith('tramo')]; prueba(sc, f'{SAL}/dia.png', .4, 24)
    if a[0] == 'gris': bpy.context.view_layer.material_override = mat('gris', (.5, .5, .5), .8); prueba(sc, f'{SAL}/gris.png', .4, 12)
    if a[0] == 'prueba': prueba(sc, f'{SAL}/prueba.png', float(a[1]) if len(a) > 1 else .4, int(a[2]) if len(a) > 2 else 24)
    if a[0] == 'placa': esc = float(a[2]) if len(a) > 2 else 1; sacar(sc, f'renders/scene-03/placa{"" if esc == 1 else "-p"}.exr', int(a[1]) if len(a) > 1 else 128, esc, transparentes=[bpy.data.objects['lente']])
    if a[0] == 'vuelo':                                 # la hoja que se levanta: solo su recuadro, con los mismos grupos de luz
        import placa; n, mu, esc = int(a[1]), int(a[2]), float(a[3]) if len(a) > 3 else 1
        for k in range(n):
            r = f'renders/scene-03/vuelo{"" if esc > .5 else "-p"}/{k:02d}.exr'
            if os.path.exists(os.path.join(RAIZ, r)): continue
            sc = escena(alza_hoja((k + 1) / (n + 1))); q = sc.render; q.use_border = q.use_crop_to_border = True; q.border_min_x, q.border_max_x, q.border_min_y, q.border_max_y = VENTANA; sacar(sc, r, mu, esc, transparentes=[bpy.data.objects['lente']], calidad=5, semilla=3)
    if a[0] == 'datos': datos(sc, f'{SAL}/datos', float(a[1]) if len(a) > 1 else 2.0, [o for o in sc.objects if o.name.startswith('tramo')], [bpy.data.materials['vidrio_lente']])
