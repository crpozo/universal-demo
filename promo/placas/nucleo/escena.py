"""Placas del núcleo para la película: la oficina en orden y, en el centro, la pieza de seis prismas de la obra 05 a escala de escultura,
sobre un pedestal de porcelana. Seis corrientes, una por isla, entran al núcleo.

  python escena.py --vista centro|cerca --modo gris|luz|placa [--escala .3] [--m 12]     salidas en renders/promo/ (sufijo _p si escala < 1)

vista centro -> nucleo.exr: cámara idéntica a la de la obra 01 (se funden por posición en el mundo), sin techo.
vista cerca  -> cerca.exr: a la altura de los ojos, con techo, una persona de pie que le habla al núcleo y cuatro aros de onda en el piso.
  Sus 12 grupos: sol, cielo, artificial, pantallas, nucleo_int, nucleo_halo, flujo_a (mitad de las islas), flujo_b (mitad del núcleo), onda_0 a onda_3.

Grupos de la vista centro (13):
  sol, cielo, artificial            ambiente de mañana
  pantallas_a / pantallas_b         las encendidas / las que despiertan
  nucleo_int / nucleo_halo          luz dentro del vidrio / anillo del pedestal y derrame azul sobre el piso
  flujo_0 ... flujo_5               corrientes por tramo: 0 junto a las islas, 5 junto al núcleo, igual en las seis
nucleo.json guarda las seis rutas (de la isla al núcleo), el centro y las medidas, para dibujar pulsos finos encima."""
import os, sys, math, json
AQ = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(AQ))), 'cinematics'); sys.path[:0] = [os.path.join(C, 'scene-01'), os.path.join(C, 'scene-05')]
from comun import *
import bmesh, placa, forma
D = carpeta('promo'); modo = arg('modo', 'luz'); esc = float(arg('escala', .3)); m = int(arg('m', 10)); suf = '' if esc >= 1 else '_p'
CERCA = arg('vista', 'centro') == 'cerca'; NOM = 'cerca' if CERCA else 'nucleo'; N = (.05, -.38); PED = (.80, .36); ALTO = float(arg('alto', 1.6)); K = ALTO / forma.ALTO; TRAMOS = 6                       # centro, pedestal (radio, alto), alto de la pieza
DESPIERTAN = {(0, 0), (1, 3), (2, 1), (3, 2), (4, 3), (5, 2)}                                                    # (isla, puesto) que empiezan apagados
mod, ofi = oficina(estado='orden', detalle='alto', luz='manana', cerrado=CERCA); sc = bpy.context.scene
for o in ofi['luces'].objects: grupo_luz(o, o.lightgroup or 'artificial')
for o in ofi['objetos']['pantallas'].objects:
    q = o.matrix_basis.translation; k, j = min(((k, j) for k in range(6) for j in range(4)), key=lambda t: math.dist(ofi['islas'][t[0]]['puestos'][t[1]]['pantalla'][:2], q[:2])); grupo_luz(o, 'pantallas' if CERCA else 'pantallas_b' if (k, j) in DESPIERTAN else 'pantallas_a')
