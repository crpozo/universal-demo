"""Máquina industrial en un taller limpio, con un sensor pequeño atornillado al motor.  python maquina.py --modo gris|luz|placa [--escala .3] [--m 12]
Grupos: clave, cielo, sensor (blanco, para teñir), calma (baliza en calma, blanco; no puede llamarse 'normal', que es una guía de la placa), alerta (baliza ámbar). Máscaras: vibra (motor, soporte y sensor), sensor."""
from base import *
mt.RECETAS.update(laton=mt._liso((.62, .44, .22), .3, 1., .06, 14))
R = random.Random(3)
# ---------- taller ----------
p = O.Pieza(); p.caja((0, 2, -.05), (18, 16, .1), 'epoxi', 0); p.caja((0, 7.1, 2.6), (18, .2, 5.4), 'muro_liso', 0); p.caja((-7.1, 2, 2.6), (.2, 16, 5.4), 'muro_liso', 0); p.caja((8.1, 2, 2.6), (.2, 16, 5.4), 'muro_liso', 0); p.caja((0, 6.98, .55), (18, .02, 1.1), 'marino', 0); p.caja((0, 6.96, .06), (18, .03, .12), 'grafito', 0)
for x in (-6, -2, 2, 6): p.caja((x, 6.9, 2.6), (.22, .2, 5.2), 'chapa', .01)
p.caja((0, 4.2, 3.3), (18, .20, .30), 'marino', .01); p.caja((0, 4.2, 3.13), (18, .30, .03), 'marino', .004); p.caja((3.6, 4.2, 3.02), (.5, .34, .24), 'chapa', .02)
for y in (-.95, 2.55): p.caja((.2, y, .0005), (7.6, .07, .003), 'teal_mate', 0)                      # líneas de paso en el piso
pon(p.malla('taller'))
vent = O.Pieza(); vent.rejilla(lambda u, v: (-6.95, -3 + 9 * u, 2.0 + 2.3 * v), 1, 1, 'blanco', True); pon(con(vent.malla('ventana'), aditiva('dia', (.86, .93, 1), 2.2)), grupo='cielo'); p = O.Pieza()
for i in range(7): p.caja((-6.93, -3 + i * 1.5, 3.15), (.08, .06, 2.4), 'grafito', .004)
for z in (2.0, 3.15, 4.3): p.caja((-6.93, 1.5, z), (.08, 9.06, .06), 'grafito', .004)
pon(p.malla('marco'))
def gabinete(w, h, n):
    p = O.Pieza(); p.caja((0, 0, h / 2 + .04), (w, .6, h - .08), 'marino', .01); p.caja((0, 0, .03), (w - .06, .54, .06), 'grafito', 0); p.caja((0, 0, h + .012), (w + .03, .63, .03), 'roble', .006)
    for k in range(n): H = (h - .1) / n; p.caja((0, -.305, .07 + (k + .5) * H), (w - .05, .02, H - .015), 'marino', .004); p.caja((0, -.322, .07 + (k + .82) * H), (w * .55, .014, .016), 'acero', .004)
    return p.malla('gabinete')
G = [gabinete(.8, .95, 5), gabinete(1.1, .95, 4)]
for i, x in enumerate((-4.9, -3.95, -2.95, 3.6, 4.6, 5.65)): pon(G[i % 2], (x, 6.45, 0))
p = O.Pieza()                                                                                           # tablero de herramientas
p.caja((4.6, 6.86, 1.75), (3.1, .03, 1.1), 'chapa', .006)
for i in range(13): x = 3.25 + i * .225; h = .22 + .05 * (i % 4); p.caja((x, 6.82, 2.12 - h / 2), (.030, .02, h), 'acero', .006); p.caja((x, 6.81, 2.12 - h - .06), (.042, .032, .14), ['marino', 'teal_mate', 'grafito'][i % 3], .010)
pon(p.malla('herramientas'))

