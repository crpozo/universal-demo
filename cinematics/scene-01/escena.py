"""Obra 01, Sin IA. Uso: python escena.py [--modo gris|luz|placa] [--escala .3] [--m 16] [--cam a]
luz: PNG de prueba con trazos. placa: EXR por grupos de luz, cámara y mapa del sol en renders/scene-01/ (sufijo _p si escala < 1)."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
import rutas, placa
D = carpeta('scene-01'); modo = arg('modo', 'gris'); esc = float(arg('escala', .3)); m = int(arg('m', 12)); suf = '' if esc >= 1 else '_p'
mod, ofi = oficina(estado='caos', detalle='alto', luz='atardecer'); sc = bpy.context.scene
CAMS = {'a': ((1.5, -17, 12.5), (.6, 1.2, 0), 38), 'b': ((-11, -15.5, 11), (0, 1.0, .3), 40), 'c': ((6, -15.8, 11.2), (.1, .7, .3), 40), 'd': ((4, -14.5, 10.6), (.0, .9, .3), 38)}
p, q, l = CAMS[arg('cam', 'c')]; cam = camara(p, q, l)
if ofi:
    for o in ofi['luces'].objects: grupo_luz(o, o.lightgroup or 'artificial')
if mod is None:
    sol(rot=(.95, .25, .9)); cielo((.62, .72, .9), .35)
    for x in (-6, 1, 7): area((x, 2, 6.5), (x, 2, 0), 4, 130, (1, .93, .84))
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name == 'pantalla': grupo_luz(o, 'pantallas')
def ventanales(lejos=19, vano=2.7, pilar=1.7, alto=15):
    """Fachada que solo proyecta sombra: parte el sol en franjas largas, como un ventanal alto, y da claroscuro al piso."""
    s = next(o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'); d = -(s.matrix_world.to_3x3() @ V((0, 0, -1))); a = math.atan2(d.y, d.x); u, w = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)); v = []; f = []
    def paño(x0, x1, z0, z1): b = len(v); v.extend([tuple(u * lejos + w * x + V((0, 0, z))) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]); f.append((b, b + 1, b + 2, b + 3))
    x = -24.0
    while x < 24: paño(x, x + pilar, 0, alto); x += pilar + vano
    paño(-24, 24, 8.6, 9.2); d = bpy.data.meshes.new('ventanales'); d.from_pydata(v, [], f); o = bpy.data.objects.new('ventanales', d); sc.collection.objects.link(o)
    o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False; return o
gobo = ventanales()
estilo.preparar(sc, m, esc)
giro_sol = float(arg('giro', 1.4))
if modo == 'sol_b':
    # Segundo sol, girado un poco y sin ninguna otra luz: fundirlo con el primero mueve las sombras como si pasara una nube.
    from mathutils import Euler
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            if o.data.type == 'SUN': o.rotation_euler = (Euler((0, 0, math.radians(giro_sol))).to_matrix() @ Euler((math.radians(giro_sol * .35), 0, 0)).to_matrix() @ o.rotation_euler.to_matrix()).to_euler()
            else: o.hide_render = True
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0
if modo == 'gris': gris()
elif modo not in ('sol_b', 'z'):
    for k, T in enumerate(rutas.TRAZOS):
        C = curva(T, 420); s = np.linspace(0, 1, len(C)); br = np.clip(s / .04, 0, 1) * np.clip((rutas.APAGA[k] - s) / .28, 0, 1) ** 1.3
        corriente(C, rutas.GRUPOS, desfase=[0, 3, 6, 8][k], radio=.0095, color=(1, .40, .07), fuerza=9, brillo=br, tramos=12, prefijo='trazo', hilos=2, abre=.045, vueltas=5)
def vidrios(): return [o for o in ofi['objetos']['vidrios'].objects if o.data.name.startswith(('of_cristales', 'of_ventanas'))] if ofi else [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0].name.startswith('vidrio')]
def fondo(c, ancho, alto, sin_vidrio):
    """Pase de profundidad de una muestra desde la cámara c."""
    r, cy = sc.render, sc.cycles; g = (sc.camera, r.resolution_x, r.resolution_y, cy.samples, cy.use_denoising, cy.pixel_filter_type, cy.filter_width, cy.max_bounces, cy.use_adaptive_sampling); xs = [x for x in placa._objetos(vidrios()) if x.visible_camera] if sin_vidrio else []
    for x in xs: x.visible_camera = False
    sc.camera = c; r.resolution_x, r.resolution_y = ancho, alto; cy.samples, cy.use_denoising, cy.pixel_filter_type, cy.filter_width, cy.max_bounces, cy.use_adaptive_sampling = 1, False, 'BOX', .01, 0, False
    vl = bpy.context.view_layer; vl.use_pass_z = True; f = f'{D}/_z.exr'; placa._exr_salida(sc, f); bpy.ops.render.render(write_still=True); e = placa.leer_exr(f); z = next(v for k, v in e.items() if k.endswith(('Depth', '.Z')) or k == 'Z'); os.remove(f); vl.use_pass_z = False
    for x in xs: x.visible_camera = True
    sc.camera, r.resolution_x, r.resolution_y, cy.samples, cy.use_denoising, cy.pixel_filter_type, cy.filter_width, cy.max_bounces, cy.use_adaptive_sampling = g; return np.minimum(z, 1e4).astype(np.float32)
def mapa_sol(ruta, lado=30, pix=1500):
    """Profundidad vista desde el sol, sin vidrios: dice qué hojas y qué parte del piso reciben luz directa."""
    s = max((o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'), key=lambda o: o.data.energy); d = (s.matrix_world.to_3x3() @ V((0, 0, -1))).normalized()
    c = bpy.data.cameras.new('desde_sol'); c.type = 'ORTHO'; c.ortho_scale = lado; c.clip_end = 300; o = bpy.data.objects.new('desde_sol', c); sc.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('-Z', 'Y'); o.location = V((0, 0, 1)) - d * 60; bpy.context.view_layer.update()
    gobo.visible_camera = True; z = fondo(o, pix, pix, True); gobo.visible_camera = False; W = np.array(o.matrix_world.inverted()); k = pix / lado; M = np.array([W[0] * k + [0, 0, 0, pix / 2], -W[1] * k + [0, 0, 0, pix / 2], -W[2]])
    np.savez_compressed(ruta, z=z, matriz=M, dir=np.array(d), con_vidrio=fondo(cam, sc.render.resolution_x, sc.render.resolution_y, False))
if modo in ('gris', 'luz'): sacar(f"{D}/{modo}_{arg('cam', 'c')}.png")
elif modo == 'z':
    # Rehace solo las profundidades (con perfiles, sin cristales) y las cambia dentro de las placas ya hechas.
    mapa_sol(f'{D}/sol{suf}.npz'); z = fondo(cam, sc.render.resolution_x, sc.render.resolution_y, True); per = [o for o in ofi['objetos']['vidrios'].objects if o not in vidrios()]
    for o in per: o.visible_camera = False
    z0 = fondo(cam, sc.render.resolution_x, sc.render.resolution_y, True); perfil = z < z0 - .01            # solo se tocan los pixeles de los perfiles: las personas de la placa son de otra versión
    for n in ('placa', 'placa_b'):
        r = f'{D}/{n}{suf}.exr'
        if os.path.exists(r): e = placa.leer_exr(r); e['z'] = np.where(perfil, np.minimum(z, e['z']), e['z']); placa.guardar_exr(r, e)
    print('profundidad lista', z.min(), np.median(z))
elif modo == 'sol_b': placa.sacar(sc, cam, f'{D}/placa_b{suf}.exr', transparentes=vidrios(), camara=f'{D}/camara_b{suf}.json', mascaras={n: [ofi['objetos'][n]] for n in ('plantas', 'pantallas', 'personas')})
else:
    mapa_sol(f'{D}/sol{suf}.npz')
    placa.sacar(sc, cam, f'{D}/placa{suf}.exr', transparentes=vidrios() if ofi else vidrios(), camara=f'{D}/camara{suf}.json')
