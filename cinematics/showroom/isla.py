"""La isla y el pabellón del showroom: geometría, plantas, puntos del recorrido y luz horneada con Cycles.

  isla.py exportar <isla.glb> <mundo.json>          malla para el navegador y datos (estaciones, choques, plantas)
  isla.py hornear dia|noche suelo|casa <lado> <muestras> <salida.npy>
  isla.py ver dia|noche <imagen.png> [muestras]     vistas de control
  isla.py cartoon <salida.json>                     la versión de pocas caras (hace falta contourpy)

Metros. Aquí Z es arriba y Y es el norte; en el navegador (x, y, z) = (x, z, -y). El visitante llega por el sur.
Si cambia una medida hay que exportar y hornear otra vez: el navegador lee todo de mundo.json."""
import bpy, sys, os, math, json, random
import numpy as np
from mathutils import Vector, Matrix
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'shared'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
pi, tau, sin, cos = math.pi, math.tau, math.sin, math.cos
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# ---------------------------------------------------------------- medidas
A, B, CY = 18.0, 13.0, 3.0                      # muro: elipse centrada en (0, CY)
FI = math.radians(122)                          # el muro va de -FI a +FI desde el norte; al sur queda abierto
ALTO = 5.0                                      # alero del fondo
OA, OB = 5.0, 4.0                               # óculo
LADO = 38.0                                     # el mapa del suelo cubre [-LADO, LADO]²
PAN, PAL, PZ = 5.6, 3.15, .92                   # pantalla: ancho, alto, altura de la base
SOL = {'dia': Vector((.62, -.50, .60)).normalized(), 'noche': Vector((-.52, .72, .46)).normalized()}

fis = np.linspace(-FI, FI, 4001); px, py = A * np.sin(fis), CY + B * np.cos(fis); largo = np.concatenate([[0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))]); L = largo[-1]
def muro(s, sep=0.):
    """Punto del muro a s metros del extremo oeste, con su normal hacia adentro y su derecha (mirando al muro)."""
    f = np.interp(s, largo, fis); t = np.array([A * cos(f), -B * sin(f)]); t /= np.hypot(*t); n = np.array([-t[1], t[0]]) * -1.
    p = np.array([A * sin(f), CY + B * cos(f)]); n = n if np.dot(n, np.array([0, CY]) - p) > 0 else -n
    return p + n * sep, n, t, f
PASO = L / 6
EST = []; PORTICO = np.array([8.3, -21.8])       # el aro «¿Y tu empresa?», en su terraza al este de la plaza
for k in range(6):
    p, n, t, f = muro((k + .5) * PASO); c = p + n * 1.05 - t * 1.45; pod = p + n * 2.05 + t * 3.35; q = p + n * 6.0 - t * 2.3; rot = muro((k + .5) * PASO + 3.3, .14)
    EST.append(dict(muro=p, n=n, t=t, pantalla=c, podio=pod, mira=q, rotulo=rot[0], rn=rot[1]))
def elipse(x, y, a, b, cy=CY): r = np.sqrt((x / a) ** 2 + ((y - cy) / b) ** 2); return (r - 1) * np.minimum(a, b) * (r > 0)
def segm(x, y, x0, y0, x1, y1, r): dx, dy = x1 - x0, y1 - y0; t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1); return np.hypot(x - x0 - t * dx, y - y0 - t * dy) - r
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def camino(x, y):
    """Distancia al borde del pavimento (negativa adentro)."""
    d = elipse(x, y, A + 1.5, B + 1.5); d = smin(d, np.hypot(x, y + 18.5) - 6.6, 5.); d = smin(d, segm(x, y, 0, -20, 0, -29.5, 2.5), 2.5); d = smin(d, np.hypot(x, y + 30.5) - 3.3, 1.6); d = smin(d, np.hypot(x - PORTICO[0], y - PORTICO[1]) - 2.7, 1.8)
    for e in (-1, 1):
        arco = np.abs(np.hypot(x - e * 11.5, y + 8.5) - 13.6) - 1.25                                          # senderos laterales
        arco = np.maximum(arco, np.maximum(-(y + 19.2) , -(e * x - 9.5))); d = smin(d, np.where(y < 2, arco, 9.), 1.2); d = smin(d, np.hypot(x - e * 25.6, y + 7.) - 3.0, 1.6)
    return d
def agua(x, y): return np.minimum(*[np.sqrt(((x - e * 11.7) / 1.75) ** 2 + (y + 15.0) ** 2) - 2.35 for e in (-1, 1)])
def orilla(t): return 35.2 + 1.3 * np.sin(3 * t + .8) + .9 * np.sin(5 * t + 2.1) + .5 * np.sin(9 * t) - 5.0 * np.maximum(0, np.sin(t)) ** 2     # radio de la isla según el ángulo
def borde(x, y): return np.hypot(x, y) - orilla(np.arctan2(y, x))
def altura(x, y):
    """Relieve del césped. En el pavimento es 0."""
    d = camino(x, y); a = agua(x, y); e = borde(x, y); m = ss(.8, 5.5, d) * ss(.2, 2.5, a) * ss(-.3, -5, e); return .03 * ss(0, .15, d) * ss(-.1, .1, a) + m * (.42 + .34 * np.sin(x * .27 + 1) * np.cos(y * .23)) - .55 * ss(-1.6, .2, e)
def alero(f, r):
    """Altura del cielo raso: r va de 0 (óculo) a 1 (borde)."""
    s = (1 - np.cos(f)) / 2; return ALTO + .25 + 1.75 * s ** 1.6 + (.75 - .55 * s) * (1 - r) ** 1.4 + .34 * np.cos(2 * f) * r * r * s - .20 * r ** 4
def planta(f, r):                                                                                              # del óculo al borde del techo, en planta
    s = (1 - np.cos(f)) / 2; a, b = A + 2.6 + 1.2 * np.sin(f) ** 2, B + 2.6 + 3.2 * s ** 3; q = r; return (OA + (a - OA) * q) * np.sin(f), CY + (OB + (b - OB) * q) * np.cos(f)

# ---------------------------------------------------------------- materiales (los del navegador se ponen en mundo.js por nombre)
def mat(n, c, r=.6, m=0., e=None, f=1.):
    x = bpy.data.materials.new(n); x.use_nodes = True; b = x.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (*c, 1); b['Roughness'].default_value = r; b['Metallic'].default_value = m
    if e: b['Emission Color'].default_value = (*e, 1); b['Emission Strength'].default_value = f
    return x
NOCHE = 'noche' in sys.argv
M = {n: mat(n, *a) for n, a in dict(yeso=((.80, .785, .765), .7), listones=((.60, .445, .30), .55), roble=((.62, .46, .30), .5), metal=((.045, .048, .055), .4, .6), blanco=((.84, .84, .83), .35), hormigon=((.52, .51, .49), .8), tierra=((.10, .07, .05), .95),
     led=((1, 1, 1), .5, 0, (1, .80, .56), 11. if NOCHE else 10.), ledt=((1, 1, 1), .5, 0, (.16, .95, .80), 5. if NOCHE else 1.6), suelo=((.50, .49, .47), .5), roca=((.36, .33, .30), .9), hoja=((.16, .30, .09), .8), flor=((.8, .5, .62), .8), lila=((.38, .26, .62), .8), tronco=((.20, .14, .10), .9)).items()}
