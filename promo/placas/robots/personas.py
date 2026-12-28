"""Dos personas de pie que trabajan con los brazos: una acerca las manos a la pieza y otra lleva una tableta.
  python personas.py <carpeta con los GLB de ara3d>     deja personas.blend aquí al lado (mismas fuentes que assets/personas)"""
import os, sys; AQ = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(AQ, '..', '..', '..', 'cinematics'); sys.path.insert(0, os.path.join(C, 'shared', 'personas'))
import bpy; from mathutils import Vector as V, Quaternion as Q, Matrix as M; import posar
from posar import brazo, gira
def mira(arm, meta):
    pb = arm.pose.bones
    for h, f in (('Neck', .45), ('Head', 1)):
        R = pb['Head'].matrix.to_3x3() @ arm.data.bones['Head'].matrix_local.to_3x3().inverted(); o = (pb['LeftEye'].matrix.translation + pb['RightEye'].matrix.translation) / 2
        q = Q().slerp((R @ V((0, -1, -.02))).rotation_difference(meta - o), f); b = pb[h]; p = b.matrix.translation.copy(); b.matrix = M.Translation(p) @ q.to_matrix().to_4x4() @ M.Translation(-p) @ b.matrix; bpy.context.view_layer.update()
LISTA = [('nadia', 'coloca', 'Idle', 24), ('luis', 'tableta', 'Idle', 50)]
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); sal = []
    for nom, pose, ac, cuadro in LISTA:
        for a in list(bpy.data.actions): bpy.data.actions.remove(a)
        arm, mal = posar.cargar(f'{sys.argv[1]}/{nom}.glb'); posar.accion(arm, ac, cuadro); h = arm.pose.bones['Hips'].matrix.translation; off = V((h.x, h.y, 0)); P = lambda x, y, z: V((x, -y, z)) + off
        if pose == 'coloca':
            gira(arm, 'Spine', (1, 0, 0), 9); gira(arm, 'Spine1', (1, 0, 0), 5)
            for L, s in ((True, 1), (False, -1)): brazo(arm, L, P(s * .115, .36, 1.115), P(s * .42, .02, .95), (-s * .28, -1, .10), (s, .15, .25), 14)
            mira(arm, P(.05, .75, 1.10))
        if pose == 'tableta':
            gira(arm, 'Spine', (1, 0, 0), 3); brazo(arm, True, P(.13, .30, 1.10), P(.40, -.05, .95), (-.75, -1, .10), (.25, -.15, -1), 20); brazo(arm, False, P(-.10, .30, 1.19), P(-.42, -.02, 1.0), (.45, -1, -.25), (-.35, 0, 1), 24); mira(arm, P(-.35, 1.2, 1.25))
        o = posar.hornear(arm, mal, f'{pose}_{nom}', off); posar.aligerar(o, 40000); o.data.name = o.name; o.use_fake_user = True; sal.append(o)
        for x in (arm, mal): bpy.data.objects.remove(x)
    bpy.data.orphans_purge(do_recursive=True); posar.achicar(1024); f = os.path.join(AQ, 'personas.blend'); bpy.data.libraries.write(f, set(sal), compress=True, fake_user=True); print(len(sal), 'personas', os.path.getsize(f) // 1024, 'KB', [tuple(round(x, 2) for x in o.dimensions) for o in sal])
main()
