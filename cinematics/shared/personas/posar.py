"""Posa a las personas de ara3d (GLB con esqueleto) y las guarda como mallas fijas en assets/personas/personas.blend.

  python posar.py <carpeta con los GLB> [--ver]     --ver saca además una hoja de contacto en renders/oficina/

Cada persona queda con el origen en el centro del asiento (o entre los pies), a nivel de piso y mirando a +Y.
Los GLB se regeneran con:  ara3d export --params assets/personas/parametros/<nombre>.json --animations sit_idle,idle,talk_gestures,talk,texting"""
import bpy, sys, os, math, random
import numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SALIDA = os.path.join(RAIZ, 'assets', 'personas', sys.argv[sys.argv.index('--salida') + 1] if '--salida' in sys.argv else 'personas.blend')
MESA, ASIENTO = .75, .47
# nombre, pose, accion base, cuadro
LISTA = [('ana', 'teclea', 6), ('sofia', 'raton', 14), ('mei', 'teclea', 22), ('nadia', 'raton', 3), ('carla', 'papeles', 30), ('ines', 'teclea', 11),
         ('luis', 'raton', 8), ('marco', 'teclea', 19), ('kenji', 'raton', 27), ('diego', 'raton', 2), ('paul', 'teclea', 33), ('tomas', 'gira', 16)]
PIE = [('luis', 'Talk with gestures', 30), ('sofia', 'Idle', 20), ('nadia', 'Talk with gestures', 62), ('paul', 'Talk', 60), ('mei', 'Texting', 20), ('marco', 'Talk', 100)]

def base(f, z):
    """Matriz con eje Y = f (dedos) y Z = z (dorso)."""
    f = V(f).normalized(); z = V(z); z = (z - f * z.dot(f)).normalized(); x = f.cross(z)
    return M((x, f, z)).transposed()

def cargar(ruta):
    a0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=ruta); n = [o for o in bpy.data.objects if o not in a0]
    arm = next(o for o in n if o.type == 'ARMATURE'); mal = next(o for o in n if o.type == 'MESH' and o.parent == arm)
    for o in n:
        if o not in (arm, mal): bpy.data.objects.remove(o)
    return arm, mal

def accion(arm, nombre, cuadro):
    ad = arm.animation_data or arm.animation_data_create()
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    ac = next(a for a in reversed(bpy.data.actions) if a.name.split('.')[0] == nombre and a.users <= 1 or a.name == nombre)
    ad.action = ac; ad.action_slot = ac.slots[0]; bpy.context.scene.frame_set(cuadro)
    val = {b.name: (b.location.copy(), b.rotation_quaternion.copy(), b.scale.copy()) for b in arm.pose.bones}
    ad.action = None
    for b in arm.pose.bones: b.location, b.rotation_quaternion, b.scale = val[b.name]
    bpy.context.view_layer.update()

def gira(arm, hueso, eje, grados):
    """Gira un hueso alrededor de un eje dado en el espacio del esqueleto, sobre su propia cabeza."""
    b = arm.pose.bones[hueso]; p = b.matrix.translation.copy()
    b.matrix = M.Translation(p) @ M.Rotation(math.radians(grados), 4, V(eje)) @ M.Translation(-p) @ b.matrix; bpy.context.view_layer.update()

def apunta(arm, hueso, hijo, punto):
    """Gira el hueso para que su hijo quede en la dirección del punto."""
    b, h = arm.pose.bones[hueso], arm.pose.bones[hijo]; p = b.matrix.translation.copy()
    q = (h.matrix.translation - p).rotation_difference(V(punto) - p)
    b.matrix = M.Translation(p) @ q.to_matrix().to_4x4() @ M.Translation(-p) @ b.matrix; bpy.context.view_layer.update()

