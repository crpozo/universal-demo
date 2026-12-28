"""Oficina corporativa compartida por las obras 01, 02 y 06.

    import oficina
    o = oficina.construir(estado='caos'|'orden', detalle='alto'|'medio'|'bajo', luz='atardecer'|'manana'|None, cerrado=False)
    o['islas']    [{'centro', 'giro', 'puestos': [{'pos', 'giro', 'ocupado', 'pantalla', 'teclado', 'persona'}]}]
    o['objetos']  {'muros','vidrios','muebles','personas','plantas','pantallas','piso','techo'}: colecciones dentro de o['raiz']
    o['luces']    colección con las lámparas (aparte de la raíz, para poder instanciar la oficina sin ellas)
    oficina.camara('general' | 'puesto')

Metros, Z arriba. En el marco de un puesto la persona se sienta en el origen y mira a +Y; la mesa va de y=.28 a y=1.03.
cerrado=True agrega techo con luminarias y muro del frente, para cámaras a la altura de los ojos; la vista general va sin techo.
Grupos de luz: 'sol', 'cielo', 'artificial' (techo y lámparas de mesa) y 'pantallas'.
Todo lo repetido comparte malla (Cycles lo instancia). Las semillas son fijas: la misma llamada da la misma oficina."""
import bpy, bmesh, math, random, os
import numpy as np
from mathutils import Vector as V, Matrix as M, Euler
import materiales as mt
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISLAS = [(-7, 5, .1), (-6.5, -.5, .05), (0, 3.2, 0), (5.5, 6, .08), (6.5, .2, -.1), (.5, -3.6, .05)]
DIVISIONES = [(-3.4, 8, -3.4, -1.5), (-3.4, 1.2, 3.1, 1.2), (3.1, 7.6, 3.1, -1.6), (3.1, -1.6, 9.1, -1.6)]
PLANTAS = [(-11.2, 7.2, 'g'), (-4.3, 8.4, 'g'), (-2.6, -.7, 'a'), (2.2, 6.6, 'g'), (3.9, -.5, 'a'), (9.4, 8.2, 'g'), (10.6, -1.7, 'g'), (-2.3, -5.5, 'g'), (4.4, -3.2, 'g'), (-10.2, 2.1, 'a'), (11.7, 4.1, 'g'), (8.4, -4.4, 'a'), (-11.6, -3.4, 'g'), (-3.9, -6.3, 'b'), (3.7, 4.2, 'b'), (-.9, 7.4, 'b')]
ALTO = 4.2
_BM = {}

# ---------- mallas ----------
def _cubo(w, d, h, b, s):
    k = (round(w, 4), round(d, 4), round(h, 4), b, s)
    if k not in _BM:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        if b: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(b, min(w, d, h) * .45), segments=s, affect='EDGES', profile=.5)
        bm.verts.index_update(); _BM[k] = (np.array([v.co[:] for v in bm.verts]), [tuple(v.index for v in f.verts) for f in bm.faces]); bm.free()
    return _BM[k]

class Pieza:
    """Junta primitivas en una sola malla con varios materiales."""
    def __init__(s): s.v, s.f, s.mi, s.m, s.n, s.uv = [], [], [], [], 0, {}
    def _mat(s, m):
        if m not in s.m: s.m.append(m)
        return s.m.index(m)
    def suma(s, v, f, m, uv=None):
        i = s._mat(m)
        if uv is not None: s.uv[len(s.f)] = (len(f), uv)
        s.v.append(np.asarray(v, float)); s.f += [tuple(a + s.n for a in q) for q in f]; s.mi += [i] * len(f); s.n += len(v); return s
    def caja(s, c, d, m, b=.004, r=None, seg=2, fn=None):
        v, f = _cubo(*d, b, seg); v = v.copy()
        if fn is not None: v = fn(v)
        if r is not None: v = v @ np.array((Euler(r) if not isinstance(r, M) else r).to_matrix() if not isinstance(r, M) else r).T
        return s.suma(v + np.array(c), f, m)
    def tubo(s, p, r, m, n=10, tapas=True):
        p = [V(q) for q in p]; r = r if isinstance(r, (list, tuple)) else [r] * len(p); a = None; v = []; f = []
        for i, q in enumerate(p):
            t = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
            if a is None: a = t.orthogonal().normalized()
            a = (a - t * a.dot(t)).normalized(); b = t.cross(a); v += [tuple(q + (a * math.cos(k / n * math.tau) + b * math.sin(k / n * math.tau)) * r[i]) for k in range(n)]
        for i in range(len(p) - 1): f += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
        if tapas: f += [tuple(range(n))[::-1], tuple(range((len(p) - 1) * n, len(p) * n))]
        return s.suma(v, f, m)
    def torno(s, perfil, m, c=(0, 0, 0), n=24):
        v = [(c[0] + r * math.cos(k / n * math.tau), c[1] + r * math.sin(k / n * math.tau), c[2] + z) for r, z in perfil for k in range(n)]
        return s.suma(v, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(perfil) - 1) for k in range(n)], m)
    def rejilla(s, fn, nu, nv, m, uv=False):
        v = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
        return s.suma(v, f, m, [(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)] if uv else None)
    def lamina(s, a, b, z0, z1, m):
        """Vidrio vertical de una sola cara: cada cristal gasta un rebote transparente y no dos."""
        return s.suma([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], m)
    def malla(s, nombre, angulo=38):
        d = bpy.data.meshes.new(nombre); d.from_pydata(np.concatenate(s.v), [], s.f); d.polygons.foreach_set('material_index', s.mi)
        for m in s.m: d.materials.append(mt.dar(m))
        if s.uv:
            l = d.uv_layers.new(name='UV'); base = 0; ini = {}; k = 0
            for f0, (nf, uv) in s.uv.items():
                vmin = min(min(q) for q in s.f[f0:f0 + nf])
                for p in range(f0, f0 + nf):
                    pl = d.polygons[p]
                    for li in pl.loop_indices: l.data[li].uv = uv[d.loops[li].vertex_index - vmin]
        d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(angulo)); return d

def _una(nombre, fn, *a):
    """Malla en caché por nombre: la segunda vez devuelve la misma (instancia)."""
    d = bpy.data.meshes.get('of_' + nombre)
    if d is None: d = fn(*a); d.name = 'of_' + nombre
    return d

