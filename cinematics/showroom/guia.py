"""La guía del showroom: ropa con los colores de MindfulTech, pose de equilibrio sobre la patineta y sus variantes.

  ARA3D_TELEMETRY=0 npx ara3d@0.34.0 export --params guia.json --animations idle --formats glb --out <carpeta>
  python3 guia.py <carpeta>/guia.glb <salida.glb> [--ver imagen.png]

Exporta cuatro animaciones de cuerpo entero (Flota, Rapido, Izquierda, Derecha) que el navegador mezcla por pesos,
y la patineta como objeto aparte. Blender: Z arriba, el cuerpo mira a -Y y la patineta avanza hacia +X (la izquierda del cuerpo)."""
import bpy, sys, math, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion
ENT, SAL = sys.argv[1], sys.argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=ENT)
sc = bpy.context.scene; sc.render.fps = 24
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); mallas = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm]
for t in list(arm.animation_data.nla_tracks) if arm.animation_data else []: arm.animation_data.nla_tracks.remove(t)
if arm.animation_data: arm.animation_data.action = None
for a in list(bpy.data.actions): bpy.data.actions.remove(a)

# ---------------------------------------------------------------- ropa
def hexa(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
def pinta(im, f):
    w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4); f(a); im.pixels.foreach_set(a.ravel()); im.update(); im.pack()
def ropa(a):
    c = a[..., :3]; l = c.mean(-1, keepdims=True); h, w = a.shape[:2]; y = 1 - (np.arange(h) + .5)[:, None] / h; x = (np.arange(w) + .5)[None, :] / w
    jean = (y > .555) & (x < .595); sat = c.max(-1) - c.min(-1)
    camisa = ((x > .575) & (x < .70) & (y < .31)) | ((x > .83) & (y > .25) & (y < .56)) | ((x < .21) & (y < .225) & ~((x > .165) & (y < .17))) | ((x > .60) & (x < .80) & (y > .55) & (y < .635))
    gris = np.clip(l / .27, 0, 1.5) ** 1.15                                      # la chaqueta conserva costuras y pliegues
    c[:] = np.where(jean[..., None], hexa('#2b3144') * np.clip(.62 + (l - .42) * 1.1, .3, 1.35), np.where(camisa[..., None], hexa('#eef1f5') * np.clip(.90 + l * .10, 0, 1), hexa('#3f8a80') * gris))
for im in bpy.data.images:
    n = im.name.lower()
    if n.startswith('outfit') and 'normal' not in n: pinta(im, ropa)
for m in bpy.data.materials:
    b = m.node_tree and m.node_tree.nodes.get('Principled BSDF')
    if not b: continue
    if m.name == 'Backpack':
        for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
        b.inputs['Base Color'].default_value = (.022, .036, .078, 1)
    if m.name.startswith('Backpack straps'): b.inputs['Base Color'].default_value = (.018, .026, .05, 1)
    if m.name.startswith('Hair') and b.inputs['Base Color'].links:                # negro azabache a castaño oscuro
        for im in {n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image}:
            if 'hair' in im.name.lower(): pinta(im, lambda a: a.__setitem__((..., slice(0, 3)), np.array([.27, .165, .115], np.float32) * (.55 + 1.5 * np.sqrt(np.clip(a[..., :3].mean(-1, keepdims=True), 0, .3)))))

# ---------------------------------------------------------------- pose
H = arm.pose.bones; M0 = {b.name: b.bone.matrix_local.copy() for b in H}; esc = arm.matrix_world.to_scale().x; inv = arm.matrix_world.inverted()
def pto(n, cola=False): b = arm.data.bones[n]; return arm.matrix_world @ (b.tail_local if cola else b.head_local)
tob = {l: pto(l + 'Foot') for l in ('Left', 'Right')}; cad = pto('Hips'); PIE = tob['Left'].z                       # altura del tobillo sobre la suela
print('cadera', cad, 'tobillo', tob, 'escala', esc)
def gira(n, eje, ang):                                                                                          # giro en ejes del mundo alrededor de la cabeza del hueso
    bpy.context.view_layer.update(); b = H[n]; R = Matrix.Rotation(ang, 4, inv.to_3x3().normalized() @ Vector(eje)); c = b.matrix.to_translation(); b.matrix = Matrix.Translation(c) @ R @ Matrix.Translation(-c) @ b.matrix
def lleva(n, hija, destino):                                                                                    # orienta un hueso para que su hijo apunte al destino (mundo)
    bpy.context.view_layer.update(); b = H[n]; a = (H[hija].head - b.head).normalized(); d = (inv @ destino - b.head).normalized(); q = a.rotation_difference(d).to_matrix().to_4x4(); c = b.matrix.to_translation(); b.matrix = Matrix.Translation(c) @ q @ Matrix.Translation(-c) @ b.matrix