def brazo(arm, L, muneca, codo, dedos, dorso, curva=18, pulgar=8):
    """Cinemática inversa de dos huesos: lleva la muñeca al punto, el codo hacia 'codo', y orienta la mano."""
    pb = arm.pose.bones; s = 'Left' if L else 'Right'; sg = 1 if L else -1
    h = pb[s + 'Arm'].matrix.translation.copy(); a = (pb[s + 'ForeArm'].matrix.translation - h).length; b = (pb[s + 'Hand'].matrix.translation - pb[s + 'ForeArm'].matrix.translation).length
    w = V(muneca); d = w - h
    if d.length > (a + b) * .985: d = d.normalized() * (a + b) * .985; w = h + d
    c = d.length; k = (a * a + c * c - b * b) / (2 * c); r = math.sqrt(max(0, a * a - k * k)); u = d.normalized(); p = V(codo) - h; p = (p - u * p.dot(u)).normalized()
    apunta(arm, s + 'Arm', s + 'ForeArm', h + u * k + p * r); apunta(arm, s + 'ForeArm', s + 'Hand', w)
    mano = pb[s + 'Hand']; bo = arm.data.bones
    f0 = bo[s + 'HandMiddle1'].head_local - bo[s + 'Hand'].head_local; n0 = (bo[s + 'HandIndex1'].head_local - bo[s + 'Hand'].head_local).cross(bo[s + 'HandPinky1'].head_local - bo[s + 'Hand'].head_local) * (1 if L else -1)
    if n0.dot(V((sg, 0, .6))) < 0: n0 = -n0                      # dorso: hacia afuera y arriba en la pose A
    R = base(dedos, dorso) @ base(f0, n0).transposed()
    mano.matrix = M.Translation(mano.matrix.translation.copy()) @ (R @ bo[s + 'Hand'].matrix_local.to_3x3()).to_4x4(); bpy.context.view_layer.update()
    eje = V(dorso).cross(V(dedos)).normalized() * -1             # flexiona los dedos hacia la palma
    for n in ('Index', 'Middle', 'Ring', 'Pinky'):
        for i, g in ((1, curva), (2, curva * 1.25), (3, curva * .8)):
            b = pb[f'{s}Hand{n}{i}']; b.rotation_quaternion = Q(); b.location = (0, 0, 0)
        bpy.context.view_layer.update()
        for i, g in ((1, curva), (2, curva * 1.25), (3, curva * .8)): gira(arm, f'{s}Hand{n}{i}', eje, g)
    return w

def sentar(arm, pose, rng):
    pb = arm.pose.bones; frente = V((0, -1, 0)); arr = V((0, 0, 1))
    # tronco casi recto, apenas hacia la mesa
    dx = rng.uniform(-3, 3); gira(arm, 'Spine', (1, 0, 0), {'papeles': 11, 'gira': 3}.get(pose, 8)); gira(arm, 'Spine1', (0, 0, 1), dx + (22 if pose == 'gira' else 0))
    # los puntos van en el marco de la persona: asiento en el origen, mira a -Y
    off = V((pb['Hips'].matrix.translation.x, pb['Hips'].matrix.translation.y - .03, 0)); z = MESA + arm['alza']
    P = lambda x, y, h: V((x, -y, z + h)) + off
    teclado = .40
    def tecla(L): s = 1 if L else -1; return brazo(arm, L, P(s * .135, teclado - .075, .062), P(s * .40, -.10, -.22), (-s * .16, -1, -.12), (s * .10, -.1, 1), 19)
    if pose in ('teclea', 'raton', 'gira'): tecla(True)
    if pose == 'teclea': tecla(False)
    if pose == 'raton': brazo(arm, False, P(-.27, teclado - .08, .052), P(-.44, -.10, -.2), (.05, -1, -.12), (-.15, -.1, 1), 13)
    if pose == 'gira': brazo(arm, False, P(-.30, .30, .045), P(-.6, 0, -.05), (.75, -1, -.08), (0, -.05, 1), 10)
    if pose == 'papeles':
        brazo(arm, True, P(.24, .32, .04), P(.6, .02, -.06), (-.75, -1, -.06), (.05, 0, 1), 9); brazo(arm, False, P(-.17, .36, .062), P(-.55, 0, -.1), (.35, -1, -.2), (-.55, .1, 1), 26)
    # mirada: el objetivo se corrige con el cuello y la cabeza a medias
    ojo = lambda: (pb['LeftEye'].matrix.translation + pb['RightEye'].matrix.translation) / 2
    meta = {'papeles': P(0, .46, .02), 'gira': P(1.35, .15, .42)}.get(pose, P(rng.uniform(-.05, .05), .78, .30))
    for h, f in (('Neck', .45), ('Head', 1)):
        cab = pb['Head']; R = cab.matrix.to_3x3() @ arm.data.bones['Head'].matrix_local.to_3x3().inverted(); v = R @ V((0, -1, -.02)); q = v.rotation_difference(meta - ojo()); q = Q().slerp(q, f)
        b = pb[h]; p = b.matrix.translation.copy(); b.matrix = M.Translation(p) @ q.to_matrix().to_4x4() @ M.Translation(-p) @ b.matrix; bpy.context.view_layer.update()
    return off