# ---------- cuerpo de la máquina: línea baja de chapa blanca con puertas de vidrio, tablero y baliza ----------
W, H, Dp = 2.7, 1.17, 1.2; CAB = V((.32, 1.56, 0)); FY = CAB.y - Dp / 2; p = O.Pieza(); U = lambda x, y, z: CAB + V((x, y, z))
p.caja(U(0, 0, .08), (W - .12, Dp - .12, .16), 'grafito', .006); p.caja(U(0, 0, .40), (W, Dp, .54), 'chapa', .020, None, 4); p.caja(U(0, 0, H - .065), (W, Dp, .13), 'chapa', .024, None, 4); p.caja(U(-W / 2 + .07, 0, .88), (.14, Dp - .010, .46), 'chapa', .012); p.caja(U(.88, 0, .88), (.94, Dp - .010, .46), 'chapa', .010); p.caja(U(0, Dp / 2 - .03, .88), (W, .06, .46), 'chapa', 0)
p.caja(U(0, -Dp / 2 - .002, .615), (W - .03, .008, .045), 'marino', .002); p.caja(U(-.35, 0, .682), (1.75, Dp - .1, .02), 'acero', 0); x0, x1 = -W / 2 + .14, .41
for k in range(4): p.caja(U(x0 + (x1 - x0) * k / 3, -Dp / 2 + .008, .88), (.045, .032, .42), 'marino', .006)
for z in (.695, 1.040): p.caja(U((x0 + x1) / 2, -Dp / 2 + .008, z), (x1 - x0, .04, .045), 'marino', .006)
for k in range(3): x = x0 + (x1 - x0) * (k + .84) / 3; p.tubo([U(x, -Dp / 2 - .01, .77), U(x, -Dp / 2 - .042, .785), U(x, -Dp / 2 - .042, .975), U(x, -Dp / 2 - .01, .99)], .009, 'acero', 12)
for k in range(7): p.tubo([U(x0 + .12 + k * .24, -.32, .80), U(x0 + .12 + k * .24, .32, .80)], .035, 'acero', 24)                              # rodillos y paquetes dentro
p.caja(U((x0 + x1) / 2, 0, .842), (x1 - x0 - .06, .52, .012), 'goma', .004)
for k in range(5): p.caja(U(x0 + .22 + k * .34, .02, .925), (.21, .26, .15), 'porcelana' if k % 2 else 'carton', .012)
for i in range(8): p.caja(U(.88, -Dp / 2 - .001, .22 + i * .038), (.50, .012, .016), 'grafito', .003)
for x in (-W / 2 + .05, W / 2 - .05, .41 + .05):
    for z in (.20, .56, H - .095, H - .035): cilindro(p, 0, .004, .0085, 'acero', U(x, -Dp / 2, z), .001, M.Rotation(math.pi / 2, 4, 'X'))
q = U(.0, 0, 0); q = V((.33, FY, 0)); p.caja(q + V((0, -.045, .93)), (.40, .09, .30), 'marino', .020, None, 4); p.caja(q + V((0, -.091, .955)), (.31, .004, .175), 'visor', .001)
for k in range(5): cilindro(p, 0, .014, .013, ['teal_mate', 'chapa', 'chapa', 'chapa', 'grafito'][k], q + V((-.12 + .06 * k, -.09, .825)), .003, M.Rotation(math.pi / 2, 4, 'X'))
mq = p.malla('maquina'); pon(mq); pon(mq, (-3.6, 4.1, 0), 0.); v = O.Pieza(); v.lamina((CAB.x + x0, FY + .005), (CAB.x + x1, FY + .005), .70, 1.06, 'vidrio'); pon(v.malla('puerta')); luz(tuple(U(-.47, 0, 1.02)), tuple(U(-.47, 0, .7)), 1.6, 20, (1, .97, .92), 'cielo', .12)
def aro(r, h, z, c, n=40): p = O.Pieza(); tor(p, [(r - .001, z), (r, z + .001), (r, z + h - .001), (r - .001, z + h)], 'blanco', M.Translation(c), n); return p.malla('aro')
BZ = V((-.36, FY + .13, H)); p = O.Pieza(); I4 = M.Identity(4); cilindro(p, 0, .016, .045, 'grafito', BZ, .004, I4); cilindro(p, .01, .075, .012, 'acero', BZ, .002, I4); cilindro(p, .070, .086, .040, 'grafito', BZ, .004, I4); cilindro(p, .086, .148, .036, 'visor', BZ, .003, I4); cilindro(p, .148, .154, .038, 'acero', BZ, .001, I4); cilindro(p, .154, .216, .036, 'visor', BZ, .003, I4); cilindro(p, .216, .236, .040, 'grafito', BZ, .006, I4); pon(p.malla('baliza'))
for g, z, c_, e, w in (('calma', .090, (1, 1, 1), 3.2, .5), ('alerta', .158, (1, .45, .08), 6.5, 3.2)):
    pon(con(aro(.0372, .054, z, BZ), aditiva('luz_' + g, c_, e)), grupo=g)
    for k in range(3): t = -math.pi / 2 + (k - 1) * 1.1; l = bpy.data.lights.new('baliza', 'POINT'); l.energy = w; l.color = c_; l.shadow_soft_size = .02; o = bpy.data.objects.new('baliza', l); o.location = BZ + V((.075 * math.cos(t), .075 * math.sin(t), z + .03)); col.objects.link(o); grupo_luz(o, g); o.visible_camera = o.visible_glossy = False
