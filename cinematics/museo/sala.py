"""Sala del museo: geometría, luz y horneado con Cycles.

  sala.py hornear [luz] [muestras] [escala]   mapas de irradiancia por superficie, uno por luz: cielo, foso, anillo, relleno
  sala.py vista   [muestras] [escala]         foto de control desde el centro, para comparar con la referencia

Metros, Z hacia arriba, ojo en el centro. La obra k mira al centro desde el ángulo k·60° (hacia la derecha).
Las medidas de aquí y las de src/museo/sala/sala.js deben coincidir."""
import bpy, sys, math, os, time, warnings; warnings.filterwarnings('ignore')
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); SAL = os.path.join(os.path.dirname(AQUI), 'renders', 'museo'); os.makedirs(SAL, exist_ok=True)
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'shared'))

A, P = 6.5, 12                       # muro: hexágono muy redondeado (distancia al centro de cada lado y dureza)
H, HM = 3.60, 3.84                   # sofito y fondo del foso de luz
FOSO = .16                           # separación entre el sofito y el muro
RL, HL = 5.03, 3.66                  # anillo de luz: radio, y altura del segundo sofito
RC, HV = 4.79, 3.88                  # claraboya: radio y altura del vidrio
ZOC = .035                           # zócalo
W, HP, Y0, D = 6.4, 2.95, .31, 6.1   # obra activa con marco
DR, ER = 6.2, .97                    # en reposo: distancia y escala
OJO = 1.46
SOL = (.35, .5, .79)

def rm(t):
    """Radio del muro en el ángulo t."""
    s = 0
    for k in range(6): s = s + np.maximum(0, np.cos(t - k * math.pi / 3)) ** P
    return A / s ** (1 / P)

