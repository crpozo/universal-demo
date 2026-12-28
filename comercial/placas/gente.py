"""Dos personas sentadas que conversan, posadas para la placa conversa.  python gente.py <carpeta con los GLB de ara3d>   deja gente.blend aquí al lado
Cada una queda con el asiento en el origen y mirando a +Y. La mesa del diseño está a .72 m de alto y empieza a .30 m delante del asiento."""
import os, sys, math; AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQ, '..', '..', '..', 'shared', 'personas'))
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
    for nom, pose, cuadro in (('mei', 'cliente', 12), ('luis', 'escucha', 20)):
        for a in list(bpy.data.actions): bpy.data.actions.remove(a)
        arm, mal = posar.cargar(f'{sys.argv[1]}/{nom}.glb'); posar.accion(arm, 'Sit idle (chair)', cuadro); dg = bpy.context.evaluated_depsgraph_get(); me = mal.evaluated_get(dg).to_mesh(); c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); h = arm.pose.bones['Hips'].matrix.translation.copy()
        z = c[(abs(c[:, 0] - h.x) < .16) & (abs(c[:, 1] - h.y) < .1)][:, 2].min() - ASI; off = V((h.x, h.y - .03, z)); P = lambda x, y, k: V((x, -y, k)) + off
        if pose == 'cliente':                                       # apenas inclinada, brazos abajo: de ella solo se ve el torso
            gira(arm, 'Spine', (1, 0, 0), 7); gira(arm, 'Spine1', (0, 0, 1), 4)
            for L, q in ((True, 1), (False, -1)): brazo(arm, L, P(q * .085, .235, .560), P(q * .27, -.08, .70), (-q * .35, -1, -.10), (q * .15, 0, 1), 18)      # manos en el regazo, bajo la mesa
            mira(arm, P(.0, 1.35, 1.14))
        else:                                                         # más inclinado hacia delante, antebrazos en la mesa; una mano en la libreta con el lápiz
            gira(arm, 'Spine', (1, 0, 0), 11); gira(arm, 'Spine1', (1, 0, 0), 3)
            brazo(arm, True, P(.13, .19, .585), P(.36, -.06, .70), (-.55, -1, -.15), (.15, 0, 1), 18)          # la otra mano descansa en el regazo, fuera de cuadro
            # la derecha escribe: apoyada sobre el canto, dedos recogidos; el bolígrafo pasa entre pulgar e índice y descansa junto al nudillo. (En posar.brazo la curva positiva abre los dedos hacia el dorso: aquí va negativa)
            FD, DO = (.40, -1, -.10), (-.50, -.05, .86); brazo(arm, False, P(-.150, .380, .784), P(-.33, .0, .62), FD, DO, -26); junta(arm, False, DO, 1.0); pb = arm.pose.bones; D_ = V(DO).normalized(); F_ = V(FD).normalized(); ej = F_.cross(D_).normalized(); gira(arm, 'RightHandIndex1', ej, 8); gira(arm, 'RightHandThumb1', D_, -14); gira(arm, 'RightHandThumb2', D_, -12)
            pun = lambda n: pb[n].matrix.translation.copy(); A_ = pun('RightHandIndex4') * .6 + pun('RightHandThumb4') * .4; B_ = pun('RightHandIndex1') + D_ * .014 + (pun('RightHandThumb1') - pun('RightHandIndex1')).normalized() * .012; mira(arm, P(-.05, .75, .85))
            print('alturas', {n: round(pun(f'RightHand{n}').z - off.z - .72, 3) for n in ('Index1', 'Index4', 'Middle1', 'Middle4', 'Pinky1', 'Pinky4', 'Thumb1', 'Thumb4')}, 'pulgar a índice', round((pun('RightHandIndex4') - pun('RightHandThumb4')).length, 3))
        o = posar.hornear(arm, mal, f'{pose}_{nom}', off); posar.aligerar(o, 46000); o.data.name = o.name; o.use_fake_user = True; sal.append(o)
        if pose == 'escucha': fin = M.Rotation(math.pi, 4, 'Z') @ M.Translation(-off); o['boli'] = [*(fin @ A_), *(fin @ B_)]; print('boli', [round(v, 3) for v in o['boli']])
        for x in (arm, mal): bpy.data.objects.remove(x)
    bpy.data.orphans_purge(do_recursive=True); posar.achicar(1024); f = os.path.join(AQ, 'gente.blend'); bpy.data.libraries.write(f, set(sal), compress=True, fake_user=True); print(len(sal), 'personas', os.path.getsize(f) // 1024, 'KB', [tuple(round(x, 2) for x in o.dimensions) for o in sal])
main()
