"""Bodega: a la izquierda, una tarima de cajas iguales que lleva meses quieta (polvo y plástico opaco); a la derecha, una percha con otro producto y un hueco de cuatro cajas.
  python bodega.py --modo gris|luz|placa [--escala .3] [--m 12]
Grupos: clave, ambiente, quieto (luz sobre la tarima), hueco (luz dentro del vacío). Máscaras: tarima, hueco. Datos: 8 esquinas de la tarima con cajas y 8 del hueco."""
from base import *
R = random.Random(5); NM = np.random.default_rng(5)
def _polvo(base):
    """Cartón apagado con polvo gris: más en lo que mira hacia arriba y en manchas."""
    def f(n):
        a = n.ruido(5, 6, .6); g = n('NewGeometry'); k = g.outputs['Random Per Island']; c = n.mezcla(a.outputs[0], tuple(x * .86 for x in base), tuple(x * 1.1 for x in base)); c = n.mezcla(n.rampa(k, 0, 1, 0, .35), c, tuple(x * .72 for x in base)); s = n('SeparateXYZ', Vector=g.outputs['Normal'])
        m_ = n.ruido(3.2, 7, .65, g.outputs['Position']); q = n('Math', {'operation': 'ADD'}, i0=n.rampa(s.outputs[2], .4, .95, 0, .90), i1=n.rampa(m_.outputs[0], .38, .72, .06, .50)); n.poner(Base_Color=n.mezcla(q, c, lin('#b0aca4')), Roughness=.95); n.relieve(n.ruido(110, 2), .12, .001)
    return f
def _plastico(n):
    """Película estirable vieja: arrugas finas en todas direcciones, brillo quebrado y polvo pegado."""
    pos = n('NewGeometry').outputs['Position']; a = n.ruido(9, 7, .66, pos, 1.8); b_ = n.ruido(34, 5, .6, pos, .9); d_ = n.ruido(2.1, 6, .6, pos)
    n.poner(Base_Color=(.60, .59, .56), Roughness=n.rampa(d_.outputs[0], .35, .68, .09, .40), Specular_IOR_Level=.75); h = n('Math', {'operation': 'ADD'}, i0=a.outputs[0], i1=n('Math', {'operation': 'MULTIPLY'}, i0=b_.outputs[0], i1=.35)); n.relieve(h, .9, .009)
    t = n('BsdfTransparent', Color=(.93, .92, .90)); f = n('MixShader', Fac=n.rampa(d_.outputs[0], .30, .72, .16, .50)); n.t.links.new(t.outputs[0], f.inputs[1]); n.t.links.new(n.p.outputs[0], f.inputs[2]); n.t.links.new(f.outputs[0], n.sal.inputs[0])
def _usado(c, bajo, r=.42, metal=.0):
    """Pintura con saltaduras y roces."""
    def f(n):
        pos = n('NewGeometry').outputs['Position']; a = n.ruido(7, 9, .72, pos, .3); b_ = n.ruido(46, 4, .6, pos); g = n.ruido(1.3, 4, .5, pos); k = n('Math', {'operation': 'ADD'}, i0=a.outputs[0], i1=n('Math', {'operation': 'MULTIPLY'}, i0=b_.outputs[0], i1=.16)); s_ = n.rampa(k, .725, .745)
        n.poner(Base_Color=n.mezcla(s_, n.mezcla(n.rampa(g.outputs[0], .3, .7), tuple(x * .80 for x in c), c), bajo), Roughness=n.rampa(a.outputs[0], .3, .7, r - .10, r + .22), Metallic=metal); n.relieve(s_, -.25, .0006)
    return f
def _suelo(n):
    """Cemento de bodega con manchas, huellas de ruedas a lo largo del pasillo y juntas."""
    pos = n('NewGeometry').outputs['Position']; g = n.ruido(.5, 6, .6, pos, .5); m_ = n.ruido(3.1, 8, .68, pos, .3); r_ = n.ruido(1.6, 8, .7, n('Mapping', Vector=pos, Scale=(5.5, .22, 1.)).outputs[0], .4); s_ = n('SeparateXYZ', Vector=pos)
    c = n.mezcla(n.rampa(g.outputs[0], .3, .7), lin('#7f7d78'), lin('#a3a09a')); c = n.mezcla(n.rampa(m_.outputs[0], .52, .74, 0, .50), c, lin('#62605c')); c = n.mezcla(n.rampa(r_.outputs[0], .56, .72, 0, .42), c, lin('#4d4b48')); L_ = [n('Math', {'operation': 'PINGPONG'}, i0=n('Math', {'operation': 'ADD'}, i0=s_.outputs[e], i1=50.4), i1=2.0) for e in (0, 1)]; j = n.rampa(n('Math', {'operation': 'MINIMUM'}, i0=L_[0], i1=L_[1]), .004, .009, 1, 0)
    c = n.mezcla(j, c, lin('#3f3d3a')); n.poner(Base_Color=c, Roughness=n('Math', {'operation': 'MAXIMUM'}, i0=n.rampa(m_.outputs[0], .3, .72, .22, .52), i1=n.rampa(r_.outputs[0], .5, .75, 0, .5))); n.relieve(n('Math', {'operation': 'SUBTRACT'}, i0=n('Math', {'operation': 'MULTIPLY'}, i0=m_.outputs[0], i1=.3), i1=j), .22, .002)
