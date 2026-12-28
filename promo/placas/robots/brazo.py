"""Brazo robótico de seis ejes para la película: porcelana mate, aros de aluminio y articulaciones de grafito. Todo por código.

    b = Brazo('A', base=(-.55, .95, 0), col=coleccion);  b.poner(punto_de_agarre, eje=(1, 0), apertura=.066)

La pinza apunta siempre hacia abajo; la cinemática inversa es cerrada, en el plano vertical que pasa por la base y el objetivo."""
import math, numpy as np, bpy
from mathutils import Matrix as M, Vector as V
import oficina as O, materiales as mt
from estilo import lin, AZUL
H0, HB, L2, L3, LT, ZG = .55, .42, .92, .80, .10, .205                 # pedestal, hombro, brazo, antebrazo, muñeca, centro de agarre bajo la brida
mt.RECETAS.update(porcelana=mt._liso(lin('#e9e7e2'), .40, var=.025, escala=5), alu_claro=mt._liso((.60, .61, .62), .28, 1., .06, 18), goma=mt._liso(lin('#1b1c1f'), .55, var=.15, escala=14), anillo=mt._emite(AZUL, 6.))
LAT = M.Rotation(math.pi / 2, 4, 'Y')                                   # el eje z del torno pasa a ser el lateral x

def tor(p, perfil, m, T=None, n=56):
    v = np.array([(r * math.cos(k / n * math.tau), r * math.sin(k / n * math.tau), z) for r, z in perfil for k in range(n)])
    if T is not None: A = np.array(T); v = v @ A[:3, :3].T + A[:3, 3]
    p.suma(v, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(perfil) - 1) for k in range(n)], m)
def cilindro(p, a, b, r, m, c=(0, 0, 0), ch=.007, T=LAT):
    """Tapa a tapa sobre el eje lateral, con el canto redondeado."""
    q = [(0, a), (r - ch, a)] + [(r - ch + ch * math.sin(t), a + ch - ch * math.cos(t)) for t in np.linspace(.3, math.pi / 2, 4)] + [(r - ch + ch * math.cos(t), b - ch + ch * math.sin(t)) for t in np.linspace(0, math.pi / 2 - .3, 4)] + [(r - ch, b), (0, b)]; tor(p, q, m, M.Translation(c) @ T)
def loft(p, sec, m, n=48, e=2.7):
    """Cáscara de sección superelíptica: sec = [(z, rx, ry, cx, cy)]."""
    a = np.arange(n) / n * math.tau; c, s = np.cos(a), np.sin(a); f = lambda x: np.sign(x) * np.abs(x) ** (2 / e); v = np.concatenate([np.c_[cx + rx * f(c), cy + ry * f(s), np.full(n, z)] for z, rx, ry, cx, cy in sec])
    p.suma(v, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(sec) - 1) for k in range(n)] + [tuple(range(n))[::-1], tuple(range((len(sec) - 1) * n, len(sec) * n))], m)
suave = lambda a, b, t: a + (b - a) * (t * t * (3 - 2 * t))

def _base():
    p = O.Pieza(); tor(p, [(0, 0), (.262, 0), (.268, .006), (.268, .026), (.262, .032), (.20, .034)], 'grafito')
    for k in range(8): a = k * math.tau / 8 + .2; tor(p, [(0, .046), (.013, .046), (.015, .043), (.015, .03)], 'alu_claro', M.Translation((.235 * math.cos(a), .235 * math.sin(a), 0)), 12)
    tor(p, [(.19, .03), (.198, .036), (.198, .06)] + [(suave(.196, .166, t), .06 + (H0 - .125) * t) for t in np.linspace(0, 1, 9)] + [(.160, H0 - .058)], 'porcelana'); tor(p, [(.150, H0 - .058), (.150, H0 - .034)], 'negro'); tor(p, [(.150, H0 - .034), (.170, H0 - .034), (.173, H0 - .030), (.173, H0 - .008), (.170, H0 - .003), (.10, H0 - .003)], 'alu_claro')
    p.caja((0, -.186, .20), (.09, .02, .13), 'grafito', .006); return p.malla('base', 32)