def alcanza(a, b, c, destino, polo):                                                                            # dos huesos: hombro-codo-mano o cadera-rodilla-tobillo
    bpy.context.view_layer.update(); P = arm.matrix_world @ H[a].head; l1 = (H[b].head - H[a].head).length * esc; l2 = (H[c].head - H[b].head).length * esc
    d = destino - P; L = min(d.length, (l1 + l2) * .995); u = d.normalized(); k = (l1 * l1 + L * L - l2 * l2) / (2 * L); al = math.sqrt(max(0, l1 * l1 - k * k)); q = (polo - P) - u * (polo - P).dot(u); codo = P + u * k + q.normalized() * al
    lleva(a, b, codo); lleva(b, c, P + u * L)
def pose(t, vel=0., lado=0.):
    """t: fase 0..1 del vaivén. vel: 0 paseo, 1 rápido (más agachada). lado: -1 izquierda, 1 derecha según la marcha."""
    s = lambda f=1, p=0.: math.sin(math.tau * (f * t + p))
    for b in H: b.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    # marcha hacia +X; inclinarse a la derecha de la marcha es hacia -Y (el frente del cuerpo)
    baja = .135 + .10 * vel + .016 * s(1); adel = .035 + .07 * vel; b = H['Hips']; c = b.matrix.copy(); c.translation = inv @ (Vector((adel + .010 * s(1, .2), .045 - .075 * lado + .05 * vel, cad.z - baja))); b.matrix = c
    gira('Hips', (0, 0, 1), .34); gira('Hips', (0, 1, 0), .05 + .09 * vel); gira('Hips', (1, 0, 0), .10 + .16 * vel + .11 * lado)
    gira('Spine', (0, 0, 1), .15); gira('Spine', (1, 0, 0), .06 + .10 * vel - .05 * lado + .012 * s(1, .1)); gira('Spine1', (0, 0, 1), .17); gira('Spine1', (0, 1, 0), -.02 - .05 * vel + .015 * s(1, .4)); gira('Spine2', (0, 0, 1), .15 + .02 * s(1, .3)); gira('Spine2', (1, 0, 0), -.03)
    gira('Neck', (0, 0, 1), .22); gira('Head', (0, 0, 1), .30 + .03 * s(1, .6)); gira('Head', (0, 1, 0), -.07 * vel - .02)
    for l, x, y in (('Left', .33, -.015), ('Right', -.31, .01)):
        d = Vector((x, y, PIE)); alcanza(l + 'UpLeg', l + 'Leg', l + 'Foot', d, Vector((x * 1.75, -1.1, .55)))
        bpy.context.view_layer.update(); f = H[l + 'Foot']; m = M0[l + 'Foot'].copy(); ang = .42 if l == 'Left' else -.12; R = Matrix.Rotation(ang, 4, inv.to_3x3().normalized() @ Vector((0, 0, 1))); p = f.matrix.to_translation(); m = R @ m; m.translation = p; f.matrix = m
    alto = 1.09 - baja * .72
    alcanza('LeftArm', 'LeftForeArm', 'LeftHand', Vector((.57 + .05 * vel, -.27 - .05 * lado + .02 * s(1, .15), alto - .06 + .10 * lado + .022 * s(1, .35))), Vector((.55, .35, .3)))
    alcanza('RightArm', 'RightForeArm', 'RightHand', Vector((-.52 - .06 * vel, .10 - .06 * lado + .02 * s(1, .5), alto - .13 + .15 * vel - .09 * lado + .024 * s(1, .7))), Vector((-.5, .9, .2)))
    gira('LeftHand', (0, 0, 1), .15); gira('LeftHand', (1, 0, 0), -.20); gira('RightHand', (1, 0, 0), .25)
    bpy.context.view_layer.update()
def graba(nombre, n, paso, **k):
    a = bpy.data.actions.new(nombre); arm.animation_data_create(); arm.animation_data.action = a
    for b in H: b.rotation_mode = 'QUATERNION'
    ant = {}
    for f in range(0, n + 1, paso):
        pose(f / n, **k)
        for b in H:
            q = b.rotation_quaternion.copy()
            if b.name in ant and q.dot(ant[b.name]) < 0: b.rotation_quaternion = -q; q = -q
            ant[b.name] = q; b.keyframe_insert('rotation_quaternion', frame=f)
        H['Hips'].keyframe_insert('location', frame=f)
    arm.animation_data.action = None; t = arm.animation_data.nla_tracks.new(); t.name = nombre; z = t.strips.new(nombre, 0, a); t.mute = True; return a
CLIPS = [('Flota', dict()), ('Rapido', dict(vel=1.)), ('Izquierda', dict(lado=-1.)), ('Derecha', dict(lado=1.))]
for n, k in CLIPS: graba(n, 96, 8, **k)

# ---------------------------------------------------------------- patineta: el piso de los pies queda en z=0
def material(n, c, r, me=0., e=None, f=1.):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (*c, 1); b['Roughness'].default_value = r; b['Metallic'].default_value = me
    if e: b['Emission Color'].default_value = (*e, 1); b['Emission Strength'].default_value = f
    return m
