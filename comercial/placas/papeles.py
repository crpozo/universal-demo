"""Escritorio visto desde arriba: pedido (izquierda) y factura (derecha) en blanco, lado a lado, entre pilas de facturas, bolígrafo y calculadora sin números.
  python papeles.py --modo gris|luz|placa [--escala .3] [--m 12]
Grupos: clave (ventana), ambiente, lampara, marca (luz rasante sobre las hojas, blanca). Máscaras: pedido, factura. Datos: esquinas de cada hoja y una rejilla de 9x13 puntos para seguir su curva."""
from base import *; from base import _veta
R = random.Random(21)
def _hoja(n): n.poner(Base_Color=(.86, .855, .835), Roughness=.82); n.relieve(n.ruido(900, 3), .05, .0002)
mt.RECETAS.update(mesa_clara=_veta(lin('#a98660'), lin('#cdaa80'), .40, .19), hoja=_hoja, boli=mt._liso(MARINO, .22, var=.03, brillo=.6), calc=mt._liso(lin('#2a2f38'), .5, var=.06), tecla=mt._liso(lin('#d9d7d1'), .5, var=.03), lcd=mt._liso(lin('#8f9a8c'), .25, var=.03), laton=mt._liso((.62, .44, .22), .3, 1., .06, 14))
p = O.Pieza(); p.caja((0, 0, -.02), (1.8, 1.1, .04), 'mesa_clara', .006, None, 3); pon(p.malla('mesa')); p = O.Pieza(); p.caja((0, 0, -.8), (6, 6, .05), 'marino_mate', 0); pon(p.malla('piso'))
W, L = .210, .297
def a4(nombre, c, g, fn, n=(24, 34)):
    """Hoja con curva propia: fn(x, y) da la altura, con la hoja centrada en el origen."""
    h0 = min(fn((i / 24 - .5) * W, (j / 34 - .5) * L) for i in range(25) for j in range(35)); f = lambda u, v: ((u - .5) * W, (v - .5) * L, fn((u - .5) * W, (v - .5) * L) - h0)
    p = O.Pieza(); p.rejilla(f, *n, 'hoja', True); o = pon(p.malla('hoja', 180), c, g); s = o.modifiers.new('g', 'SOLIDIFY'); s.thickness = .00016; bpy.context.view_layer.update(); B = M.Translation(c) @ M.Rotation(g, 4, 'Z')
    DATOS[nombre] = [tuple(B @ V(f(u, v))) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]; DATOS[nombre + '_rejilla'] = [[tuple(B @ V(f(i / 8, j / 12))) for i in range(9)] for j in range(13)]; return o
