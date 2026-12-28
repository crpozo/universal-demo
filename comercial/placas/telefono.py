"""Teléfono en un soporte bajo sobre una mesa de madera junto a la ventana de un negocio pequeño. Noche y mañana en la misma placa.
  python telefono.py [--cam a|b] --modo gris|luz|placa [--escala .3] [--m 12] [--hora noche|dia]
a: frontal, pantalla en (.68, .50) con el 84 % del alto. b: tres cuartos, más abierta. Grupos: noche, lampara | manana, cielo | pantalla, relleno. Máscaras: pantalla, telefono."""
from base import *; from base import _veta
import cv2
R = random.Random(8); cual = arg('cam', 'a')
mt.RECETAS.update(mesa_madera=_veta(lin('#8d6a46'), lin('#b8936a')), lino=mt._tela(lin('#cfc8ba')), laton=mt._liso((.62, .44, .22), .3, 1., .06, 14), roble_claro=mt._madera(lin('#b99a70'), lin('#cfb48c'), .45))
# ---------- local: ventana ancha al fondo, otra angosta a la izquierda por donde entra una sola franja de sol ----------
p = O.Pieza(); p.caja((.05, -.05, -.02), (1.9, 1.25, .04), 'mesa_madera', .006, None, 3)
for x in (-.8, .9):
    for y in (-.55, .45): p.caja((x, y, -.40), (.055, .055, .72), 'marino', .006)