def hornear(arm, mal, nombre, off, escalaz=0, telefono=False):
    dg = bpy.context.evaluated_depsgraph_get(); ev = mal.evaluated_get(dg); d = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg); d.name = nombre
    d.transform(M.Rotation(math.pi, 4, 'Z') @ M.Translation(V((-off.x, -off.y, -off.z))) @ mal.matrix_world)
    import bmesh; bm = bmesh.new(); bm.from_mesh(d)
    fuera = {i for i, m in enumerate(d.materials) if m and (m.name.startswith('Phone') and not telefono or m.name.split('.')[0] == 'Mouth')}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in fuera or f.calc_area() < 1e-12], context='FACES')
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)          # el GLB parte los vértices en las costuras de la UV
    for l in list(bm.verts.layers.deform.values()): bm.verts.layers.deform.remove(l)
    bm.to_mesh(d); bm.free(); d.shade_smooth()
    for a in ('custom_normal', '.select_vert', '.select_edge', '.select_poly', '.uv_select_vert', '.uv_select_edge', '.uv_select_face', 'sharp_edge'):
        if a in d.attributes: d.attributes.remove(d.attributes[a])
    while d.color_attributes and len(d.color_attributes) > 1: d.color_attributes.remove(d.color_attributes[-1])
    o = bpy.data.objects.new(nombre, d); o.use_fake_user = True; return o

def achicar(maximo):
    """Baja las texturas y las guarda en WebP dentro del .blend: el archivo va a git."""
    import tempfile, shutil; tmp = tempfile.mkdtemp(dir=os.path.join(RAIZ, 'renders', 'oficina'))
    for k, i in enumerate([i for i in bpy.data.images if i.size[0]]):
        m = 256 if any(q in i.name for q in ('eyes', 'eyebrow', 'rough')) else 512 if '_n.' in i.name else 2048 if 'short02' in i.name else maximo; esp = i.colorspace_settings.name
        if max(i.size) > m: f = m / max(i.size); i.scale(int(i.size[0] * f), int(i.size[1] * f))
        r = os.path.join(tmp, f'{k}.webp'); i.file_format = 'WEBP'; i.save(filepath=r, quality=88); j = bpy.data.images.load(r); j.colorspace_settings.name = esp; j.alpha_mode = i.alpha_mode; j.pack(); n = i.name; i.user_remap(j); bpy.data.images.remove(i); j.name = n.rsplit('.', 1)[0]
    shutil.rmtree(tmp)

def aligerar(o, tope):
    """Copia reducida a unos 'tope' triángulos."""
    n = len(o.data.polygons); d = o.data
    if n <= tope: return
    bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = tope / n; dg = bpy.context.evaluated_depsgraph_get(); e = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); o.modifiers.clear(); o.data = e; bpy.context.scene.collection.objects.unlink(o)
    if d.users == 0: bpy.data.meshes.remove(d)
    e.shade_smooth()