def color_vertice(m):
    t = m.node_tree; a = t.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; t.links.new(a.outputs['Color'], t.nodes['Principled BSDF'].inputs['Base Color'])
M['planta'] = mat('planta', (.2, .4, .1), .8); color_vertice(M['planta']); color_vertice(M['roca'])

class Malla:
    """Acumula caras con su material, UV en metros y, si se da, su lugar fijo en el mapa de luz."""
    def __init__(s): s.v = []; s.f = []; s.m = []; s.uv = []; s.luz = []; s.sua = []; s.n = 0
    def rejilla(s, P, uv, mat_, luz=None, dar_vuelta=False, suave=True):
        P = np.asarray(P, float); nj, ni = P.shape[:2]; b = s.n; s.v.append(P.reshape(-1, 3)); s.n += nj * ni; uv = np.asarray(uv, float); lz = None if luz is None else np.asarray(luz, float)
        for j in range(nj - 1):
            for i in range(ni - 1):
                q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]; q = q[::-1] if dar_vuelta else q
                s.f.append([b + a * ni + c for a, c in q]); s.m.append(mat_); s.sua.append(suave); s.uv += [tuple(uv[a, c]) for a, c in q]; s.luz += [tuple(lz[a, c]) if lz is not None else None for a, c in q]
    def caras(s, V, F, mat_, uv=None, suave=False):
        b = s.n; V = np.asarray(V, float); s.v.append(V); s.n += len(V)
        for q in F:
            s.f.append([b + i for i in q]); s.m.append(mat_); s.sua.append(suave); s.luz += [None] * len(q)
            p = V[list(q)]; nrm = np.abs(np.cross(p[1] - p[0], p[2] - p[0])); e = int(np.argmax(nrm)); ej = [(1, 2), (0, 2), (0, 1)][e]; s.uv += [tuple(uv[i]) for i in q] if uv is not None else [(a[ej[0]], a[ej[1]]) for a in p]
    def prisma(s, C, z0, z1, mat_, bisel=0., tapa=None, suave=False, abajo=False):
        """Contorno en planta (antihorario) levantado de z0 a z1, con un canto matado arriba."""
        C = np.asarray(C, float); n = len(C); cen = C.mean(0); N = []; niv = [(C, z0), (C, z1 - bisel)]
        if bisel: d = cen - C; d /= np.linalg.norm(d, axis=1, keepdims=True); niv.append((C + d * bisel, z1))
        V = np.concatenate([np.column_stack([c, np.full(n, z)]) for c, z in niv]); F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(niv) - 1) for i in range(n)]
        u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([C, C[:1]]), axis=0), axis=1))])
        s.caras(V, F, mat_, np.concatenate([np.column_stack([u[:n], np.full(n, z)]) for _, z in niv]), suave); k = len(niv) - 1; s.caras(V[k * n:], [tuple(range(n))], tapa or mat_)
        if abajo: s.caras(V[:n], [tuple(range(n))[::-1]], mat_)
    def caja(s, c, ex, ey, ez, mat_, giro=(1, 0), bisel=.0):
        gx = np.array(giro, float); gy = np.array([-gx[1], gx[0]]); c = np.array(c, float); C = [c[:2] + gx * a * ex / 2 + gy * b * ey / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; s.prisma(C, c[2], c[2] + ez, mat_, bisel, abajo=c[2] > .02)
    def objeto(s, nombre, mats, luz=True):
        me = bpy.data.meshes.new(nombre); me.from_pydata(np.concatenate(s.v).tolist(), [], s.f)
        for m in mats: me.materials.append(M[m])
        ix = {m: i for i, m in enumerate(mats)}; me.polygons.foreach_set('material_index', [ix[m] for m in s.m]); me.polygons.foreach_set('use_smooth', s.sua)
        a = me.uv_layers.new(name='UVMap'); a.data.foreach_set('uv', np.array(s.uv, np.float32).ravel())
        if luz: b = me.uv_layers.new(name='Luz'); b.data.foreach_set('uv', np.array([q or (-1, -1) for q in s.luz], np.float32).ravel())
        me.update(); o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); return o
circulo = lambda c, r, n=40, ry=None: [(c[0] + r * cos(tau * i / n), c[1] + (ry or r) * sin(tau * i / n)) for i in range(n)]

# ---------------------------------------------------------------- suelo: un solo mapa visto desde arriba
def suelo():
    m = Malla(); nt, rs = 220, np.concatenate([np.linspace(0, 1, 46)]); T = np.linspace(0, tau, nt + 1); R = orilla(T); P = np.zeros((len(rs), nt + 1, 3))
    for j, r in enumerate(rs): x, y = R * r * np.cos(T), R * r * np.sin(T); P[j] = np.column_stack([x, y, altura(x, y) - .10 * (agua(x, y) < 0)])
    luz = (P[..., :2] / LADO + 1) / 2; m.rejilla(P, P[..., :2], 'suelo', luz, dar_vuelta=True); o = m.objeto('suelo', ['suelo']); return o

from mathutils import noise
def ruido(p, e, sem=0): return np.array([noise.fractal(Vector((a[0] * e + sem, a[1] * e, a[2] * e)), 1., 2.1, 5) for a in p])
def roca(nombre, R, hondo, sem, nt=110, nr=16, cima=False):
    """Base rocosa que baja en punta. Colores por vértice."""
    T = np.linspace(0, tau, nt + 1)[:-1]; V = []; rad = R(T) if callable(R) else np.full(nt, R)
    for j in range(nr + 1):
        q = j / nr; k = (1 - q) ** .62 * (1 - .10 * sin(q * 9)) + .02; z = -hondo * q ** 1.12; V += [(rad[i] * k * cos(T[i]), rad[i] * k * sin(T[i]), z) for i in range(nt)]
    V = np.array(V); n = ruido(V, .16, sem); n2 = ruido(V, .55, sem + 9); f = np.repeat(np.linspace(0, 1, nr + 1), nt); d = V[:, :2] / np.maximum(np.linalg.norm(V[:, :2], axis=1, keepdims=True), .01); am = ss(0, .10, f) * (rad.mean() / 35) ** .5
    V[:, :2] += d * (n * 5.2 + n2 * 1.5)[:, None] * am[:, None]; V[:, 2] += (n2 * 2.4 - .5) * am - .5 * (f == 0) * (0 if cima else 1); F = [(j * nt + i, (j + 1) * nt + i, (j + 1) * nt + (i + 1) % nt, j * nt + (i + 1) % nt) for j in range(nr) for i in range(nt)]
    if cima: F.append(tuple(range(nt)))
    me = bpy.data.meshes.new(nombre); me.from_pydata(V.tolist(), [], F); me.materials.append(M['roca']); c = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); g = np.clip(.5 + n2 * .9, 0, 1)[:, None]
    col = np.array([.30, .27, .245]) * (1 - g) + np.array([.56, .51, .455]) * g; mus = (np.clip(1.15 - f * 9 + n * 1.2, 0, 1) * (1 - .5 * f))[:, None]; col = col * (1 - mus) + np.array([.20, .30, .10]) * mus; col *= (1 - .45 * f)[:, None]
    if cima: col[f == 0] = (.24, .40, .12)
    c.data.foreach_set('color', np.column_stack([col, np.ones(len(col))]).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(F)); o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); return o