p.caja((.6, .6, -.78), (7, 7, .06), 'roble', 0); XI, YF = -1.55, 1.75
p.caja((1.75, YF + .06, .55), (1.7, .12, 2.7), 'muro_liso', 0); p.caja((-.4, YF + .06, -.50), (2.6, .12, .56), 'muro_liso', 0); p.caja((-.4, YF + .06, 1.75), (2.6, .12, .3), 'muro_liso', 0); p.caja((-.4, YF - .03, -.205), (2.62, .20, .03), 'roble_claro', .004)
VA, VB = .41, .71                                                              # vano izquierdo, en y
p.caja((XI - .06, (VA - 3.) / 2, .55), (.12, VA + 3., 2.7), 'muro_liso', 0); p.caja((XI - .06, (VB + YF + .1) / 2, .55), (.12, YF + .1 - VB, 2.7), 'muro_liso', 0); p.caja((XI - .06, (VA + VB) / 2, -.42), (.12, VB - VA, .72), 'muro_liso', 0); p.caja((2.6, .3, .55), (.12, 4.6, 2.7), 'muro_liso', 0)
pon(p.malla('local')); p = O.Pieza()
for x in np.linspace(-1.62, .86, 4): p.caja((x, YF, .70), (.045, .06, 1.85), 'grafito', .003)
for z in (-.18, 1.02, 1.6): p.caja((-.38, YF, z), (2.5, .06, .045), 'grafito', .003)
p.caja((XI, (VA + VB) / 2 + .03, .75), (.05, .022, 1.7), 'grafito', .002); pon(p.malla('ventana'))
def calle(noche, w=1600, h=760):
    """Calle fuera de foco. De día, fachadas claras; de noche, casi negro con discos de luz."""
    g = np.random.default_rng(6); y = np.linspace(0, 1, h)[:, None, None]
    if noche:
        a = np.array((.010, .016, .034)) * (1 - y) + np.array((.030, .023, .022)) * y + np.zeros((h, w, 3)); L = np.zeros((h, w, 3), np.float32)
        for _ in range(120):
            c = [(1, .60, .26), (1, .78, .50), (.55, .80, 1), (.35, .85, .75), (1, .30, .16)][g.choice(5, p=[.44, .30, .13, .06, .07])]; e = g.uniform(.10, 1.0) ** 1.4; o = np.zeros_like(L); cv2.circle(o, (int(g.uniform(0, w)), int(h * g.normal(.56, .15))), int(g.uniform(9, 24)), [float(q * e) for q in c], -1, cv2.LINE_AA); L += o
        a = a + cv2.GaussianBlur(L, (0, 0), 2.2) + cv2.GaussianBlur(L, (0, 0), 40) * .5
    else:
        a = np.array((.78, .89, 1.0)) * (1 - y) + np.array((.86, .80, .70)) * y + np.zeros((h, w, 3))
        for _ in range(60): x0 = int(g.uniform(-80, w)); t = int(h * g.uniform(.18, .78)); a[t:, x0:x0 + int(g.uniform(70, 200))] = np.array([(.88, .80, .68), (.50, .58, .62), (.94, .90, .82), (.30, .42, .26)][g.integers(4)]) * g.uniform(.45, 1.05)
        a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 7)
    o = np.ones((h, w, 4), np.float32); o[..., :3] = a; im = bpy.data.images.new('calle', w, h, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(o[::-1].ravel()); im.pack(); return im
for n, e, y in (('cielo', .95, 4.4), ('noche', 1.3, 4.45)):
    f = O.Pieza(); f.rejilla(lambda u, v: (-5.2 + 8 * u, y, -1.2 + 3.8 * v), 1, 1, 'blanco', True); o = pon(con(f.malla('fondo'), aditiva('fondo_' + n, (1, 1, 1), e, calle(n == 'noche'))), grupo=n); o.visible_shadow = False
# estante con mercadería a la derecha, al fondo
p = O.Pieza()
for z in (-.30, .10, .50, .90): p.caja((1.78, 1.60, z), (1.5, .28, .03), 'roble_claro', .004)
for z in (-.285, .115, .515, .915):
    x = 1.06
    while x < 2.42:
        t = R.choice(['caja', 'caja', 'frasco', 'lata', 'pila']); w = {'caja': R.uniform(.13, .22), 'frasco': .10, 'lata': .11, 'pila': .20}[t]
        if t == 'caja': h = R.uniform(.12, .27); p.caja((x + w / 2, 1.58, z + h / 2), (w - .01, .20, h), R.choice(['carton', 'chapa', 'teal_mate', 'lino', 'marino']), .004)
        elif t == 'pila': [p.caja((x + w / 2, 1.58, z + .026 + k * .054), (w - .02, .20, .050), ['lino', 'chapa', 'marino_mate', 'lino'][k], .012) for k in range(4)]
        else: h = R.uniform(.14, .22); p.torno([(0, 0), (.040, 0), (.042, .004), (.042, h * .75), (.026, h * .86), (.026, h), (0, h)], R.choice(['ceramica', 'teal_mate', 'laton', 'ceramica_gris']), (x + w / 2, 1.58, z), 28)
        x += w + R.choice([.006, .01, .05])
pon(p.malla('estante'))
# ---------- teléfono: pantalla de 9:19,5 ----------
SH = .1500; SW = SH * 9 / 19.5; BIS = .0028; TW, TH, TG, RAD = SW + 2 * BIS, SH + 2 * BIS, .0080, .0125; tel = bpy.data.collections.new('telefono'); col.children.link(tel); GT, IN = math.radians(-12), math.radians(-8)
BASE = M.Rotation(GT, 4, 'Z') @ M.Translation((0, 0, .0175)) @ M.Rotation(IN, 4, 'X') @ M.Translation((0, 0, TH / 2))                          # marco del teléfono: x ancho, z alto, la pantalla mira a -y
def redondo(w, h, r, n=10): return [(sx * (w / 2 - r) + r * math.cos(a), sz * (h / 2 - r) + r * math.sin(a)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians(np.linspace(a0, a0 + 90, n))]
def losa(p, w, h, r, capas, m_):
    """Placa redondeada: capas = [(y, encoge)] de atrás hacia delante."""
    n = 40; v = [(x, y, z) for y, e in capas for x, z in redondo(w - 2 * e, h - 2 * e, max(r - e, .001))]
    p.suma(v, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(capas) - 1) for k in range(n)] + [tuple(range(n))[::-1], tuple(range((len(capas) - 1) * n, len(capas) * n))], m_)