if not CERCA: cam = camara((6, -15.8, 11.2), (.1, .7, .3), 40)
else:
    g, d = math.radians(30), 4.2; ojo = V((N[0] - d * math.cos(g), N[1] - d * math.sin(g), 1.35)); eje = g + math.radians(11.9); cam = camara(ojo, ojo + V((math.cos(eje), math.sin(eje), -.055)), 29, d, 1.0)      # el núcleo cae en el tercio derecho
    for o in list(ofi['objetos']['plantas'].objects):
        if math.dist(o.matrix_basis.translation[:2], (-2.6, -.7)) < .3: bpy.data.objects.remove(o)                    # tapaba a la persona
    for o in ofi['objetos']['personas'].objects:
        if math.dist(o.matrix_basis.translation[:2], (1.55, 1.95)) < .05: o.rotation_euler.z += 1.35                  # sin caras hacia la cámara
        if math.dist(o.matrix_basis.translation[:2], (9.7, 2.6)) < .05: o.rotation_euler.z += 2.3
    q = (N[0] + 1.78 * math.cos(math.radians(166)), N[1] + 1.78 * math.sin(math.radians(166))); o = bpy.data.objects.new('habla', bpy.data.objects[arg('persona', 'pie_2_nadia')].data); o.location = (*q, 0); o.rotation_euler.z = math.atan2(-(N[0] - q[0]), N[1] - q[1]); ofi['objetos']['personas'].objects.link(o)
    # mañana como la de la obra 02, con el sol fuera de cuadro a la izquierda: de frente, su reflejo en el piso quemaba detrás del núcleo
    s = next(o for o in ofi['luces'].objects if o.type == 'LIGHT' and o.data.type == 'SUN'); e, a = math.radians(15), math.radians(74); s.rotation_euler = V((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))).to_track_quat('Z', 'Y').to_euler(); s.data.color = (1, .84, .66); s.data.energy = 7; s.data.angle = math.radians(1.0)
    for o in (area((12.8, 0, 2.3), (0, 0, 1.4), 19.5, 1100, (.86, .93, 1), 'cielo', 3.4), area((8.4, 9.8, 2.3), (6, 0, 1.4), 9, 520, (.86, .93, 1), 'cielo', 3.4), area((-6, -8.5, 3.6), (0, 0, 1), 8, 200, (1, .97, .93), 'artificial', 1.6)): o.visible_camera = o.visible_glossy = o.visible_transmission = False
# ---------- pedestal y pieza ----------
def mat(n, c, r=.4, trans=0, ior=1.5, coat=0):
    M = bpy.data.materials.new(n); M.use_nodes = True; I = M.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*c, 1); I['Roughness'].default_value = r; I['Transmission Weight'].default_value = trans; I['IOR'].default_value = ior; I['Coat Weight'].default_value = coat; return M
def torno(P, M, nom, n=160):
    P = np.array(P, float); a = np.arange(n) / n * 2 * np.pi; v = np.stack([np.outer(P[:, 0], np.cos(a)), np.outer(P[:, 0], np.sin(a)), np.repeat(P[:, 1:2], n, 1)], -1).reshape(-1, 3); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(n)]
    d = bpy.data.meshes.new(nom); d.from_pydata(v.tolist(), [], f); d.materials.append(M); d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(35)); o = bpy.data.objects.new(nom, d); o.location = (*N, 0); sc.collection.objects.link(o); return o
R, H = PED; b = .022; canto = [(R - b + b * math.sin(t), H - b + b * math.cos(t)) for t in np.linspace(0, math.pi / 2, 8)]
porc = mat('porcelana_pedestal', (.74, .73, .71), .32, coat=.25); graf = mat('zocalo_pedestal', estilo.GRAFITO, .5)
ped = [torno([(0, H)] + canto + [(R, .075), (R - .07, .060)], porc, 'pedestal'), torno([(R - .07, .062), (R - .07, 0)], graf, 'zocalo')]
vid = mat('vidrio_nucleo', (.955, .975, 1), 0, trans=1, ior=1.50); prismas = []
for k in range(6):
    d = bpy.data.meshes.new('prisma'); d.from_pydata((forma.prisma(k) * K).tolist(), [], forma.CARAS); d.materials.append(vid); q = bmesh.new(); q.from_mesh(d); bmesh.ops.recalc_face_normals(q, faces=q.faces); bmesh.ops.bevel(q, geom=q.edges[:], offset=.0019 * K, segments=2, affect='EDGES', profile=.5); q.to_mesh(d); q.free(); d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(16))
    o = bpy.data.objects.new('prisma', d); o.location = (*N, H); o.visible_shadow = False; sc.collection.objects.link(o); prismas.append(o)      # sin cáusticas el vidrio daría una sombra negra