# ---------------------------------------------------------------- pabellón
CHOCA = dict(circulos=[], tramos=[])                                                                            # para el navegador
def casa():
    m = Malla(); nf = 180; F = np.linspace(-pi, pi, nf + 1); R = np.linspace(0, 1, 15); S = np.zeros((len(R), nf + 1, 3)); T = S.copy()
    for j, r in enumerate(R): x, y = planta(F, r); z = alero(F, r); S[j] = np.column_stack([x, y, z]); T[j] = np.column_stack([x, y, z + .16 + (1.05 - .25 * np.cos(F)) * (4 * r * (1 - r)) ** .6 * (.75 + .25 * r)])
    arco = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S[7, :, :2], axis=0), axis=1))]); hondo = np.linalg.norm(S[-1] - S[0], axis=1); U = np.stack([R[:, None] * hondo[None], np.tile(arco, (len(R), 1))], -1)      # los listones del techo corren en anillos
    u01 = np.tile((F + pi) / tau, (len(R), 1)); fr = lambda a, b, v: np.stack([u01[:, :] * .996 + .002, np.tile((a + .004 + (b - a - .008) * v)[:, None], (1, nf + 1))], -1)
    m.rejilla(S, U, 'listones', fr(0, .18, R), dar_vuelta=True); m.rejilla(T, U, 'blanco', fr(.18, .27, R))      # la normal decide de qué lado se hornea la luz
    for j, v in ((-1, True), (0, False)): m.rejilla(np.stack([S[j], T[j]]), np.stack([np.column_stack([arco, 0 * arco]), np.column_stack([arco, 0 * arco + .2])]), 'blanco', np.stack([np.column_stack([u01[0] * .996 + .002, 0 * arco + (.272 if v else .284)]), np.column_stack([u01[0] * .996 + .002, 0 * arco + (.280 if v else .292)])]), dar_vuelta=v)
    # cuello del óculo y tres aros de luz en el cielo raso
    x, y = planta(F, 0.); z = alero(F, 0.); c = np.stack([np.column_stack([x * .985, CY + (y - CY) * .985, z - .16]), np.column_stack([x * .985, CY + (y - CY) * .985, z + .75])]); m.rejilla(c, np.stack([np.column_stack([arco, 0 * arco]), np.column_stack([arco, 0 * arco + .9])]), 'blanco', np.stack([np.column_stack([u01[0] * .996 + .002, 0 * arco + .296]), np.column_stack([u01[0] * .996 + .002, 0 * arco + .308])]))
    for r0, r1, mt in ((.045, .062, 'led'), (.36, .371, 'led'), (.68, .691, 'led')):
        a = [np.column_stack([*planta(F, r), alero(F, r) - .012]) for r in (r0, r1)]; m.rejilla(np.stack(a), np.zeros((2, nf + 1, 2)), mt)
    # muro: adentro listones entre dos franjas de yeso, afuera yeso
    n = 150; s = np.linspace(0, L, n + 1); I = [muro(q) for q in s]; p = np.array([i[0] for i in I]); nn = np.array([i[1] for i in I]); f = np.array([i[3] for i in I])
    rr = lambda q: np.array([np.interp(0, [0], [0])] * 0); techo = np.array([alero(a, .80) + .12 for a in f]); us = s / L * .996 + .002
    def franja(z0, z1, sep, mt, v0, v1, dar=False): P = np.stack([np.column_stack([p + nn * sep, np.broadcast_to(z, n + 1)]) for z in (z0, z1)]); m.rejilla(P, np.stack([np.column_stack([s, np.broadcast_to(z, n + 1)]) for z in (z0, z1)]), mt, np.stack([np.column_stack([us, 0 * s + v]) for v in (v0, v1)]), dar_vuelta=dar)
    franja(0, .10, .03, 'metal', .312, .316); franja(.10, .10, .015, 'metal', .316, .3165); franja(.10, 4.35, 0, 'listones', .32, .385); franja(4.35, 4.35, .02, 'yeso', .386, .387); franja(4.42, techo, 0, 'yeso', .388, .402); franja(4.36, 4.42, .012, 'led', .4022, .4028); franja(0, techo + .1, -.32, 'yeso', .405, .43, True)
    for e, k in ((0, 0), (n, n)):                                                                              # remates: aletas curvas que suben del piso al alero
        q, nr, t = p[k], nn[k], I[k][2] * (-1 if k == 0 else 1); V = []; nz = 14
        for z in np.linspace(0, 1, nz + 1): w = 1.0 + 1.9 * z ** 2.2; h = techo[k] * z; V += [(*(q + nr * .34 - t * .3), h), (*(q + nr * .34 + t * w), h), (*(q - nr * .34 + t * w), h), (*(q - nr * .34 - t * .3), h)]
        m.caras(V, [(4 * j + a, 4 * j + (a + 1) % 4, 4 * j + 4 + (a + 1) % 4, 4 * j + 4 + a)[::(-1 if k == 0 else 1)] for j in range(nz) for a in range(4)], 'blanco', suave=False); CHOCA['tramos'].append([*(q - t * .3), *(q + t * 1.2), .40])
    for k in range(1, 6):                                                                                       # separadores de roble entre estaciones
        q, nr, t, _ = muro(k * PASO); h = 3.9; pr = 1.7
        for i, d in enumerate(np.linspace(.18, pr, 9)): m.caja((*(q + nr * d), .0), .055, .13, h, 'roble', t, .008)
        m.caja((*(q + nr * (pr / 2 + .1)), .0), .10, pr + .2, .12, 'metal', t, .01); CHOCA['tramos'].append([*q, *(q + nr * pr), .12])
    # estaciones: marco de pantalla y podio
    for e in EST:
        c, nr, t = e['pantalla'], e['n'], e['t']; b = .07
        m.caja((*(c - nr * .10), PZ - b), PAN + 2 * b, .14, PAL + 2 * b, 'metal', t, .012)                      # la imagen va delante, en el navegador
        for a in (-1.9, 1.9): m.caja((*(c + t * a - nr * .10), 0), .09, .09, PZ - b, 'metal', t)
        m.caja((*(c - nr * .08), 0), PAN - .4, .42, .10, 'metal', t, .012); m.caja((*(c + nr * .20), .10), PAN - .6, .03, .02, 'ledt', t)
        d = e['podio']; m.prisma(circulo(d, 1.12, 48), .06, .44, 'blanco', .03, 'blanco', True); m.prisma(circulo(d, 1.03, 48), 0, .06, 'ledt'); CHOCA['circulos'].append([*d, 1.15]); CHOCA['tramos'].append([*(c - t * PAN / 2), *(c + t * PAN / 2), .32])
    # jardinera central con banca
    cen = (0, CY); m.prisma(circulo(cen, 3.0, 72, 2.7), 0, .46, 'blanco', .05, 'tierra', True); a = np.linspace(0, tau, 97)
    B0 = [np.column_stack([r * np.cos(a), CY + r * .92 * np.sin(a), 0 * a + z]) for r, z in ((3.02, .36), (3.62, .36), (3.66, .40), (3.66, .455), (3.62, .47), (2.9, .47))]; m.rejilla(np.stack(B0[1:]), np.stack([np.column_stack([a * 3.4, 0 * a + v]) for v in (.6, .66, .72, .75, 1.4)]), 'roble', dar_vuelta=False); m.prisma(circulo(cen, 3.40, 72, 3.13), .02, .08, 'led'); CHOCA['circulos'].append([0, CY, 3.7])
    # columnas de la fachada
    for g in (-154, -138, 138, 154):
        f_ = math.radians(g); x, y = planta(f_, .82); h = float(alero(f_, .82)); V = []; nv = 20
        for z, r in ((0, .20), (.05, .20), (.06, .085), (h - .5, .085), (h + .1, .19)): V += [(x + r * cos(tau * i / nv), y + r * sin(tau * i / nv), z) for i in range(nv)]
        m.caras(V, [(j * nv + i, j * nv + (i + 1) % nv, (j + 1) * nv + (i + 1) % nv, (j + 1) * nv + i) for j in range(4) for i in range(nv)], 'blanco', suave=True); CHOCA['circulos'].append([float(x), float(y), .28])
    # estanques, bancas, luminarias bajas, mostrador de bienvenida y pórtico «tu empresa»
    for e in (-1, 1):
        a = np.linspace(0, tau, 81); O = [np.column_stack([e * 11.7 + 1.75 * r * np.cos(a), -15 + r * np.sin(a), 0 * a + z]) for r, z in ((2.62, -.02), (2.62, .26), (2.58, .30), (2.36, .30), (2.32, .26), (2.32, -.12))]; m.rejilla(np.stack(O), np.stack([np.column_stack([a * 3.5, 0 * a + v]) for v in (0, .3, .35, .6, .65, 1.)]), 'blanco', dar_vuelta=False)
        for q in np.linspace(-1.9, 1.9, 5): CHOCA['circulos'].append([e * 11.7 + q, -15., 2.55])
        for x, y, g in ((e * 25.9, -5.1, e * .3), (e * 27.4, -8.2, e * 1.25)): gx = (cos(g), sin(g)); m.caja((x, y, .36), 1.9, .5, .07, 'roble', gx, .015); [m.caja((x + gx[0] * a, y + gx[1] * a, 0), .08, .40, .36, 'metal', gx) for a in (-.7, .7)]; CHOCA['circulos'].append([x, y, .9])
        for y in (-22.5, -25.5, -28.5): x = e * 3.0; m.caja((x, y, 0), .12, .12, .62, 'metal', bisel=.01); m.caja((x, y, .62), .122, .122, .05, 'led'); CHOCA['circulos'].append([x, y, .14])
    o = m.objeto('casa', ['yeso', 'listones', 'roble', 'metal', 'blanco', 'tierra', 'led', 'ledt']); return o

