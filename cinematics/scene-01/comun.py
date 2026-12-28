"""Herramientas de Blender que comparten las obras 01, 02 y 06: oficina (real o provisional), tubos de luz por tramos, pases y pruebas."""
import os, sys, math, json, time
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, 'shared'))
import bpy, numpy as np
from mathutils import Vector as V, Matrix
import estilo
bpy.ops.wm.read_factory_settings(use_empty=True)       # sin esto quedan el cubo, la lámpara y la cámara de fábrica

def carpeta(n):
    d = os.path.join(estilo.RENDERS, n); os.makedirs(d, exist_ok=True); return d

def provisional():
    """Oficina de relleno: la del benchmark sin papeles, trazos ni luces."""
    os.environ['BENCH_OUT'] = carpeta('scene-01'); av, sys.argv = sys.argv, ['x']
    s = open(os.path.join(RAIZ, 'shared', 'referencia_bench.py')).read()
    s = s[:s.index("s=bpy.data.lights.new('sol'")]; a = s.index('for i in range(260)'); b = s.index('for i in range(60)'); s = s[:a] + s[b:]
    s = s[:s.index('for k in range(4):\n    c=bpy.data.curves')]; exec(compile(s, 'bench', 'exec'), {'__name__': 'bench'}); sys.argv = av
    return None

def oficina(**k):
    """La de shared/oficina.py si existe; si no, la provisional. Devuelve (módulo, diccionario) o (None, None)."""
    try: import oficina as m
    except ImportError: provisional(); return None, None
    return m, m.construir(**k)

# ---------- curvas ----------
def curva(P, n=200, cerrada=False):
    """Catmull-Rom centrípeta por los puntos P, remuestreada a n puntos con paso uniforme."""
    P = np.asarray(P, float); E = np.vstack([P[-1:], P, P[:2]]) if cerrada else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(E) - 2):
        p0, p1, p2, p3 = E[i - 1:i + 3]; t0 = 0; t1 = t0 + max(1e-6, np.linalg.norm(p1 - p0)) ** .5; t2 = t1 + max(1e-6, np.linalg.norm(p2 - p1)) ** .5; t3 = t2 + max(1e-6, np.linalg.norm(p3 - p2)) ** .5
        t = np.linspace(t1, t2, 40, endpoint=False)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1; a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2; a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2; b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3; o.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    C = np.vstack(o + [E[-2:-1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, C[:, k]) for k in range(3)], 1)

def marcos(C):
    """Tangente, lateral y normal a lo largo de una curva, sin giros bruscos."""
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(T, [0, 0, 1.]); m = np.linalg.norm(S, axis=1, keepdims=True); S /= np.maximum(m, 1e-6); return T, S, np.cross(S, T)

# ---------- luz por tramos ----------
_mats = {}
def mat_luz(color, fuerza):
    """Emisor que deja pasar la luz: los tramos vecinos se superponen y suman, sin costuras. La fuerza va en el atributo 'peso'."""
    k = (tuple(color), fuerza)
    if k in _mats: return _mats[k]
    M = bpy.data.materials.new('luz'); M.use_nodes = True; N = M.node_tree; N.nodes.clear(); o = N.nodes.new('ShaderNodeOutputMaterial'); s = N.nodes.new('ShaderNodeAddShader'); t = N.nodes.new('ShaderNodeBsdfTransparent'); e = N.nodes.new('ShaderNodeEmission'); a = N.nodes.new('ShaderNodeAttribute'); m = N.nodes.new('ShaderNodeMath')
    a.attribute_name = 'peso'; m.operation = 'MULTIPLY'; m.inputs[1].default_value = fuerza / 2; e.inputs[0].default_value = (*color, 1)
    N.links.new(a.outputs['Fac'], m.inputs[0]); N.links.new(m.outputs[0], e.inputs[1]); N.links.new(e.outputs[0], s.inputs[0]); N.links.new(t.outputs[0], s.inputs[1]); N.links.new(s.outputs[0], o.inputs[0])
    try: M.cycles.emission_sampling = 'FRONT_BACK'
    except Exception: pass
    _mats[k] = M; return M