mt.RECETAS.update(suelo=_suelo, linea=_usado(lin('#b3b0a4'), lin('#85827c'), .6), parante=_usado(MARINO, (.30, .29, .27)), larguero=_usado(lin('#b7b9ba'), lin('#6f6a62'), .40, .15), chapa_v=_usado(lin('#c9c7c1'), lin('#8b877f'), .5))
mt.RECETAS.update(caja_vieja=_polvo(lin('#a88a64')), pino=mt._madera(lin('#a98a63'), lin('#c2a47a'), .7), pino_viejo=mt._madera(lin('#86745c'), lin('#9c8a70'), .85), plastico=_plastico, cinta=mt._liso(lin('#cdb083'), .3, var=.05), cinta_vieja=mt._liso(lin('#a89a80'), .6, var=.1), cemento=mt._liso(lin('#b3b0aa'), .30, var=.08, escala=.8), caja_nueva=mt._liso(lin('#efece6'), .42, var=.02, escala=6), faja=mt._liso(lin('#50978d'), .45, var=.04))
# ---------- nave ----------
p = O.Pieza(); p.caja((0, 7, -.05), (16, 24, .1), 'suelo', 0); p.caja((0, 18.2, 3), (16, .2, 6.4), 'muro_liso', 0); p.caja((0, 7, 6.1), (16, 24, .1), 'muro_liso', 0) if False else None; p.caja((6.6, 7, 3), (.2, 24, 6.4), 'muro_liso', 0); p.caja((.1, 18.05, 2.25), (3.0, .1, 1.7), 'chapa_v', .01); p.caja((.1, 18.0, 1.40), (3.0, .12, .08), 'grafito', .01)
for k in range(5): p.caja((.1, 17.98, 1.62 + k * .33), (2.9, .04, .012), 'gris', 0)
for y in range(0, 18, 4): p.caja((0, y, 5.6), (13.2, .18, .36), 'marino', .01)
for x in (-.86, .98): p.caja((x, 7.5, .0006), (.07, 21, .003), 'linea', 0)
pon(p.malla('nave'))
def percha(largo, n, niv, fondo, m_):
    p = O.Pieza()
    for i in range(n + 1):
        y = largo * i / n
        for x in (0, fondo):
            p.caja((x, y, niv[-1] / 2 + .20), (.075, .085, niv[-1] + .40), m_, .006)
            for k in range(12): p.caja((x + (-.038 if x == 0 else .038), y, .25 + k * .22), (.002, .018, .05), 'negro', 0) if False else None
        for k in range(3): p.tubo([(0, y, .2 + k * .58), (fondo, y, .2 + (k + .75) * .58)], .015, m_, 8)
    for z in niv:
        for x in (0, fondo): p.caja((x, largo / 2, z - .055), (.045, largo, .105), 'larguero', .006)
        p.caja((fondo / 2, largo / 2, z - .006), (fondo - .06, largo, .012), 'chapa_v', .002)
    return p.malla('percha')
def caja(w, d, h, m_, c_, faja=None):
    p = O.Pieza(); p.caja((0, 0, h / 2), (w, d, h), m_, .004, None, 2)
    if faja: p.caja((0, 0, h * .30), (w + .002, d + .002, h * .16), faja, 0)
    p.caja((0, 0, h * .5), (.048, d + .0025, h + .0025), c_, 0) if c_ else None; return p.malla('caja')
# ---------- tarima de cajas quietas, a la izquierda y cerca ----------
def tarima(m_):
    p = O.Pieza(); W, L = 1.0, 1.2
    for i in range(7): p.caja((0, -L / 2 + .06 + i * (L - .12) / 6, .134), (W, .115, .020), m_, .003, None, 1)
    for x in (-W / 2 + .05, 0, W / 2 - .05):
        p.caja((x, 0, .011), (.10, L, .020), m_, .003, None, 1); p.caja((x, 0, .1145), (.10, L, .019), m_, .002, None, 1)
        for y in (-L / 2 + .07, 0, L / 2 - .07): p.caja((x, y, .063), (.098, .14, .084), m_, .004, None, 1)
    return p.malla('tarima')