def mat(n, c=(0, 0, 0), r=1, e=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs
    b['Base Color'].default_value = (*c, 1); b['Roughness'].default_value = r
    if r >= 1: b['Specular IOR Level'].default_value = 0
    if e: b['Emission Color'].default_value = (*e, 1); b['Emission Strength'].default_value = 1
    return m

def rejilla(n, f, nu, nv, m, uv=None):
    """Superficie f(u,v)->(x,y,z) con su mapa en 0..1."""
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); p = np.stack(np.broadcast_arrays(*f(u, v)), -1).reshape(-1, 3)
    i = np.arange(nv)[:, None] * (nu + 1) + np.arange(nu)[None]; c = np.stack([i, i + 1, i + nu + 2, i + nu + 1], -1).reshape(-1, 4)
    a = p[c[len(c) // 2 + nu // 3]]; q = np.cross(a[1] - a[0], a[3] - a[0])           # la normal mira hacia dentro de la sala: el horneado la usa
    if (q * (np.array([0, 0, 1.5]) - a[0])).sum() < 0: c = c[:, ::-1]
    d = bpy.data.meshes.new(n); d.from_pydata(p.tolist(), [], c.tolist()); d.materials.append(m)
    q = np.stack((uv or (lambda u, v: (u, v)))(u, v), -1).reshape(-1, 2); d.uv_layers.new(name='luz').data.foreach_set('uv', q[c.ravel()].ravel().astype(np.float32))
    d.shade_smooth(); o = bpy.data.objects.new(n, d); bpy.context.scene.collection.objects.link(o); return o

def polar(r, z):
    def f(u, v):
        t = u * math.tau; q = r(t, v) if callable(r) else r; return q * np.sin(t), q * np.cos(t), (z(v) if callable(z) else z)
    return f

def caja(n, dim, pos, giro, m):
    x, y, z = (d / 2 for d in dim); v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    d = bpy.data.meshes.new(n); d.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); d.materials.append(m)
    o = bpy.data.objects.new(n, d); o.location = pos; o.rotation_euler = (0, 0, giro); bpy.context.scene.collection.objects.link(o); return o

def construir(luces=('cielo', 'foso', 'anillo', 'relleno'), prueba=False, activo=0):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    yeso = mat('yeso', (.76, .705, .675)); techo = mat('techo', (.76, .715, .69)); piso = mat('piso', (.44, .415, .40), .28 if prueba else 1); negro = mat('negro', (.012, .012, .013), .4 if prueba else 1); metal = mat('metal', (.10, .105, .115))
    o = {}
    o['muro'] = rejilla('muro', polar(lambda t, v: rm(t), lambda v: v * HM), 720, 24, yeso)
    o['piso'] = rejilla('piso', lambda u, v: (lambda t, r: (r * np.sin(t), r * np.cos(t), 0))(u * math.tau, v * rm(u * math.tau)), 360, 24, piso,
                        uv=lambda u, v: (v * rm(u * math.tau) * np.sin(u * math.tau) / 14.4 + .5, v * rm(u * math.tau) * np.cos(u * math.tau) / 14.4 + .5))
    o['sofito1'] = rejilla('sofito1', polar(lambda t, v: RL + v * (rm(t) - FOSO - RL), H), 720, 8, techo)
    o['sofito2'] = rejilla('sofito2', polar(lambda t, v: RC + v * (RL - RC), HL), 720, 2, techo)
    o['tiro'] = rejilla('tiro', polar(RC, lambda v: HL + v * (HV - HL)), 720, 6, techo)
    rejilla('zocalo', polar(lambda t, v: rm(t) - .012, lambda v: v * ZOC), 360, 1, negro)
    rejilla('canto', polar(lambda t, v: rm(t) - FOSO, lambda v: H + v * (HM - H)), 720, 1, techo)
    rejilla('fondo', polar(lambda t, v: rm(t) - FOSO * (1 - v), HM), 720, 1, techo)
    if 'foso' in luces: rejilla('led foso', polar(lambda t, v: rm(t) - FOSO + .006, lambda v: 3.675 + v * .05), 720, 1, mat('foso', e=(9, 7.6, 6.2)))
    if 'anillo' in luces: rejilla('led anillo', polar(RL - .002, lambda v: 3.612 + v * .038), 720, 1, mat('anillo', e=(5, 4.5, 4.0)))
    rejilla('canto anillo', polar(RL, lambda v: H + v * (HL - H)), 720, 1, techo)
    for k in range(18):
        t = k * math.tau / 18; caja('montante', (.06, RC - .9, .16), (math.sin(t) * (RC + .9) / 2, math.cos(t) * (RC + .9) / 2, HV + .09), -t, metal)
    for r in (.9, 2.85): rejilla('aro', polar(r, lambda v: HV + .01 + v * .16), 180, 1, metal); rejilla('aro', polar(lambda t, v: r + v * .06, HV + .01), 180, 1, metal)
    for k in range(6):
        t = k * math.pi / 3; ac = k == activo; d, e = (D, 1) if ac else (DR, ER); c = Y0 + HP / 2
        caja('obra', (W * e, .08, HP * e), (math.sin(t) * (d + .04), math.cos(t) * (d + .04), c), -t, negro)
        if prueba:
            m = mat('imagen'); T = m.node_tree; i = T.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(SAL, f'prueba{k}.png'), check_existing=True); b = T.nodes['Principled BSDF'].inputs
            T.links.new(i.outputs[0], b['Emission Color']); b['Emission Strength'].default_value = 1
            rejilla('imagen', lambda u, v: ((lambda x, y: (x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t), c + (v - .5) * 2.82 * e))((u - .5) * 6.27 * e, d - .002)), 1, 1, m)
    if 'relleno' in luces:            # luz de fotógrafo: una esfera grande y suave en el centro, que no se ve
        l = bpy.data.lights.new('relleno', 'POINT'); l.shadow_soft_size = 1.0; l.energy = 160; q = bpy.data.objects.new('relleno', l); q.location = (0, 0, 2.3); sc.collection.objects.link(q)
    w = bpy.data.worlds.new('cielo'); sc.world = w; w.use_nodes = True; T = w.node_tree; bg = T.nodes['Background']
    if 'cielo' in luces:
        i = T.nodes.new('ShaderNodeTexEnvironment'); i.image = bpy.data.images.load(os.path.join(SAL, 'cielo_luz.exr')); T.links.new(i.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1
        l = bpy.data.lights.new('portal', 'AREA'); l.shape = 'DISK'; l.size = RC * 2; l.cycles.is_portal = True; q = bpy.data.objects.new('portal', l); q.location = (0, 0, HV + .3); sc.collection.objects.link(q)
    else: bg.inputs[1].default_value = 0
    return sc, o

def cycles(sc, n):
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = n; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 10; c.diffuse_bounces = 10; c.glossy_bounces = 3; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 0

MAPAS = {'muro': (3072, 256), 'piso': (512, 512), 'sofito1': (1024, 64), 'sofito2': (512, 16), 'tiro': (512, 32)}

def hornear(luz, n, esc):
    sc, o = construir((luz,), activo=-1); cycles(sc, n)
    for k, ob in o.items():
        t = time.time(); w, h = (max(8, round(x * esc)) for x in MAPAS[k]); im = bpy.data.images.new(k, w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'
        for s in ob.data.materials[0].node_tree.nodes: s.select = False
        T = ob.data.materials[0].node_tree; q = T.nodes.new('ShaderNodeTexImage'); q.image = im; T.nodes.active = q; q.select = True
        for x in sc.objects: x.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=6, use_clear=True)
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., :3]; np.save(os.path.join(SAL, f'{luz}_{k}.npy'), a.astype(np.float32)); T.nodes.remove(q)
        print(f'{luz} {k} {w}x{h} media {a.mean((0, 1)).round(3)} en {time.time() - t:.0f} s, {w * h * n / (time.time() - t) / 1e6:.2f} M/s', flush=True)

def vista(n, esc, giro=0):
    sc, o = construir(prueba=True); cycles(sc, n); r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = round(1672 * esc), round(941 * esc), 100
    c = bpy.data.cameras.new('ojo'); q = bpy.data.objects.new('ojo', c); q.location = (0, 0, OJO); q.rotation_euler = (math.pi / 2, 0, -giro * math.pi / 3); c.sensor_width = 36; c.angle = math.radians(91); sc.collection.objects.link(q); sc.camera = q
    r.image_settings.file_format = 'OPEN_EXR'; sc.view_settings.view_transform = 'Raw'; r.filepath = os.path.join(SAL, 'vista.exr'); t = time.time(); bpy.ops.render.render(write_still=True); print('vista', round(time.time() - t), 's')

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'hornear':
        for l in ('relleno', 'cielo', 'foso', 'anillo') if a[1] == 'todo' else a[1].split(','): hornear(l, int(a[2]), float(a[3]))
    else: vista(int(a[1]), float(a[2]))