def uv_luz(o):
    """Lo que no tiene lugar fijo en el mapa de luz se reparte arriba de la fila .44."""
    me = o.data; n = len(me.loops); bpy.context.view_layer.objects.active = o; o.select_set(True); me.uv_layers.active = me.uv_layers['Luz']
    uv = np.empty(n * 2, np.float32); me.uv_layers['Luz'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); ini = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_start', ini); libre = uv[ini, 0] < 0
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT'); me.polygons.foreach_set('select', libre); bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0016, area_weight=0, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    w = np.empty(n * 2, np.float32); me.uv_layers['Luz'].data.foreach_get('uv', w); w = w.reshape(-1, 2); tot = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', tot); ml = np.repeat(libre, tot); a, b = w[ml].min(0), w[ml].max(0); w[ml] = (w[ml] - a) / (b - a) * np.array([.996, .556]) + np.array([.002, .442]); w[~ml] = uv[~ml]; me.uv_layers['Luz'].data.foreach_set('uv', w.ravel())

# ---------------------------------------------------------------- plantas: hojas como triángulos con color por vértice
class Mata:
    def __init__(s, sem): s.r = np.random.default_rng(sem); s.v = []; s.f = []; s.c = []; s.nn = []
    def pon(s, V, F, C, N): b = len(s.v); s.v += [tuple(p) for p in V]; s.f += [tuple(b + i for i in q) for q in F]; s.c += [tuple(np.clip(c, 0, 1)) for c in C]; s.nn += [tuple(n) for n in N]
    def tubo(s, a, b, r0, r1, c, n=6):
        a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d); u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u); V, C, N = [], [], []
        for p, r in ((a, r0), (b, r1)):
            for i in range(n): q = u * cos(tau * i / n) + w * sin(tau * i / n); V.append(p + q * r); N.append(q); C.append(np.array(c) * (.85 + .3 * s.r.random()))
        s.pon(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], C, N)
    def hoja(s, p, d, l, w, c, nrm):                                                                           # rombo doblado
        d = d / np.linalg.norm(d); u = np.cross(d, nrm); u /= max(np.linalg.norm(u), 1e-6); s.pon([p, p + d * l * .45 + u * w, p + d * l, p + d * l * .45 - u * w], [(0, 1, 2, 3)], [c * .82, c, c * 1.12, c], [nrm] * 4)
    def copa(s, c, rad, n, l, cols, achata=1., llena=.45):
        c = np.array(c, float); D = s.r.normal(size=(n, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True); R = (llena + (1 - llena) * s.r.random(n) ** .5) * rad; P = c + D * R[:, None] * np.array([1, 1, achata]); i = 0
        for p, d, r in zip(P, D, R):
            col = np.array(cols[s.r.integers(len(cols))], float) * (.62 + .42 * (r / rad)) * (.80 + .28 * max(-.4, d[2])) * (.9 + .2 * s.r.random()); e = d + s.r.normal(size=3) * .75; nm = d * .8 + np.array([0, 0, .35]) + s.r.normal(size=3) * .18; s.hoja(p, e, l * (.75 + .5 * s.r.random()), l * .36, col, nm / np.linalg.norm(nm))
    def objeto(s, n):
        me = bpy.data.meshes.new(n); me.from_pydata(s.v, [], s.f); me.materials.append(M['planta']); c = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); c.data.foreach_set('color', np.column_stack([np.array(s.c), np.ones(len(s.c))]).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(s.f)); me.update(); me.normals_split_custom_set_from_vertices([tuple(np.array(q) / np.linalg.norm(q)) for q in s.nn]); o = bpy.data.objects.new(n, me); return o