# ---------- muebles ----------
def m_silla():
    p = Pieza()
    for i in range(5):
        a = i * math.tau / 5 + .3; c, s = math.cos(a), math.sin(a)
        p.tubo([(c * .03, s * .03, .115), (c * .17, s * .17, .10), (c * .31, s * .31, .072)], [.026, .02, .014], 'alu', 8)
        for k in (-1, 1): q = V((c * .31 - s * .013 * k, s * .31 + c * .013 * k, .028)); e = V((-s, c, 0)) * .009; p.tubo([q - e, q + e], .027, 'negro', 12)
    p.tubo([(0, 0, .09), (0, 0, .24)], .036, 'negro', 14).tubo([(0, 0, .2), (0, 0, .40)], .019, 'cromo', 14)
    p.caja((0, -.03, .395), (.2, .26, .045), 'negro', .012)
    def asiento(v): v = v.copy(); y = v[:, 1]; v[:, 2] -= np.clip(y - .10, 0, 1) ** 2 * 1.7; v[:, 2] += .012 * (np.abs(v[:, 0]) / .24) ** 2 * (v[:, 2] > 0); v[:, 0] *= 1 - .10 * np.clip(-y / .24, 0, 1); return v
    v = _cubo(.50, .48, .07, .034, 5); p.caja((0, .02, .435), (.50, .48, .07), 'tela_negra', .034, None, 5, asiento); p.caja((0, .02, .405), (.44, .42, .02), 'negro', .008)
    def resp(u, w): x = u * 2 - 1; z = .56 + .50 * w; an = (.225 + .02 * math.sin(w * 2.2)) * (1 - .16 * w ** 4); return (x * an, -.262 - .085 * w + .055 * x * x + .032 * math.exp(-((w - .28) / .2) ** 2) * (1 - x * x * .5), z)
    p.rejilla(resp, 14, 14, 'malla')
    b = [resp(t, 0) for t in np.linspace(0, 1, 9)] + [resp(1, t) for t in np.linspace(.08, 1, 10)] + [resp(t, 1) for t in np.linspace(.94, .06, 9)] + [resp(0, t) for t in np.linspace(1, 0, 11)]; p.tubo(b, .0115, 'negro', 8)
    p.tubo([(0, -.12, .39), (0, -.27, .42), (0, -.315, .52), (0, -.318, .72)], [.024, .024, .02, .013], 'negro', 10); p.caja((0, -.272, .72), (.34, .022, .05), 'negro', .009)
    for k in (-1, 1): p.tubo([(k * .20, -.02, .40), (k * .285, -.02, .42), (k * .295, -.03, .52), (k * .29, -.02, .635)], [.014, .016, .014, .013], 'negro', 8); p.caja((k * .285, .02, .65), (.075, .25, .026), 'negro', .012, None, 3)
    return p.malla('silla')

def m_mesa(lado, alto_detalle=True):
    p = Pieza(); y0, y1 = .28, 1.03; yc = (y0 + y1) / 2
    p.caja((0, yc, .737), (1.50, .75, .026), 'laminado', .0035); p.caja((0, yc, .7215), (1.46, .71, .006), 'canto', 0)
    p.caja((-lado * .725, yc, .36), (.026, .70, .715), 'laminado', .003); p.caja((0, y1 - .06, .5), (1.42, .018, .40), 'frente', .002)
    for y in (y0 + .06, y1 - .06): p.caja((lado * .72, y, .36), (.045, .045, .715), 'grafito', .004)
    p.caja((lado * .72, yc, .04), (.045, .66, .04), 'grafito', .004); p.caja((0, y0 + .1, .705), (1.40, .04, .03), 'grafito', .003)
    x = -lado * .50; p.caja((x, yc + .02, .345), (.40, .58, .60), 'frente', .004); p.caja((x, yc + .02, .03), (.36, .54, .03), 'negro', .004)   # cajonera
    for z, h in ((.565, .135), (.42, .135), (.20, .285)): p.caja((x, y0 + .087, z), (.392, .018, h), 'laminado', .003); p.caja((x, y0 + .0755, z + h / 2 - .022), (.15, .012, .010), 'grafito', .003)
    if alto_detalle:
        p.caja((lado * .2, y1 - .13, .655), (.7, .10, .006), 'grafito', .002); p.caja((lado * .2, y1 - .085, .68), (.7, .006, .05), 'grafito', .002)
        p.torno([(.032, .7502), (.032, .7525), (.022, .7525), (.022, .745)], 'negro', (lado * .32, .955, 0), 20)
        rr = random.Random(3)
        for k in range(3): xx = lado * (.16 + .08 * k); p.tubo([(lado * .32, .955, .75), (lado * .31, .94, .70), (xx, .92 - .02 * k, .64), (xx + lado * .1, .91, .60 - .05 * k), (lado * .70, .95, .42 - .1 * k), (lado * .705, .955, .02)], .0035, 'negro', 6)
    return p.malla('mesa')

def m_monitor():
    """Origen en la base; la pantalla mira a -Y (hacia quien se sienta)."""
    p = Pieza(); z = .355
    p.caja((0, .012, z), (.614, .013, .362), 'negro', .0045, None, 3); p.caja((0, .030, z - .01), (.36, .03, .20), 'negro', .012, None, 3); p.caja((0, .0052, z), (.606, .002, .354), 'negro_brillo', 0)
    p.caja((0, .062, .19), (.05, .014, .30), 'alu', .005, (-.08, 0, 0)); p.caja((0, .045, .006), (.235, .17, .008), 'alu', .003, None, 3); p.tubo([(0, .075, .15), (.03, .10, .08), (.05, .115, .004)], .003, 'negro', 6)
    return p.malla('monitor')
def m_pantalla(i):
    z, w, h = .357, .592, .334; p = Pieza(); p.rejilla(lambda u, v: ((u - .5) * w, .0038, z + (v - .5) * h), 1, 1, f'pantalla{i}', True); return p.malla('pantalla')
def m_teclado():
    p = Pieza(); p.caja((0, 0, .006), (.432, .128, .010), 'negro', .003)
    for f in range(5):
        x = -.206; y = .048 - f * .0235; an = [[1] * 13 + [2], [1.5] + [1] * 12 + [1.5], [1.8] + [1] * 11 + [2.2], [2.3] + [1] * 10 + [2.7], [1.3, 1.3, 1.3, 6.2, 1.2, 1.2, 1.2, 1.3]][f]
        for a in an: w = a * .412 / sum(an); p.caja((x + w / 2, y, .0125), (w - .0032, .0202, .005), 'teclas', .0012, None, 1); x += w
    return p.malla('teclado')