DATOS['baliza_calma'], DATOS['baliza_alerta'] = tuple(BZ + V((0, -.037, .117))), tuple(BZ + V((0, -.037, .185)))

# ---------- grupo motriz: motor aletado, cople protegido, bomba y tubería sobre bancada ----------
vib = bpy.data.collections.new('vibra'); col.children.link(vib); ZM = .74; Y0 = .10; X = V((.10, Y0, ZM)); RX = M.Rotation(math.pi / 2, 4, 'Y')
p = O.Pieza()
for y in (-.24, .24): p.caja((.26, Y0 + y, .40), (1.26, .10, .12), 'marino', .008); 
for x in (-.32, .84): p.caja((x, Y0, .40), (.10, .46, .11), 'marino', .006)
for x in (-.27, .80):
    for y in (-.24, .24): p.caja((x, Y0 + y, .18), (.09, .09, .34), 'marino', .006); p.caja((x, Y0 + y, .012), (.17, .17, .022), 'acero', .004); cilindro(p, .02, .045, .014, 'acero', (x + .055, Y0 + y - .055, 0), .003, M.Identity(4))
p.caja((.36, Y0, .475), (.62, .50, .03), 'acero', .004); pon(p.malla('bancada'))
mo = O.Pieza(); cx = .12; L = .46; r0 = .185
tor(mo, [(r0 - .03, 0), (r0, .004), (r0, L - .004), (r0 - .03, L)], 'hierro', M.Translation((cx, Y0, ZM)) @ RX, 72)
for k in range(44):
    a = k / 44 * math.tau
    if abs(math.sin(a / 2 + math.pi / 4)) > 2: continue
    c_, s_ = math.cos(a), math.sin(a)
    if s_ < -.80 or (abs(a - math.pi / 2) < .32): continue
    mo.caja((cx + L / 2, Y0 + c_ * (r0 + .017), ZM + s_ * (r0 + .017)), (L - .03, .042, .0065), 'hierro', .002, (a, 0, 0), 1)
campana = lambda x, s: M.Translation((x, Y0, ZM)) @ (RX if s > 0 else M.Rotation(-math.pi / 2, 4, 'Y'))
tor(mo, [(.205, -.012), (.212, -.006), (.212, .022), (.205, .030), (.17, .040), (.125, .070), (.092, .078), (.088, .100), (.082, .106), (.0, .106)], 'hierro', campana(cx, -1), 64)                 # tapa del lado del eje, con caja de rodamiento
for k in range(8): a = k / 8 * math.tau + .39; cilindro(mo, .026, .040, .011, 'acero', (cx, Y0 + .186 * math.cos(a), ZM + .186 * math.sin(a)), .002, M.Rotation(-math.pi / 2, 4, 'Y'))
tor(mo, [(.200, -.004), (.214, .0), (.214, .150), (.208, .166), (.192, .176), (.175, .178)], 'marino', campana(cx + L, 1), 64); tor(mo, [(0, .150), (.19, .150)], 'visor', campana(cx + L, 1), 40)      # cubierta del ventilador
for r_ in (.045, .075, .105, .135, .165): tor(mo, [(r_ - .003, .172), (r_, .176), (r_ + .003, .172)], 'grafito', campana(cx + L, 1), 48)
for k in range(6): a = k / 6 * math.pi; mo.tubo([(cx + L + .172, Y0 + .185 * math.cos(a), ZM + .185 * math.sin(a)), (cx + L + .172, Y0 - .185 * math.cos(a), ZM - .185 * math.sin(a))], .003, 'grafito', 8)
for x in (cx + .07, cx + L - .07):
    for s_ in (-1, 1): mo.caja((x, Y0 + s_ * .155, ZM - .215), (.10, .11, .05), 'hierro', .008); cilindro(mo, -.24 + .05, -.24 + .068, .014, 'acero', (x, Y0 + s_ * .185, ZM), .003, M.Identity(4))