def main():
    carpeta = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); sal = []
    for nom, pose, cuadro in LISTA:
        for a in list(bpy.data.actions): bpy.data.actions.remove(a)
        arm, mal = cargar(f'{carpeta}/{nom}.glb'); accion(arm, 'Sit idle (chair)', cuadro)
        # altura del asiento: la parte de abajo del muslo junto a la cadera
        dg = bpy.context.evaluated_depsgraph_get(); me = mal.evaluated_get(dg).to_mesh(); c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); hp = arm.pose.bones['Hips'].matrix.translation
        z = c[(abs(c[:, 0] - hp.x) < .16) & (abs(c[:, 1] - hp.y) < .1)][:, 2].min(); arm['alza'] = z - (ASIENTO - .012); print(nom, 'cadera', [round(x, 3) for x in hp], 'asiento', round(z, 3), 'pies', round(c[:, 2].min(), 3), 'alto', round(c[:, 2].max(), 3), flush=True)
        off = sentar(arm, pose, random.Random(nom)); off.z = arm['alza']; o = hornear(arm, mal, f'sentada_{nom}', off); o['pose'] = pose; sal.append(o)
        for x in (arm, mal): bpy.data.objects.remove(x)
    for k, (nom, ac, cuadro) in enumerate(PIE):
        for a in list(bpy.data.actions): bpy.data.actions.remove(a)
        arm, mal = cargar(f'{carpeta}/{nom}.glb'); accion(arm, ac, cuadro); hp = arm.pose.bones['Hips'].matrix.translation
        o = hornear(arm, mal, f'pie_{k}_{nom}', V((hp.x, hp.y, 0)), telefono=ac == 'Texting'); o['pose'] = ac; sal.append(o)
        for x in (arm, mal): bpy.data.objects.remove(x)
    # versión ligera para las vistas lejanas y el edificio de la obra 06
    for o in list(sal):         # diego, protagonista de la obra 02, conserva todo su detalle
        nm = o.name; m = bpy.data.objects.new(nm + '_m', o.data.copy()); m['pose'] = o['pose']; aligerar(m, 5000); aligerar(o, 60000 if 'sentada_diego' in nm else 26000); m.data.name, o.data.name = nm + '_m', nm; m.use_fake_user = True; sal.append(m)
    # un solo juego de materiales e imágenes por persona, aunque aparezca sentada y de pie
    for im in list(bpy.data.images):
        b = im.name.rsplit('.', 1); b0 = im.name[:-4] if im.name[-4:-3] == '.' and im.name[-3:].isdigit() else None
        if b0 and b0 in bpy.data.images and tuple(bpy.data.images[b0].size) == tuple(im.size): im.user_remap(bpy.data.images[b0])
    bpy.data.orphans_purge(do_recursive=True); achicar(1024)
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True); bpy.data.libraries.write(SALIDA, set(sal), compress=True, fake_user=True); print(len(sal), 'personas', sum(len(o.data.polygons) for o in sal), 'triángulos', os.path.getsize(SALIDA) // 1024, 'KB')
    if '--ver' in sys.argv: ver([o for o in sal if not o.name.endswith('_m')])

def ver(sal):
    sc = bpy.context.scene; col = sc.collection
    bpy.ops.mesh.primitive_plane_add(size=60); piso = bpy.context.object; m = bpy.data.materials.new('p'); piso.data.materials.append(m)
    for i, o in enumerate(sal):
        s = o.name.startswith('sentada'); x = (i % 6) * 1.25 - 3.1; y = -(i // 6) * 2.3; o.location = (x, y, 0); col.objects.link(o)
        if '--espalda' in sys.argv: o.rotation_euler[2] = math.radians(-35)
        else: o.rotation_euler[2] = math.radians(150)
        if s:
            for (cx, cy, cz, a, b, h) in ((0, .28 + .375, .735, 1.1, .75, .03), (0, .40 + .0, .757, .42, .13, .014), (0, 0, ASIENTO - .03, .46, .44, .05)):
                bpy.ops.mesh.primitive_cube_add(size=1); q = bpy.context.object; q.scale = (a, b, h); q.parent = o; q.location = (cx, cy, cz); q.data.materials.append(m)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.85, .9, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
    l = bpy.data.lights.new('s', 'SUN'); l.energy = 2.5; l.angle = .1; lo = bpy.data.objects.new('s', l); lo.rotation_euler = (.7, .2, .5); col.objects.link(lo)
    c = bpy.data.cameras.new('c'); c.lens = 50; co = bpy.data.objects.new('c', c); co.location = (0, -13.5, 6.2); co.rotation_euler = (math.radians(66), 0, 0); col.objects.link(co); sc.camera = co
    r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 1600, 1000; sc.view_settings.view_transform = 'AgX'
    r.filepath = os.path.join(RAIZ, 'renders', 'oficina', 'personas' + ('_esp' if '--espalda' in sys.argv else '') + '.png'); bpy.ops.render.render(write_still=True)
if __name__ == "__main__": main()