def _aro(r, z, h=.010): p = O.Pieza(); tor(p, [(r, z), (r + .0025, z + .002), (r + .0025, z + h - .002), (r, z + h)], 'anillo'); return p.malla('aro')
def _torreta():
    p = O.Pieza(); tor(p, [(.10, 0), (.166, 0), (.172, .006)] + [(suave(.172, .118, t), .02 + .16 * t) for t in np.linspace(0, 1, 9)] + [(.10, .19), (0, .195)], 'porcelana')
    loft(p, [(.10, .092, .125, -.02, 0), (.2, .094, .118, -.02, 0), (.32, .10, .118, -.02, 0), (HB, .10, .11, -.02, 0)], 'porcelana'); cilindro(p, -.150, .094, .130, 'porcelana', (0, 0, HB), .012); cilindro(p, .094, .112, .118, 'grafito', (0, 0, HB), .004)
    cilindro(p, -.172, -.148, .108, 'grafito', (0, 0, HB), .008); cilindro(p, -.180, -.170, .060, 'alu_claro', (0, 0, HB), .003); return p.malla('torreta', 32)
def _brazo():
    p = O.Pieza(); x = .180; cilindro(p, .114, .246, .126, 'porcelana', ch=.014); cilindro(p, .114, .246, .108, 'porcelana', (0, 0, L2), .014)
    loft(p, [(.05 + (L2 - .10) * t, .056 - .008 * t, suave(.112, .086, t) - .016 * math.sin(math.pi * t), x, 0) for t in np.linspace(0, 1, 13)], 'porcelana')
    for z, r in ((0, .088), (L2, .074)): cilindro(p, .244, .256, r, 'grafito', (0, 0, z), .004); cilindro(p, .254, .259, r * .5, 'alu_claro', (0, 0, z), .002)
    p.caja((x + .0475, 0, L2 * .5), (.014, .052, L2 - .36), 'grafito', .006, None, 3); q = [(x, -.070 - .045 * math.sin(math.pi * t), .10 + (L2 - .2) * t) for t in np.linspace(0, 1, 16)]; p.tubo(q, .013, 'goma', 12)
    for z in (.30, .62): p.caja((x, -.090, z), (.040, .055, .024), 'grafito', .006)
    return p.malla('brazo', 32)
def _antebrazo():
    p = O.Pieza(); cilindro(p, -.098, .112, .100, 'porcelana', ch=.012); cilindro(p, -.110, -.096, .080, 'grafito', ch=.004); cilindro(p, -.114, -.108, .040, 'alu_claro', ch=.002)
    loft(p, [(.03, .080, .092, 0, 0), (.10, .080, .088, 0, 0), (.20, .078, .080, 0, 0), (.235, .078, .078, 0, 0)], 'porcelana', e=2.2); tor(p, [(.05, .234), (.072, .234), (.072, .246), (.05, .246)], 'negro'); tor(p, [(.05, .245), (.080, .245), (.083, .249), (.083, .270), (.080, .274), (.05, .274)], 'alu_claro')
    tor(p, [(.05, .274), (.076, .274), (.078, .280)] + [(suave(.078, .050, t), .29 + (L3 - .37) * t) for t in np.linspace(0, 1, 11)] + [(.046, L3 - .072), (0, L3 - .070)], 'porcelana'); loft(p, [(L3 - .12, .030, .046, 0, 0), (L3 - .03, .031, .048, 0, 0), (L3, .031, .046, 0, 0)], 'porcelana')
    q = [(0, -.082 - .030 * math.sin(math.pi * t) + .020 * t, .10 + (L3 - .28) * t) for t in np.linspace(0, 1, 14)]; p.tubo(q, .010, 'goma', 10); p.caja((0, -.092, .36), (.034, .045, .020), 'grafito', .005); return p.malla('antebrazo', 32)
def _muneca():
    p = O.Pieza(); cilindro(p, -.060, .060, .060, 'porcelana', ch=.010)
    for s in (-1, 1): cilindro(p, min(s * .058, s * .069), max(s * .058, s * .069), .046, 'grafito', ch=.003)
    tor(p, [(.044, .02), (.047, .05), (.047, .084), (.044, .088), (0, .088)], 'porcelana'); tor(p, [(.0, LT), (.050, LT), (.053, LT - .003), (.053, .089), (.050, .086), (.03, .086)], 'alu_claro'); return p.malla('muneca', 32)
