"""Una conversación contada desde la mesa: a la izquierda, el hombro y el brazo de quien escucha; enfrente, la clienta desenfocada y cortada por el mentón. Nítidos, el cuaderno y la taza.  python conversa.py --modo gris|luz|placa [--escala .3] [--m 12]
Grupos: clave (sol de mañana), cielo, ambiente, acento (blanco: tira de luz en la pared del fondo). Máscaras: personas. Datos: mesa, cabezas."""
from base import *; from base import _veta
R = random.Random(4)
mt.RECETAS.update(hoja_c=mt._liso(lin('#eeece5'), .85, var=.02), mesa_madera=_veta(lin('#8d6a46'), lin('#b8936a')), roble_claro=mt._madera(lin('#b99a70'), lin('#cfb48c'), .45), lino=mt._tela(lin('#cfc8ba')), cortina=mt._tela(lin('#e9e5dc')), laton=mt._liso((.62, .44, .22), .3, 1., .06, 14))
AL = 3.0; YV = 1.55                                                         # la ventana corre detrás de la mesa
p = O.Pieza(); p.caja((0, 0, -.05), (9, 8, .1), 'roble_claro', 0); p.caja((-3.9, YV + .1, AL / 2), (2.6, .2, AL), 'muro_liso', 0); p.caja((3.9, YV + .1, AL / 2), (2.6, .2, AL), 'muro_liso', 0); p.caja((0, YV + .1, .22), (5.4, .2, .44), 'muro_liso', .006); p.caja((0, YV + .02, .455), (5.4, .36, .03), 'roble_claro', .005); p.caja((0, YV + .1, AL - .12), (5.4, .2, .24), 'muro_liso', 0)
p.caja((-4.6, -1, AL / 2), (.2, 6, AL), 'muro_liso', 0); p.caja((4.6, -1, AL / 2), (.2, 6, AL), 'muro_liso', 0); pon(p.malla('local')); p = O.Pieza()
for x in np.linspace(-2.6, 2.6, 5): p.caja((x, YV + .06, (AL + .44 - .24) / 2), (.05, .07, AL - .68), 'grafito', .004)
for z in (.49, 2.05, AL - .26): p.caja((0, YV + .06, z), (5.2, .07, .05), 'grafito', .004)
pon(p.malla('marco'))
def calle(w=1600, h=760):
    import cv2
    g = np.random.default_rng(16); y = np.linspace(0, 1, h)[:, None, None]; a = np.array((.80, .90, 1.0)) * (1 - y) + np.array((.90, .85, .76)) * y + np.zeros((h, w, 3))
    for _ in range(30): x0 = int(g.uniform(-80, w)); t = int(h * g.uniform(.25, .72)); a[t:, x0:x0 + int(g.uniform(80, 220))] = np.array([(.90, .84, .74), (.80, .82, .80), (.95, .92, .85), (.72, .76, .64)][g.integers(4)]) * g.uniform(.7, 1.05)
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 60); o = np.ones((h, w, 4), np.float32); o[..., :3] = a; im = bpy.data.images.new('calle', w, h, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(o[::-1].ravel()); im.pack(); return im
f = O.Pieza(); f.rejilla(lambda u, v: (-8 + 16 * u, 7.5, -1.6 + 7.6 * v), 1, 1, 'blanco', True); o = pon(con(f.malla('fondo'), aditiva('fondo_calle', (1, .93, .82), 1.6, calle())), grupo='cielo'); o.visible_shadow = False
# cortinas de lino recogidas a los lados
p = O.Pieza()
for x0, x1 in ((-2.75, -2.05), (2.05, 2.75)): p.rejilla(lambda u, v: (x0 + (x1 - x0) * u, YV - .10 + .045 * math.sin(u * 44) * (1 - .25 * v), .03 + 2.78 * v), 90, 4, 'cortina')
p.tubo([(-2.9, YV - .10, 2.84), (2.9, YV - .10, 2.84)], .012, 'grafito', 10); pon(p.malla('cortina', 60))
# mesa redonda, sillas y lo que hay encima
MZ = .72; p = O.Pieza(); p.torno([(0, MZ - .030), (.42, MZ - .030), (.455, MZ - .018), (.460, MZ - .010), (.460, MZ - .004), (.456, MZ), (0, MZ)], 'mesa_madera', n=96); p.torno([(0, 0), (.23, 0), (.235, .006), (.225, .016), (.030, .030), (.026, .10), (.026, MZ - .10), (.10, MZ - .032), (0, MZ - .032)], 'grafito', n=48); pon(p.malla('mesa'))
def silla():
    p = O.Pieza(); s2 = lambda v: v
    p.caja((0, .0, .425), (.46, .45, .055), 'marino_mate', .024, None, 5); p.rejilla(lambda u, v: ((u * 2 - 1) * (.225 - .02 * v), -.205 - .06 * v + .10 * (u * 2 - 1) ** 2 * (.6 + .4 * v), .50 + .32 * v), 20, 10, 'marino_mate'); p.rejilla(lambda u, v: ((u * 2 - 1) * (.225 - .02 * v), -.232 - .06 * v + .10 * (u * 2 - 1) ** 2 * (.6 + .4 * v), .50 + .32 * v), 20, 10, 'marino_mate')
    p.tubo([((u * 2 - 1) * .205, -.219 - .06 + .10 * (u * 2 - 1) ** 2, .82) for u in np.linspace(0, 1, 15)], .014, 'marino_mate', 10)
    for sx in (-1, 1):
        for sy in (-1, 1): p.tubo([(sx * .17, sy * .16, .405), (sx * .215, sy * .21, 0)], [.016, .010], 'roble', 12)
        p.tubo([(sx * .17, -.17, .41), (sx * .20, -.215, .52), (sx * .205, -.18, .70)], .012, 'roble', 10)
    return p.malla('silla')
SI = silla(); per = bpy.data.collections.new('personas'); col.children.link(per); E_, C_ = V((-.27, -.70, 0)), V((.28, .93, 0)); GE = -math.atan2(C_.x - E_.x, C_.y - E_.y); GC = GE + math.pi       # quien escucha y el cliente
with bpy.data.libraries.load(os.path.join(AQ, 'gente.blend')) as (a, b): b.objects = list(a.objects)
G = {o.name.split('_')[0]: o.data for o in b.objects}
for q, g, n in ((E_, GE, 'escucha'), (C_, GC, 'cliente')): pon(SI, q, g); pon(G[n], q, g, c=per)
en = lambda q, g, x, y: tuple(q + M.Rotation(g, 3, 'Z') @ V((x, y, MZ)))
# cuaderno abierto con el bolígrafo encima y dos tazas
p = O.Pieza(); ho = lambda s_: p.rejilla(lambda u, v: (s_ * (.002 + .146 * u), (v - .5) * .208, .0035 + .010 * math.sin(min(1, u * 2.6) * math.pi / 2) * (1 - .55 * u)), 14, 2, 'hoja_c') if s_ > 0 else p.rejilla(lambda u, v: (-.002 - .146 * (1 - u), (v - .5) * .208, .0035 + .010 * math.sin(min(1, (1 - u) * 2.6) * math.pi / 2) * (1 - .55 * (1 - u))), 14, 2, 'hoja_c'); ho(1); ho(-1); p.caja((0, 0, .0012), (.306, .216, .0022), 'marino_mate', .0008)
for s_ in (-1, 1): p.caja((s_ * .074, 0, .0040), (.143, .205, .004), 'canto_papel', .0006)
cu = pon(p.malla('cuaderno', 60)); p = O.Pieza(); T = M.Rotation(math.pi / 2, 4, 'X'); q = [(0, 0), (.0006, .001), (.0011, .004), (.0024, .013), (.0044, .026), (.0050, .032), (.0050, .083), (.0053, .084), (.0053, .088), (.0050, .089), (.0050, .132), (.0044, .136), (.0024, .137), (.0024, .146), (0, .147)]; tor(p, q[:6], 'acero', T, 32); tor(p, q[5:11], 'marino', T, 32); tor(p, q[10:], 'acero', T, 32); p.caja((0, -.112, .0062), (.0034, .042, .0012), 'acero', .0005); bo = pon(p.malla('boligrafo', 40)); q_ = next(o for o in b.objects if o.name.startswith('escucha'))['boli']; ME = M.Translation(E_) @ M.Rotation(GE, 4, 'Z'); A_, B_ = ME @ V(q_[:3]), ME @ V(q_[3:]); ax = (B_ - A_).normalized(); pt = A_ - ax * ((A_.z - (MZ + .0140)) / ax.z)         # la punta toca la página
lat_ = ax.cross(V((0, 0, 1))).normalized(); bo.matrix_world = M.Translation(pt) @ M((lat_, -ax, lat_.cross(-ax))).transposed().to_4x4(); GQ = GE + .10; cc = V((pt.x, pt.y, 0)) - M.Rotation(GQ, 3, 'Z') @ V((-.030, -.084, 0)); cu.location = (cc.x, cc.y, MZ); cu.rotation_euler[2] = GQ; print('cuaderno', [round(v, 3) for v in cc], 'punta', [round(v, 3) for v in pt], 'inclinación', round(math.degrees(math.asin(ax.z))))
pon(O.m_taza('ceramica'), (.130, .300, MZ), 2.5); pon(O.m_taza('ceramica'), (.265, -.075, MZ + .006), -.7); p = O.Pieza(); p.torno([(0, 0), (.050, 0), (.066, .006), (.068, .009), (.050, .006), (0, .005)], 'ceramica', n=56); pon(p.malla('platillo'), (.265, -.075, MZ + .0002)); p = O.Pieza(); p.tubo([(-.055, 0, .012), (0, .003, .0105), (.035, .002, .0115)], [.0014, .0014, .0018], 'acero', 10); p.caja((.045, .002, .012), (.026, .016, .0016), 'acero', .0007); pon(p.malla('cucharita'), (.262, -.128, MZ), .35)
ver = O._traer('recursos.blend', ['planta_mesa', 'planta_alta']); pon(ver['planta_mesa'], (1.05, YV - .02, .47), 1.0, 1.35); pon(ver['planta_mesa'], (-.75, YV - .02, .47), 2.4, 1.1); pon(ver['planta_alta'], (-2.35, .85, 0), .6, 1.35) if 'planta_alta' in ver else None
DATOS['mesa'] = [(-.40, -.40, MZ), (.40, -.40, MZ), (.40, .40, MZ), (-.40, .40, MZ)]
# ---------- luces: tarde, sol rasante que entra por la ventana y cruza la mesa; el interior queda abajo para que recorte las siluetas ----------
sol(hacia=(-.66, -.70, -.235), fuerza=15, angulo=math.radians(1.3), color=(1, .74, .46), grupo='clave'); o = luz((1.5, YV - .25, 1.7), (.1, 0, .9), 1.0, 26, (1, .84, .64), 'clave', 1.3)
luz((0, YV - .15, 1.6), (0, -.6, .8), 4.6, 42, (.92, .95, 1), 'cielo', 2.0); cielo((.90, .93, 1), .13, 'cielo')
luz((1.6, -3.2, 2.5), (0, 0, .8), 2.4, 9, (1, .96, .91), 'ambiente', 1.8); luz((0, -.4, 2.9), (0, 0, 0), 2.4, 6, (1, .97, .94), 'ambiente', 2.0)
o = luz((.95, -.75, 1.35), (.05, -.1, .74), .35, 3.0, (1, 1, 1), 'acento', .35); o.visible_glossy = False
# cerca y baja: ninguna cara entra en cuadro
FC = V((.05, -.14, MZ + .01)); cam = encuadra((.42, -1.30, 1.16), FC, .47, .52, 72, 1.215, 4.5); DATOS['cuaderno'] = tuple(FC)
salir(arg('nombre', 'conversa'), cam, mascaras={'personas': [per]})
