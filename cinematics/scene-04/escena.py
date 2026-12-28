"""Obra 04, Habla. Un auricular en el centro de un campo de varillas de porcelana que ondula con dos voces.
Uso: escena.py camara | placa [muestras] [escala]"""
import sys, os; A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(A, '..', 'scene-03')]
from piezas import *; import campo
SAL = os.path.join(RAIZ, 'renders', 'scene-04'); os.makedirs(SAL, exist_ok=True)

def varillas(m, n=10):
    """Varillas en reposo: no se ven a cámara, solo rebotan luz sobre los objetos (las que se mueven las dibuja campo.py)."""
    k = campo.HAY & (np.minimum(campo.DA, campo.DB) < .75); c = np.stack([campo.CX[k], campo.CY[k]], 1); a = np.linspace(0, 2 * np.pi, n, endpoint=False); R, h = campo.RADIO, campo.ALTO0 + .008
    v = np.concatenate([np.stack([R * q * np.cos(a), R * q * np.sin(a), np.full(n, z)], 1) for q, z in ((1, 0), (1, h - R), (.7, h - .3 * R))] + [np.array([[0, 0, h]])]); K = len(v); N = len(c)
    f = [(q * n + j, q * n + (j + 1) % n, (q + 1) * n + (j + 1) % n, (q + 1) * n + j) for q in range(2) for j in range(n)] + [(2 * n + j, 2 * n + (j + 1) % n, K - 1) for j in range(n)]
    o = pon(malla('varillas', (v[None] + np.concatenate([c, np.zeros((N, 1))], 1)[:, None]).reshape(-1, 3), [tuple(i + K * q for i in p) for q in range(N) for p in f], m)); return o

def auricular(p, giro):
    """Diadema con micrófono sobre un soporte de aluminio."""
    g = bpy.data.objects.new('auricular', None); bpy.context.scene.collection.objects.link(g); g.location = (*p, 0); g.rotation_euler = (0, 0, math.radians(giro)); P = lambda d, l=(0, 0, 0), r=(0, 0, 0): pon(d, l, r, padre=g)
    neg = mat('goma', (.020, .022, .026), .52, var=.08, esc=40, grano=.08, esc_grano=2500); esp = mat('espuma', (.016, .017, .020), .9, var=.03, grano=.5, esc_grano=1800); alu = mat('aluminio', (.80, .81, .83), .27, 1, var=.05, esc=60, aniso=.4); por = mat('concha', (.115, .118, .125), .34, .85, var=.07, esc=30, aniso=.3); cue = mat('cuero', (.045, .034, .028), .50, var=.10, esc=50, grano=.35, esc_grano=1100)
    zc = .150; an = .079                                # altura del centro de las copas y media separación
    t = np.linspace(-.16, math.pi + .16, 90); arco = np.stack([an * 1.02 * np.cos(t), 0 * t, zc + .028 + .098 * np.sin(t)], 1)
    P(tubo(arco, .0105, alu, 28, aplasta=.22, nombre='banda')); s = np.linspace(.62, math.pi - .62, 50); per = .0125 * np.clip(np.sin((s - .62) / (math.pi - 1.24) * math.pi) * 4, .15, 1) ** .5
    P(tubo(np.stack([an * .945 * np.cos(s), 0 * s, zc + .028 + .0905 * np.sin(s)], 1), per, cue, 24, aplasta=.42, nombre='cojin'))
    for q in (-1, 1):
        rot = (0, math.radians(90 * q + 5 * q), 0); c = (q * an * .98, 0, zc)
        P(torno(redondear([(0, -.012), (.0335, -.012), (.0375, .001), (.0350, .0125), (.0215, .0165), (0, .0165)], .0045, 8), por, 128, nombre='concha', angulo=60), c, rot); P(torno(redondear([(.0215, .0158), (.0205, .0176), (0, .0176)], .0004), alu, 96, nombre='tapa'), c, rot)
        P(torno([(.0265 + .0095 * math.cos(a), -.0205 + .0095 * math.sin(a)) for a in np.linspace(0, math.tau, 28, endpoint=False)], cue, 128, True, 'almohadilla', 80), c, rot); P(torno([(0, -.0165), (.0262, -.0165), (.0262, -.012)], neg, 64, nombre='malla'), c, rot)
        P(tubo([(q * (an * 1.0 + .0012), 0, zc + .034), (q * (an * 1.0 + .0135), 0, zc + .022), (q * (an * 1.0 + .0185), 0, zc + .008)], .0042, alu, 16, aplasta=.5, nombre='horquilla'))
    # brazo del micrófono: sale de la copa izquierda hacia el frente
    from scipy.interpolate import CubicSpline
    k = np.array([(-an - .012, -.012, zc - .002), (-an - .012, -.040, zc - .018), (-an + .004, -.078, zc - .046), (-an + .040, -.100, zc - .064), (-an + .066, -.104, zc - .069)]); q = CubicSpline(np.linspace(0, 1, 5), k)(np.linspace(0, 1, 60)); P(tubo(q, .0024, neg, 16, nombre='brazo'))
    d = V(q[-1] - q[-6]).normalized(); m = torno([(.0082 * math.sin(a) * (1 + .0 * a), -.0125 * math.cos(a)) for a in np.linspace(0, math.pi, 30)], esp, 48, nombre='micro', angulo=80); P(m, tuple(q[-1] + np.array(d) * .008), d.to_track_quat('Z', 'Y').to_euler())
    P(torno(redondear([(0, -.004), (.0125, -.004), (.0125, .010), (0, .010)], .0025), alu, 64, nombre='pivote'), (-an - .0165, -.004, zc - .002), (0, math.radians(-90), 0))
    # soporte
    P(torno(redondear([(0, 0), (.060, 0), (.060, .010), (.050, .013), (0, .013)], .003, 6), alu, 128, nombre='soporte')); P(torno(redondear([(0, .010), (.0062, .010), (.0062, zc + .1085), (0, zc + .1085)], .001), alu, 48, nombre='soporte'))
    b = np.linspace(1.0, math.pi - 1.0, 40); P(tubo(np.stack([an * .87 * np.cos(b), 0 * b, zc + .028 + .0818 * np.sin(b)], 1), .0095, alu, 24, aplasta=.36, nombre='soporte')); return g