mo.caja((cx + .29, Y0, ZM + .245), (.19, .17, .10), 'marino', .012, None, 3); mo.caja((cx + .29, Y0, ZM + .300), (.20, .18, .016), 'marino', .005)
for sx in (-1, 1):
    for sy in (-1, 1): cilindro(mo, .306, .314, .008, 'acero', (cx + .29 + sx * .082, Y0 + sy * .072, ZM), .002, M.Identity(4))
cilindro(mo, .0, .04, .024, 'acero', (cx + .29, Y0 + .085, ZM + .245), .004, M.Rotation(-math.pi / 2, 4, 'X')); mo.caja((cx + .23, Y0 - (r0 + .045), ZM + .02), (.13, .004, .075), 'acero', .002)
pon(mo.malla('motor', 34), c=vib)
# soporte del eje (chumacera partida) con el sensor atornillado encima
XP, KS = cx - .205, 1.28; so = O.Pieza(); T = M.Translation((XP, Y0, ZM)) @ RX; tor(so, [(0, -.30), (.030, -.30), (.030, .11), (0, .11)], 'acero', T, 36)                                  # eje
so.caja((XP, Y0, ZM - .262), (.13, .34, .045), 'hierro', .008, None, 3); so.caja((XP, Y0, ZM - .165), (.095, .17, .17), 'hierro', .014, None, 3)
for s_ in (-1, 1): so.caja((XP, Y0 + s_ * .075, ZM - .165), (.03, .16, .15), 'hierro', .010, (s_ * -.35, 0, 0)); cilindro(so, -.242, -.222, .015, 'acero', (XP, Y0 + s_ * .135, ZM), .003, M.Identity(4))
tor(so, [(.030, -.062), (.078, -.062), (.086, -.056), (.090, -.045), (.108, -.044), (.112, -.040), (.112, .040), (.108, .044), (.090, .045), (.086, .056), (.078, .062), (.030, .062)], 'hierro', T, 64)
for s_ in (-1, 1): so.caja((XP, Y0 + s_ * .128, ZM), (.075, .050, .060), 'hierro', .009, None, 3); so.caja((XP, Y0 + s_ * .128, ZM), (.0765, .0515, .003), 'negro', 0); cilindro(so, .028, .046, .013, 'acero', (XP, Y0 + s_ * .132, ZM), .003, M.Identity(4))
for k in range(6): a = k / 6 * math.tau + .5; cilindro(so, .056, .066, .0075, 'acero', (XP, Y0 + .062 * math.cos(a), ZM + .062 * math.sin(a)), .002, RX)
so.tubo([(XP - .028, Y0 - .068, ZM + .082), (XP - .028, Y0 - .092, ZM + .110)], .0055, 'laton', 12); so.caja((XP + .004, Y0, ZM + .112), (.078, .086, .022), 'hierro', .005, None, 3); pon(so.malla('soporte', 34), c=vib)
SE = V((XP + .004, Y0, ZM + .123)); Ts = M.Translation(SE) @ M.Diagonal((KS, KS, KS, 1)); se = O.Pieza(); tor(se, [(0, 0), (.027, 0), (.029, .002), (.029, .013), (.026, .015), (0, .015)], 'acero', Ts, 6)
tor(se, [(.020, .014), (.0290, .015), (.031, .018), (.031, .036), (.0300, .037), (.0300, .045), (.031, .046), (.031, .060), (.0285, .066), (.021, .0695), (.0195, .0690), (0, .0690)], 'porcelana', Ts, 64); ox = pon(se.malla('sensor', 30), c=vib)
SC = SE + V((0, 0, .041 * KS)); pon(con(aro(.0311 * KS, .0074 * KS, .0373 * KS, SE, 64), aditiva('luz_sensor', (1, 1, 1), 2.6)), grupo='sensor', c=vib); DATOS['sensor'] = tuple(SC + V((0, -.031 * KS, 0))); DATOS['sensor_centro'] = tuple(SC); DATOS['sensor_radio'] = .031 * KS
halo = bpy.data.collections.new('halo'); [halo.objects.link(o) for o in col.all_objects if o.type == 'MESH' and o.data.name.split('.')[0] in ('motor', 'soporte', 'maquina', 'bancada')]          # el derrame tiñe lo de alrededor, no el propio sensor
for k in range(4): a = -math.pi / 2 + (k - 1.5) * 1.0; l = bpy.data.lights.new('led', 'POINT'); l.energy = .30; l.shadow_soft_size = .012; o = bpy.data.objects.new('led', l); o.location = SC + V((.056 * math.cos(a), .056 * math.sin(a), 0)); col.objects.link(o); grupo_luz(o, 'sensor'); o.visible_camera = o.visible_glossy = False; o.light_linking.receiver_collection = halo
# banda y su guarda: del eje a la máquina, hacia atrás
p = O.Pieza(); XG = XP - .150; A_, B_ = V((XG, Y0, ZM)), V((XG, FY + .02, .93)); dr = (B_ - A_); Lg = dr.length; ang = math.atan2(dr.z, dr.y); Rg = M.Translation(A_) @ M.Rotation(ang, 4, 'X')
def oblonga(r0_, r1_, x0_, x1_, m_, ch=.008):
    n = 28; pf = lambda r_a, r_b: [(r_a * math.cos(t), r_a * math.sin(t)) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, n)] + [(Lg + r_b * math.cos(t), r_b * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, n)]
    v = []; K = [(x0_, ch), (x0_ + ch * .3, ch * .3), (x0_ + ch, 0), (x1_ - ch, 0), (x1_ - ch * .3, ch * .3), (x1_, ch)]
    for x_, e in K: v += [tuple(Rg @ V((x_, y_, z_))) for y_, z_ in pf(r0_ - e, r1_ - e)]
    N2 = 2 * n; p.suma(v, [(i * N2 + k, i * N2 + (k + 1) % N2, (i + 1) * N2 + (k + 1) % N2, (i + 1) * N2 + k) for i in range(len(K) - 1) for k in range(N2)] + [tuple(range(N2))[::-1], tuple(range((len(K) - 1) * N2, len(K) * N2))], m_)
