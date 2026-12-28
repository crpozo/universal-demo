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
    def malla(s, n):
        d = bpy.data.meshes.new(n); d.from_pydata(s.v, [], s.f)
        for m in s.ms: d.materials.append(m)
        d.polygons.foreach_set('material_index', np.array(s.m, np.int32)); return d
def edificio(i, R):
    """Torre o bloque: losas claras, vidrio remetido, parteluces y algún retranqueo. Base de unos 18 m."""
    porc = mat('porcelana', (.74, .72, .69), .42, coat=.15); por2 = mat('porcelana_b', (.62, .61, .60), .5); vid = mat('vidrio_ciudad', (.035, .045, .06), .08, .2); luz = mat('ventana_luz', (1, .62, .30), .5, em=1.6)
    b = Bloque(); W, D = R.uniform(13, 21), R.uniform(13, 21); n = [4, 5, 6, 7, 8, 10, 12, 15, 18, 22][i % 10]; h = 3.7; z = 0; cor = [n] if n < 9 else [int(n * .55), int(n * .85), n]; w, d = W, D
    for k in range(n):
        if k in cor and k: w *= .78; d *= .8
        b.caja(-w / 2, w / 2, -d / 2, d / 2, z, z + .75, porc if i % 3 else por2); b.caja(-w / 2 + .55, w / 2 - .55, -d / 2 + .55, d / 2 - .55, z + .75, z + h, vid)
        px = 2.1 + (i % 3) * .5; nx, ny = max(2, round(w / px)), max(2, round(d / px))
        for q in range(nx + 1):
            x = -w / 2 + .18 + (w - .36) * q / nx
            for y in (-d / 2 + .3, d / 2 - .3): b.caja(x - .16, x + .16, y - .3, y + .3, z + .7, z + h + .05, porc)
        for q in range(1, ny):
            y = -d / 2 + .18 + (d - .36) * q / ny
            for x in (-w / 2 + .3, w / 2 - .3): b.caja(x - .3, x + .3, y - .16, y + .16, z + .7, z + h + .05, porc)
        for q in range(nx):
            for y in (-d / 2 + .5, d / 2 - .5):
                if R.random() < .06: x0 = -w / 2 + .18 + (w - .36) * q / nx; b.caja(x0 + .25, x0 + (w - .36) / nx - .25, y - .06, y + .06, z + .95, z + h - .2, luz)
        for q in range(ny):
            for x in (-w / 2 + .5, w / 2 - .5):
                if R.random() < .06: y0 = -d / 2 + .18 + (d - .36) * q / ny; b.caja(x - .06, x + .06, y0 + .25, y0 + (d - .36) / ny - .25, z + .95, z + h - .2, luz)
        z += h
    b.caja(-w / 2 - .1, w / 2 + .1, -d / 2 - .1, d / 2 + .1, z, z + .9, porc); b.caja(-w / 2 + .5, w / 2 - .5, -d / 2 + .5, d / 2 - .5, z + .9, z + .92, por2); b.caja(-w * .22, w * .2, -d * .2, d * .22, z + .9, z + 3.2, porc); b.caja(w * .24, w * .36, -d * .3, d * .1, z + .9, z + 2.0, por2)
    return b.malla(f'edificio{i}'), z
