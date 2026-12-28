"""Piezas comunes a las obras 03, 04 y 05: materiales, mallas de producto, luces por grupo y salida de placas y datos."""
import bpy, bmesh, math, os, sys, time
import numpy as np
from mathutils import Vector as V, Matrix
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, 'shared')); import estilo

def nueva():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    w = bpy.data.worlds.new('mundo'); sc.world = w; w.use_nodes = True; return sc
def mundo(sc, color, fuerza, grupo=None):
    b = sc.world.node_tree.nodes['Background']; b.inputs[0].default_value = (*color, 1); b.inputs[1].default_value = fuerza
    if grupo: sc.world.lightgroup = grupo

def mat(n, color=(.8, .8, .8), rug=.5, metal=0, trans=0, ior=1.5, emis=0, capa=0, rug_capa=.05, var=.08, esc=6, grano=0, esc_grano=300, sss=0, img=None, aniso=0, brillo=.5):
    """Material físico con variación de rugosidad (var) y microrrelieve (grano) para que nada se vea plástico."""
    M = bpy.data.materials.new(n); M.use_nodes = True; T = M.node_tree; b = T.nodes['Principled BSDF']; I = b.inputs
    I['Base Color'].default_value = (*color, 1); I['Roughness'].default_value = rug; I['Metallic'].default_value = metal
    I['Transmission Weight'].default_value = trans; I['IOR'].default_value = ior; I['Specular IOR Level'].default_value = brillo
    I['Coat Weight'].default_value = capa; I['Coat Roughness'].default_value = rug_capa; I['Subsurface Weight'].default_value = sss; I['Anisotropic'].default_value = aniso
    if sss: I['Subsurface Radius'].default_value = (.02, .015, .012); I['Subsurface Scale'].default_value = 1
    if emis: I['Emission Color'].default_value = (*color, 1); I['Emission Strength'].default_value = emis
    co = T.nodes.new('ShaderNodeTexCoord')
    if var:
        z = T.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = esc; z.inputs['Detail'].default_value = 6; z.inputs['Roughness'].default_value = .62
        r = T.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = .3; r.inputs[2].default_value = .7; r.inputs[3].default_value = max(.01, rug - var); r.inputs[4].default_value = min(1, rug + var)
        T.links.new(co.outputs['Object'], z.inputs['Vector']); T.links.new(z.outputs[0], r.inputs[0]); T.links.new(r.outputs[0], I['Roughness'])
    if grano:
        z = T.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = esc_grano; z.inputs['Detail'].default_value = 3
        q = T.nodes.new('ShaderNodeBump'); q.inputs['Strength'].default_value = grano; q.inputs['Distance'].default_value = .001
        T.links.new(co.outputs['Object'], z.inputs['Vector']); T.links.new(z.outputs[0], q.inputs['Height']); T.links.new(q.outputs[0], I['Normal'])
    if img is not None:
        i = T.nodes.new('ShaderNodeTexImage'); i.image = img; i.name = 'dibujo'; T.links.new(i.outputs[0], I['Base Color'])
    return M

def malla(n, v, f, m, suave=True, angulo=None, uv=None):
    d = bpy.data.meshes.new(n); d.from_pydata([tuple(map(float, p)) for p in v], [], f)
    if m: d.materials.append(m)
    if suave: d.shade_smooth()
    if angulo:
        d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(angulo))
    if uv is not None:
        l = d.uv_layers.new(name='uv'); k = np.zeros(len(d.loops), np.int64); d.loops.foreach_get('vertex_index', k); l.data.foreach_set('uv', np.asarray(uv, np.float32)[k].ravel())
    d.update(); return d
def pon(d, p=(0, 0, 0), r=(0, 0, 0), s=1, padre=None):
    o = bpy.data.objects.new(d.name, d); o.location = p; o.rotation_euler = r; o.scale = (s,) * 3 if isinstance(s, (int, float)) else s
    bpy.context.scene.collection.objects.link(o)
    if padre: o.parent = padre
    return o
