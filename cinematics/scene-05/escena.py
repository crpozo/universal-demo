"""Obra 05, Propone. Sala de reuniones de noche, mesa oscura y una pieza de vidrio que se arma con partículas.
Uso: escena.py prueba | placa <sola|pieza> [muestras] [escala]"""
import sys, os; A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, '..', 'scene-03')]
from piezas import *; import forma
SAL = os.path.join(RAIZ, 'renders', 'scene-05'); os.makedirs(SAL, exist_ok=True)

def ciudad(w=2400, h=1000):
    """Fondo de ciudad desenfocado: torres apenas visibles y luces convertidas en discos por la lente."""
    import cv2
    r = np.random.default_rng(12); y = np.linspace(0, 1, h)[:, None]; a = np.zeros((h, w, 3), np.float32); a[:] = (np.array((.010, .015, .030)) * (1 - y[..., None]) + np.array((.040, .036, .046)) * y[..., None]) * .8; x = 0; T = []
    while x < w: b = int(r.uniform(70, 210)); t = int(h * r.uniform(.22, .80)); T.append((x, b, t)); a[t:, x:x + b] = np.array((.010, .012, .019)) * r.uniform(.7, 1.6); x += int(b * r.uniform(.75, 1.15))
    a = cv2.GaussianBlur(a, (0, 0), 14); L = np.zeros_like(a)
    for x, b, t in T:
        c0 = np.array((1, .72, .42)) if r.random() < .62 else np.array((.80, .88, 1))
        for yy in range(t + 20, h - 10, 27):
            for xx in range(x + 14, x + b - 8, 24):
                if r.random() < .30: q = c0 * r.uniform(.03, .36) ** 1.2 * (1.0 if r.random() < .9 else 2.2); m = L[max(0, yy - 13):yy + 14, max(0, xx - 13):xx + 14]; d = np.zeros((27, 27, 3), np.float32); cv2.circle(d, (13, 13), 8, tuple(float(v) for v in q), -1, cv2.LINE_AA); m += d[:m.shape[0], :m.shape[1]]
    a += cv2.GaussianBlur(L, (0, 0), 1.6) * .75 + cv2.GaussianBlur(L, (0, 0), 22) * .6; o = np.ones((h, w, 4), np.float32); o[..., :3] = a
    im = bpy.data.images.new('ciudad', w, h, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(o[::-1].ravel()); im.pack(); return im

def pieza():
    """Los seis prismas, con aristas biseladas, y debajo un disco azul muy tenue que solo se ve a través del vidrio."""
    o = []; vid = mat('vidrio', (.985, .993, 1), .0, trans=1, ior=1.52, var=0)
    for k in range(6):
        d = malla('pieza', forma.prisma(k), forma.CARAS, vid, False); bm = bmesh.new(); bm.from_mesh(d); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.0019, segments=2, affect='EDGES', profile=.5); bm.to_mesh(d); bm.free(); d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(16)); o.append(pon(d))
    luz = mat('nucleo', (0, 0, 0), 1, emis=1, var=0, brillo=0); T = luz.node_tree; E = T.nodes['Principled BSDF'].inputs; E['Emission Color'].default_value = (.030, .150, 1, 1); g = T.nodes.new('ShaderNodeNewGeometry'); l = T.nodes.new('ShaderNodeVectorMath'); l.operation = 'LENGTH'; m = T.nodes.new('ShaderNodeMapRange'); m.interpolation_type = 'SMOOTHSTEP'; m.inputs[1].default_value, m.inputs[2].default_value, m.inputs[3].default_value, m.inputs[4].default_value = 0, .078, 9, 0
    T.links.new(g.outputs['Position'], l.inputs[0]); T.links.new(l.outputs['Value'], m.inputs[0]); T.links.new(m.outputs[0], E['Emission Strength']); h = pon(torno([(0, .0002), (.080, .0002)], luz, 96, nombre='nucleo')); h.lightgroup = 'nucleo'; o.append(h)
    # la luz nace en el centro: siete elipsoides de volumen que emiten, uno dentro de otro y sin superficie; sumados dan una campana suave sin borde
    qs = (.26, .43, .60, .77, .95, 1.13, 1.32); gs = [math.exp(-(q / .62) ** 2) for q in qs] + [0]
    for k, q in enumerate(qs):
        e = 8.5 * (gs[k] - gs[k + 1])
        m = bpy.data.materials.new(f'luz_{k}'); m.use_nodes = True; T = m.node_tree; T.nodes.remove(T.nodes['Principled BSDF']); v = T.nodes.new('ShaderNodeEmission'); v.inputs[0].default_value = (.030, .150, 1, 1); v.inputs[1].default_value = e; T.links.new(v.outputs[0], next(n for n in T.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Volume'])
        h = pon(torno([(.062 * q * math.sin(t), .165 - .120 * q * math.cos(t)) for t in np.linspace(0, math.pi, 48)], m, 64, nombre='luz', angulo=80)); h.lightgroup = f'centro_{min(2, k // 2)}'; o.append(h)
    # derrame azul sobre la madera: el vidrio no lo bloquea
    p = bpy.data.lights.new('derrame', 'POINT'); p.energy = .55; p.color = (.06, .22, 1); p.shadow_soft_size = .05; q = bpy.data.objects.new('derrame', p); q.location = (0, 0, .055); bpy.context.scene.collection.objects.link(q); q.lightgroup = 'nucleo'; q.visible_glossy = q.visible_transmission = q.visible_camera = False
    c = bpy.data.collections.new('mesa_sola'); c.objects.link(bpy.data.objects['mesa']); q.light_linking.receiver_collection = c; q.light_linking.blocker_collection = c; return o

def silla(x, y, g):
    t = mat('tela', (.028, .030, .036), .85, var=.05, grano=.3, esc_grano=500); m = mat('pata', (.05, .05, .055), .35, .8); e = bpy.data.objects.new('silla', None); bpy.context.scene.collection.objects.link(e); e.location = (x, y, -.74); e.rotation_euler = (0, 0, math.radians(g))
    u, v = np.meshgrid(np.linspace(-1, 1, 30), np.linspace(0, 1, 24), indexing='ij'); an = .235 * (1 - .12 * v ** 3); q = np.stack([u * an, .10 - .085 * u ** 2 + .07 * v, .50 + .40 * v - .03 * u ** 4 * v ** 3], -1).reshape(-1, 3); d = malla('silla', q, [(i * 24 + j, (i + 1) * 24 + j, (i + 1) * 24 + j + 1, i * 24 + j + 1) for i in range(29) for j in range(23)], t); o = pon(d, padre=e); s = o.modifiers.new('g', 'SOLIDIFY'); s.thickness = .032; b = o.modifiers.new('b', 'BEVEL'); b.width = .012; b.segments = 4
    pon(caja(.47, .45, .07, t, .03, 4, 'silla'), (0, -.10, .42), padre=e); pon(torno([(0, 0), (.022, 0), (.022, .42), (0, .42)], m, 24, nombre='silla'), (0, -.1, 0), padre=e)

def escena(con_pieza=True):
    sc = nueva(); mundo(sc, (.34, .46, .85), .035, 'cielo')
    madera = mat('madera', (.030, .024, .021), .27, var=.10, esc=5, grano=.05, esc_grano=900, capa=.35, rug_capa=.16); T = madera.node_tree; b = T.nodes['Principled BSDF']                # nogal oscuro con veta
    co = T.nodes.new('ShaderNodeTexCoord'); mp = T.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.4, 26, 1); z = T.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = 3; z.inputs['Detail'].default_value = 9; z.inputs['Distortion'].default_value = .6; cr = T.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .32; cr.color_ramp.elements[1].position = .72; cr.color_ramp.elements[0].color = (.030, .021, .016, 1); cr.color_ramp.elements[1].color = (.135, .088, .060, 1)
    T.links.new(co.outputs['Object'], mp.inputs[0]); T.links.new(mp.outputs[0], z.inputs[0]); T.links.new(z.outputs[0], cr.inputs[0]); T.links.new(cr.outputs[0], b.inputs['Base Color'])
    pon(caja(3.6, 1.45, .045, madera, .007, 4, 'mesa'), (0, .06, -.045))
    osc = mat('oscuro', (.045, .046, .052), .7, var=.08); perf = mat('perfil', (.03, .03, .034), .35, .7); pon(caja(12, 9, .1, mat('piso', (.05, .048, .05), .35, var=.1), 0, n='piso'), (0, 1, -.84)); pon(caja(12, 9, .1, osc, 0, n='techo'), (0, 1, 2.0))
    for x in np.arange(-4.4, 4.5, 1.1): pon(caja(.05, .09, 2.8, perf, .004, 2, 'marco'), (x + .28, 3.4, -.74))
    pon(caja(10, .10, .06, perf, .004, 2, 'marco'), (0, 3.4, -.74)); pon(caja(10, .11, .05, perf, .004, 2, 'marco'), (0, 3.4, .78))
    ci = mat('ciudad', (0, 0, 0), 1, var=0, brillo=0, img=ciudad()); T = ci.node_tree; e = T.nodes['Principled BSDF']; T.links.remove(e.inputs['Base Color'].links[0]); T.links.new(T.nodes['dibujo'].outputs[0], e.inputs['Emission Color']); e.inputs['Emission Strength'].default_value = 1.6
    o = pon(malla('ciudad', [(-7.2, 6.2, -2.0), (7.2, 6.2, -2.0), (7.2, 6.2, 4.0), (-7.2, 6.2, 4.0)], [(0, 1, 2, 3)], ci, False, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])); o.lightgroup = 'noche'
    for x, y, g in ((-1.18, 1.02, 8), (-.34, 1.06, -5), (.52, 1.02, 4), (1.36, 1.08, -14)): silla(x, y, g)
    # rastro humano: cuaderno y lápiz que alguien dejó
    pap = mat('papel', (.62, .61, .58), .8, var=.05); cub = mat('cubierta', (.030, .034, .045), .6, var=.08, grano=.2, esc_grano=800); c = pon(caja(.150, .212, .011, pap, .0015, 2, 'cuaderno'), (.345, .035, .0022), (0, 0, math.radians(-27))); pon(caja(.156, .218, .0022, cub, .001, 2, 'cuaderno'), (0, 0, -.0022), padre=c); pon(caja(.156, .218, .0022, cub, .001, 2, 'cuaderno'), (0, 0, .011), padre=c)
    pon(torno(redondear([(0, 0), (.0007, .001), (.0036, .014), (.0036, .135), (0, .138)], .0005), mat('aluminio', (.80, .81, .83), .27, 1), 32, nombre='lapiz'), (.268, .105, .0170), (math.pi / 2, 0, math.radians(45)))
    area('luna', (-2.2, 2.6, 1.7), (0, .1, 0), (1.6, 1.2), 26, (.56, .70, 1), 'luna'); o = bpy.data.objects['luna']; o.visible_glossy = False; area('canto', (.95, 1.95, 1.55), (0, 0, .16), (.35, 1.1), 15, (.88, .93, 1), 'canto'); canto = bpy.data.objects['canto']; area('colgante', (.1, -.1, 1.75), (0, .05, 0), (1.5, .30), 7, (1, .86, .70), 'colgante')
    # lámpara cálida encendida sobre un mueble del fondo: alguien estuvo aquí
    lat = mat('laton', (.55, .38, .20), .3, 1, var=.05); pan = mat('pantalla', (1, .66, .36), .9, emis=2.3, var=0); x, y = -.78, 2.35; pon(caja(1.5, .42, .74, osc, .006, 3, 'mueble'), (x, y + .02, -.745)); pon(torno(redondear([(0, 0), (.07, 0), (.07, .012), (.007, .018), (.007, .20), (0, .20)], .003), lat, 64, nombre='lampara'), (x, y, 0))
    o = pon(torno([(.150, .175), (.105, .345)], pan, 96, nombre='pantalla'), (x, y, 0)); o.lightgroup = 'lampara'; l = bpy.data.lights.new('bombilla', 'POINT'); l.energy = 9; l.color = (1, .68, .38); l.shadow_soft_size = .05; o = bpy.data.objects.new('bombilla', l); o.location = (x, y, .24); sc.collection.objects.link(o); o.lightgroup = 'lampara'
    area('calida', (-1.3, .2, .9), (.1, 0, 0), (.5, .5), 3.2, (1, .74, .48), 'lampara').visible_glossy = False
    # lo que la nube de partículas le hace a la mesa: una bola de luz suave que la cámara no ve
    n = mat('nube', (1, .72, .40), 1, emis=1.2, var=0, brillo=0); n.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1); o = pon(torno([(.15 * math.sin(a), -.17 * math.cos(a)) for a in np.linspace(0, math.pi, 30)], n, 48, nombre='nube'), (0, 0, .185)); o.visible_camera = False; o.visible_shadow = False; o.visible_transmission = False; o.visible_glossy = False; o.lightgroup = 'nube'
    p = pieza() if con_pieza else []; # el contraluz recorta la pieza, las sillas y el cuaderno, pero no deja mancha en la mesa
    rec = bpy.data.collections.new('recibe_canto'); [rec.objects.link(o) for o in sc.objects if o.type == 'MESH' and o.name.split('.')[0] in ('pieza', 'silla', 'cuaderno', 'lapiz')]; canto.light_linking.receiver_collection = rec
    for q, t, e, n in (((-1.0, -.9, .95), (.7, .9), 6, 'tarjetas'), ((.1, .15, 1.5), (1.3, .8), 12, 'tarjetas'), ((-1.3, .25, .30), (.7, 1.1), 1.6, 'lados'), ((1.3, .15, .30), (.7, 1.1), 1.6, 'lados')): area('tarjeta', q, (0, 0, .17), t, e, (.90, .95, 1), n).light_linking.receiver_collection = rec      # tarjetas que solo reflejan las facetas
    camara((.0, -1.46, .385), (0, 0, .158), 48, foco=(0, -.06, .17), f=3.2); return sc, p

if __name__ == '__main__':
    a = sys.argv[1:] or ['prueba']; sola = 'sola' in a; sc, p = escena(not sola)
    if a[0] == 'prueba': prueba(sc, f'{SAL}/prueba.png', .4, int(a[1]) if len(a) > 1 else 40, 1)
    if a[0] == 'placa':
        e = float(a[3]) if len(a) > 3 else 1; sc_ = sc; s = '' if e == 1 else '-p'
        if p: R_ = sc.render; R_.use_border, R_.use_crop_to_border, R_.border_min_x, R_.border_max_x, R_.border_min_y, R_.border_max_y = True, False, .24, .76, 0, .97      # solo cambia el centro: la mitad del costo
        sacar(sc, f'renders/scene-05/placa-{a[1]}{s}.exr', int(a[2]), e, rebotes=18 if p else 7, mascaras={'pieza': p[:6]} if p else None, camara=f'renders/scene-05/camara-{a[1]}{s}.json')