# ---------- luz del núcleo: cáscaras que emiten más donde miran de frente; sumadas dan un corazón suave, sin borde y sin volumen ----------
def mat_corazon(c, f):
    M = bpy.data.materials.new('corazon'); M.use_nodes = True; T = M.node_tree; T.nodes.clear(); n = lambda x: T.nodes.new('ShaderNode' + x); s = n('OutputMaterial'); a = n('AddShader'); e = n('Emission'); t = n('BsdfTransparent'); w = n('LayerWeight'); r = n('Math'); p = n('Math'); g = n('Math')
    r.operation = 'SUBTRACT'; r.inputs[0].default_value = 1; p.operation = 'POWER'; p.inputs[1].default_value = 3.4 if CERCA else 2.4; g.operation = 'MULTIPLY'; g.inputs[1].default_value = f / 2; e.inputs[0].default_value = (*c, 1); w.inputs[0].default_value = .5
    T.links.new(w.outputs['Facing'], r.inputs[1]); T.links.new(r.outputs[0], p.inputs[0]); T.links.new(p.outputs[0], g.inputs[0]); T.links.new(g.outputs[0], e.inputs[1]); T.links.new(e.outputs[0], a.inputs[0]); T.links.new(t.outputs[0], a.inputs[1]); T.links.new(a.outputs[0], s.inputs[0]); return M
# Desde arriba el corazón va centrado y fuerte, para que se lea a distancia; de cerca queda dentro de los tres prismas altos y no asoma su contorno.
ancho, medio, largo, atras, G = (.185, .42, .30, .17, 1.0) if CERCA else (.215, .45, .33, .05, 1.7)
for q, f, c in ((.42, 5.0, (.16, .50, 1)), (.70, 2.8, (.05, .24, 1)), (.98, 1.5, (.022, .13, 1))):
    o = torno([(max(1e-4, ancho * q * math.sin(t)), H + ALTO * (medio - largo * q * math.cos(t))) for t in np.linspace(0, math.pi, 40)], mat_corazon(c, f * G), 'corazon', 72); o.location.y += atras; o.visible_shadow = False; grupo_luz(o, 'nucleo_int')
an = np.linspace(0, 2 * np.pi, 160); anillo = np.c_[N[0] + (R + .004) * np.cos(an), N[1] + (R + .004) * np.sin(an), np.full(160, H - .055)]; grupo_luz(tubo(anillo, .007, estilo.AZUL, 5, nombre='anillo'), 'nucleo_halo')
def punto(z, w, r, c=(.05, .22, 1)):
    l = bpy.data.lights.new('derrame', 'POINT'); l.energy = w; l.color = c; l.shadow_soft_size = r; o = bpy.data.objects.new('derrame', l); o.location = (*N, z); sc.collection.objects.link(o); o.visible_camera = o.visible_glossy = o.visible_transmission = False; grupo_luz(o, 'nucleo_halo'); return o
punto(H + ALTO * .55, 70, .28); zoc = tubo(np.c_[N[0] + (R - .045) * np.cos(an), N[1] + (R - .045) * np.sin(an), np.full(160, .032)], .008, estilo.AZUL, 6, nombre='zocalo_luz'); grupo_luz(zoc, 'nucleo_halo')
# ---------- corrientes: de cada isla al núcleo, por los pasillos ----------
P = lambda k, j, z=.80, dx=0, dy=0: (lambda q: (q[0] + dx, q[1] + dy, z))(ofi['islas'][k]['puestos'][j]['pantalla'])
RUTAS = [
    [P(0, 3), (-5.55, 3.55, .74), (-5.05, 2.5, .30), (-4.75, .6, .20), (-4.45, -1.30, .20), (-3.5, -2.05, .20), (-2.1, -1.80, .20), (-1.05, -1.22, .20)],
    [P(1, 1), (-5.25, -.15, .74), (-4.65, -.55, .32), (-3.85, -1.45, .20), (-2.85, -1.60, .20), (-1.9, -1.02, .20), (-1.15, -.62, .20)],
    [P(2, 3), (.80, 2.35, .74), (.88, 1.9, .30), (.92, 1.2, .20), (.72, .70, .20)],
    [P(3, 2), (4.75, 5.05, .74), (4.42, 4.35, .30), (4.25, 2.7, .20), (3.65, 1.35, .20), (2.5, .42, .20), (1.30, .02, .20)],
    [P(4, 2), (5.35, -.35, .74), (4.85, -.82, .30), (3.9, -1.24, .20), (2.6, -1.12, .20), (1.42, -.74, .20)],
    [P(5, 0, .80, .74, .10), (.50, -3.05, .79), (.48, -2.62, .52), (.42, -2.25, .22), (.28, -1.72, .20)]]