def contorno(lx, ly, n=14):                                                                                    # cápsula: lx, ly son medias medidas
    P = []; r = ly
    for cx, a0 in ((lx - r, -90), (-(lx - r), 90)): P += [(cx + r * math.cos(math.radians(a0 + 180 * i / n)), r * math.sin(math.radians(a0 + 180 * i / n))) for i in range(n + 1)]
    return P
def sube(x): return .055 * max(0, (abs(x) - .40) / .27) ** 2                                                   # las puntas suben un poco
def cuerpo(nombre, capas, mat, tapa=True):
    V = []; F = []; n = 0
    for lx, ly, z in capas: P = contorno(lx, ly); n = len(P); V += [(x, y, z + sube(x)) for x, y in P]
    for k in range(len(capas) - 1):
        for i in range(n): a, b = k * n + i, k * n + (i + 1) % n; F.append((a, b, b + n, a + n))
    if tapa:
        for k, inv_ in ((0, True), (len(capas) - 1, False)):                                                   # tapas en tiras para que sigan la curva
            h = n // 2
            for i in range(h - 1): q = [k * n + i, k * n + i + 1, k * n + n - 2 - i, k * n + n - 1 - i]; F.append(tuple(q if not inv_ else q[::-1]))
    me = bpy.data.meshes.new(nombre); me.from_pydata(V, [], F); me.materials.append(mat); me.validate(); me.shade_smooth(); me.set_sharp_from_angle(angle=.6); o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); return o
metal = material('Patineta metal', (.62, .66, .70), .28, .9); negro = material('Patineta goma', (.018, .021, .027), .85); casco = material('Patineta casco', (.03, .045, .075), .35, .3); luz = material('Patineta luz', (.05, .3, .27), .4, 0, (.12, .92, .78), 6.)
P = [cuerpo('tabla', [(.655, .155, -.082), (.675, .172, -.070), (.685, .180, -.045), (.685, .180, -.020), (.678, .174, -.010)], casco),
     cuerpo('aro', [(.678, .175, -.030), (.692, .188, -.026), (.692, .188, -.014), (.676, .172, -.007), (.655, .152, -.007)], metal, False),
     cuerpo('goma', [(.655, .152, -.009), (.652, .149, 0.)], negro), cuerpo('cinta', [(.681, .177, -.058), (.690, .186, -.055), (.690, .186, -.046), (.681, .177, -.043)], luz, False)]
for x in (-.36, 0, .36):                                                                                       # propulsores
    bpy.ops.mesh.primitive_cylinder_add(radius=.105 if x else .07, depth=.02, location=(x, 0, -.090 + sube(x)), vertices=36); o = bpy.context.object; o.data.materials.append(luz); P.append(o)
    bpy.ops.mesh.primitive_torus_add(major_radius=.118 if x else .083, minor_radius=.013, location=(x, 0, -.088 + sube(x)), major_segments=36, minor_segments=8); o = bpy.context.object; o.data.materials.append(metal); P.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in P: o.select_set(True)
bpy.context.view_layer.objects.active = P[0]; bpy.ops.object.join(); tabla = bpy.context.object; tabla.name = 'Patineta'; tabla.data.name = 'Patineta'

# ---------------------------------------------------------------- aligerar y exportar
tri = 0
for o in mallas:
    for m in [m for m in o.modifiers if m.type != 'ARMATURE']: o.modifiers.remove(m)
    n = sum(len(p.vertices) - 2 for p in o.data.polygons); f = .34 if n > 12000 else .42 if n > 2500 else .7 if n > 600 else 1
    if f < 1 and not any(k in o.name.lower() for k in ('brow', 'lash')):
        if o.data.shape_keys: o.shape_key_clear()
        d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = f; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_move_to_index(modifier='dec', index=0); bpy.ops.object.modifier_apply(modifier='dec')
    tri += sum(len(p.vertices) - 2 for p in o.data.polygons)
print('triángulos', tri, [(o.name, len(o.data.polygons)) for o in mallas])
if '--ver' in sys.argv:
    im = sys.argv[sys.argv.index('--ver') + 1]; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .85, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.data.energy = 3; s.rotation_euler = (.8, .3, .4); sc.collection.objects.link(s); c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.lens = 62
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 10; sc.cycles.use_denoising = True; sc.render.resolution_x = 420; sc.render.resolution_y = 460; sc.view_settings.view_transform = 'Standard'
    for i, (k, pos) in enumerate([(dict(), (1.5, -4.2, 1.1)), (dict(), (-4.2, .9, 1.9)), (dict(vel=1.), (-3.0, -3.2, 1.3)), (dict(lado=1.), (-4.2, 0, 1.5))]):
        pose(.0, **k); c.location = pos; c.rotation_euler = (Vector((0, 0, .78)) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = im.replace('.png', f'_{i}.png'); bpy.ops.render.render(write_still=True)
    for o in (s, c): bpy.data.objects.remove(o)
for b in H: b.matrix_basis = Matrix.Identity(4)
bpy.ops.export_scene.gltf(filepath=SAL, export_format='GLB', export_animation_mode='NLA_TRACKS', export_image_format='WEBP', export_image_quality=88, export_skins=True, export_morph=False, export_optimize_animation_size=True, export_yup=True)
