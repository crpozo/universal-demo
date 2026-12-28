"""Dos personas sentadas que conversan, posadas para la placa conversa.  python gente.py <carpeta con los GLB de ara3d>   deja gente.blend aquí al lado
Cada una queda con el asiento en el origen y mirando a +Y. La mesa del diseño está a .72 m de alto y empieza a .30 m delante del asiento."""
import os, sys; AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQ, '..', '..', '..', 'shared', 'personas'))
import bpy, numpy as np; from mathutils import Vector as V, Quaternion as Q, Matrix as M; import posar
from posar import brazo, gira
def mira(arm, meta):
    pb = arm.pose.bones
    for h, f in (('Neck', .45), ('Head', 1)):
        R = pb['Head'].matrix.to_3x3() @ arm.data.bones['Head'].matrix_local.to_3x3().inverted(); o = (pb['LeftEye'].matrix.translation + pb['RightEye'].matrix.translation) / 2
        q = Q().slerp((R @ V((0, -1, -.02))).rotation_difference(meta - o), f); b = pb[h]; p = b.matrix.translation.copy(); b.matrix = M.Translation(p) @ q.to_matrix().to_4x4() @ M.Translation(-p) @ b.matrix; bpy.context.view_layer.update()
def junta(arm, L, dorso, f=.8):
    """Cierra el abanico de los dedos hacia el medio: la mano en reposo no los lleva abiertos."""
    import math; pb = arm.pose.bones; s = 'Left' if L else 'Right'; n = V(dorso).normalized(); d = lambda q: (lambda w: (w - n * w.dot(n)).normalized())(pb[f'{s}Hand{q}2'].matrix.translation - pb[f'{s}Hand{q}1'].matrix.translation)
    for q in ('Index', 'Ring', 'Pinky'): a, b = d(q), d('Middle'); gira(arm, f'{s}Hand{q}1', n, math.degrees(math.atan2(a.cross(b).dot(n), a.dot(b))) * f)
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); sal = []; ASI = .455
    for nom, pose, cuadro in (('carla', 'cliente', 12), ('luis', 'escucha', 20)):
        for a in list(bpy.data.actions): bpy.data.actions.remove(a)
        arm, mal = posar.cargar(f'{sys.argv[1]}/{nom}.glb'); posar.accion(arm, 'Sit idle (chair)', cuadro); dg = bpy.context.evaluated_depsgraph_get(); me = mal.evaluated_get(dg).to_mesh(); c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); h = arm.pose.bones['Hips'].matrix.translation.copy()
        z = c[(abs(c[:, 0] - h.x) < .16) & (abs(c[:, 1] - h.y) < .1)][:, 2].min() - ASI; off = V((h.x, h.y - .03, z)); P = lambda x, y, k: V((x, -y, k)) + off
        if pose == 'cliente':                                       # apenas inclinada, codos pegados y las dos manos alrededor de la taza (centro en y = .42)
            gira(arm, 'Spine', (1, 0, 0), 7); gira(arm, 'Spine1', (0, 0, 1), 4)
            for L, q in ((True, 1), (False, -1)): brazo(arm, L, P(q * .070, .338, .770), P(q * .27, -.04, .66), (-q * .20, -1, .02), (q, -.10, .40), 36); junta(arm, L, (q, -.10, .40))
            mira(arm, P(.0, 1.35, 1.14))
        else:                                                         # más inclinado hacia delante, antebrazos en la mesa; una mano en la libreta con el lápiz
            gira(arm, 'Spine', (1, 0, 0), 11); gira(arm, 'Spine1', (1, 0, 0), 3)
            brazo(arm, True, P(.13, .19, .585), P(.36, -.06, .70), (-.55, -1, -.15), (.15, 0, 1), 18)          # la otra mano descansa en el regazo, fuera de cuadro
            brazo(arm, False, P(-.165, .335, .764), P(-.31, -.02, .62), (.16, -1, -.09), (-.04, -.09, 1), 16); junta(arm, False, (-.04, -.09, 1)); mira(arm, P(.0, 1.35, 1.12))
        o = posar.hornear(arm, mal, f'{pose}_{nom}', off); posar.aligerar(o, 46000); o.data.name = o.name; o.use_fake_user = True; sal.append(o)
        for x in (arm, mal): bpy.data.objects.remove(x)
    bpy.data.orphans_purge(do_recursive=True); posar.achicar(1024); f = os.path.join(AQ, 'gente_v1.blend'); bpy.data.libraries.write(f, set(sal), compress=True, fake_user=True); print(len(sal), 'personas', os.path.getsize(f) // 1024, 'KB', [tuple(round(x, 2) for x in o.dimensions) for o in sal])
main()