def arbol(i, R):
    bm = bmesh.new()
    for k in range(5):
        t = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)['verts']; c = V((R.gauss(0, .75), R.gauss(0, .75), 3.4 + R.uniform(-.6, 1.3))); r = R.uniform(1.0, 1.55)
        for v in t: v.co = c + v.co * r * (1 + .13 * math.sin(v.co.x * 9 + k) * math.sin(v.co.y * 8 + 2 * k) * math.sin(v.co.z * 10) + R.uniform(-.09, .09))
    n = len(bm.faces); bmesh.ops.create_cone(bm, segments=6, radius1=.16, radius2=.10, depth=3, matrix=Matrix.Translation((0, 0, 1.5)))
    d = bpy.data.meshes.new(f'arbol{i}'); bm.to_mesh(d); bm.free(); d.materials.append(mat(f'copa{i % 3}', [(.075, .13, .045), (.10, .15, .05), (.055, .105, .05)][i % 3], .75)); d.materials.append(mat('tronco', (.12, .08, .05), .9)); d.polygons.foreach_set('material_index', np.r_[np.zeros(n, np.int32), np.ones(len(d.polygons) - n, np.int32)]); return d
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
    d, L, Q = cinta(C, an, .03, agua, 'rio'); pon(d); arb = [arbol(i, R) for i in range(6)]
    for P, s in ((L, 1), (Q, -1)):
        pon(muro(P, 0, 1.0, .7, piedra, 'malecon')); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.c_[-T[:, 1], T[:, 0]] * s; w = bpy.data.meshes.new('paseo'); E = P + S * 5.2; k = len(P)
        w.from_pydata([(*p, .28) for p in P] + [(*p, .28) for p in E], [], [(i, i + 1, i + 1 + k, i + k) if s < 0 else (i, i + k, i + k + 1, i + 1) for i in range(k - 1)]); w.materials.append(acera); pon(w)
        for i in range(2, k - 2):
            if R.random() < .62: q = P[i] + S[i] * R.uniform(2.6, 4.2); pon(arb[R.randrange(6)], (*q, .25), R.uniform(0, 6), R.uniform(.75, 1.15))
    for i in (74, 150, 196):                                                                          # puentes
        t = C[i + 1, :2] - C[i - 1, :2]; g = math.atan2(t[1], t[0]); b = Bloque(); l = an[i] / 2 + 6; b.caja(-3.4, 3.4, -l, l, 1.1, 1.7, piedra)
        for x in (-3.3, 3.3): b.caja(x - .12, x + .12, -l, l, 1.7, 2.6, piedra)
        for y in (-l * .45, 0, l * .45): b.caja(-2.6, 2.6, y - .5, y + .5, 0, 1.1, piedra)
        pon(b.malla('puente'), (*C[i, :2], 0), g)
    eds = [edificio(i, R) for i in range(16)]; techos = []; P = 33                                      # manzanas
    lejos = lambda x, y: np.min(np.hypot(C[:, 0] - x, C[:, 1] - y) - an / 2)
    for iy in range(-3, 18):
        for ix in range(-13, 15):
            x, y = ix * P + (6 if iy % 2 else -4), iy * P + 4; r = math.hypot(x, y)
            if lejos(x, y) < 17 or (abs(x) < 44 and -44 < y < 34): continue
            b = Bloque(); b.caja(-12.8, 12.8, -12.8, 12.8, 0, .26, acera); pon(b.malla('manzana'), (x, y, 0)); delante = y < 12
            if (R.random() < .12 and r < 260) or (delante and y < -40) or (x > 30 and y < 12 and x < 190):
                b = Bloque(); b.caja(-11, 11, -11, 11, .2, .34, pasto); pon(b.malla('parque'), (x, y, 0))
                for k in range(16): pon(arb[R.randrange(6)], (x + R.uniform(-10, 10), y + R.uniform(-10, 10), .25), R.uniform(0, 6), R.uniform(.8, 1.3))
                continue
            este = x > 30 and y < 30; k = R.randrange(0, 3) if delante else (R.randrange(0, 5) if r < 100 else R.randrange(2, 8) if r < 180 else R.randrange(3, 16)); d, h = eds[k]
            sz = R.uniform(.82, 1.18) if not delante else R.uniform(.7, .9); pon(d, (x, y, .2), R.choice([0, 1, 2, 3]) * math.pi / 2, (1, 1, sz)); techos.append((x, y, .2 + h * sz + 1.0))
            if r < 260:
                for q in range(7): a = R.randrange(4); t = R.uniform(-11.5, 11.5); u = 11.9; pon(arb[R.randrange(6)], (x + [t, t, u, -u][a], y + [u, -u, t, t][a], .25), R.uniform(0, 6), R.uniform(.5, .78))
    b = Bloque(); b.caja(-29, 30, -26, 22, 0, .30, piedra)                                             # plaza de la sede
    for i in range(12): b.caja(-29 + i * 5, -28.9 + i * 5, -26, 22, .30, .312, acera)
    pon(b.malla('plaza')); b = Bloque()
    for x0, x1, y0, y1 in ((-27, -17, -23, -13.5), (18, 28, -22, -13.5), (-27, -17.5, -8, 18), (18, 28, -4, 19), (-40.5, -34.5, -20, 19), (35, 43, -2, 30), (-24, 26, 25.5, 31)): b.caja(x0, x1, y0, y1, .28, .62, piedra); b.caja(x0 + .35, x1 - .35, y0 + .35, y1 - .35, .6, .68, pasto)
    pon(b.malla('jardineras'))
    for x0, x1, y0, y1, n in ((-26, -18, -22, -14, 7), (19, 27, -21, -13, 7), (-26, -18.5, -7, 17, 14), (19, 27, -3, 18, 13), (-39.7, -35.3, -19, 18, 16), (36, 42, -1, 29, 15), (-23, 25, 26.3, 30.2, 17)):
        for _ in range(n): pon(arb[R.randrange(6)], (R.uniform(x0, x1), R.uniform(y0, y1), .6), R.uniform(0, 6), R.uniform(.62, .95))
    pint = [mat('auto_a', (.75, .74, .72), .25, coat=1), mat('auto_b', (.05, .055, .065), .25, coat=1), mat('auto_c', (.30, .33, .38), .25, coat=1)]; aut = []
    for m in pint: b = Bloque(); b.caja(-2.2, 2.2, -.9, .9, .30, .92, m); b.caja(-1.15, 1.35, -.78, .78, .92, 1.42, mat('vidrio_ciudad', (.035, .045, .06), .08, .2)); b.caja(-1.0, 1.2, -.74, .74, 1.42, 1.48, m); aut.append(b.malla('auto'))
    for _ in range(300):                                                                              # autos en las calles, por la derecha de cada eje
        iy, ix = R.randrange(-2, 9), R.randrange(-7, 9); s = R.choice([-1, 1])
        if R.random() < .55: x, y, g = ix * P + R.uniform(-16, 16), iy * P + 4 + 16.5 - s * 1.7, 0 if s > 0 else math.pi
        else: x, y, g = ix * P + (6 if iy % 2 else -4) + 16.5 + s * 1.7, iy * P + 4 + R.uniform(-13, 13), s * math.pi / 2
        if lejos(x, y) < 8 or (-47 < x < 46 and -40 < y < 34) or (R.random() < .55 and math.hypot(x, y) < 170): continue
        pon(R.choice(aut), (x, y, 0), g, .88)
    return techos