VERDE = [(.17, .30, .07), (.22, .37, .09), (.28, .43, .12)]; OLIVA = [(.27, .33, .19), (.34, .40, .25), (.40, .46, .31)]; ROSA = [(.94, .55, .68), (.98, .70, .79), (.90, .42, .60), (1., .84, .88)]; CIPRES = [(.08, .17, .06), (.11, .22, .08), (.14, .26, .09)]; LILA = [(.40, .27, .68), (.50, .35, .78), (.33, .22, .60)]
def arbol(sem, alto, cols, copas, n, l, tronco=(.24, .17, .13), r0=.13):
    a = Mata(sem); r = a.r; p = np.zeros(3); d = np.array([.10, .03, 1.]); k = 5; nodos = []
    for i in range(k): q = p + d * alto * .46 / k; a.tubo(p, q, r0 * (1 - .12 * i), r0 * (1 - .12 * (i + 1)), tronco, 8); p = q; d = d + r.normal(size=3) * np.array([.16, .16, 0])
    for i in range(copas):
        g = tau * i / copas + r.random() * .7; ab = .55 + .55 * r.random(); u = np.array([cos(g) * ab, sin(g) * ab, .75 + .5 * r.random()]); q = p - np.array([0, 0, alto * .05]); rr = r0 * .5
        for j in range(3): t = q + u * alto * .125; a.tubo(q, t, rr, rr * .66, tronco, 5); q = t; rr *= .66; u = u + r.normal(size=3) * .22
        nodos.append(q)
    nodos.append(p + np.array([0, 0, alto * .30]))
    for q in nodos: a.copa(q, alto * (.17 + .05 * r.random()), n // len(nodos), l, cols, .78)
    return a
def cipres(sem):
    a = Mata(sem); a.tubo((0, 0, 0), (0, 0, .5), .09, .08, (.22, .16, .12)); r = a.r
    for i in range(1150): z = r.random() ** .85; ra = .60 * (1 - z) ** .62 * min(1, z * 9 + .35) * (.82 + .2 * r.random()); g = tau * r.random(); d = np.array([cos(g), sin(g), 0.]); p = np.array([ra * d[0], ra * d[1], .32 + z * 5.4]); c = np.array(CIPRES[r.integers(3)]) * (.75 + .5 * r.random()); a.hoja(p - d * .06, d * .32 + np.array([0, 0, 1.]), .34 * (1 - .4 * z), .075, c, (lambda m: m / np.linalg.norm(m))(d + np.array([0, 0, .25])))
    return a
def lavanda(sem):
    a = Mata(sem); r = a.r
    for i in range(20):
        g, ab = tau * r.random(), .30 * r.random() ** .6; d = np.array([cos(g) * ab * 1.25, sin(g) * ab * 1.25, 1.]); h = .40 + .22 * r.random(); p0 = np.array([cos(g) * ab * .35, sin(g) * ab * .35, 0]); p1 = p0 + d * h; a.hoja(p0, d, h, .009, np.array((.30, .42, .22)), np.array([0, -.4, .9]))
        for j in range(7): q = p1 + d * (-.02 + .024 * j); e = tau * r.random(); w = np.array([cos(e), sin(e), .8]); a.hoja(q, w, .050 - .004 * j, .021, np.array(LILA[r.integers(3)]) * (.8 + .06 * j), (lambda m: m / np.linalg.norm(m))(w + np.array([0, 0, .4])))
    for i in range(16): g = tau * r.random(); a.hoja(np.array([cos(g) * .05, sin(g) * .05, 0]), np.array([cos(g), sin(g), 1.1]), .24, .016, np.array((.36, .45, .30)) * (.7 + .4 * r.random()), np.array([0, 0, 1.]))
    return a
def flor(sem, cols, n=9):
    a = Mata(sem); r = a.r
    for i in range(26): g = tau * r.random(); q = .22 * r.random() ** .5; a.hoja(np.array([cos(g) * q, sin(g) * q, .02]), np.array([cos(g), sin(g), .9]), .15 + .06 * r.random(), .032, np.array(VERDE[r.integers(3)]) * (.8 + .4 * r.random()), np.array([cos(g) * .3, sin(g) * .3, .9]))
    for i in range(n):
        g = tau * r.random(); q = .25 * r.random() ** .5; c = np.array([cos(g) * q, sin(g) * q, .17 + .13 * r.random()]); col = np.array(cols[r.integers(len(cols))]); a.hoja(np.array([c[0] * .5, c[1] * .5, 0]), c - np.array([c[0] * .5, c[1] * .5, 0]), np.linalg.norm(c) * .95, .005, np.array((.2, .34, .1)), np.array([0, 0, 1.]))
        for ca, m_ in ((6, .036), (5, .022)):
            for j in range(ca): e = tau * j / ca + ca; w = np.array([cos(e), sin(e), .35 if ca == 6 else 1.]); a.hoja(c, w, m_ * 1.5, m_ * .62, col * (1 if ca == 6 else .86), (lambda m: m / np.linalg.norm(m))(np.array([w[0] * .3, w[1] * .3, 1.])))
        a.hoja(c + np.array([-.008, 0, .012]), np.array([1, 0, .1]), .018, .009, np.array((.95, .75, .25)), np.array([0, 0, 1.]))
    return a
def pasto(sem):
    a = Mata(sem); r = a.r
    for i in range(13): g = tau * r.random(); q = .13 * r.random() ** .5; d = np.array([cos(g) * .45, sin(g) * .45, 1.]); c = np.array(((.27, .42, .11), (.33, .49, .14), (.23, .37, .10))[r.integers(3)]); p = np.array([cos(g) * q, sin(g) * q, -.01]); h = .10 + .10 * r.random(); u = np.array([-sin(g), cos(g), 0]) * .008; a.pon([p - u, p + u, p + d * h], [(0, 1, 2)], [c * .6, c * .6, c * 1.15], [(0, 0, 1)] * 3)
    return a
def arbusto(sem, cols=VERDE, n=720, l=.10): a = Mata(sem); a.copa((0, 0, .42), .52, n, l, cols, .86, .80); return a
ESPECIES = {'cerezo': lambda: arbol(3, 4.6, ROSA, 8, 3300, .135), 'olivo': lambda: arbol(8, 3.6, OLIVA, 6, 1700, .15, (.34, .30, .25), .17), 'central': lambda: arbol(5, 7.4, ROSA, 12, 8200, .15, r0=.21), 'cipres': lambda: cipres(4), 'lavanda': lambda: lavanda(6), 'rosa': lambda: flor(7, [(.95, .46, .60), (.98, .66, .74), (.90, .34, .50)]), 'margarita': lambda: flor(9, [(.98, .97, .93), (.96, .95, .98)], 11), 'pasto': lambda: pasto(10), 'arbusto': lambda: arbusto(11), 'boj': lambda: arbusto(12, CIPRES + VERDE, 760, .085)}

def sembrar():
    """Posiciones de las plantas: [x, y, giro, escala] por especie."""
    r = np.random.default_rng(20); P = {k: [] for k in ESPECIES}; ocup = []
    def libre(x, y, rad): return all((x - a) ** 2 + (y - b) ** 2 > (rad + c) ** 2 for a, b, c in ocup)
    def pon(k, x, y, e=1., rad=0., choca=0.): P[k].append([float(x), float(y), float(r.random() * tau), float(e)]); (ocup.append((x, y, rad)) if rad else 0); (CHOCA['circulos'].append([float(x), float(y), choca]) if choca else 0)
    P['central'].append([0, CY, .6, 1.])
    for x, y, e in ((-7.6, -23.2, 1.), (8.4, -28.0, .92), (-18.8, -21.5, 1.05), (18.4, -20.9, 1.1), (-29.6, -12.5, 1.), (30.0, -2.0, .95), (-29.8, 1.5, 1.1), (28.6, -14.2, 1.08), (-13.2, -28.2, .9), (15.2, -27.2, 1.)): pon('cerezo', x, y, e, 1.9, .3)
    for x, y, e in ((-19.0, -9.2, 1.), (18.6, -9.0, 1.05), (-24.3, -17.2, .95), (23.8, -16.6, 1.), (-4.9, -33.0, .8), (5.2, -33.0, .85)): pon('olivo', x, y, e, 1.6, .34)
    for g in np.linspace(-2.05, 2.05, 21): x, y = (A + 6.6 + 1.2 * r.random()) * sin(g), CY + (B + 5.6 + 1.2 * r.random()) * cos(g); pon('cipres', x, y, .85 + .4 * r.random(), .7, .45) if borde(x, y) < -1.4 and camino(x, y) > 1.2 else 0
    # setos bajos y lavanda siguiendo el pavimento; el jardín crece hacia afuera
    G = r.uniform(-37, 37, (90000, 2)); d = camino(G[:, 0], G[:, 1]); a = agua(G[:, 0], G[:, 1]); b = borde(G[:, 0], G[:, 1]); ok = (d > .25) & (a > .55) & (b < -1.0); G, d, a, b = G[ok], d[ok], a[ok], b[ok]
    sur = G[:, 1] < 1; dens = .5 + .5 * np.sin(G[:, 0] * .55 + 2) * np.cos(G[:, 1] * .48 + 1)
    for (x, y), D, W, Q in zip(G, d, a, dens):
        if len(P['lavanda']) < 430 and y < 4 and .35 < D < 1.9 and Q > .52 and libre(x, y, .24): pon('lavanda', x, y, .85 + .4 * r.random(), .20)
        elif len(P['boj']) < 95 and y < 6 and 1.4 < D < 4.5 and Q < .40 and libre(x, y, .62): pon('boj', x, y, .7 + .5 * r.random(), .5, .42)
        elif len(P['arbusto']) < 70 and D > 2.2 and Q > .75 and libre(x, y, .8): pon('arbusto', x, y, .9 + .6 * r.random(), .7, .5)
        elif len(P['rosa']) < 300 and .3 < D < 3.4 and y < 3 and .28 < Q < .55 and libre(x, y, .22): pon('rosa', x, y, .9 + .5 * r.random(), .19)
        elif len(P['margarita']) < 330 and .3 < D < 6 and y < 3 and libre(x, y, .22): pon('margarita', x, y, .9 + .5 * r.random(), .17)
    n = 0
    for (x, y), D in zip(G[::-1], d[::-1]):
        if n > 5200: break
        if D < 7 and y < 8: P['pasto'].append([float(x), float(y), float(r.random() * tau), float(.8 + .8 * r.random())]); n += 1
    for i in range(80): g = tau * r.random(); q = (.45 + .5 * r.random()); k = ('lavanda', 'margarita', 'rosa', 'margarita')[i % 4]; P[k].append([q * 2.75 * cos(g), CY + q * 2.45 * sin(g), float(r.random() * tau), .9 + .3 * r.random()])
    return P
def pisoz(x, y): return .44 if ((x / 3.) ** 2 + ((y - CY) / 2.7) ** 2) < 1 else float(altura(np.array(x), np.array(y)))

# ---------------------------------------------------------------- armar
def quieto(a): return [[round(float(v), 3) for v in q] for q in a]
def armar(plantas=True, sembradas=('cerezo', 'olivo', 'central', 'cipres', 'arbusto', 'boj', 'lavanda')):
    S = suelo(); K = casa(); uv_luz(K); R = roca('roca', orilla, 25, 3); P = sembrar(); O = {}
    if plantas:
        for k, f in ESPECIES.items(): O[k] = f().objeto('v_' + k)
        for k in sembradas:
            for x, y, g, e in P[k]: o = bpy.data.objects.new(k, O[k].data); o.location = (x, y, pisoz(x, y) - .02); o.rotation_euler.z = g; o.scale = (e,) * 3; sc.collection.objects.link(o)
    return S, K, R, P, O

def cielo(cual):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; t = w.node_tree; g = t.nodes['Background']; co = t.nodes.new('ShaderNodeTexCoord'); se = t.nodes.new('ShaderNodeSeparateXYZ'); ra = t.nodes.new('ShaderNodeValToRGB'); mp = t.nodes.new('ShaderNodeMapRange'); t.links.new(co.outputs['Generated'], se.inputs[0]); t.links.new(se.outputs['Z'], mp.inputs['Value']); mp.inputs['From Min'].default_value = -1; t.links.new(mp.outputs['Result'], ra.inputs['Fac']); t.links.new(ra.outputs['Color'], g.inputs['Color'])
    e = ra.color_ramp.elements; pal = [(0, (.80, .84, .90)), (.49, (.86, .90, .95)), (.52, (.70, .83, .98)), (1, (.20, .42, .85))] if cual == 'dia' else [(0, (.20, .27, .42)), (.5, (.20, .28, .46)), (1, (.05, .085, .19))]; e[0].position, e[0].color = pal[0][0], (*pal[0][1], 1); e[1].position, e[1].color = pal[-1][0], (*pal[-1][1], 1)
    for p, c in pal[1:-1]: q = e.new(p); q.color = (*c, 1)
    g.inputs['Strength'].default_value = 1.15 if cual == 'dia' else .30; s = bpy.data.objects.new('sol', bpy.data.lights.new('sol', 'SUN')); s.data.energy = 4.6 if cual == 'dia' else .42; s.data.color = (1, .90, .76) if cual == 'dia' else (.62, .75, 1); s.data.angle = math.radians(1.1 if cual == 'dia' else 2.5); s.rotation_euler = SOL[cual].to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(s)
    # cada pantalla ilumina con el color medio de su obra; dos focos por podio
    tono = [(.75, .52, .34), (.42, .56, .85), (.32, .52, .92), (.55, .56, .72), (.38, .46, .80), (.85, .66, .55)]; f = .8 if cual == 'dia' else 2.6
    for c, e in zip(tono, EST):
        l = bpy.data.objects.new('p', bpy.data.lights.new('p', 'AREA')); l.data.shape = 'RECTANGLE'; l.data.size, l.data.size_y = PAN, PAL; l.data.color = c; l.data.energy = f * 38; l.location = (*(e['pantalla'] + e['n'] * .06), PZ + PAL / 2); l.rotation_euler = Vector((*e['n'], 0)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
        q = e['podio']; l = bpy.data.objects.new('f', bpy.data.lights.new('f', 'SPOT')); l.data.energy = 200 if cual == 'dia' else 300; l.data.color = (1, .86, .68); l.data.spot_size = .62; l.data.spot_blend = .8; l.data.shadow_soft_size = .08; l.location = (*(q + e['n'] * 1.2), 4.9); l.rotation_euler = (Vector((*(q + e['n'] * 1.2), 4.9)) - Vector((*q, .4))).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(l)
def cycles(m):
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = m; c.use_adaptive_sampling = False; c.max_bounces = 6; c.diffuse_bounces = 4; c.glossy_bounces = 1; c.transmission_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.use_denoising = False; sc.view_settings.view_transform = 'Standard'

que = sys.argv[1]
if que == 'exportar':
    S, K, R, P, O = armar(True, ())
    islotes = [roca(f'islote{i}', r, h, 20 + i * 7, 40, 10, True) for i, (r, h) in enumerate(((5.2, 8), (3.6, 7)))]
    bpy.ops.object.select_all(action='DESELECT')
    for o in O.values(): sc.collection.objects.link(o)
    bpy.ops.export_scene.gltf(filepath=sys.argv[2], export_format='GLB', export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=True, export_yup=True, export_apply=False)
    w2 = lambda p: [round(float(p[0]), 3), round(-float(p[1]), 3)]
    json.dump(dict(lado=LADO, centro=w2((0, CY)), muro=dict(a=A, b=B, fi=round(FI, 4), alto=ALTO), oculo=[OA, OB], pantalla=[PAN, PAL, PZ], sol={k: [round(v.x, 4), round(v.z, 4), round(-v.y, 4)] for k, v in SOL.items()},
        estaciones=[{k: w2(e[k] if k not in 'nt' else e[k]) for k in ('muro', 'n', 't', 'pantalla', 'podio', 'mira', 'rotulo', 'rn')} for e in EST], portico=w2(PORTICO), inicio=w2((0, -30.4)),
        circulos=[[round(float(a), 2), round(-float(b), 2), round(float(c), 2)] for a, b, c in CHOCA['circulos']], tramos=[[round(float(a), 2), round(-float(b), 2), round(float(c), 2), round(-float(d), 2), e] for a, b, c, d, e in CHOCA['tramos']],
        muros=[w2(muro(s, -.16)[0]) for s in np.linspace(0, L, 41)], orilla=[round(float(orilla(-t)), 2) for t in np.linspace(0, tau, 73)[:-1]],
        plantas={k: [[round(q[0], 2), round(pisoz(q[0], q[1]) - .02, 2), round(-q[1], 2), round(q[2], 2), round(q[3], 2)] for q in v] for k, v in P.items()}), open(sys.argv[3], 'w'), separators=(',', ':'))
    n = 3072; g = (np.arange(n) + .5) / n * 2 - 1; X, Y = np.meshgrid(g * LADO, -g * LADO); d = np.clip(.5 + camino(X, Y) / 4, 0, 1); a = np.clip(.5 + agua(X, Y) / 4, 0, 1); im = np.stack([d, a, np.clip(altura(X, Y) + .3, 0, 1)], -1)[::3, ::3]
    from PIL import Image; Image.fromarray((im * 255 + .5).astype(np.uint8)).save(sys.argv[2].replace('.glb', '-mascara.webp'), lossless=True, method=6)
    print({k: (len(v), sum(len(p.vertices) - 2 for p in O[k].data.polygons)) for k, v in P.items()}, 'casa', len(K.data.polygons), 'L', round(L, 1), 'paso', round(PASO, 2))
elif que == 'hornear':
    cual, parte, lado, mu, sal = sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
    S, K, R, P, O = armar(True, ('cerezo', 'olivo', 'central', 'cipres') if parte == 'casa' else ('cerezo', 'olivo', 'central', 'cipres', 'arbusto', 'boj', 'lavanda')); cielo(cual); cycles(mu); o = {'suelo': S, 'casa': K}[parte]; im = bpy.data.images.new('h', lado, lado, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.generated_color = (0, 0, 0, 0)
    for m in o.data.materials: t = m.node_tree; n = t.nodes.new('ShaderNodeTexImage'); n.image = im; t.nodes.active = n
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; o.data.uv_layers.active = o.data.uv_layers['Luz']; o.data.uv_layers['Luz'].active_render = True
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, use_clear=True, margin=0, target='IMAGE_TEXTURES')
    a = np.empty(lado * lado * 4, np.float32); im.pixels.foreach_get(a); np.save(sal, a.reshape(lado, lado, 4).astype(np.float16)); print('horneado', cual, parte, a.reshape(-1, 4)[:, :3].max())
elif que == 'cartoon':                                                                                        # la misma arquitectura en pocas caras, para dibujo.js. Aquí ya en ejes del navegador
    import contourpy; J = lambda q: [round(float(q[0]), 2), round(float(q[2]), 2), round(-float(q[1]), 2)]; P2 = lambda q: [round(float(q[0]), 2), round(-float(q[1]), 2)]; GR = []
    class Grupo:
        """v: puntos; f: [color, i, j, k, ...] con la cara vista en sentido antihorario; t: en qué capa se dibuja; h: contorno de tinta."""
        def __init__(s, t='n', h=1): s.d = dict(t=t, h=h, v=[], f=[]); GR.append(s.d)
        def cara(s, col, *q): n = len(s.d['v']) // 3; s.d['v'] += [x for a in q for x in J(a)]; s.d['f'].append([col] + list(range(n, n + len(q))))
        def prisma(s, C, z0, z1, lado, tapa=None):
            n = len(C)
            for i in range(n): a, b = C[i], C[(i + 1) % n]; s.cara(lado if isinstance(lado, str) else lado[i % len(lado)], (*a, z0), (*b, z0), (*b, z1), (*a, z1))
            if tapa: s.cara(tapa, *[(*c, z1) for c in C])
        def caja(s, c, ex, ey, z0, z1, col, g=(1, 0), tapa=None): gx = np.array(g, float); gy = np.array([-gx[1], gx[0]]); c = np.array(c, float); s.prisma([c + gx * a * ex / 2 + gy * b * ey / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], z0, z1, col, tapa or col)
    nf = 36; F = np.linspace(-pi, pi, nf + 1); B0 = [0, .05, .068, .16, .26, .355, .378, .48, .58, .675, .698, .80, .90, 1.]; q3 = lambda f, r: (*[float(x) for x in planta(f, r)], float(alero(f, r)))
    for j in range(len(B0) - 1):
        for i in range(nf): g = Grupo('techo', 0) if i % 6 == 0 else g; r0, r1 = B0[j], B0[j + 1]; g.cara('luz' if r1 - r0 < .03 else ('techo1', 'techo2')[j % 2], q3(F[i + 1], r0), q3(F[i], r0), q3(F[i], r1), q3(F[i + 1], r1))
    for i in range(nf): g = Grupo('borde', 0) if i % 6 == 0 else g; a, b = q3(F[i], 1.), q3(F[i + 1], 1.); g.cara('blanco', b, a, (*a[:2], a[2] + .55), (*b[:2], b[2] + .55))
    for i in range(nf): g = Grupo('techo', 0) if i % 6 == 0 else g; a, b = q3(F[i], 0), q3(F[i + 1], 0); g.cara('blanco', a, b, (*b[:2], b[2] + .8), (*a[:2], a[2] + .8))
    ns = 30; S0 = np.linspace(0, L, ns + 1)
    for i in range(ns):
        g = Grupo('n', 0); s0, s1 = S0[i], S0[i + 1]; pa = [muro(s0 + (s1 - s0) * u)[0] for u in np.linspace(0, 1, 5)]; ta, tb = [float(alero(muro(x)[3], .80)) + .1 for x in (s0, s1)]
        for k in range(4): g.cara(('list1', 'list2')[k % 2], (*pa[k], .1), (*pa[k + 1], .1), (*pa[k + 1], 4.35), (*pa[k], 4.35))
        g.cara('yeso', (*pa[0], 4.45), (*pa[4], 4.45), (*pa[4], tb), (*pa[0], ta)); g.cara('luz', (*pa[0], 4.35), (*pa[4], 4.35), (*pa[4], 4.45), (*pa[0], 4.45)); g.cara('metal', (*pa[0], 0), (*pa[4], 0), (*pa[4], .1), (*pa[0], .1))
        oa, ob = muro(s0, -.32)[0], muro(s1, -.32)[0]; g.cara('blanco', (*ob, 0), (*oa, 0), (*oa, ta), (*ob, tb))
    for s_, sg in ((0, -1), (L, 1)):
        q, nr, t, f = muro(s_); t = t * sg; g = Grupo(); h = float(alero(f, .8)); w = lambda z: 1.0 + 1.9 * (z / h) ** 2.2; zs = [0, h * .45, h * .8, h]
        for z0, z1 in zip(zs[:-1], zs[1:]):
            for e in (1, -1): a = [(*(q + nr * .34 * e - t * .3), z0), (*(q + nr * .34 * e + t * w(z0)), z0), (*(q + nr * .34 * e + t * w(z1)), z1), (*(q + nr * .34 * e - t * .3), z1)]; g.cara('blanco', *(a if (e > 0) == (sg > 0) else a[::-1]))
            a = [(*(q + nr * .34 + t * w(z0)), z0), (*(q - nr * .34 + t * w(z0)), z0), (*(q - nr * .34 + t * w(z1)), z1), (*(q + nr * .34 + t * w(z1)), z1)]; g.cara('blanco', *(a if sg > 0 else a[::-1]))
    for k in range(1, 6): q, nr, t, _ = muro(k * PASO); g = Grupo(); g.caja(q + nr * .92, .14, 1.75, 0, 3.9, ('roble', 'roble2', 'roble', 'roble2'), t, 'roble')
    for e in EST:
        c, nr, t = e['pantalla'], e['n'], e['t']; g = Grupo(); [g.caja(c + t * a - nr * .12, .12, .10, 0, PZ, 'metal', t) for a in (-1.9, 1.9)]; g.caja(c - nr * .10, PAN + .2, .16, PZ - .1, PZ + PAL + .1, 'metal', t); g.caja(c + nr * .12, PAN - .6, .10, .02, .12, 'teal', t)
        g = Grupo(); d = e['podio']; g.prisma(circulo(d, 1.12, 14), .10, .44, 'blanco', 'blanco'); g.prisma(circulo(d, 1.06, 14), 0, .10, 'teal')
    a = [tau * i / 18 for i in range(18)]
    for i in range(18): u, v = a[i], a[(i + 1) % 18]; e = lambda x, r: (r * cos(x), CY + r * .92 * sin(x)); g = Grupo('n', 0); g.cara('luz', (*e(u, 3.4), 0), (*e(v, 3.4), 0), (*e(v, 3.4), .3), (*e(u, 3.4), .3)); g.cara('roble', (*e(u, 3.66), .3), (*e(v, 3.66), .3), (*e(v, 3.66), .47), (*e(u, 3.66), .47)); g.cara('roble2' if i % 2 else 'roble', (*e(u, 3.66), .47), (*e(v, 3.66), .47), (*e(v, 2.95), .47), (*e(u, 2.95), .47))
    for i in range(6): Grupo('n', 0).cara('tierra', (0, CY, .44), *[(2.95 * cos(tau * (i + j / 3) / 6), CY + 2.71 * sin(tau * (i + j / 3) / 6), .44) for j in range(4)])
    for gg in (-154, -138, 138, 154): f = math.radians(gg); x, y = planta(f, .82); Grupo().prisma(circulo((float(x), float(y)), .12, 6), 0, float(alero(f, .82)), 'blanco')
    for e in (-1, 1):
        b = lambda x, r: (e * 11.7 + 1.75 * r * cos(x), -15 + r * sin(x))
        for i in range(18): u, v = a[i], a[(i + 1) % 18]; g = Grupo('n', 0); g.cara('blanco', (*b(u, 2.62), 0), (*b(v, 2.62), 0), (*b(v, 2.62), .3), (*b(u, 2.62), .3)); g.cara('blanco', (*b(u, 2.62), .3), (*b(v, 2.62), .3), (*b(v, 2.32), .3), (*b(u, 2.32), .3)); g.cara('blanco', (*b(v, 2.32), 0), (*b(u, 2.32), 0), (*b(u, 2.32), .3), (*b(v, 2.32), .3))
        for x, y, gi in ((e * 25.9, -5.1, e * .3), (e * 27.4, -8.2, e * 1.25)): gx = (cos(gi), sin(gi)); g = Grupo(); [g.caja((x + gx[0] * k, y + gx[1] * k), .10, .40, 0, .36, 'metal', gx) for k in (-.7, .7)]; g.caja((x, y), 1.9, .5, .36, .44, 'roble', gx)
        for y in (-22.5, -25.5, -28.5): g = Grupo(); g.caja((e * 3.0, y), .16, .16, 0, .60, 'metal'); g.caja((e * 3.0, y), .17, .17, .60, .68, 'luz')
    # contorno del pavimento y de los estanques, simplificado
    x = np.linspace(-38, 38, 305); X, Y = np.meshgrid(x, x)
    def simple(q, tol=.05):
        if len(q) < 3: return q
        d = q[-1] - q[0]; n = np.hypot(*d); k = np.abs(np.cross(np.append(d, 0), np.column_stack([q - q[0], np.zeros(len(q))]))[:, 2]) / n if n > .01 else np.hypot(*(q - q[0]).T); i = int(k.argmax()); return np.array([q[0], q[-1]]) if k[i] < tol else np.vstack([simple(q[:i + 1], tol)[:-1], simple(q[i:], tol)])
    piso = [[c for q in simple(l) for c in P2(q)] for l in contourpy.contour_generator(X, Y, camino(X, Y)).lines(0.)]; t_ = np.linspace(0, tau, 73)[:-1]; el = lambda a, b, n=48: [c for i in range(n) for c in P2((a * cos(tau * i / n), CY + b * sin(tau * i / n)))]
    json.dump(dict(grupos=GR, piso=piso, isla=[c for i in t_ for c in P2((orilla(i) * cos(i), orilla(i) * sin(i)))], sala=el(A + .3, B + .3), techo=el(A + 3.6, B + 3.6), guia=[c for s_ in np.linspace(L * .03, L * .97, 40) for c in P2(muro(s_, 5.9)[0])]), open(sys.argv[2], 'w'), separators=(',', ':'))
    print('grupos', len(GR), 'caras', sum(len(g['f']) for g in GR), 'piso', [len(q) // 2 for q in piso])
elif que == 'ver':
    cual = sys.argv[2]; armar(); cielo(cual); cycles(int(sys.argv[4]) if len(sys.argv) > 4 else 12); sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 640, 360; sc.view_settings.view_transform = 'AgX'
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.lens = 24
    e = EST[1]; V = [((0, -33.5, 2.2), (0, 0, 3.2)), ((26, -38, 22), (0, -4, 0)), ((0, -8.4, 2.0), (0, 9, 2.6)), ((*(e['mira'] + e['n'] * .5), 1.9), (*(e['muro'] + e['t'] * .8), 1.9))]
    for i, (p, q) in enumerate(V): c.location = p; c.rotation_euler = (Vector(q) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = sys.argv[3].replace('.png', f'_{i}.png'); bpy.ops.render.render(write_still=True)