p = O.Pieza(); b = TG / 2; losa(p, TW, TH, RAD, [(b, .0018), (b - .0005, .0008), (b - .0016, 0), (-b + .0016, 0), (-b + .0005, .0008), (-b, .0014)], 'grafito'); losa(p, TW - .0020, TH - .0020, RAD - .0010, [(-b + .0002, 0), (-b - .0003, .0002), (-b - .0005, .0008)], 'vidrio_pantalla')
for z, h in ((.030, .016), (.010, .009), (-.004, .009)): p.caja((TW / 2 + .0004, 0, z), (.0014, .0026, h), 'grafito', .0005)
o = pon(p.malla('cuerpo', 40), c=tel); o.matrix_world = BASE; yp = -b - .00062; SR = RAD - BIS; q = redondo(SW, SH, SR); d = bpy.data.meshes.new('pantalla'); d.from_pydata([(x, yp, z) for x, z in q], [], [tuple(range(len(q)))]); u = d.uv_layers.new(name='UV')
for l in d.loops: x, z = q[l.vertex_index]; u.data[l.index].uv = (x / SW + .5, z / SH + .5)
em = bpy.data.materials.new('pantalla_tel'); em.use_nodes = True; I = em.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (.006, .006, .008, 1); I['Roughness'].default_value = .07; I['Emission Color'].default_value = (1, 1, 1, 1); I['Emission Strength'].default_value = .75
pan = pon(con(d, em), grupo='pantalla', c=tel); pan.matrix_world = BASE; PC = BASE @ V((0, yp, 0)); NOR = (BASE.to_3x3() @ V((0, -1, 0))).normalized()
DATOS['pantalla'] = [tuple(BASE @ V((sx * SW / 2, yp, sz * SH / 2))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; DATOS['centro'] = tuple(PC)
l = bpy.data.lights.new('derrame', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = SW, SH; l.energy = .16; l.color = (.95, .98, 1); o = bpy.data.objects.new('derrame', l); o.matrix_world = M.Translation(NOR * .002) @ BASE @ M.Translation((0, yp, 0)) @ M.Rotation(math.pi / 2, 4, 'X'); col.objects.link(o); o.visible_camera = o.visible_glossy = False; grupo_luz(o, 'pantalla')
p = O.Pieza(); p.caja((0, .016, .008), (.098, .074, .016), 'roble_claro', .003, None, 3); p.caja((0, .024, .042), (.060, .009, .060), 'roble_claro', .003, (IN, 0, 0)); p.caja((0, -.0105, .0185), (.098, .006, .008), 'roble_claro', .0018); o = pon(p.malla('atril')); o.matrix_world = M.Rotation(GT, 4, 'Z')
# ---------- lo que hay en la mesa ----------
tz = pon(O.m_taza('ceramica'), (-.245, .215, .006), 2.6); p = O.Pieza(); p.torno([(0, 0), (.050, 0), (.066, .006), (.068, .009), (.050, .006), (0, .005)], 'ceramica', n=48); pon(p.malla('platillo'), (-.245, .215, .0002))
p = O.Pieza(); p.caja((0, 0, .006), (.150, .210, .012), 'canto_papel', .001); p.caja((0, 0, .0128), (.154, .214, .0016), 'marino_mate', .0006); p.caja((0, 0, -.0002), (.154, .214, .0016), 'marino_mate', .0006); p.tubo([(-.02, -.06, .0185), (.035, .055, .0185)], .0042, 'acero', 12); p.tubo([(.035, .055, .0185), (.041, .068, .0185)], [.0042, .0012], 'laton', 12); pon(p.malla('cuaderno'), (.27, .10, .001), .42)
p = O.Pieza(); aro_ = lambda c, r, t, m_, k=26: p.tubo([(c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2] + .0015 * math.sin(3 * a)) for a in np.linspace(0, math.tau, k)], t, m_, 8); aro_((0, 0, .003), .012, .0010, 'acero')                                     # llavero
for g, L, m_ in ((.15, .036, 'laton'), (.62, .040, 'acero'), (-.42, .034, 'acero')): c_, s_ = math.cos(g), math.sin(g); p.caja((c_ * .020, s_ * .020, .0045 + (g + .5) * .002), (.020, .018, .0022), m_, .0010, (0, 0, g)); p.caja((c_ * (.028 + L / 2), s_ * (.028 + L / 2), .0045 + (g + .5) * .002), (L, .0062, .0020), m_, .0006, (0, 0, g))
p.caja((-.034, -.004, .004), (.044, .017, .005), 'marino_mate', .0022, (0, 0, .12)); pon(p.malla('llaves'), (-.135, .035, 0), -.35)
ver = O._traer('recursos.blend', ['planta_mesa']); pon(ver['planta_mesa'], (-.46, .46, 0), 1.0, 1.15)
p = O.Pieza(); [p.caja((R.gauss(0, .003), R.gauss(0, .003), .035 + k * .072), (.20 - .012 * k, .155, .069), 'carton', .003, (0, 0, R.gauss(0, .05))) for k in range(2)]; pon(p.malla('paquetes'), (.52, .42, 0), .22)
# ---------- luces ----------
sol(hacia=(.88, -.30, -.215), fuerza=25, angulo=math.radians(.9), color=(1, .80, .56), grupo='manana')
luz((-.4, YF - .12, .72), (-.05, 0, .05), 2.3, 17, (.86, .93, 1), 'cielo', 1.6); luz((XI + .1, .5, .8), (0, 0, .05), .45, 3, (.88, .94, 1), 'cielo', 1.4); cielo((.86, .92, 1), .13, 'cielo')
luz((-.4, YF - .12, .72), (-.05, 0, .05), 2.3, .9, (.34, .48, 1), 'noche', 1.6)
l = bpy.data.lights.new('colgante', 'SPOT'); l.energy = 24; l.color = (1, .62, .30); l.spot_size = math.radians(33); l.spot_blend = .35; l.shadow_soft_size = .035; o = bpy.data.objects.new('colgante', l); o.location = (-.10, .10, .92); col.objects.link(o); grupo_luz(o, 'lampara'); o.rotation_euler = (V((-.02, .02, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = False
p = O.Pieza(); p.torno([(.018, .11), (.024, .10), (.10, .0), (.103, -.004), (.098, -.002), (.020, .095)], 'marino', (-.10, .10, .93), 56); p.tubo([(-.10, .10, 1.03), (-.10, .10, 1.9)], .003, 'grafito', 8); pon(p.malla('lampara')); luz((1.7, 1.40, 1.75), (1.75, 1.6, .3), 1.2, 3.2, (1, .66, .36), 'lampara', .12)
o = luz((.5, -1.3, .9), (0, 0, .06), 1.2, 1.6, (1, .97, .93), 'relleno', .8); o.visible_glossy = False
if cual == 'a': cam = encuadra((-.030, PC.y - .485, .128), PC, .68, .50, 55, None, 4.5); nom = 'telefono'
else: g = math.radians(23); cam = encuadra((PC.x + .60 * math.sin(g), PC.y - .60 * math.cos(g), .112), PC, .60, .47, 46, None, 5.6); nom = 'telefono_b'
if arg('hora'):
    fuera = ('manana', 'cielo') if arg('hora') == 'noche' else ('noche', 'lampara')
    for o in bpy.data.objects: o.hide_render = o.hide_render or o.lightgroup in fuera
    if arg('hora') == 'noche': sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0
salir(nom, cam, mascaras={'pantalla': [pan], 'telefono': [tel]})