TA = V((-1.10, 3.30, 0)); GA = .17; tar = bpy.data.collections.new('tarima'); col.children.link(tar); BT = M.Translation(TA) @ M.Rotation(GA, 4, 'Z'); en = lambda d, p_, g=0., **k: (lambda o: (setattr(o, 'matrix_world', BT @ M.Translation(p_) @ M.Rotation(g, 4, 'Z')), o)[1])(pon(d, **k))
en(tarima('pino_viejo'), (0, 0, 0), c=tar); 
def hundida(sem):
    r_ = random.Random(sem); w, d, h = .325, .395, .27; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=9, use_grid_fill=True); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts); q_ = [r_.uniform(0, .020) for _ in range(4)]; pz = r_.uniform(.006, .016); ab = r_.uniform(.002, .008)
    for v in bm.verts:
        x, y, z = v.co; u_, t_, k_ = x / w + .5, y / d + .5, z / h + .5; v.co.z = z + h / 2 - k_ * ((q_[0] * (1 - u_) + q_[1] * u_) * (1 - t_) + (q_[2] * (1 - u_) + q_[3] * u_) * t_) - (k_ > .999) * pz * math.sin(math.pi * u_) * math.sin(math.pi * t_); e_ = ab * math.sin(math.pi * k_); v.co.x += math.copysign(e_ * math.sin(math.pi * t_), x) if abs(abs(x) - w / 2) < 1e-4 else 0; v.co.y += math.copysign(e_ * math.sin(math.pi * u_), y) if abs(abs(y) - d / 2) < 1e-4 else 0
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.2], offset=.004, segments=2, affect='EDGES'); p = O.Pieza(); bm.verts.index_update(); p.suma([v.co[:] for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces], 'caja_vieja'); bm.free(); return p.malla('vieja', 50)
viejas = [hundida(k) for k in range(6)]; NV = 4; z0 = .146
for k in range(NV):
    for i in range(3):
        for j in range(3): en(viejas[R.randrange(6)], (-.332 + i * .332 + R.gauss(0, .004), -.40 + j * .40 + R.gauss(0, .004), z0 + k * .2715), R.gauss(0, .010) + (math.pi if (i + j + k) % 2 else 0), c=tar)
hz = z0 + NV * .2715; n = 168; lados = []                                       # el plástico: faldón apenas ondulado alrededor de las cajas
for k in range(73):
    z = z0 + .02 + (hz + .012 - z0 - .02) * k / 72
    for q in range(n):
        a = q / n * math.tau; c_, s_ = math.cos(a), math.sin(a); e = 16.; r_ = (abs(c_ / .526) ** e + abs(s_ / .632) ** e) ** (-1 / e); r_ += .0055 * (1 - abs(math.sin(a * 6 + z * 13 + 1.3 * math.sin(a * 9)))) ** 3 + .0045 * (1 - abs(math.sin(a * 9 - z * 17 + math.sin(z * 11)))) ** 3 + .002 * math.sin(z * 40 + a * 5) + NM.normal(0, .0004); lados.append((r_ * c_, r_ * s_, z))
q0 = int(n * (math.atan2(-.632, .526) % math.tau) / math.tau)                    # esquina de delante a la derecha: ahí el plástico está rasgado y cuelga
def roto(k, q): d = ((q - q0 + n / 2) % n) - n / 2; return k > 72 - 34 * math.exp(-(d / 15.) ** 2) * (1 + .22 * math.sin(q * 1.2) + .16 * math.sin(q * 3.1 + 1)) and abs(d) < 27
p = O.Pieza(); p.suma(lados, [(k * n + q, k * n + (q + 1) % n, (k + 1) * n + (q + 1) % n, (k + 1) * n + q) for k in range(72) for q in range(n) if not roto(k, q)], 'plastico')
for (cx_, cy_, zz, an_, lg, gr) in ((.38, -.638, 1.02, .24, .46, .35), (.532, -.44, .98, .17, .38, -1.2), (.20, -.640, 1.13, .13, .24, .2)):            # tiras caídas
    c_, s_ = math.cos(gr), math.sin(gr); p.rejilla(lambda u, v: (cx_ + (c_ if gr > -1 else 0) * (u - .5) * an_ * (1 - .55 * v) + (.035 * math.sin(v * 2.6) if gr < -1 else 0), cy_ + ((u - .5) * an_ * (1 - .55 * v) if gr < -1 else -.045 * math.sin(v * 2.6) - .014 * math.sin(u * 9 + v * 4)), zz - lg * v - .03 * math.sin(u * 7)), 10, 16, 'plastico'); pl = en(p.malla('plastico', 60), (0, 0, 0), c=tar)