oblonga(.158, .120, -.045, .045, 'marino', .012); oblonga(.166, .128, -.010, .004, 'grafito', .003); oblonga(.105, .070, .0445, .0475, 'grafito', .001)
for k in range(8): t = k / 8; y_ = -.02 + (Lg - .04) * t; [cilindro(p, .044, .051, .0065, 'acero', Rg @ V((0, y_, s_ * (.142 - .036 * t))), .0015, M.Rotation(math.pi / 2, 4, 'Y')) for s_ in (-1, 1)]
p.caja((XG, Y0, ZM - .25), (.08, .10, .22), 'marino', .006); halo.objects.link(pon(p.malla('guarda', 32)))
p = O.Pieza(); hx = cx + .29; p.tubo(curva([(hx, Y0 + .12, ZM + .245), (hx, Y0 + .22, ZM + .25), (hx - .02, Y0 + .36, ZM + .14), (hx - .06, Y0 + .52, ZM - .05), (hx - .12, Y0 + .80, ZM - .22), (hx - .25, Y0 + 1.0, ZM - .28)], 40).tolist(), .017, 'grafito', 14); pon(p.malla('cable'))
# ---------- luces ----------
# la clave entra por la izquierda y desde atrás, en dos paños angostos: dibuja las aletas y recorta el lomo del motor; el cielo solo levanta las sombras
luz((-3.1, -1.5, 2.5), (.1, .1, .70), 1.0, 300, (1, .95, .88), 'clave', 1.7); luz((1.9, 1.95, 2.7), (.25, .1, .85), .55, 210, (1, .97, .92), 'clave', 1.5); luz((-1.9, 3.4, 2.4), (-.1, .3, .9), .5, 90, (1, .97, .92), 'clave', 1.4)
luz((0, 1.5, 5.0), (0, 1.4, 0), 9, 130, (.95, .97, 1), 'cielo', 5); luz((2.4, -3.2, 2.2), (.2, .3, .8), 2.4, 14, (1, .98, .96), 'cielo', 1.6); cielo((.90, .94, 1), .16, 'cielo')
# el ámbar de la baliza alcanza el soporte del eje y el piso de al lado
for q_, e, r_ in ((BZ + V((-.10, -.34, .16)), 26, .05), (V((-1.30, -.10, 1.15)), 38, .09)):
    l = bpy.data.lights.new('ambar', 'POINT'); l.energy = e; l.color = (1, .42, .07); l.shadow_soft_size = r_; o = bpy.data.objects.new('ambar', l); o.location = q_; col.objects.link(o); grupo_luz(o, 'alerta'); o.visible_camera = o.visible_glossy = False
g = math.radians(float(arg('az', 26))); dist = 1.78; cam = encuadra((SC.x + dist * math.sin(g), SC.y - dist * math.cos(g), .90), SC, .64, .46, 40, None, 4.0)
salir('maquina', cam, mascaras={'vibra': [vib], 'sensor': [ox]}, transparentes=[bpy.data.objects['puerta']])