s2 = lambda x: 1 / (1 + math.exp(-x))
PE = a4('pedido', (-.112, .0, .0012), math.radians(1.6), lambda x, y: .009 * max(0, (y - .05) / .1) ** 2 * (1 + 2.2 * x) + .010 * max(0, (-x - .055) / .05) ** 2 * (1 - 2 * y)); FA = a4('factura', (.122, -.004, .0012), math.radians(-1.8), lambda x, y: .012 * max(0, (x - .045) / .06) ** 2 * (1 + 2.5 * y) + .006 * max(0, (-y - .07) / .08) ** 2)
# pilas alrededor: hojas sueltas de verdad, cada una un poco corrida
def pila(n, c, g, dx=.004, dg=.02, clip=False):
    p = O.Pieza(); z = 0
    for k in range(n): h = R.uniform(.0003, .0009); a = R.gauss(0, dg); c_, s_ = math.cos(a), math.sin(a); ox, oy = R.gauss(0, dx), R.gauss(0, dx); al = R.uniform(0, .0012); p.suma([(ox + c_ * x - s_ * y, oy + s_ * x + c_ * y, z + (al if (x > 0) == (y > 0) else 0) + t) for t in (0, .00025) for x, y in ((-W / 2, -L / 2), (W / 2, -L / 2), (W / 2, L / 2), (-W / 2, L / 2))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'hoja'); z += h
    if clip: p.tubo([(.03 + x, L / 2 + y, z + .001) for x, y in ((0, -.026), (0, .004), (.0015, .006), (.0055, .006), (.007, .004), (.007, -.018), (.0055, -.020), (.0025, -.020), (.0015, -.018), (.0015, -.002))], .0005, 'acero', 8)
    pon(p.malla('pila', 180), c, g); return z
pila(60, (-.035, .335, 0), .09, .005, .035, True); pila(38, (.215, .345, 0), -.13, .006, .05); pila(18, (.09, .372, .033), .32, .006, .05); pila(80, (.375, .06, 0), .05, .005, .03, True); pila(30, (.38, -.255, 0), -.12, .007, .05); pila(14, (-.29, .43, 0), -.20, .006, .05)
# bolígrafo y calculadora
def lapiz(c, g):
    p = O.Pieza(); q = [(0, 0), (.0006, .001), (.0011, .004), (.0024, .013), (.0044, .026), (.0050, .032), (.0050, .083), (.0053, .084), (.0053, .088), (.0050, .089), (.0050, .132), (.0044, .136), (.0024, .137), (.0024, .146), (0, .147)]; T = M.Rotation(math.pi / 2, 4, 'X')
    tor(p, q[:6], 'acero', T, 32); tor(p, q[5:11], 'boli', T, 32); tor(p, q[10:], 'acero', T, 32); p.caja((0, -.112, .0062), (.0034, .042, .0012), 'acero', .0005); p.caja((0, -.131, .0052), (.0034, .004, .003), 'acero', .0005); o = pon(p.malla('boligrafo', 40), c, g); return o
lapiz((-.140, -.176, .0001), math.radians(80))
p = O.Pieza(); p.caja((0, 0, .007), (.080, .140, .012), 'calc', .005, None, 4); p.caja((0, .046, .0132), (.066, .026, .0016), 'lcd', .0008)
for i in range(4):
    for j in range(5): p.caja((-.0255 + i * .017, .018 - j * .0175, .0140), (.0135, .0125, .0040), 'faja' if (i, j) == (3, 4) else 'calc' if i == 3 or j == 0 else 'tecla', .0016, None, 3)
mt.RECETAS.update(faja=mt._liso(lin('#50978d'), .45, var=.04)); pon(p.malla('calculadora'), (.128, -.216, 0), math.radians(94))
# ---------- luces ----------
gob = O.Pieza()                                                                 # parteluces fuera de cuadro: la ventana cae en paños sobre la mesa
for k in range(-2, 4): gob.caja((-1.15, -.30 + k * .34, .95), (.02, .035, 1.5), 'grafito', 0)
gob.caja((-1.15, .3, .92), (.02, 2.4, .035), 'grafito', 0); o = pon(gob.malla('parteluz')); o.visible_camera = o.visible_glossy = False
sol(hacia=(.80, -.20, -.56), fuerza=5.2, angulo=math.radians(2.2), color=(1, .90, .76), grupo='clave'); luz((-1.5, .5, 1.1), (.05, 0, 0), 1.1, 17, (1, .97, .93), 'clave', .9)
luz((.2, .1, 2.2), (.05, 0, 0), 2.6, 9, (.94, .97, 1), 'ambiente', 2.2); cielo((.92, .95, 1), .16, 'ambiente')
l = bpy.data.lights.new('foco', 'SPOT'); l.energy = 15; l.color = (1, .66, .36); l.spot_size = math.radians(52); l.spot_blend = .7; l.shadow_soft_size = .035; o = bpy.data.objects.new('foco', l); o.location = (.52, .62, .62); o.rotation_euler = (V((.08, .02, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler(); col.objects.link(o); grupo_luz(o, 'lampara'); o.visible_glossy = False
o = luz((-.02, -.62, .20), (.01, .05, 0), .62, 2.6, (1, 1, 1), 'marca', .10); o.data.spread = math.radians(70); o.visible_glossy = False; rec = bpy.data.collections.new('hojas'); rec.objects.link(PE); rec.objects.link(FA); o.light_linking.receiver_collection = rec      # solo toca las dos hojas
# cámara: 25 grados de inclinación desde la vertical; el centro de las dos hojas queda en (.665, .50)
H_ = .815; inc = math.radians(25); LE = 38; CX, CY = .006, .004; px = CX - (.665 - .5) * 36 / LE * H_; pos = (px, CY - H_ * math.sin(inc), H_ * math.cos(inc)); cam = camara(pos, (px, CY, 0), LE, H_ * 1.02, 6.3)       # sin giro: la cámara se corre a la izquierda, no se tuerce
salir('papeles', cam, mascaras={'pedido': [PE], 'factura': [FA]})