def tubo(C, radio, color, fuerza, perfil=None, lados=8, nombre='luz'):
    """Tubo a lo largo de C (n×3). perfil: fuerza relativa por punto; donde vale 0 no hay geometría."""
    n = len(C); w = np.ones(n) if perfil is None else np.asarray(perfil, float); viv = np.nonzero(w > 0)[0]
    if len(viv) < 2: return None
    a, b = max(0, viv[0] - 1), min(n, viv[-1] + 2); T, S, U = marcos(C); C, S, U, w = C[a:b], S[a:b], U[a:b], w[a:b]; r = radio[a:b] if np.ndim(radio) else np.full(len(C), radio); q = np.arange(lados) / lados * 2 * np.pi
    v = (C[:, None] + r[:, None, None] * (np.cos(q)[None, :, None] * S[:, None] + np.sin(q)[None, :, None] * U[:, None])).reshape(-1, 3); m = len(C)
    f = [(i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j) for i in range(m - 1) for j in range(lados)]
    d = bpy.data.meshes.new(nombre); d.from_pydata(v.tolist(), [], f); d.shade_smooth(); at = d.attributes.new('peso', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.repeat(w, lados).astype(np.float32)); d.materials.append(mat_luz(color, fuerza))
    o = bpy.data.objects.new(nombre, d); bpy.context.scene.collection.objects.link(o); o.visible_shadow = False; return o

def corriente(C, grupos, desfase=0, radio=.02, color=estilo.AZUL, fuerza=20, brillo=None, tramos=None, prefijo='flujo', hilos=1, abre=.05, vueltas=1.5, resplandor=0., ancho_res=.03):
    """Corriente de luz repartida en `grupos` grupos de luz cíclicos ('flujo_00'...). Cada tramo es una ventana triangular; juntas suman 1.
    La composición la anima con pesos por grupo: pulso(g/grupos - fase)."""
    n = len(C); J = tramos or grupos; s = np.linspace(0, 1, n) * J - .5; br = np.ones(n) if brillo is None else np.asarray(brillo); T, S, U = marcos(C)
    for h in range(hilos):
        q = 2 * np.pi * (h / hilos + vueltas * np.linspace(0, 1, n)); D = C + (abre * (np.cos(q)[:, None] * S + np.sin(q)[:, None] * U) if hilos > 1 else 0)
        for j in range(J):
            w = np.clip(1 - np.abs(s - j), 0, 1)
            if j == 0: w = np.where(s < 0, 1, w)
            if j == J - 1: w = np.where(s > J - 1, 1, w)
            o = tubo(D, radio * (1 + .012 * (j % 2)), color, fuerza, w * br)
            if o: grupo_luz(o, f'{prefijo}_{(j + desfase) % grupos:02d}')
            if resplandor and h == 0:                                        # emisor invisible y más ancho: ilumina mesa y piso sin engrosar el hilo
                o = tubo(C, ancho_res, color, resplandor, w * br, lados=6)
                if o: o.visible_camera = o.visible_glossy = o.visible_transmission = False; grupo_luz(o, f'{prefijo}_{(j + desfase) % grupos:02d}')

def grupo_luz(o, g):
    vl = bpy.context.view_layer
    if g not in [x.name for x in vl.lightgroups]: vl.lightgroups.add(name=g)
    o.lightgroup = g

# ---------- render ----------
def camara(pos, mira, lente=38, foco=None, f=2.8, inclina=0):
    d = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', d); bpy.context.scene.collection.objects.link(o); o.location = pos; q = (V(mira) - V(pos)).to_track_quat('-Z', 'Y'); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q; d.lens = lente; d.clip_end = 2000; estilo.con_margen(o)
    if foco: d.dof.use_dof = True; d.dof.focus_distance = foco; d.dof.aperture_fstop = f
    bpy.context.scene.camera = o; bpy.context.view_layer.update(); return o

def arg(n, d=None):
    a = sys.argv; return a[a.index('--' + n) + 1] if '--' + n in a else d

def pases():
    vl = bpy.context.view_layer; vl.use_pass_z = True; vl.cycles.denoising_store_passes = True

def sacar(ruta, exr=False):
    """Render a PNG (prueba) o EXR multicapa (placa). Devuelve segundos."""
    sc = bpy.context.scene; im = sc.render.image_settings
    if exr:
        try: im.media_type = 'MULTI_LAYER_IMAGE'
        except Exception: pass
        im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'ZIP'; pases()
    else:
        try: im.media_type = 'IMAGE'
        except Exception: pass
        im.file_format = 'PNG'; im.color_mode = 'RGB'
    sc.render.filepath = ruta; t = time.time(); bpy.ops.render.render(write_still=True); t = time.time() - t; print(f'RENDER {os.path.basename(ruta)} {sc.render.resolution_x}x{sc.render.resolution_y} {sc.cycles.samples} m {t:.1f} s', flush=True); return t