rutas = []
for k, T in enumerate(RUTAS):
    x, y = T[-1][0] - N[0], T[-1][1] - N[1]; r = math.hypot(x, y); u = (x / r, y / r); e = lambda q, z: (N[0] + u[0] * q, N[1] + u[1] * q, z); rutas.append(curva(T + [e(R + .10, .19), e(R + .035, H - .03), e(R - .10, H + .018), e(.46, H + .02)], 360))      # sube por el canto del pedestal y toca el vidrio
json.dump({'centro': [*N, H], 'alto_pieza': ALTO, 'pedestal': PED, 'tramos': TRAMOS, 'rutas': [r.round(4).tolist() for r in rutas], 'despiertan': sorted(DESPIERTAN)}, open(f'{D}/{NOM}.json', 'w'))
estilo.preparar(sc, m, esc); sc.cycles.transmission_bounces = 12; sc.cycles.max_bounces = 12
if modo == 'gris': gris()
for K_ in rutas:
    F = .55 if CERCA else 1; s = np.linspace(0, 1, len(K_)); br = np.clip(s / .03, 0, 1); com = dict(brillo=br, tramos=TRAMOS, prefijo='flujo')
    corriente(K_, TRAMOS, radio=.0070, color=estilo.AZUL, fuerza=9 * F, hilos=3, abre=.029, vueltas=3, resplandor=13 * F, ancho_res=.035, **com); corriente(K_, TRAMOS, radio=.0055, color=(.12, .55, 1), fuerza=8 * F, hilos=1, **com)
def renombra(g, n):
    vl = bpy.context.view_layer; xs = [o for o in bpy.data.objects if o.lightgroup == g]
    if n not in vl.lightgroups: vl.lightgroups.add(name=n)
    for o in xs: o.lightgroup = n
for k in range(TRAMOS): renombra(f'flujo_{k:02d}', f'flujo_{"a" if k < TRAMOS // 2 else "b"}' if CERCA else f'flujo_{k}')
if CERCA:
    an = np.linspace(0, 2 * np.pi, 240)
    for k, r in enumerate((.95, 1.45, 2.1, 2.9)):
        A = np.c_[N[0] + r * np.cos(an), N[1] + r * np.sin(an), np.full(240, .014)]; grupo_luz(tubo(A, .007, estilo.AZUL, 6, nombre='onda'), f'onda_{k}'); A[:, 2] = .05; o = tubo(A, .04, estilo.AZUL, 9, lados=6, nombre='onda_luz'); o.visible_camera = o.visible_glossy = o.visible_transmission = False; grupo_luz(o, f'onda_{k}')
bpy.ops.scene.view_layer_remove_unused_lightgroups(); print('grupos', sorted(x.name for x in bpy.context.view_layer.lightgroups))
CRISTAL = [o for o in ofi['objetos']['vidrios'].objects if o.data.name.startswith(('of_cristales', 'of_ventanas'))]
if modo in ('gris', 'luz'): sacar(f'{D}/{NOM}_{modo}.png')
else:
    placa.esquinas_pantallas([ofi['objetos']['pantallas']], f'{D}/{NOM}_pantallas.npy')
    placa.sacar(sc, cam, f'{D}/{NOM}{suf}.exr', transparentes=CRISTAL, mascaras={'nucleo': prismas, **({'personas': [ofi['objetos']['personas']]} if CERCA else {'plantas': [ofi['objetos']['plantas']]})}, camara=f'{D}/{NOM}_camara{suf}.json')