DATOS['tarima'] = [tuple(BT @ V((x, y, z))) for z in (0, hz) for x, y in ((-.51, -.61), (.51, -.61), (.51, .61), (-.51, .61))]
# ---------- percha con el producto que se vende, a la derecha y casi de frente: dos tramos, y en el de la izquierda faltan cuatro cajas seguidas ----------
NIV = (.10, .74, 1.38); LP, FP = 3.0, .80; BR = M.Translation((3.27, 2.66, 0)) @ M.Rotation(math.radians(90 - 9), 4, 'Z'); er = lambda d, p_, g=0., **k: (lambda o: (setattr(o, 'matrix_world', BR @ M.Translation(p_) @ M.Rotation(g, 4, 'Z')), o)[1])(pon(d, **k))
er(percha(LP, 2, NIV, FP, 'parante'), (0, 0, 0)); cw, ch_ = .268, .205; nueva = caja(.36, cw, ch_, 'caja_nueva', None, 'marino'); otra = [caja(.38, .33, .27, 'carton', 'cinta'), caja(.36, .272, .235, 'caja_nueva', None, 'gris'), caja(.38, .44, .22, 'carton', 'cinta')]; alto_ = lambda q: max(v.co.z for v in q.vertices); ancho_ = lambda q: max(v.co.y for v in q.vertices) * 2 + .006
for lv, z in enumerate(NIV):
    for tr in (0, 1):
        q = nueva if lv == 1 else otra[(lv + tr * 2) % 3]; w = ancho_(q); a0 = tr * 1.5 + .055; N_ = int(1.392 / w); mg = (1.39 - N_ * w) / 2
        for k in range(N_):
            y = a0 + mg + (k + .5) * w
            for h_ in range(2 if lv < 2 else 1):
                if lv == 1 and tr == 1 and k < 4: continue
                er(q, (.22 + R.gauss(0, .003), y, z + h_ * (alto_(q) + .001)), R.gauss(0, .006)); er(q, (.60, y, z + h_ * (alto_(q) + .001)), R.gauss(0, .006))
hy0 = 1.5 + .055 + (1.39 - 5 * (cw + .006)) / 2; HY = (hy0, hy0 + 4 * (cw + .006)); HZ = NIV[1]; x0, x1 = .04, .74; zt = NIV[2] - .11
DATOS['hueco'] = [tuple(BR @ V((x, y, z))) for z in (HZ, HZ + 2 * ch_) for x, y in ((x0, HY[1]), (x0, HY[0]), (x1, HY[0]), (x1, HY[1]))]                 # frente izq., frente der., fondo der., fondo izq.; abajo y arriba
p = O.Pieza(); p.caja(((x0 + x1) / 2, (HY[0] + HY[1]) / 2, HZ + .001), (x1 - x0, HY[1] - HY[0], .002), 'chapa', 0); p.caja((x1 + .03, (HY[0] + HY[1]) / 2, HZ + .27), (.004, HY[1] - HY[0] + .04, .53), 'chapa', 0); hue = er(p.malla('hueco'), (0, 0, 0))
p = O.Pieza(); p.caja((.785, LP / 2, .86), (.006, LP, 1.62), 'chapa', 0); er(p.malla('respaldo'), (.02, 0, 0))
# fondo del pasillo: más percha a la izquierda, tarimas y un carrito, todo fuera de foco
pon(percha(9., 5, NIV, FP, 'parante'), (-2.55, 5.4, 0)); pon(percha(7.5, 5, NIV, FP, 'parante'), (1.25, 7.6, 0))
for lv, z in enumerate(NIV):
    for y, fin, x in ((5.5, 14, -1.97), (7.7, 14.8, 1.47)):
        while y < fin: q = otra[(lv + int(y)) % 3]; w = ancho_(q) + .006; h = alto_(q); [pon(q, (x, y + w / 2, z + k * h), R.gauss(0, .01)) for k in range(2)]; y += w + (.3 if R.random() < .12 else 0)