def gris():
    """Todo en arcilla, para juzgar encuadre y masas."""
    M = bpy.data.materials.new('arcilla'); M.use_nodes = True; b = M.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.5, .5, .5, 1); b.inputs['Roughness'].default_value = .9; bpy.context.view_layer.material_override = M

def sol(rot=None, hacia=None, fuerza=4.5, angulo=.01, color=(1, .82, .6), grupo='sol'):
    l = bpy.data.lights.new('sol', 'SUN'); l.energy = fuerza; l.angle = angulo; l.color = color; o = bpy.data.objects.new('sol', l); bpy.context.scene.collection.objects.link(o)
    if hacia is not None: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = V(hacia).to_track_quat('-Z', 'Y')
    else: o.rotation_euler = rot
    grupo_luz(o, grupo); return o

def cielo(color, fuerza, grupo='cielo'):
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*color, 1); w.node_tree.nodes['Background'].inputs[1].default_value = fuerza
    vl = bpy.context.view_layer
    if grupo not in [x.name for x in vl.lightgroups]: vl.lightgroups.add(name=grupo)
    w.lightgroup = grupo; return w

def area(pos, mira, tam, fuerza, color=(1, 1, 1), grupo='areas', tam_y=None):
    l = bpy.data.lights.new('area', 'AREA'); l.energy = fuerza; l.size = tam; l.color = color
    if tam_y: l.shape = 'RECTANGLE'; l.size_y = tam_y
    o = bpy.data.objects.new('area', l); o.location = pos; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (V(mira) - V(pos)).to_track_quat('-Z', 'Y'); bpy.context.scene.collection.objects.link(o); grupo_luz(o, grupo); return o

# ---------- mapa de profundidad visto desde el sol, para objetos que se dibujan en la composición ----------
def fondo(sc, c, ancho, alto, ocultar=()):
    """Profundidad con una muestra desde la cámara c, sin los objetos de `ocultar`."""
    import placa
    r, cy = sc.render, sc.cycles; A = ('samples', 'use_denoising', 'pixel_filter_type', 'filter_width', 'max_bounces', 'use_adaptive_sampling'); g = [getattr(cy, a) for a in A]; h = (sc.camera, r.resolution_x, r.resolution_y); xs = [x for x in placa._objetos(list(ocultar)) if x.visible_camera]
    for x in xs: x.visible_camera = False
    sc.camera = c; r.resolution_x, r.resolution_y = ancho, alto
    for a, v in zip(A, (1, False, 'BOX', .01, 0, False)): setattr(cy, a, v)
    vl = bpy.context.view_layer; vl.use_pass_z = True; f = os.path.join(estilo.RENDERS, f'_z{os.getpid()}.exr'); placa._exr_salida(sc, f); bpy.ops.render.render(write_still=True); z = next(v for k, v in placa.leer_exr(f).items() if k.endswith(('Depth', '.Z')) or k == 'Z'); os.remove(f); vl.use_pass_z = False
    for x in xs: x.visible_camera = True
    for a, v in zip(A, g): setattr(cy, a, v)
    sc.camera, r.resolution_x, r.resolution_y = h; return np.minimum(z, 1e4).astype(np.float32)

def mapa_sol(sc, ruta, ocultar=(), lado=30, pix=1500, centro=(0, 0, 1)):
    """Guarda en ruta .npz lo que ve el sol (matriz de mundo a pixel, profundidad y dirección). Lo lee papeles.Pintor."""
    s = next(o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'); d = (s.matrix_world.to_3x3() @ V((0, 0, -1))).normalized()
    c = bpy.data.cameras.new('desde_sol'); c.type = 'ORTHO'; c.ortho_scale = lado; c.clip_end = 1500; o = bpy.data.objects.new('desde_sol', c); sc.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('-Z', 'Y'); o.location = V(centro) - d * 500; bpy.context.view_layer.update()
    z = fondo(sc, o, pix, pix, ocultar); W = np.array(o.matrix_world.inverted()); k = pix / lado; np.savez_compressed(ruta, z=z, matriz=np.array([W[0] * k + [0, 0, 0, pix / 2], -W[1] * k + [0, 0, 0, pix / 2], -W[2]]), dir=np.array(d)); bpy.data.objects.remove(o)