def caja(w, d, h, m, b=.002, seg=3, n='caja'):
    """Caja con cantos biselados, apoyada en z=0."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts); bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    if b: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(b, min(w, d, h) * .45), segments=seg, affect='EDGES', profile=.5)
    e = bpy.data.meshes.new(n); bm.to_mesh(e); bm.free(); e.materials.append(m); e.shade_smooth(); e.set_sharp_from_angle(angle=math.radians(50)); return e
def redondear(perfil, r, seg=5):
    """Redondea las esquinas de un perfil (lista de (r, z)) con radio r."""
    P = [np.array(p, float) for p in perfil]; o = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = a - b, c - b; lu, lw = np.linalg.norm(u), np.linalg.norm(w); q = min(r, lu * .49, lw * .49); s, e = b + u / lu * q, b + w / lw * q
        o += [(1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e for t in np.linspace(0, 1, seg + 1)]
    return o + [P[-1]]
def torno(perfil, m, n=128, cerrado=False, nombre='torno', angulo=40):
    """Sólido de revolución alrededor de Z."""
    P = np.array(perfil, float); k = len(P); a = np.linspace(0, math.tau, n, endpoint=False)
    v = np.stack([P[None, :, 0] * np.cos(a)[:, None], P[None, :, 0] * np.sin(a)[:, None], np.broadcast_to(P[None, :, 1], (n, k))], -1).reshape(-1, 3); f = []
    for i in range(n):
        for j in range(k if cerrado else k - 1): f.append((i * k + j, (i + 1) % n * k + j, (i + 1) % n * k + (j + 1) % k, i * k + (j + 1) % k))
    d = malla(nombre, v, f, m, angulo=angulo); bm = bmesh.new(); bm.from_mesh(d); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(d); bm.free(); return d
def tubo(pts, r, m, n=20, cerrado=False, tapas=True, nombre='tubo', aplasta=1.0):
    """Barrido de sección redonda (u ovalada con aplasta) por una curva, con transporte paralelo."""
    P = np.array(pts, float); k = len(P); r = np.broadcast_to(np.asarray(r, float), (k,)); T = np.gradient(P, axis=0) if not cerrado else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]
    u = np.cross(T[0], (0, 0, 1)); u = u / np.linalg.norm(u) if np.linalg.norm(u) > .01 else np.array((1., 0, 0)); v = []; a = np.linspace(0, math.tau, n, endpoint=False)
    for i in range(k):
        u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u); v += list(P[i] + r[i] * (np.cos(a)[:, None] * u + aplasta * np.sin(a)[:, None] * w))
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) % k * n + (j + 1) % n, (i + 1) % k * n + j) for i in range(k if cerrado else k - 1) for j in range(n)]
    if tapas and not cerrado: f += [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))]
    return malla(nombre, v, f, m, angulo=50)

def mirar(o, a): o.rotation_euler = (V(a) - o.location).to_track_quat('-Z', 'Y').to_euler()
def area(n, p, a, tam, w, color=(1, 1, 1), grupo=None, forma='RECTANGLE', camara=False, dispersion=math.pi):
    l = bpy.data.lights.new(n, 'AREA'); l.shape = forma; l.size = tam[0]; l.size_y = tam[1]; l.energy = w; l.color = color; l.spread = dispersion
    o = bpy.data.objects.new(n, l); o.location = p; bpy.context.scene.collection.objects.link(o); mirar(o, a); o.visible_camera = camara
    if grupo: o.lightgroup = grupo
    return o
def camara(p, a, mm, foco=None, f=8, giro=0):
    c = bpy.data.cameras.new('cam'); c.lens = mm; o = bpy.data.objects.new('cam', c); o.location = p; mirar(o, a); bpy.context.scene.collection.objects.link(o)
    if giro: o.rotation_euler = (o.rotation_euler.to_matrix() @ Matrix.Rotation(giro, 3, 'Z')).to_euler()
    bpy.context.scene.camera = o; estilo.con_margen(o); c.clip_start = .01; c.clip_end = 200
    if foco is not None: c.dof.use_dof = True; c.dof.focus_distance = (V(foco) - V(p)).length if not isinstance(foco, (int, float)) else foco; c.dof.aperture_fstop = f
    bpy.context.view_layer.update(); return o

def exr(sc, capas=True, prof='16'):
    s = sc.render.image_settings; s.media_type = 'MULTI_LAYER_IMAGE' if capas else 'IMAGE'; s.file_format = 'OPEN_EXR_MULTILAYER' if capas else 'OPEN_EXR'; s.color_depth = prof; s.exr_codec = 'ZIP'
def png(sc): s = sc.render.image_settings; s.media_type = 'IMAGE'; s.file_format = 'PNG'; s.color_mode = 'RGB'; s.color_depth = '8'
def prueba(sc, ruta, escala=.4, muestras=24, exposicion=0):
    estilo.preparar(sc, muestras, escala); sc.view_settings.exposure = exposicion; png(sc); sc.render.filepath = ruta; t = time.time(); bpy.ops.render.render(write_still=True); print(f'prueba {ruta} {time.time() - t:.1f} s', flush=True)
def sacar(sc, ruta, muestras, escala=1.0, transparente=False, semilla=1, rebotes=7, **k):
    """Placa con la tubería común (shared/placa.py). Los grupos de luz son los que ya llevan los objetos."""
    import placa
    estilo.preparar(sc, muestras, escala, transparente, semilla); c = sc.cycles; c.adaptive_threshold = .015; c.max_bounces = c.transmission_bounces = rebotes
    g = {}; [g.setdefault(o.lightgroup, []).append(o) for o in sc.objects if o.lightgroup]; mu = sc.world.lightgroup or None; placa.grupos(sc, dict(sorted(g.items())), mundo=None if mu in g else mu); sc.world.lightgroup = mu or ''; return placa.sacar(sc, sc.camera, ruta, **k)

def datos(sc, ruta, escala=2.0, quitar=(), vidrio=(), textura='dibujo'):
    """Datos exactos por píxel a través del vidrio: cada superficie emite su posición, su normal o su identidad.
    vidrio: materiales que refractan limpio; quitar: objetos que se ocultan."""
    estilo.preparar(sc, 1, escala); c, r = sc.cycles, sc.render; c.use_denoising = False; c.use_adaptive_sampling = False; c.pixel_filter_type = 'BOX'; r.filter_size = .01; c.sample_clamp_indirect = 0; c.sample_clamp_direct = 0
    c.max_bounces = 12; c.transmission_bounces = 12; sc.camera.data.dof.use_dof = False; sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0; oc = []
    for o in sc.objects:
        if o.type == 'LIGHT' or o in quitar: o.hide_render = True
    ids = {}; mats = [m for m in bpy.data.materials if m.users and m.use_nodes]
    for i, o in enumerate(x for x in sc.objects if x.type == 'MESH'): o.pass_index = i + 1; ids[o.name] = i + 1
    for modo in ('pos', 'nor', 'ide'):
        for m in mats:
            T = m.node_tree; N = T.nodes; sal = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
            if m in vidrio:
                b = N.get('_v') or N.new('ShaderNodeBsdfRefraction'); b.name = '_v'; b.inputs['Roughness'].default_value = 0; b.inputs['IOR'].default_value = 1.5; T.links.new(b.outputs[0], sal.inputs[0]); continue
            e = N.get('_e') or N.new('ShaderNodeEmission'); e.name = '_e'; x = N.get('_x') or N.new('ShaderNodeVectorMath'); x.name = '_x'; x.operation = 'ADD'; g = N.get('_g') or N.new('ShaderNodeNewGeometry'); g.name = '_g'
            if modo in ('pos', 'nor'):
                k = 10 if modo == 'pos' else 2; x.inputs[1].default_value = (k,) * 3; T.links.new(g.outputs['Position' if modo == 'pos' else 'Normal'], x.inputs[0]); T.links.new(x.outputs[0], e.inputs[0])
            else:
                q = N.new('ShaderNodeCombineColor'); oi = N.new('ShaderNodeObjectInfo'); dv = N.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = 100; T.links.new(oi.outputs['Object Index'], dv.inputs[0]); T.links.new(dv.outputs[0], q.inputs[0])
                if textura in N: T.links.new(N[textura].outputs[0], q.inputs[1]); T.links.new(N[textura].outputs['Alpha'], q.inputs[2])
                T.links.new(q.outputs[0], e.inputs[0])
            T.links.new(e.outputs[0], sal.inputs[0])
        exr(sc, False, '32'); sc.render.filepath = f'{ruta}-{modo}.exr'; bpy.ops.render.render(write_still=True)
    import json; json.dump(ids, open(f'{ruta}-ids.json', 'w')); print('datos listos', ids, flush=True)