def _pinza():
    p = O.Pieza(); tor(p, [(0, .0), (.046, .0), (.046, .014), (0, .014)], 'negro'); tor(p, [(.03, .024), (.049, .024), (.049, .034), (.03, .034)], 'alu_claro'); p.caja((0, 0, .064), (.186, .074, .060), 'grafito', .010, None, 4); p.caja((0, 0, .094), (.176, .034, .012), 'alu_claro', .002); return p.malla('pinza', 32)
def _dedo():
    """Mira a +x: la almohadilla queda del lado x = 0."""
    p = O.Pieza(); p.caja((.014, 0, .112), (.034, .046, .026), 'alu_claro', .004); p.caja((.012, 0, .170), (.013, .032, .110), 'alu_claro', .004, None, 3); p.caja((.0035, 0, .198), (.007, .030, .050), 'goma', .0025); return p.malla('dedo', 32)

class Brazo:
    def __init__(s, nombre, base, col, grupo_aro='artificial', giro_base=0.):
        s.b = V(base); f = lambda n, g, *a: O._una('robot_' + n, g, *a); s.p = {}; s.n = nombre
        for n, d in (('base', f('base', _base)), ('aro0', f('aro0', _aro, .1505, H0 - .051)), ('torreta', f('torreta', _torreta)), ('brazo', f('brazo', _brazo)), ('antebrazo', f('antebrazo', _antebrazo)), ('muneca', f('muneca', _muneca)), ('pinza', f('pinza', _pinza)), ('aro1', f('aro1', _aro, .0465, .014, .009)), ('dedo0', f('dedo', _dedo)), ('dedo1', f('dedo', _dedo))):
            o = bpy.data.objects.new(f'{nombre}_{n}', d); col.objects.link(o); s.p[n] = o
            if n.startswith('aro'): o.lightgroup = grupo_aro
        s.p['base'].matrix_world = s.p['aro0'].matrix_world = M.Translation(s.b) @ M.Rotation(giro_base, 4, 'Z')
    @property
    def objetos(s): return list(s.p.values())
    def poner(s, punto, eje=(1, 0), apertura=.066):
        """punto: centro de agarre en el mundo. eje: dirección horizontal en la que cierran los dedos."""
        q = V(punto) - s.b; yaw = math.atan2(q.y, q.x) - math.pi / 2; r = math.hypot(q.x, q.y); z = q.z + LT + ZG - H0 - HB; D = math.hypot(r, z); lim = (L2 + L3) * .995
        if D > lim: raise ValueError(f'{s.n}: fuera de alcance ({D:.2f} m de {lim:.2f}) en {tuple(round(x, 2) for x in punto)}')
        a = math.atan2(r, z) - math.acos((L2 * L2 + D * D - L3 * L3) / (2 * L2 * D)); e = (L2 * math.sin(a), L2 * math.cos(a)); c = math.atan2(r - e[0], z - e[1]); R = lambda g: M.Rotation(-g, 4, 'X'); T = lambda z: M.Translation((0, 0, z))
        T1 = M.Translation(s.b) @ T(H0) @ M.Rotation(yaw, 4, 'Z'); J2 = T1 @ T(HB) @ R(a); J3 = J2 @ T(L2) @ R(c - a); J5 = J3 @ T(L3) @ R(math.pi - c)
        x = V((*eje, 0)).normalized(); zz = V((0, 0, -1)); y = zz.cross(x); G = M.Translation(V(punto) + V((0, 0, ZG))) @ M((x, y, zz)).transposed().to_4x4()
        for n, m in (('torreta', T1), ('brazo', J2), ('antebrazo', J3), ('muneca', J5), ('pinza', G), ('aro1', G), ('dedo0', G @ M.Translation((apertura, 0, 0))), ('dedo1', G @ M.Rotation(math.pi, 4, 'Z') @ M.Translation((apertura, 0, 0)))): s.p[n].matrix_world = m