def m_raton():
    p = Pieza(); p.caja((0, 0, .015), (.060, .105, .032), 'negro', .0145, None, 4, lambda v: np.c_[v[:, 0] * (1 - .12 * np.clip(v[:, 1] / .05, 0, 1)), v[:, 1], np.maximum(v[:, 2], -.012) - np.clip(v[:, 1], 0, 1) * .16 * (v[:, 2] > 0)]); return p.malla('raton')
def m_taza(mat):
    p = Pieza(); p.torno([(0, .002), (.030, .002), (.036, .008), (.039, .05), (.040, .092), (.0385, .094), (.036, .090), (.0355, .05), (.034, .012)], mat, n=28); p.torno([(0, .078), (.0355, .078)], 'cafe', n=28)
    p.tubo([(.038 + .026 * math.sin(t), 0, .05 + .027 * math.cos(t)) for t in np.linspace(.15, 2.99, 11)], .0048, mat, 8); return p.malla('taza')
def m_lapicero():
    p = Pieza(); p.torno([(0, .002), (.036, .002), (.038, .006), (.038, .095), (.0355, .095), (.034, .01)], 'grafito', n=24); R = random.Random(5)
    for k in range(6): a = R.uniform(0, 6.3); q = (math.cos(a) * .012, math.sin(a) * .012, .01); t = (math.cos(a) * .032, math.sin(a) * .032, R.uniform(.13, .165)); p.tubo([q, t], .0036, ['negro', 'roble', 'gris', 'roble', 'alu', 'negro'][k], 7)
    return p.malla('lapicero')
def m_lampara():
    p = Pieza(); p.torno([(0, 0), (.085, 0), (.088, .006), (.086, .016), (0, .018)], 'grafito', n=32); p.tubo([(0, 0, .015), (0, 0, .05)], .010, 'grafito'); p.tubo([(0, 0, .04), (-.02, .16, .34)], .0065, 'grafito'); p.tubo([(-.02, .16, .34), (0, -.12, .50)], .0065, 'grafito')
    p.tubo([(-.032, .16, .34), (-.008, .16, .34)], .014, 'grafito', 12); p.torno([(.018, .055), (.022, .05), (.050, .0), (.062, -.028), (.060, -.028), (.047, .0), (.016, .045)], 'grafito', (0, -.13, .485), 28); return p.malla('lampara')
