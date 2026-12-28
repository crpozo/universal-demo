"""Ejemplo mínimo y prueba de la técnica: bodegón con sol, cielo, dos esferas de color y una pantalla.
Uso:  python3 cinematics/shared/cola.py rapido -n ejemplo -- $PY cinematics/shared/ejemplo_placa.py [escala] [muestras]"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estilo, placa
esc, mu = (float(sys.argv[1]) if len(sys.argv) > 1 else .25), (int(sys.argv[2]) if len(sys.argv) > 2 else 32)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(n, c, r=.5, met=0, trans=0, em=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; I = m.node_tree.nodes['Principled BSDF'].inputs
    I['Base Color'].default_value = (*c, 1); I['Roughness'].default_value = r; I['Metallic'].default_value = met; I['Transmission Weight'].default_value = trans
    if em: I['Emission Color'].default_value = (*c, 1); I['Emission Strength'].default_value = em
    return m
def pon(m, forma='cube', **k):
    getattr(bpy.ops.mesh, f'primitive_{forma}_add')(**k); o = bpy.context.object; o.data.materials.append(m)
    if forma == 'uv_sphere': bpy.ops.object.shade_smooth()
    return o
blanco = mat('blanco', estilo.lin('#D8D6D0'), .5)
piso = pon(blanco, 'plane', size=30); fondo = pon(blanco, 'cube', location=(0, 5, 2), scale=(12, .1, 3))
caja = pon(mat('grafito', estilo.GRAFITO, .3), location=(-1.4, .6, .5), scale=(.5, .5, .5), rotation=(0, 0, .5)); bola = pon(mat('cromo', (.8, .8, .8), .08, 1), 'uv_sphere', segments=64, ring_count=32, radius=.6, location=(.1, 1.2, .6))
vid = pon(mat('vidrio', (.95, .98, 1), .02, 0, 1), 'uv_sphere', segments=64, ring_count=32, radius=.45, location=(1.3, .1, .45))
amb = pon(mat('ambar', estilo.AMBAR, .5, em=12), 'uv_sphere', radius=.16, location=(-.5, -.5, .16)); azu = pon(mat('azul', estilo.AZUL, .5, em=20), 'uv_sphere', radius=.16, location=(2.2, .8, .16))
bpy.ops.object.light_add(type='SUN', rotation=(.9, .2, .8)); sol = bpy.context.object; sol.data.energy = 2.5; sol.data.angle = .03
sc.world = bpy.data.worlds.new('m'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .62, .8, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = .5
bpy.ops.object.camera_add(location=(0, -6.5, 2.1), rotation=(math.radians(77), 0, 0)); cam = bpy.context.object; cam.data.lens = 40; estilo.con_margen(cam)
estilo.preparar(sc, mu, esc)
placa.grupos(sc, {'sol': [sol], 'ambar': [amb], 'azul': [azu]}, mundo='cielo')
if __name__ == '__main__': placa.sacar(sc, cam, 'renders/banco/placa.exr', mascaras={'caja': [caja], 'bola': [bola]}, transparentes=[vid], crudo=True)
