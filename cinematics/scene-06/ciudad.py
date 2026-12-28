"""Ciudad de porcelana de la obra 06: manzanas, edificios con losas y ventanas de verdad, río, puentes y árboles. Todo instanciado."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector as V, Matrix
import estilo, red
def mat(n, c, r=.5, metal=0, em=0, coat=0):
    if n in bpy.data.materials: return bpy.data.materials[n]
    M = bpy.data.materials.new(n); M.use_nodes = True; I = M.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*c, 1); I['Roughness'].default_value = r; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat
    if em: I['Emission Color'].default_value = (*c, 1); I['Emission Strength'].default_value = em
    return M
class Bloque:
    """Cajas acumuladas en una malla, con material por caja."""
    def __init__(s): s.v, s.f, s.m, s.ms = [], [], [], []
    def caja(s, x0, x1, y0, y1, z0, z1, m):
        b = len(s.v); s.v += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        s.f += [tuple(b + i for i in q) for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
        if m not in s.ms: s.ms.append(m)
        s.m += [s.ms.index(m)] * 6
    def prisma(s, P, z0, z1, m):
        """Prisma recto de contorno P (lista de (x, y) en sentido antihorario)."""
        b, k = len(s.v), len(P); s.v += [(x, y, z0) for x, y in P] + [(x, y, z1) for x, y in P]; F = [tuple(b + i for i in range(k))[::-1], tuple(b + k + i for i in range(k))] + [(b + i, b + (i + 1) % k, b + k + (i + 1) % k, b + k + i) for i in range(k)]; s._mas(F, m)
    def aro(s, r0, r1, z0, z1, m, n=40, e=1.):
        """Anillo de radios r0 < r1; e aplasta en y."""
        b = len(s.v); q = [i / n * math.tau for i in range(n)]
        for r, z in ((r0, z0), (r1, z0), (r1, z1), (r0, z1)): s.v += [(r * math.cos(t), r * e * math.sin(t), z) for t in q]
        s._mas([(b + j * n + i, b + j * n + (i + 1) % n, b + (j + 1) % 4 * n + (i + 1) % n, b + (j + 1) % 4 * n + i) for j in range(4) for i in range(n)], m)
    def cara(s, P, m): b = len(s.v); s.v += [tuple(p) for p in P]; s._mas([tuple(range(b, b + len(P)))], m)
    def _mas(s, F, m):
        s.f += F
        if m not in s.ms: s.ms.append(m)
        s.m += [s.ms.index(m)] * len(F)
    def malla(s, n):
        d = bpy.data.meshes.new(n); d.from_pydata(s.v, [], s.f)
        for m in s.ms: d.materials.append(m)
        d.polygons.foreach_set('material_index', np.array(s.m, np.int32)); return d
def rect(w, d, x=0, y=0): return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
PISOS_ED = [4, 6, 5, 3, 7, 5, 9, 12, 8, 10, 6, 14, 18, 16, 22, 13, 9, 20]
def edificio(i, R):
    """Seis familias de fachada (rejilla, franjas, pilastras, torre redonda, terrazas, vidrio). Devuelve cuerpo, ventanas encendidas y altura."""
    porc = mat('porcelana', (.77, .755, .73), .42, coat=.15); por2 = mat('porcelana_b', (.60, .59, .58), .5); cal = mat('porcelana_c', (.70, .665, .615), .5); vid = mat('vidrio_ciudad', (.035, .05, .07), .08, .2); luz = mat('ventana_luz', (1, .66, .36), .5, em=2.2); verde = mat('pasto', (.13, .18, .08), .9)
    b, v = Bloque(), Bloque(); n = PISOS_ED[i % 18]; T = i % 6; h = 3.7; W, D = R.uniform(14, 21), R.uniform(13, 20); base = (porc, porc, cal, porc, por2, porc)[T]; z = 0
    if n > 12: W, D = min(W, 17), min(D, 16)
    def luces(P, z0, z1, paso, prob, sale=.05):              # ventanas: rectángulos sobre el vidrio de cada cara
        for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
            l = math.hypot(x1 - x0, y1 - y0); k = max(1, round(l / paso)); ux, uy = (x1 - x0) / l, (y1 - y0) / l; nx, ny = uy * sale, -ux * sale; q = 0
            while q < k:
                m = R.choice((1, 1, 2, 3)); a0, a1 = q / k * l + .16, min(k, q + m) / k * l - .16; q += m
                if R.random() < prob and a1 > a0: v.cara([(x0 + ux * a0 + nx, y0 + uy * a0 + ny, z0), (x0 + ux * a1 + nx, y0 + uy * a1 + ny, z0), (x0 + ux * a1 + nx, y0 + uy * a1 + ny, z1), (x0 + ux * a0 + nx, y0 + uy * a0 + ny, z1)], luz)
    def aletas(w, d, z0, z1, paso, an, sale, m):
        for l, ot, hor in ((w, d, 1), (d, w, 0)):
            k = max(2, round(l / paso))
            for q in range(k + 1):
                t = -l / 2 + an / 2 + (l - an) * q / k
                for g in (-1, 1): c = g * (ot / 2 - sale / 2); b.caja(*((t - an / 2, t + an / 2, c - sale / 2, c + sale / 2) if hor else (c - sale / 2, c + sale / 2, t - an / 2, t + an / 2)), z0, z1, m)
    w, d = W, D; cor = [int(n * .6), int(n * .85)] if n >= 9 else []
    if T == 3:                                                # torre redonda
        r = min(W, D) / 2; q = lambda r, n=32: [(r * math.cos(t / n * math.tau), r * math.sin(t / n * math.tau)) for t in range(n)]; g = 24
        for k in range(n):
            b.prisma(q(r), z, z + .8, porc); b.prisma(q(r - .6), z + .8, z + h, vid); luces(q(r - .6, 16), z + 1, z + h - .2, 2.4, .20)
            for j in range(g): t = j / g * math.tau; c, e = math.cos(t), math.sin(t); b.prisma([(c * a - e * o, e * a + c * o) for a, o in ((r - .65, -.12), (r - .02, -.12), (r - .02, .12), (r - .65, .12))], z + .8, z + h, porc)
            z += h
        b.prisma(q(r + .15), z, z + 1.0, porc); b.prisma(q(r * .5), z + 1, z + 3, por2); return b.malla(f'edificio{i}'), v.malla(f'ventanas{i}'), z + 1.0
    for k in range(n):
        if k in cor: w *= .80; d *= .82
        if T == 4 and k and k % 2 == 0 and w > 8: b.caja(w / 2 - 3.0, w / 2 - .3, -d / 2 + .3, d / 2 - .3, z, z + .85, verde); b.caja(w / 2 - .35, w / 2, -d / 2, d / 2, z, z + 1.0, porc); w -= 3.0
        if T == 0:
            b.prisma(rect(w, d), z, z + .75, base); b.prisma(rect(w - 1.1, d - 1.1), z + .75, z + h, vid); aletas(w, d, z + .7, z + h + .05, 2.1 + i % 3 * .5, .34, .6, base); luces(rect(w - 1.1, d - 1.1), z + .95, z + h - .2, 2.1 + i % 3 * .5, .17)
        elif T == 1:                                          # franjas corridas con antepecho claro
            b.prisma(rect(w, d), z, z + 1.35, base); b.prisma(rect(w - .7, d - .7), z + 1.35, z + h, vid); aletas(w - .5, d - .5, z + 1.3, z + h, 5.2, .22, .22, por2); luces(rect(w - .7, d - .7), z + 1.45, z + h - .1, 2.6, .20)
        elif T == 2:                                          # pilastras de piso a techo
            b.prisma(rect(w - 1.3, d - 1.3), z, z + .6, por2); b.prisma(rect(w - 1.6, d - 1.6), z + .6, z + h, vid); luces(rect(w - 1.6, d - 1.6), z + .8, z + h - .1, 2.7, .18); aletas(w, d, z, z + h, 2.7, .62, .85, base)
        elif T == 4:                                          # terrazas escalonadas con jardín
            b.prisma(rect(w, d), z, z + .55, porc); b.prisma(rect(w - 1.8, d - 1.8), z + .55, z + h, vid); luces(rect(w - 1.8, d - 1.8), z + .7, z + h - .2, 3.0, .26); aletas(w - .3, d - .3, z + .5, z + h, 6.0, .4, .4, base)
        else:                                                 # caja de vidrio con montantes finos y núcleo de porcelana
            b.prisma(rect(w, d), z, z + .32, por2); b.prisma(rect(w - .25, d - .25), z + .32, z + h, vid); luces(rect(w - .25, d - .25), z + .5, z + h - .15, 1.7, .15); aletas(w + .1, d + .1, z, z + h, 1.7, .10, .22, porc)
        z += h
    if T == 5: b.caja(-w / 2 - 2.6, -w / 2 + .1, -d * .22, d * .22, 0, z + 3.4, porc)
    if T == 2: aletas(w, d, z, z + 2.0, 2.7, .62, .85, base)
    b.prisma(rect(w - (1.6 if T == 2 else -.2), d - (1.6 if T == 2 else -.2)), z, z + .9, base); b.prisma(rect(w - 1.4, d - 1.4), z + .9, z + .93, por2); b.caja(-w * .22, w * .2, -d * .2, d * .22, z + .9, z + 3.0, por2 if T in (1, 4) else porc); b.caja(w * .24, w * .36, -d * .3, d * .1, z + .9, z + 1.8, por2)
    if i % 4 == 1: b.caja(-w * .42, -w * .26, -d * .4, d * .4, z + .9, z + 1.25, verde)
    return b.malla(f'edificio{i}'), v.malla(f'ventanas{i}'), z
def estadio():
    """Estadio pequeño: graderío escalonado, corona de costillas y cancha."""
    porc = mat('porcelana', (.77, .755, .73), .42, coat=.15); por2 = mat('porcelana_b', (.60, .59, .58), .5); luz = mat('ventana_luz', (1, .66, .36), .5, em=2.2); b, v = Bloque(), Bloque(); e = .82
    for k in range(6): b.aro(7.2 + k * .95, 14.2 if k == 0 else 7.2 + k * .95 + 1.0, .2 if k == 0 else .9 + (k - 1) * .75, .9 + k * .75, por2 if k % 2 else porc, 56, e)
    b.prisma([(7.4 * math.cos(t / 40 * math.tau), 7.4 * e * math.sin(t / 40 * math.tau)) for t in range(40)], .2, .5, mat('pasto', (.13, .18, .08), .9)); b.aro(12.9, 14.9, 6.2, 6.6, porc, 56, e); b.aro(10.2, 14.9, 6.6, 6.78, porc, 56, e)
    for j in range(44):
        t = j / 44 * math.tau; c, q = math.cos(t), math.sin(t); b.prisma([(c * a - q * o, (q * a + c * o) * e) for a, o in ((13.9, -.14), (14.8, -.14), (14.8, .14), (13.9, .14))], .2, 6.3, porc)
        t += math.tau / 88; c, q = math.cos(t), math.sin(t); v.cara([((c * a - q * o), (q * a + c * o) * e, z) for a, o, z in ((13.0, -.7, 5.75), (13.0, .7, 5.75), (13.0, .7, 6.1), (13.0, -.7, 6.1))], luz)
    b.aro(13.0, 13.6, .9, 6.2, mat('vidrio_ciudad', (.035, .05, .07), .08, .2), 56, e); return b.malla('edificio_estadio'), v.malla('ventanas_estadio')
def hojas(i):
    """Material de follaje: el tono cambia de un árbol a otro."""
    n = f'copa{i}'
    if n in bpy.data.materials: return bpy.data.materials[n]
    M = mat(n, (.1, .15, .05), .7); N = M.node_tree; o = N.nodes.new('ShaderNodeObjectInfo'); r = N.nodes.new('ShaderNodeValToRGB'); A, B = [((.085, .145, .05), (.20, .26, .085)), ((.10, .16, .07), (.17, .24, .10)), ((.12, .15, .045), (.27, .27, .09))][i]; r.color_ramp.elements[0].color = (*A, 1); r.color_ramp.elements[1].color = (*B, 1); N.links.new(o.outputs['Random'], r.inputs[0]); N.links.new(r.outputs[0], N.nodes['Principled BSDF'].inputs['Base Color']); return M
def arbol(i, R):
    """Copa de hojas sueltas sobre un relleno oscuro; las dos últimas especies son altas y angostas."""
    g = np.random.default_rng(40 + i); alto = i % 6 >= 4; k = 7; C = np.c_[g.normal(0, .42 if alto else .85, (k, 2)), (np.linspace(2.4, 5.6, k) if alto else 3.3 + g.uniform(-.5, 1.4, k))]; r = g.uniform(.75, 1.0, k) if alto else g.uniform(.85, 1.35, k); n = 1700; j = g.integers(0, k, n)
    q = g.normal(size=(n, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); P = C[j] + q * (r[j] * g.uniform(.72, 1.08, n))[:, None]; m = q + g.normal(0, .55, (n, 3)); m /= np.linalg.norm(m, axis=1, keepdims=True); a = np.cross(m, g.normal(size=(n, 3))); a /= np.linalg.norm(a, axis=1, keepdims=True); c = np.cross(m, a); t = g.uniform(.12, .23, n)[:, None]
    v = np.stack([P - a * t, P - c * t * .6, P + a * t, P + c * t * .6], 1).reshape(-1, 3).tolist(); f = np.arange(4 * n).reshape(-1, 4).tolist(); mi = [0] * n
    bm = bmesh.new()
    for x, w in zip(C, r): bmesh.ops.create_icosphere(bm, subdivisions=2, radius=w * .80, matrix=Matrix.Translation(x))
    bm.verts.index_update(); b = len(v); v += [tuple(x.co) for x in bm.verts]; q = [[b + x.index for x in y.verts] for y in bm.faces]; f += q; mi += [1] * len(q); bm.free(); bm = bmesh.new(); bmesh.ops.create_cone(bm, segments=7, radius1=.15, radius2=.08, depth=3.4, matrix=Matrix.Translation((0, 0, 1.7))); bm.verts.index_update(); b = len(v); v += [tuple(x.co) for x in bm.verts]; q = [[b + x.index for x in y.verts] for y in bm.faces]; f += q; mi += [2] * len(q); bm.free()
    d = bpy.data.meshes.new(f'arbol{i}'); d.from_pydata(v, [], f); d.materials.append(hojas(i % 3)); d.materials.append(mat('copa_dentro', (.045, .07, .025), .9)); d.materials.append(mat('tronco', (.12, .08, .05), .9)); d.polygons.foreach_set('material_index', np.array(mi, np.int32)); return d
def cinta(C, ancho, z, m, n):
    """Franja plana a lo largo de una curva 2D. Devuelve la malla y sus dos orillas."""
    T = np.gradient(C[:, :2], axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.c_[-T[:, 1], T[:, 0]]; a = np.asarray(ancho) * np.ones(len(C)); L, Q = C[:, :2] + S * a[:, None] / 2, C[:, :2] - S * a[:, None] / 2
    v = [(*p, z) for p in L] + [(*p, z) for p in Q]; k = len(C); d = bpy.data.meshes.new(n); d.from_pydata(v, [], [(i, i + k, i + k + 1, i + 1) for i in range(k - 1)]); d.materials.append(m); return d, L, Q
def muro(P, z0, z1, g, m, n):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.c_[-T[:, 1], T[:, 0]] * g / 2; A, B = P + S, P - S; k = len(P); v = [(*p, z0) for p in A] + [(*p, z1) for p in A] + [(*p, z1) for p in B] + [(*p, z0) for p in B]
    d = bpy.data.meshes.new(n); d.from_pydata(v, [], [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(3) for i in range(k - 1)]); d.materials.append(m); return d
def construir(curva, semilla=11):
    """Arma la ciudad. Devuelve los techos [(x, y, z)] para colgar la red."""
    R = random.Random(semilla); sc = bpy.context.scene; col = bpy.data.collections.new('ciudad'); sc.collection.children.link(col)
    def pon(d, p=(0, 0, 0), g=0, s=1): o = bpy.data.objects.new(d.name, d); o.location = p; o.rotation_euler = (0, 0, g); o.scale = (s,) * 3 if np.ndim(s) == 0 else s; col.objects.link(o); return o
    calle = mat('calle', (.30, .30, .305), .55); acera = mat('acera', (.60, .58, .55), .6); pasto = mat('pasto', (.13, .18, .08), .9); piedra = mat('piedra', (.66, .64, .60), .5)
    b = Bloque(); b.caja(-900, 900, -300, 1500, -.5, 0, calle); pon(b.malla('suelo'))
    C = curva([(x, y, 0) for x, y in red.RIO], 260); an = 23 + 5 * np.sin(np.linspace(0, 9, len(C))); agua = bpy.data.materials.new('agua'); agua.use_nodes = True; N = agua.node_tree; I = N.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (.012, .035, .055, 1); I['Roughness'].default_value = .06; I['IOR'].default_value = 1.33
    no = N.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .55; no.inputs['Detail'].default_value = 4; bu = N.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .16; bu.inputs['Distance'].default_value = .25; ge = N.nodes.new('ShaderNodeNewGeometry'); N.links.new(ge.outputs['Position'], no.inputs['Vector']); N.links.new(no.outputs[0], bu.inputs['Height']); N.links.new(bu.outputs[0], I['Normal'])
    d, L, Q = cinta(C, an, .03, agua, 'rio'); pon(d); arb = [arbol(i, R) for i in range(9)]
    for P, s in ((L, 1), (Q, -1)):
        pon(muro(P, 0, 1.0, .7, piedra, 'malecon')); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.c_[-T[:, 1], T[:, 0]] * s; w = bpy.data.meshes.new('paseo'); E = P + S * 5.2; k = len(P)
        w.from_pydata([(*p, .28) for p in P] + [(*p, .28) for p in E], [], [(i, i + 1, i + 1 + k, i + k) if s < 0 else (i, i + k, i + k + 1, i + 1) for i in range(k - 1)]); w.materials.append(acera); pon(w)
        for i in range(2, k - 2):
            if R.random() < .62: q = P[i] + S[i] * R.uniform(2.6, 4.2); pon(arb[R.randrange(9)], (*q, .25), R.uniform(0, 6), R.uniform(.55, .95))
    for i in (74, 150, 196):                                                                          # puentes
        t = C[i + 1, :2] - C[i - 1, :2]; g = math.atan2(t[1], t[0]); b = Bloque(); l = an[i] / 2 + 6; b.caja(-3.4, 3.4, -l, l, 1.1, 1.7, piedra)
        for x in (-3.3, 3.3): b.caja(x - .12, x + .12, -l, l, 1.7, 2.6, piedra)
        for y in (-l * .45, 0, l * .45): b.caja(-2.6, 2.6, y - .5, y + .5, 0, 1.1, piedra)
        pon(b.malla('puente'), (*C[i, :2], 0), g)
    eds = [edificio(i, R) for i in range(18)]; est = estadio(); techos = []; P = 33                                      # manzanas
    lejos = lambda x, y: np.min(np.hypot(C[:, 0] - x, C[:, 1] - y) - an / 2)
    for iy in range(-3, 18):
        for ix in range(-13, 15):
            x, y = ix * P + (6 if iy % 2 else -4), iy * P + 4; r = math.hypot(x, y)
            if lejos(x, y) < 17 or (abs(x) < 44 and -44 < y < 34): continue
            b = Bloque(); b.caja(-12.8, 12.8, -12.8, 12.8, 0, .26, acera); pon(b.malla('manzana'), (x, y, 0)); delante = y < 12
            if (R.random() < .12 and r < 260) or (delante and y < -40) or (x > 30 and y < 12 and x < 190):
                b = Bloque(); b.caja(-11, 11, -11, 11, .2, .34, pasto); pon(b.malla('parque'), (x, y, 0))
                for k in range(16): pon(arb[R.randrange(9)], (x + R.uniform(-10, 10), y + R.uniform(-10, 10), .25), R.uniform(0, 6), R.uniform(.55, 1.0))
                continue
            if (ix, iy) == red.ESTADIO:
                for e in est: pon(e, (x, y, .2))
                for q in range(14): t = q / 14 * math.tau; pon(arb[R.randrange(9)], (x + 16 * math.cos(t) * .97, y + 14.6 * math.sin(t), .25), R.uniform(0, 6), R.uniform(.45, .62))
                continue
            k = R.choice((0, 2, 3, 5)) if delante else R.choice((1, 2, 4, 5, 10, 3, 0)) if r < 105 else R.choice((1, 4, 6, 8, 10, 16, 0, 2)) if r < 185 else R.choice((6, 7, 8, 9, 15, 16, 4)) if r < 290 else R.choice((7, 9, 11, 12, 13, 14, 15, 17)); d, ven, h = eds[k]
            sz = R.uniform(.82, 1.18) if not delante else R.uniform(.7, .9); gi = R.choice([0, 1, 2, 3]) * math.pi / 2; pon(d, (x, y, .2), gi, (1, 1, sz)); pon(ven, (x, y, .2), gi, (1, 1, sz)); techos.append((x, y, .2 + h * sz + 1.0))
            if r < 260:
                for q in range(7): a = R.randrange(4); t = R.uniform(-11.5, 11.5); u = 11.9; pon(arb[R.randrange(9)], (x + [t, t, u, -u][a], y + [u, -u, t, t][a], .25), R.uniform(0, 6), R.uniform(.5, .78))
    b = Bloque(); b.caja(-29, 30, -26, 22, 0, .30, piedra)                                             # plaza de la sede
    for i in range(12): b.caja(-29 + i * 5, -28.9 + i * 5, -26, 22, .30, .312, acera)
    pon(b.malla('plaza')); b = Bloque()
    for x0, x1, y0, y1 in ((-27, -17, -23, -13.5), (18, 28, -22, -13.5), (-27, -17.5, -8, 18), (18, 28, -4, 19), (-40.5, -34.5, -20, 19), (35, 43, -2, 30), (-24, 26, 25.5, 31)): b.caja(x0, x1, y0, y1, .28, .62, piedra); b.caja(x0 + .35, x1 - .35, y0 + .35, y1 - .35, .6, .68, pasto)
    pon(b.malla('jardineras'))
    for x0, x1, y0, y1, n in ((-26, -18, -22, -14, 7), (19, 27, -21, -13, 7), (-26, -18.5, -7, 17, 14), (19, 27, -3, 18, 13), (-39.7, -35.3, -19, 18, 16), (36, 42, -1, 29, 15), (-23, 25, 26.3, 30.2, 17)):
        for _ in range(n): pon(arb[R.randrange(9)], (R.uniform(x0, x1), R.uniform(y0, y1), .6), R.uniform(0, 6), R.uniform(.50, .85))
    pint = [mat('auto_a', (.75, .74, .72), .25, coat=1), mat('auto_b', (.05, .055, .065), .25, coat=1), mat('auto_c', (.30, .33, .38), .25, coat=1)]; aut = []
    for m in pint: b = Bloque(); b.caja(-2.2, 2.2, -.9, .9, .30, .92, m); b.caja(-1.15, 1.35, -.78, .78, .92, 1.42, mat('vidrio_ciudad', (.035, .045, .06), .08, .2)); b.caja(-1.0, 1.2, -.74, .74, 1.42, 1.48, m); aut.append(b.malla('auto'))
    for _ in range(300):                                                                              # autos en las calles, por la derecha de cada eje
        iy, ix = R.randrange(-2, 9), R.randrange(-7, 9); s = R.choice([-1, 1])
        if R.random() < .55: x, y, g = ix * P + R.uniform(-16, 16), iy * P + 4 + 16.5 - s * 1.7, 0 if s > 0 else math.pi
        else: x, y, g = ix * P + (6 if iy % 2 else -4) + 16.5 + s * 1.7, iy * P + 4 + R.uniform(-13, 13), s * math.pi / 2
        if lejos(x, y) < 8 or (-47 < x < 46 and -40 < y < 34) or (R.random() < .55 and math.hypot(x, y) < 170): continue
        pon(R.choice(aut), (x, y, 0), g, .88)
    return techos
