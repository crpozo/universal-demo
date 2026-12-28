"""Arma assets/recursos.blend con las plantas de Poly Haven (CC0) ya decodificadas.  python convertir.py <carpeta con los GLB sin meshopt>"""
import bpy, sys, os
bpy.ops.wm.read_factory_settings(use_empty=True); sal = []
for n, sale in (('plant.floor-02', 'planta_baja'), ('plant.floor-tall', 'planta_alta'), ('plant.table', 'planta_mesa')):
    a = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{sys.argv[1]}/{n}.glb'); ms = [o for o in set(bpy.data.objects) - a if o.type == 'MESH']; bpy.context.view_layer.update()
    for o in ms: m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world.identity()
    with bpy.context.temp_override(active_object=ms[0], selected_editable_objects=ms, selected_objects=ms): bpy.ops.object.join()
    o = ms[0]; z = min(v.co.z for v in o.data.vertices); cx = sum(v.co.x for v in o.data.vertices) / len(o.data.vertices); cy = sum(v.co.y for v in o.data.vertices) / len(o.data.vertices)
    from mathutils import Matrix; o.data.transform(Matrix.Translation((-cx, -cy, -z))); o.name = o.data.name = sale; sal.append(o); print(sale, len(o.data.polygons), [round(x, 2) for x in o.dimensions])
for i in bpy.data.images:
    if i.size[0] and i.name.startswith('potted'):
        i.scale(512, 512) if ('nor' in i.name or 'rough' in i.name or 'potted_plant_04' in i.name) else None; i.pack()
bpy.data.libraries.write(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'recursos.blend'), set(sal), compress=True, fake_user=True)