def esfera(p):
    """Esfera de vidrio macizo con luz propia, apoyada en un aro de aluminio: quien responde."""
    vid = mat('vidrio', (.97, .985, 1), 0, trans=1, ior=1.47, var=0); alu = bpy.data.materials['aluminio']; z = .084; r = .060
    bola = pon(torno([(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(0, math.pi, 90)], vid, 160, nombre='esfera', angulo=80), (*p, z)); pon(torno(redondear([(.030, .004), (.050, .004), (.044, .012), (.044, .030), (.049, .036), (.045, .040), (.030, .040)], .0018), alu, 160, True, 'aro_esfera'), (*p, 0))
    # la luz nace en todo el volumen: más densa donde el vidrio es más grueso, sin bola interior
    T = vid.node_tree; e = T.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, 1, 1, 1); e.inputs[1].default_value = 7; T.links.new(e.outputs[0], next(n for n in T.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Volume']); bola.lightgroup = 'nucleo'

def escena():
    sc = nueva(); mundo(sc, (.95, .93, .90), .30, 'cielo')
    por = mat('porcelana', (.70, .695, .68), .34, var=0, brillo=.45); base = mat('base', (.34, .34, .335), .42, var=.07, esc=25, grano=.05)
    varillas(por).visible_camera = False; s = pon(caja(6, 6, .02, base, 0), (0, 1, -.021)); s.visible_camera = False      # suelo que solo se ve refractado en la esfera
    for c, r in ((campo.A_, campo.RA), (campo.B_, campo.RB)): pon(torno(redondear([(0, 0), (r - .006, 0), (r - .006, .005), (0, .005)], .0018), base, 200, nombre='claro'), (*c, 0))
    auricular(campo.A_, 24); esfera(campo.B_)
    area('clave_a', (-1.62, .50, .80), (0, .1, 0), (.8, .62), 44, (1, .86, .69), 'clave_a'); area('clave_b', (-1.32, 1.05, .88), (0, .1, 0), (.8, .62), 44, (1, .86, .69), 'clave_b'); area('contra', (1.3, 1.9, 1.0), (.1, .1, 0), (1.6, .4), 34, (1, .80, .58), 'contra'); area('frente', (.5, -1.7, 1.0), (-.1, 0, .1), (1.4, .8), 11, (.95, .97, 1), 'contra')
    # aros de luz alrededor de cada claro: lo que la onda encendida le manda a los objetos
    for n, c, r, q in (('ambar_a', campo.A_, campo.RA, estilo.lin('#FF9A2E')), ('azul_a', campo.A_, campo.RA, estilo.AZUL), ('ambar_b', campo.B_, campo.RB, estilo.lin('#FF9A2E'))):
        a = np.linspace(0, math.tau, 96, endpoint=False); m = mat(n, q, 1, emis=3, var=0, brillo=0); m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
        o = pon(malla(n, [(math.cos(t) * k, math.sin(t) * k, z) for k, z in ((r + .004, .040), (r + .030, .075)) for t in a], [(i, (i + 1) % 96, 96 + (i + 1) % 96, 96 + i) for i in range(96)], m, False), (*c, 0)); o.visible_camera = False; o.visible_shadow = False; o.lightgroup = n
    camara((.01, -1.16, .37), (.012, .06, .104), 48, foco=(-.05, .0, .12), f=3.4); return sc

if __name__ == '__main__':
    a = sys.argv[1:] or ['prueba']; sc = escena()
    if a[0] == 'camara':
        estilo.preparar(sc, 1, 1); estilo.guardar_camara(sc, sc.camera, f'{SAL}/camara.json'); import json; d = json.load(open(f'{SAL}/camara.json')); d['foco'] = sc.camera.data.dof.focus_distance; d['apertura'] = sc.camera.data.lens / 1000 / 2 / sc.camera.data.dof.aperture_fstop; json.dump(d, open(f'{SAL}/camara.json', 'w'))
    if a[0] == 'placa': e = float(a[2]) if len(a) > 2 else 1; sacar(sc, f'renders/scene-04/placa{"" if e == 1 else "-p"}.exr', int(a[1]) if len(a) > 1 else 128, e, transparente=True, camara=f'renders/scene-04/camara-x.json')