p = O.Pieza(); p.caja((0, 0, .18), (.62, .95, .05), 'marino', .015); p.tubo([(-.28, .46, .2), (-.28, .52, .95), (.28, .52, .95), (.28, .46, .2)], .016, 'acero', 12); [cilindro(p, x - .02, x + .02, .07, 'goma', (0, y, .07), .006) for x in (-.24, .24) for y in (-.36, .36)]; p.caja((0, -.1, .34), (.44, .40, .27), 'carton', .004); pon(p.malla('carrito'), (.12, 7.4, 0), .3)
# ---------- luces: sol en diagonal por un lucernario alto a la izquierda, portón entreabierto al fondo, techo casi apagado ----------
p = O.Pieza(); p.caja((-6.6, 7, 3), (.2, 24, 6.4), 'muro_liso', 0); p.caja((0, 7, 6.1), (16, 24, .1), 'muro_liso', 0); o = pon(p.malla('pared')); o.visible_shadow = False
HS = V((.76, .37, -.46)).normalized(); FO = V((-1.1, 3.0, .0)) - HS * 9; u1 = HS.cross(V((0, 0, 1))).normalized(); u2 = u1.cross(HS).normalized(); p = O.Pieza()              # el lucernario: máscara de sol que solo da sombra
def pano(x0, x1, y0, y1): p.suma([tuple(FO + u1 * x + u2 * y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 2, 3)], 'negro')
XS = [(-1.05, .95), (1.25, 2.15), (-9.5, -6.6), (-5.9, -3.9)]; lim = sorted(XS); q = -26.
for x0_, x1_ in lim: pano(q, x0_, -14, 14); q = x1_
pano(q, 26, -14, 14); [pano(x0_, x1_, 2.15, 14) for x0_, x1_ in lim]; [pano((x0_ + x1_) / 2 - .035, (x0_ + x1_) / 2 + .035, -14, 2.2) for x0_, x1_ in lim]; o = pon(p.malla('lucernario')); o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
sol(hacia=tuple(HS), fuerza=6.2, angulo=math.radians(1.6), color=(1, .84, .62), grupo='clave')
f = O.Pieza(); f.rejilla(lambda u, v: (-1.4 + 3 * u, 18.04, 1.42 * v), 1, 1, 'blanco', True); pon(con(f.malla('afuera'), aditiva('afuera', (1, .93, .82), 6)), grupo='clave'); o = luz((.1, 17.8, .8), (.1, 6, .2), 2.8, 260, (1, .93, .82), 'clave', 1.3)
for y, e in ((3.0, 46), (8., 20), (12.5, 10)): luz((.05, y, 5.4), (.05, y, 0), 1.0, e * .75, (.93, .96, 1), 'ambiente', 3.2)
cielo((.88, .93, 1), .085, 'ambiente'); luz((.6, -3.0, 2.6), (.2, 3, .8), 2.6, 36, (.95, .97, 1), 'ambiente', 1.6)
l = bpy.data.lights.new('foco', 'SPOT'); l.energy = 240; l.spot_size = math.radians(44); l.spot_blend = .8; l.shadow_soft_size = .18; o = bpy.data.objects.new('foco', l); o.location = (-1.5, 1.7, 4.0); o.rotation_euler = (V((-1.1, 3.3, .7)) - o.location).to_track_quat('-Z', 'Y').to_euler(); col.objects.link(o); grupo_luz(o, 'quieto'); o.visible_glossy = False
cz = BR @ V((.36, (HY[0] + HY[1]) / 2, zt - .02)); o = luz(tuple(cz), tuple(cz - V((0, 0, 1))), .50, 6, (1, 1, 1), 'hueco', .50); o.visible_glossy = False
cam = camara((.02, -.62, 1.46), (.04, 3.0, 1.07), 30, 3.35, 4.0)
salir('bodega', cam, mascaras={'tarima': [tar], 'hueco': [hue]}, transparentes=[pl])

if modo == 'placa':
    # bruma: por grupo, la luz lejana se mezcla con el promedio de su propio grupo según la profundidad (nada de volumen en Cycles)
    r = f'{SAL}/bodega{suf}.exr'; e = placa.leer_exr(r); z = np.minimum(e['z'], 25); t = np.exp(-.028 * np.maximum(z - 3.6, 0))[..., None].astype(np.float32); t = __import__('cv2').GaussianBlur(t[..., 0], (0, 0), max(.8, 1.3 * z.shape[1] / 2000))[..., None]; al = np.linspace(1.25, .85, z.shape[0])[:, None, None].astype(np.float32); lejos = z > 7
    for g_ in ('clave', 'ambiente', 'quieto', 'hueco'): c_ = np.median(e[g_][lejos], 0) * (1.0 if g_ in ('clave', 'ambiente') else .3); e[g_] = e[g_] * t + (1 - t) * c_ * al * 1.05
    placa.guardar_exr(r, e); print('bruma lista')