def m_bombilla(): p = Pieza(); p.torno([(0, -.018), (.035, -.016), (.040, -.006), (.030, .004)], 'bombilla', (0, -.13, .485), 18); return p.malla('bombilla')
def m_telefono():
    p = Pieza(); p.caja((0, 0, .028), (.17, .19, .03), 'negro', .008, (.16, 0, 0)); p.caja((-.055, 0, .058), (.045, .19, .026), 'negro', .011, (.16, 0, 0), 3); p.caja((.03, .045, .054), (.09, .05, .004), 'gris', .002, (.16, 0, 0))
    for i in range(12): p.caja((.005 + .025 * (i % 3), .01 - .02 * (i // 3), .046 - .0033 * (i // 3)), (.017, .013, .006), 'teclas', .0015, (.16, 0, 0), 1)
    return p.malla('telefono')
def m_libreta(mat): p = Pieza(); p.caja((0, 0, .003), (.150, .212, .003), mat, .001); p.caja((.001, 0, .0095), (.144, .206, .011), 'canto_papel', .001); p.caja((0, 0, .016), (.150, .212, .003), mat, .001); return p.malla('libreta')
def hoja(sem, plana=False):
    """A4 con curvatura suave, origen en el centro."""
    R = random.Random(sem); a, b, c = (R.uniform(-.25, .25), R.uniform(-.2, .2), R.uniform(0, .02)) if plana else (R.uniform(-1.6, 1.6), R.uniform(-1, 1), R.uniform(-.05, .05)); p = Pieza()
    def f(u, v): x = (u - .5) * .21; y = (v - .5) * .297; z = a * y * y + b * x * y * 2 + c * math.sin(u * 5 + sem); return (x, y, z)
    n0 = min(f(u / 8, v / 10)[2] for u in range(9) for v in range(11)) if plana else 0; p.rejilla(lambda u, v: (lambda q: (q[0], q[1], q[2] - n0))(f(u, v)), 8, 10, 'papel', True); return p.malla('hoja', 180)
def m_resma(n, sem, desorden):
    p = Pieza(); R = random.Random(sem); z = 0; N = max(3, n // 14)
    for k in range(N):
        h = n * .00025 + .0015; r = R.gauss(0, .10 if desorden else .008); p.caja((R.gauss(0, .012 if desorden else .001), R.gauss(0, .012 if desorden else .001), z + h / 2), (.21, .297, h), 'canto_papel' if R.random() < .8 or not desorden else 'tapas', 0, (0, 0, r)); z += h
    r = R.gauss(0, .06 if desorden else .005); c, s = math.cos(r), math.sin(r)
    p.rejilla(lambda u, v: ((u - .5) * .21 * c - (v - .5) * .297 * s, (u - .5) * .21 * s + (v - .5) * .297 * c, z + .0008), 1, 1, 'papel', True); return p.malla('resma')
def m_carpetas(n, sem):
    p = Pieza(); R = random.Random(sem); z = 0
    for k in range(n): h = R.uniform(.008, .032); p.caja((R.gauss(0, .012), R.gauss(0, .012), z + h / 2), (.235, .315, h), 'carpetas', .0015, (0, 0, R.gauss(0, .07)), 1); p.caja((R.gauss(.006, .006), 0, z + h / 2), (.236, .30, h * .6), 'canto_papel', 0, (0, 0, R.gauss(0, .05))); z += h
    return p.malla('carpetas')
def m_caja(sem, abierta=False):
    p = Pieza(); R = random.Random(sem); w, d, h = .40, .315, .27
    if abierta:
        for x, y, a, b in ((0, d / 2, w, .005), (0, -d / 2, w, .005), (w / 2, 0, .005, d), (-w / 2, 0, .005, d)): p.caja((x, y, h / 2), (a, b, h), 'carton', .0015, None, 1)
        p.caja((0, 0, .005), (w, d, .008), 'carton', 0); x = -w / 2 + .02
        while x < w / 2 - .03: e = R.uniform(.006, .03); p.caja((x + e / 2, 0, .02 + R.uniform(.25, .29) / 2), (e, .285, R.uniform(.25, .29)), 'carpetas' if R.random() < .7 else 'canto_papel', .001, (0, R.gauss(0, .04), 0), 1); x += e + .002
    else: p.caja((0, 0, h / 2), (w, d, h), 'carton', .003); p.caja((0, 0, h - .012), (w + .014, d + .014, .055), 'carton', .003)
    for y in (-1, 1): p.caja((0, y * (d / 2 + .0008), h * .60), (.085, .003, .026), 'negro', .001, None, 1)
    return p.malla('caja')
def m_librero(w, h, niveles, sem, lleno=.85, fondo=.36):
    p = Pieza(); R = random.Random(sem); g = .022; n = max(1, round(w / .82)); cw = w / n
    for i in range(n + 1): p.caja((-w / 2 + i * cw, 0, h / 2), (g, fondo, h), 'laminado', .002, None, 1)
    p.caja((0, fondo / 2 - .006, h / 2), (w, .01, h), 'frente', 0); p.caja((0, 0, .035), (w, fondo - .04, .07), 'grafito', 0); H = (h - .08) / niveles
    for j in range(niveles + 1): p.caja((0, 0, .08 + j * H - (g / 2 if j else 0)), (w + (g if j in (0, niveles) else 0), fondo, g), 'laminado', .002, None, 1)
    for i in range(n):
        for j in range(niveles):
            x = -w / 2 + i * cw + g / 2 + .008; fin = x + cw - g - .016; z = .08 + j * H + g / 2; t = R.random()
            if t > lleno: 
                if R.random() < .6: p.caja(((x + fin) / 2 + R.uniform(-.1, .1), -.02, z + .065), (.30, .24, .13), 'carton', .003)
                continue
            if t < .16: 
                for q in (0, 1): p.caja((x + .19 + q * .37, -.01, z + min(.27, H - .06) / 2), (.34, .30, min(.27, H - .06)), 'carton', .004) if x + .19 + q * .37 + .17 < fin else None
                continue
            tope = fin - R.choice([0, 0, .1, .22])
            while x < tope:
                e = R.choice([.028, .045, .055, .07, .075]); a = min(H - .05, R.choice([.24, .29, .315, .315])); 
                if x + e > fin: break
                p.caja((x + e / 2, -fondo / 2 + .15 + R.uniform(0, .015), z + a / 2), (e - .002, .27, a), 'carpetas', .002, None, 1); x += e
    return p.malla('librero')
def m_archivador(w=.80, h=1.05, cajones=3):
    p = Pieza(); d = .46; p.caja((0, .01, h / 2 + .02), (w, d - .02, h - .04), 'frente', .004); p.caja((0, 0, .03), (w - .05, d - .06, .06), 'grafito', 0); p.caja((0, 0, h - .008), (w + .006, d + .006, .022), 'laminado', .003); H = (h - .10) / cajones
    for k in range(cajones): z = .07 + (k + .5) * H; p.caja((0, -d / 2 + .009, z), (w - .008, .018, H - .006), 'laminado', .003); p.caja((0, -d / 2 - .006, z + H / 2 - .045), (.16, .014, .012), 'grafito', .004)
    return p.malla('archivador')
def m_papelera(): p = Pieza(); p.torno([(0, .004), (.115, .004), (.12, .012), (.145, .33), (.149, .335), (.143, .335), (.118, .02), (0, .02)], 'grafito', n=30); return p.malla('papelera')
def m_bola(sem):
    p = Pieza(); g = np.random.default_rng(sem); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); v = np.array([x.co[:] for x in bm.verts]); f = [tuple(x.index for x in q.verts) for q in bm.faces]; bm.free()
    d = g.normal(size=(14, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; r = 1 - .28 * np.abs(np.sin((v @ d.T) * 5 + g.uniform(0, 6, 14))).max(1); p.suma(v * r[:, None] * .045, f, 'canto_papel'); return p.malla('bola', 12)
def m_palma(sem, n=46, alto=1.15):
    """Planta grande de interior en maceta: tallos con hojas lanceoladas arqueadas."""
    p = Pieza(); R = random.Random(sem); esc = 1.
    p.torno([(0, .005), (.17, .005), (.185, .02), (.215, .40), (.222, .43), (.205, .435), (.197, .40), (0, .385)], 'maceta' if sem % 2 else 'maceta_oscura', n=36); p.torno([(0, .392), (.199, .388)], 'tierra', n=24)
    tallos = []
    for k in range(3): a = k * 2.1 + R.uniform(-.4, .4); h = alto * (1 - .22 * k); q = [(math.cos(a) * (.045 + .05 * t * t), math.sin(a) * (.045 + .05 * t * t), .38 + (h - .38) * t) for t in np.linspace(0, 1, 7)]; p.tubo(q, [.017 - .005 * t for t in np.linspace(0, 1, 7)], 'tronco', 8); tallos.append((q[-1], h))
    for i in range(n):
        q, h = tallos[i % 3]; e = i / n; a = i * 2.39996 + R.uniform(-.2, .2); el = R.uniform(.15, 1.25) * (1 - .3 * e) + .1; L = R.uniform(.46, .86); w = R.uniform(.040, .062); z0 = q[2] - R.uniform(0, .16); ca, sa = math.cos(a), math.sin(a); caida = R.uniform(.55, 1.05); tor = R.uniform(-.5, .5)
        def f(u, v):
            t = v; r = L * t * math.cos(el) * (1 - .12 * t); z = z0 + L * t * math.sin(el) - caida * L * t * t * .62; an = w * (math.sin(math.pi * min(1, t * .93 + .06)) ** .75) * (1 if t < .999 else .05); s = u * 2 - 1; return (q[0] + ca * r - sa * an * s, q[1] + sa * r + ca * an * s, z + abs(s) * an * .38 + s * tor * an * .5)
        p.rejilla(f, 2, 9, 'hoja_oscura' if sem % 3 == 0 else 'hoja')
    return p.malla('palma', 180)

# ---------- recursos ajenos ----------
def _traer(archivo, nombres):
    falta = [n for n in nombres if n not in bpy.data.objects]; ruta = os.path.join(RAIZ, 'assets', archivo)
    if falta and os.path.exists(ruta):
        with bpy.data.libraries.load(ruta, link=False) as (a, b): b.objects = [n for n in a.objects if n in falta]
        for o in b.objects: o.use_fake_user = True
        for m in {m for o in b.objects for m in o.data.materials if m and m.name.startswith('potted') and 'leaves' not in m.name and '04' not in m.name}:   # macetas: de terracota a barro gris
            t = m.node_tree; e = t.nodes.get('Principled BSDF').inputs['Base Color']
            if e.links: h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = .28; h.inputs['Value'].default_value = 1.25; q = e.links[0].from_socket; t.links.new(q, h.inputs['Color']); t.links.new(h.outputs[0], e)
    return {n: bpy.data.objects[n].data for n in nombres if n in bpy.data.objects}

SENTADAS = ['ana', 'luis', 'mei', 'marco', 'carla', 'kenji', 'sofia', 'diego', 'nadia', 'paul', 'ines', 'tomas']
PIE = ['pie_0_luis', 'pie_1_sofia', 'pie_2_nadia', 'pie_3_paul', 'pie_4_mei', 'pie_5_marco']
# por isla, qué puestos están ocupados (0,1: lado +Y; 2,3: lado -Y) y por quién
QUIEN = [['ana', 'luis', 'kenji', None], ['carla', None, 'marco', 'ines'], ['paul', 'sofia', None, 'tomas'], ['diego', None, 'mei', 'marco'], ['nadia', 'kenji', 'ana', 'luis'], ['sofia', 'nadia', 'mei', 'diego']]
DE_PIE = [(1.55, 1.95, 2.5, 0), (2.05, 1.62, 5.6, 1), (-9.6, 3.0, -.4, 3), (-9.35, 3.75, 2.9, 2), (9.7, 2.6, 1.9, 5), (4.6, 3.6, 2.2, 4)]

# ---------- armado ----------
def construir(estado='orden', detalle='alto', luz='atardecer', cerrado=False, semilla=7, nombre='oficina'):
    sc = bpy.context.scene; caos = estado == 'caos'; alto = detalle == 'alto'; bajo = detalle == 'bajo'; R = random.Random(semilla)
    sc.cycles.transparent_max_bounces = 32          # varios cristales y pelo con transparencia en fila
    raiz = bpy.data.collections.new(nombre); sc.collection.children.link(raiz); C = {}
    for n in ('muros', 'vidrios', 'muebles', 'personas', 'plantas', 'pantallas', 'piso', 'techo'): C[n] = bpy.data.collections.new(f'{nombre}_{n}'); raiz.children.link(C[n])
    def pon(d, c, p=(0, 0, 0), rz=0., s=1., r=None, base=None, grupo=None):
        o = bpy.data.objects.new(d.name, d); m = M.Translation(p) @ (Euler((*(r or (0, 0)), rz)).to_matrix().to_4x4()) @ M.Diagonal((*((s,) * 3 if isinstance(s, (int, float)) else s), 1)); o.matrix_world = base @ m if base is not None else m
        if grupo: o.lightgroup = grupo
        C[c].objects.link(o); return o
    _muros(pon, cerrado, detalle); _divisiones(pon, alto)
    gente = _traer('personas/personas.blend', [f'sentada_{n}' + ('' if alto else '_m') for n in SENTADAS] + [n + ('' if alto else '_m') for n in PIE]) if not bajo else {}
    ver = _traer('recursos.blend', ['planta_baja', 'planta_alta', 'planta_mesa'])
    silla = _una('silla', m_silla); mesa = [_una(f'mesa{k}{alto}', m_mesa, s, alto) for k, s in enumerate((1, -1))]; mon = _una('monitor', m_monitor); pan = [_una(f'pan{i}', m_pantalla, i) for i in range(8)]; tec = _una('teclado', m_teclado); rat = _una('raton', m_raton)
    tazas = [_una('taza0', m_taza, 'ceramica'), _una('taza1', m_taza, 'ceramica_gris')]; lap = _una('lapicero', m_lapicero); lam = _una('lampara', m_lampara); bom = _una('bombilla', m_bombilla); tel = _una('telefono', m_telefono); lib = [_una('lib0', m_libreta, 'negro'), _una('lib1', m_libreta, 'roble')]
    hp = [_una(f'hojap{i}', hoja, i, True) for i in range(6)]; res = [_una(f'resma{i}{caos}', m_resma, 60 + 50 * i, i, caos) for i in range(4)]; car = [_una(f'carp{i}', m_carpetas, 3 + 2 * i, i) for i in range(4)]; caj = [_una(f'caja{i}', m_caja, i, i == 2) for i in range(3)]; pap = _una('papelera', m_papelera); bol = [_una(f'bola{i}', m_bola, i) for i in range(3)]
    islas = []; np_ = 0
    for k, (x, y, g) in enumerate(ISLAS):
        base = M.Translation((x, y, 0)) @ M.Rotation(g, 4, 'Z'); puestos = []
        for j, (sx, lado) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
            r = random.Random(semilla * 100 + k * 10 + j); np_ += 1
            B = base @ M.Translation((sx * .757, lado * 1.033, 0)) @ M.Rotation(math.pi if lado > 0 else 0, 4, 'Z'); q = QUIEN[k][j]; s2 = -sx if lado > 0 else sx      # s2: hacia dónde queda el borde libre de la mesa
            P = lambda d, c, p, rz=0., s=1., rr=None, grupo=None: pon(d, c, p, rz, s, rr, B, grupo); z = .75
            P(mesa[0 if s2 > 0 else 1], 'muebles', (0, 0, 0))
            giro = r.uniform(-.12, .12) if q else (r.uniform(-1.1, 1.1) if caos else r.uniform(-.25, .25)); P(silla, 'muebles', (0 if q or not caos else r.uniform(-.1, .1), (-.02 if q else (-.32 if caos else .10)), 0), giro)
            doble = r.random() < .42; ps = [(-.05 if not doble else -.30, .80, r.uniform(-.06, .06) if not doble else .20)] + ([(.31, .815, -.26)] if doble else []); mir = r.randrange(8)
            for a, (mx, my, mg) in enumerate(ps): P(mon, 'muebles', (mx, my, z), mg); P(pan[(mir + a * 3) % 8], 'pantallas', (mx, my, z), mg, grupo='pantallas')
            if not bajo: P(tec, 'muebles', (0, .425, z), r.uniform(-.02, .02)); P(rat, 'muebles', (.285, .42, z), r.uniform(-.1, .2))
            lib_x = s2 * .60; op = -s2
            if not bajo:
                P(tazas[r.randrange(2)], 'muebles', (op * r.uniform(.42, .5), r.uniform(.5, .62), z), r.uniform(0, 6))
                if r.random() < .6: P(lap, 'muebles', (s2 * .64, .86, z), r.uniform(0, 6))
                if r.random() < (.62 if lado > 0 else .0): P(lam, 'muebles', (op * .62, .80, z), op * r.uniform(.5, 1.1) + math.pi * 0); P(bom, 'muebles', (op * .62, .80, z), op * r.uniform(.5, 1.1), grupo='artificial').matrix_world = C['muebles'].objects[-2].matrix_world
                elif 'planta_mesa' in ver and r.random() < .55: P(ver['planta_mesa'], 'plantas', (op * .60, .84, z), r.uniform(0, 6), 1.25)
                if r.random() < .35: P(tel, 'muebles', (s2 * .58, .62, z), -s2 * .25)
            if caos:
                P(res[r.randrange(4)], 'muebles', (s2 * r.uniform(.5, .6), r.uniform(.42, .5), z), r.uniform(-.4, .4))
                if r.random() < .75: P(car[r.randrange(4)], 'muebles', (op * r.uniform(.50, .58), r.uniform(.40, .48) if r.random() < .5 else .70, z), r.uniform(-.5, .5))
                for i in range((4 if alto else 2)): P(hp[r.randrange(6)], 'muebles', (r.uniform(-.6, .6), r.uniform(.40, .72), z + .001 + i * .0012 + (.0 if i else 0)), r.uniform(-1.2, 1.2))
                if r.random() < .5: P(caj[r.randrange(3)], 'muebles', (s2 * r.uniform(.95, 1.05), r.uniform(.4, .7), 0), r.uniform(-.3, .3))
            elif not bajo:
                if r.random() < .6: P(lib[r.randrange(2)], 'muebles', (s2 * .50, .44, z), r.uniform(-.06, .06))
                elif r.random() < .6: P(res[0], 'muebles', (s2 * .56, .46, z), 0)
            if q is None and not bajo and r.random() < .8:
                P(pap, 'muebles', (op * .30, .62, 0))
                if caos: [P(bol[i % 3], 'muebles', (op * .30 + r.gauss(0, .16), .30 + r.gauss(0, .12), .04), r.uniform(0, 6)) for i in range(4)]
            per = None; md = gente.get(f'sentada_{q}' + ('' if alto else '_m')) if q else None
            if md is not None: per = P(md, 'personas', (0, 0, 0), r.uniform(-.05, .05))
            puestos.append({'pos': tuple(B.translation), 'giro': B.to_euler().z, 'ocupado': bool(q), 'persona': per, 'pantalla': tuple(B @ V((ps[0][0], .80, 1.107))), 'teclado': tuple(B @ V((0, .425, .765)))})
        islas.append({'centro': (x, y, 0), 'giro': g, 'puestos': puestos})
    for x, y, g, i in DE_PIE:
        md = gente.get(PIE[i] + ('' if alto else '_m'))
        if md is not None: pon(md, 'personas', (x, y, 0), g)
    _alrededor(pon, R, caos, alto, bajo, ver, caj, car, res, hp, bol)
    o = {'islas': islas, 'objetos': C, 'raiz': raiz, 'luces': None}
    if luz: o['luces'] = luces(luz, cerrado)
    return o

def _ventanal(p, x0, x1, eje, fijo, zocalo=.35):
    """Marco de ventanas entre x0 y x1 sobre el eje dado (0: corre en X, 1: corre en Y)."""
    n = max(1, round((x1 - x0) / 1.55)); T = lambda a, z: (a, fijo, z) if eje == 0 else (fijo, a, z); D = lambda a, b, h: (a, b, h) if eje == 0 else (b, a, h); m = (x0 + x1) / 2; L = x1 - x0
    p.caja(T(m, zocalo / 2), D(L, .24, zocalo), 'muro', .006); p.caja(T(m, zocalo + .012), D(L, .30, .024), 'muro_liso', .004); p.caja(T(m, ALTO - .14), D(L, .24, .28), 'muro', .006)
    for i in range(n + 1): p.caja(T(x0 + L * i / n, (zocalo + ALTO - .28) / 2), D(.055, .13, ALTO - .28 - zocalo), 'grafito', .004)
    for z, h in ((zocalo + .05, .05), (2.75, .05), (ALTO - .305, .05)): p.caja(T(m, z), D(L, .10, h), 'grafito', .004)

def _muros(pon, cerrado, detalle):
    p = Pieza(); p.caja((0, 0, -.1), (26.4, 20.4, .2), 'piso', 0); pon(p.malla('of_piso'), 'piso')
    p = Pieza(); p.caja((-4.7, 10.12, ALTO / 2), (17.0, .24, ALTO), 'muro', .006); p.caja((-13.12, 0, ALTO / 2), (.24, 20.48, ALTO), 'muro', .006); p.caja((13.12, 10.12, ALTO / 2), (.26, .26, ALTO), 'muro', .006)
    _ventanal(p, 3.8, 13., 0, 10.12); _ventanal(p, -10., 10., 1, 13.12)
    for a, b, c, d in ((-13, 9.985, 3.8, 9.985), (-12.985, -10, -12.985, 10)): p.caja(((a + c) / 2, (b + d) / 2, .05), (max(c - a, .02), max(d - b, .02), .10), 'grafito', .003)
    # lambrín de listones de nogal al centro del muro del fondo, con repisa de luz
    for i in range(62): p.caja((-3.25 + i * .105, 9.955, 1.45), (.062, .05, 2.9), 'nogal', .003, None, 1)
    p.caja((-.05, 9.985, 1.45), (6.5, .02, 2.9), 'negro', 0); p.caja((-.05, 9.94, 2.93), (6.62, .10, .05), 'grafito', .004)
    pon(p.malla('of_muros'), 'muros')
    p = Pieza(); p.lamina((3.8, 10.12), (13., 10.12), .36, 3.92, 'ventana'); p.lamina((13.12, -10.), (13.12, 10.), .36, 3.92, 'ventana'); pon(p.malla('of_ventanas'), 'vidrios')
    if cerrado:
        p = Pieza(); p.caja((0, 0, ALTO + .1), (26.4, 20.5, .2), 'muro_liso', 0); p.caja((0, -10.12, ALTO / 2), (26.4, .24, ALTO), 'muro', .006)
        for i in range(7): p.caja((-12 + i * 4, 0, ALTO - .16), (.22, 20.2, .32), 'muro_liso', .008)
        for x, y, g in ISLAS:
            for q in (-.38, .38): p.caja((x, y + q, 2.86), (2.9, .07, .075), 'grafito', .004)
            for a in (-1.2, 1.2):
                for q in (-.38, .38): p.tubo([(x + a, y + q, 2.9), (x + a, y + q, ALTO)], .003, 'negro', 6)
        pon(p.malla('of_techo'), 'techo'); p = Pieza()
        for x, y, g in ISLAS:
            for q in (-.38, .38): p.caja((x, y + q, 2.82), (2.86, .05, .006), 'led', 0)
        pon(p.malla('of_luminarias'), 'techo', grupo='artificial'); p = Pieza(); R = random.Random(11)
        for i in range(46):   # edificios de porcelana tras las ventanas; no dan sombra dentro
            a = math.radians(-60 + i * 4.2); d = R.uniform(45, 130); w = R.uniform(10, 20); h = R.uniform(8, 20) + d * .16; p.caja((13 + d * math.cos(a), 6 + d * math.sin(a), h / 2 - 14), (w, R.uniform(10, 18), h), 'exterior', 0, (0, 0, a))
        pon(p.malla('of_exterior'), 'techo').visible_shadow = False

def _divisiones(pon, alto):
    f = Pieza(); v = Pieza(); H = 2.45; hechos = set()
    for x0, y0, x1, y1 in DIVISIONES:
        L = math.hypot(x1 - x0, y1 - y0); n = max(1, round(L / 1.25)); ex = abs(x1 - x0) > abs(y1 - y0); D = lambda a, b, h: (a, b, h) if ex else (b, a, h); m = ((x0 + x1) / 2, (y0 + y1) / 2)
        for z, h, b in ((.035, .07, .06), (H, .05, .055), (.92, .032, .04)): f.caja((*m, z), D(L + .055, b, h), 'grafito', .004)
        for i in range(n + 1):
            q = (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n); k = (round(q[0], 1), round(q[1], 1))
            if k not in hechos: f.caja((*q, H / 2), (.055, .055, H), 'grafito', .005); hechos.add(k)
        v.lamina((x0, y0), (x1, y1), .03, H - .02, 'vidrio')
    pon(f.malla('of_perfiles'), 'vidrios'); pon(v.malla('of_cristales'), 'vidrios')

def _alrededor(pon, R, caos, alto, bajo, ver, caj, car, res, hp, bol):
    palma = [_una(f'palma{i}', m_palma, i + 1, 64 if not bajo else 26, [1.45, 1.2, 1.65][i]) for i in range(3)]
    for i, (x, y, t) in enumerate(PLANTAS):
        d = palma[i % 3] if t == 'g' or not ver else ver['planta_alta' if t == 'a' else 'planta_baja']; pon(d, 'plantas', (x, y, 0), R.uniform(0, 6), R.uniform(.95, 1.2) if t == 'g' else 1.45 if t == 'a' else 1.2)
    libs = [_una(f'librero{i}', m_librero, 2.46, 1.24, 3, i) for i in range(3)]; altos = [_una(f'librero_alto{i}', m_librero, 1.64, 2.12, 5, 20 + i) for i in range(2)]; arch = [_una('arch3', m_archivador), _una('arch2', m_archivador, 1.2, .74, 2)]
    muebles = [(libs[i % 3], (-11.2 + i * 2.5, 9.77, 0), 0) for i in range(3)] + [(altos[i % 2], (-12.78, -7.6 + i * 1.68, 0), -math.pi / 2 + math.pi) for i in range(4)] + [(libs[(i + 1) % 3], (-12.78, 1.4 + i * 2.5, 0), math.pi / 2) for i in range(3)]
    muebles += [(arch[1], (4.6 + i * 1.21, 9.70, 0), 0) for i in range(6)] + [(arch[0], (12.72, -6.4 + i * .81, 0), -math.pi / 2) for i in range(5)] + [(arch[0], (-2.86 + i * .81, .92, 0), 0) for i in range(3)] + [(arch[0], (9.0 + i * .81, -6.6, 0), 0) for i in range(3)] + [(libs[2], (-9.6, -4.6, 0), 0), (libs[0], (-7.1, -4.6, 0), 0)]
    for d, p, g in muebles: pon(d, 'muebles', p, g)
    # cajas de archivo encima y en pilas
    sup = [(-11.2 + i * .47 + R.uniform(-.03, .03) - .9, 9.77, 1.25) for i in range(14)] + [(-12.78, .55 + i * .5, 1.25) for i in range(13)] + [(12.72, -6.5 + i * .5, 1.06) for i in range(7)] + [(-3. + i * .47, .92, 1.06) for i in range(5)] + [(-10.7 + i * .47, -4.6, 1.25) for i in range(10)] + [(9. + i * .47, -6.6, 1.06) for i in range(4)] + [(4.4 + i * .5, 9.7, .75) for i in range(14)]
    for i, (x, y, z) in enumerate(sup):
        ladoY = abs(x) > 12.5; t = R.random()
        if t < (.82 if caos else .28): 
            pon(caj[R.choice([0, 1, 2, 2]) if caos else R.choice([0, 1])], 'muebles', (x, y, z), (math.pi / 2 if ladoY else 0) + R.gauss(0, .08 if caos else .01), 1 if not ladoY else 1)
            if caos and R.random() < .35: pon(caj[R.randrange(2)], 'muebles', (x + R.uniform(-.03, .03), y, z + .29), (math.pi / 2 if ladoY else 0) + R.gauss(0, .12))
        elif not bajo and t < (.95 if caos else .4): pon(car[R.randrange(4)], 'muebles', (x, y, z), R.gauss(0, .3 if caos else .02))
    if caos:
        for cx, cy, n in ((-9.4, 6.9, 7), (-3.95, 2.2, 6), (-9.7, -1.9, 5), (2.5, 2.3, 5), (8.6, 7.1, 7), (9.6, -.9, 5), (-1.9, -3.2, 6), (3.6, -4.9, 6), (-8.6, 1.9, 4), (3.7, 8.6, 5), (8.9, 3.3, 4)):
            for i in range(n):
                a = i // 3; b = i % 3; pon(caj[R.choice([0, 1, 2]) if i + 3 >= n else R.randrange(2)], 'muebles', (cx + (b - 1) * .44 * (b < 2) + (.05 if b == 2 else 0) + R.gauss(0, .02), cy + (.36 if b == 2 else 0) + R.gauss(0, .02), a * .29), R.gauss(0, .1))
        for i in range(90 if alto else 40):
            x, y, g = ISLAS[R.randrange(6)]; a = R.uniform(0, 6.3); d = R.uniform(1.7, 3.2); pon(hp[R.randrange(6)], 'muebles', (max(-12.4, min(12.3, x + math.cos(a) * d * 1.2)), max(-7.5, min(9.2, y + math.sin(a) * d)), .002 + i * 1e-5), R.uniform(0, 6.3))
        for i in range(9): x, y, g = ISLAS[i % 6]; pon(car[R.randrange(4)], 'muebles', (x + R.choice([-1, 1]) * R.uniform(1.85, 2.2), y + R.uniform(-1.2, 1.2), 0), R.uniform(0, 6))

# ---------- luz y cámara ----------
LUZ = {'atardecer': dict(sol=(1., .64, .34), fuerza=11., elev=25, azim=33, ang=1.1, cenit=(.30, .36, .48), horizonte=(1., .74, .50), cielo=.85, dentro=3.2, art=(1., .74, .47), art_w=75),
       'manana': dict(sol=(1., .92, .80), fuerza=6., elev=33, azim=40, ang=1.6, cenit=(.50, .66, .92), horizonte=(.95, .97, 1.), cielo=1.35, dentro=3.6, art=(1., .93, .84), art_w=45)}
def luces(luz, cerrado=False):
    k = LUZ[luz]; sc = bpy.context.scene; col = bpy.data.collections.new('luces_' + luz); sc.collection.children.link(col); vl = bpy.context.view_layer
    for g in ('sol', 'cielo', 'artificial', 'pantallas'):
        if g not in vl.lightgroups: vl.lightgroups.add(name=g)
    def pon(n, d, p=(0, 0, 0), r=(0, 0, 0), g=None): o = bpy.data.objects.new(n, d); o.location = p; o.rotation_euler = r; o.lightgroup = g; col.objects.link(o); return o
    s = bpy.data.lights.new('sol', 'SUN'); s.energy = k['fuerza']; s.angle = math.radians(k['ang']); s.color = k['sol']; e, a = math.radians(k['elev']), math.radians(k['azim'])
    hacia = V((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))); pon('sol', s, (0, 0, 8), hacia.to_track_quat('Z', 'Y').to_euler(), 'sol')
    w = bpy.data.worlds.new('cielo_' + luz); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    t = w.node_tree; bg = t.nodes['Background']; n = lambda x: t.nodes.new('ShaderNode' + x); co = n('TexCoord'); sx = n('SeparateXYZ'); t.links.new(co.outputs['Generated'], sx.inputs[0]); mr = n('MapRange'); t.links.new(sx.outputs[2], mr.inputs[0]); mr.inputs[1].default_value = -.02; mr.inputs[2].default_value = .55
    mx = n('Mix'); mx.data_type = 'RGBA'; t.links.new(mr.outputs[0], mx.inputs[0]); mx.inputs[6].default_value = (*k['horizonte'], 1); mx.inputs[7].default_value = (*k['cenit'], 1); t.links.new(mx.outputs[2], bg.inputs[0]); w.lightgroup = 'cielo'
    # bajo techo el cielo solo entra por las ventanas: alumbra más de lo que se ve para no quemar los cristales
    lp = n('LightPath'); fz = n('Mix'); fz.data_type = 'FLOAT'; t.links.new(lp.outputs['Is Camera Ray'], fz.inputs[0]); fz.inputs[2].default_value = k['cielo'] * (k['dentro'] if cerrado else 1); fz.inputs[3].default_value = k['cielo']; t.links.new(fz.outputs[0], bg.inputs[1])
    for i, (x, y, g) in enumerate(ISLAS):
        d = bpy.data.lights.new('isla', 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = 2.8, .8; d.energy = k['art_w'] * (1.6 if cerrado else 1); d.color = k['art']; pon(f'luz_isla{i}', d, (x, y, 2.78), (0, 0, g), 'artificial')
    return col

CAMARAS = {'general': dict(lugar=(1.5, -17, 12.5), giro=(math.radians(55), 0, math.radians(4)), lente=38, foco=19, f=.8),
           'puesto': dict(lugar=(-1.35, -6.9, 1.62), mira=(1.6, 1.2, .98), lente=35, foco=3.0, f=2.8)}
def camara(cual='general'):
    k = CAMARAS[cual]; c = bpy.data.cameras.new(cual); o = bpy.data.objects.new('camara_' + cual, c); c.lens = k['lente']; c.clip_start = .05; o.location = k['lugar']
    o.rotation_euler = k['giro'] if 'giro' in k else (V(k['mira']) - V(k['lugar'])).to_track_quat('-Z', 'Y').to_euler()
    c.dof.use_dof = True; c.dof.focus_distance = k['foco']; c.dof.aperture_fstop = k['f']; bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; bpy.context.view_layer.update(); return o

if __name__ == '__main__':
    # python oficina.py general caos alto atardecer [escala] [muestras] [salida]   (pasar por la cola)
    import sys, time, resource, estilo
    a = sys.argv[1:]; cam, est, det, luz = a[:4]; esc = float(a[4]) if len(a) > 4 else .3; mu = int(a[5]) if len(a) > 5 else 24; sal = a[6] if len(a) > 6 else f'{cam}_{est}_{det}_{luz}'
    bpy.ops.wm.read_factory_settings(use_empty=True); t = time.time(); o = construir(est, det, luz, cerrado=cam != 'general'); c = camara(cam); print(f'armada en {time.time() - t:.1f} s')
    sc = bpy.context.scene; estilo.preparar(sc, mu, esc); dg = bpy.context.evaluated_depsgraph_get(); n = tri = 0; TR = {}
    for i in dg.object_instances:
        if i.object.type == 'MESH':
            d = i.object.data; n += 1
            if d.name not in TR: TR[d.name] = sum(len(p.vertices) - 2 for p in d.polygons)
            tri += TR[d.name]
    print(f'{n} objetos, {len(TR)} mallas, {sum(TR.values()) / 1e6:.2f} M triángulos únicos, {tri / 1e6:.2f} M instanciados'); os.makedirs(os.path.join(RAIZ, 'renders', 'oficina'), exist_ok=True)
    sc.render.filepath = os.path.join(RAIZ, 'renders', 'oficina', sal + '.png'); t = time.time(); bpy.ops.render.render(write_still=True); print(f'render {time.time() - t:.1f} s, memoria máxima {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024} MB')
