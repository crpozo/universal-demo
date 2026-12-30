"""Personajes low poly para la versión cartoon (src/museo/mundo/dibujo.js): una sola piel cerrada, pocas caras y colores planos.
  (necesita scipy y scikit-image)   cartoon.py <salida.json> <guia.glb sin comprimir> [ana.glb kenji.glb ...]
La guía lleva sus cuatro poses (Flota, Rapido, Izquierda, Derecha) sobre la misma malla; las demás personas, una."""
import bpy, sys, os, json, math
import numpy as np
from scipy import ndimage as nd
from skimage import measure
from mathutils import Vector, kdtree
SAL, ARCH = sys.argv[1], sys.argv[2:]; FUERA = ('lash', 'brow', 'mouth', 'eyes', 'skin details', 'teeth')
def lin2srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def hexa(c): return '#%02x%02x%02x' % tuple(int(round(float(x) * 255)) for x in np.clip(c, 0, 1))
def viva(c, s=1.25, l=1.08): g = c @ np.array([.3, .55, .15]); return np.clip((g + (c - g) * s) * l, 0, 1)
def imagen(m):
    for n in (m.node_tree.nodes if m.node_tree else []):
        if n.type == 'BSDF_PRINCIPLED':
            e = n.inputs['Base Color']; q = [e.links[0].from_node] if e.links else []
            while q:
                x = q.pop()
                if x.type == 'TEX_IMAGE' and x.image: w, h = x.image.size; a = np.empty(w * h * 4, np.float32); x.image.pixels.foreach_get(a); return a.reshape(h, w, 4), np.array(e.default_value[:3])
                q += [l.from_node for i in x.inputs for l in i.links]
            return None, np.array(e.default_value[:3])
    return None, np.array([.5, .5, .5])
def personaje(ruta, clips, caras, guia=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=ruta); sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); mallas = [o for o in bpy.data.objects if o.type == 'MESH' and (o.parent == arm or o.find_armature())]
    for t in arm.animation_data.nla_tracks: t.mute = True
    def pose(c):
        a = next(x for x in bpy.data.actions if x.name.lower().startswith(c.lower())); arm.animation_data.action = a
        if a.slots: arm.animation_data.action_slot = a.slots[0]
        sc.frame_set(12); bpy.context.view_layer.update()
        return {b.name: np.array(arm.matrix_world @ b.matrix) for b in arm.pose.bones}
    M = [pose(c) for c in clips]; pose(clips[0]); dg = bpy.context.evaluated_depsgraph_get(); V, F, C, G, W = [], [], [], [], []; n = 0
    for o in mallas:
        me = o.evaluated_get(dg).to_mesh(); mw = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; uvl = me.uv_layers.active; col = np.zeros((len(v), 3)); usa = np.zeros(len(v), bool); op = np.ones(len(v)); ini = len(F); mats = [imagen(m) for m in me.materials]; nom = [m.name.lower() for m in me.materials]
        porm = {}
        for p in me.polygons:
            if any(k in nom[p.material_index] for k in FUERA): continue
            F.append([n + i for i in p.vertices]); im, base = mats[p.material_index]
            for li, vi in zip(p.loop_indices, p.vertices):
                if usa[vi]: continue
                if im is not None: uv = uvl.data[li].uv; h, w = im.shape[:2]; c = im[int((uv[1] % 1) * h) % h, int((uv[0] % 1) * w) % w]; op[vi] = c[3] if 'hair' in nom[p.material_index] else 1; c = c[:3] * lin2srgb(base)
                else: c = lin2srgb(base)
                col[vi] = c; usa[vi] = True; porm.setdefault(nom[p.material_index], []).append(vi)
        F[ini:] = [f for f in F[ini:] if np.mean([op[i - n] for i in f]) > .45]                # el pelo transparente no cuenta
        for m, vi in porm.items():                                       # un tono por prenda; los conjuntos se separan en tres
            vi = np.array(vi); c = col[vi]
            if 'outfit' in m:
                pal = np.array([[.19, .60, .55], [.95, .96, .97], [.16, .20, .33]]) if guia else None
                if pal is None:
                    k = c[np.argsort(c.sum(1))[[len(c) // 8, len(c) // 2, -len(c) // 8 - 1]]].copy()
                    for _ in range(8): q = np.argmin(((c[:, None] - k) ** 2).sum(-1), 1); k = np.array([c[q == i].mean(0) if (q == i).any() else k[i] for i in range(3)])
                    pal = viva(k)
                    col[vi] = pal[np.argmin(((c[:, None] - k) ** 2).sum(-1), 1)]
                else:                                                    # la guía: pantalón en las piernas, camisa donde hay blanco, chaqueta en lo demás
                    gn = [g.name for g in o.vertex_groups]; pierna = np.array([sum(g.weight for g in me.vertices[i].groups if 'Leg' in gn[g.group] or 'Foot' in gn[g.group]) for i in vi]); verde = c[:, 1] - c[:, 0] > .10
                    col[vi] = np.where((c.min(1) > .55)[:, None], pal[1], np.where(((pierna > .45) & ~verde)[:, None], pal[2], pal[0]))
            elif 'skin' in m: tez = col[vi] = viva(np.median(c, 0), 1.2, 1.16)
            elif 'hair' in m: col[vi] = np.array([.36, .20, .13]) if guia else viva(np.median(c, 0) * .8 + .03, 1.3, 1.1)
            elif 'sneaker' in m or 'shoe' in m: col[vi] = np.array([.95, .95, .97]) if guia else viva(np.median(c, 0))
            elif 'backpack' in m: col[vi] = np.array([.17, .27, .50])
            else: col[vi] = viva(np.median(c, 0))
        gn = [g.name for g in o.vertex_groups]; w = [[(gn[g.group], g.weight) for g in x.groups if g.weight > .02] for x in me.vertices]; V.append(v); C.append(col); W += w; n += len(v)
    V = np.concatenate(V); C = np.concatenate(C)
    # volumen: se marcan las celdas que toca la superficie, se rellena todo lo que no se alcanza desde afuera y se saca una sola piel
    h = .017 if guia else .021; T_ = [t for f in F for t in ([f] if len(f) == 3 else [[f[0], f[i], f[i + 1]] for i in range(1, len(f) - 1)])]; A = V[np.array(T_)]; lo = V[sorted({i for f in F for i in f})].min(0) - 6 * h; lado = np.linalg.norm(A - A[:, [1, 2, 0]], axis=2).max(1); pts = [A.reshape(-1, 3)]
    for k in range(1, 40):
        q = A[lado > h * .8 * (k - 1)];
        if not len(q): break
        u = np.random.default_rng(k).random((len(q) * 6, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]; r = np.repeat(q, 6, 0); pts.append(r[:, 0] + (r[:, 1] - r[:, 0]) * u[:, :1] + (r[:, 2] - r[:, 0]) * u[:, 1:])
    ix = ((np.concatenate(pts) - lo) / h).astype(int); G_ = np.zeros(ix.max(0) + 8, bool); G_[tuple(ix.T)] = True; G_ = nd.binary_dilation(G_, iterations=2); G_ = nd.binary_erosion(nd.binary_fill_holes(G_), iterations=2); et, _ = nd.label(G_, np.ones((3, 3, 3))); G_ = et == np.bincount(et.ravel())[1:].argmax() + 1
    v_, f_, _, _ = measure.marching_cubes(nd.gaussian_filter(G_.astype(np.float32), .9), .5); v_ = v_ * h + lo + h / 2; me = bpy.data.meshes.new('t'); me.from_pydata(v_.tolist(), [], [list(map(int, x[::-1])) for x in f_]); o = bpy.data.objects.new('t', me); sc.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True)
    s = o.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = 2; bpy.ops.object.modifier_apply(modifier='s'); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = caras / len(f_); d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d');
    m = o.data; P = np.array([x.co for x in m.vertices]); T = [list(p.vertices) for p in m.polygons]; usados = sorted({i for f in F for i in f}); kd = kdtree.KDTree(len(usados)); [kd.insert(V[i], i) for i in usados]; kd.balance()
    # color de cada cara: el más común entre los puntos originales que la rodean
    e0 = (M[0]['LeftEye'][:3, 3] + M[0]['RightEye'][:3, 3]) / 2; frente = e0 - M[0]['Head'][:3, 3]; lat = M[0]['LeftEye'][:3, 3] - M[0]['RightEye'][:3, 3]; frente = np.cross(lat, [0, 0, 1.]); frente /= np.linalg.norm(frente); frente *= np.sign(np.dot(frente, e0 - M[0]['Head'][:3, 3])) or 1; cara_ = e0 - np.array([0, 0, .035])
    pal = []; cc = []
    for t in T:                                                          # manda lo que está más afuera: la ropa tapa a la piel
        c = P[t].mean(0); nr = np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]); nr /= np.linalg.norm(nr) + 1e-9; k = [i for _, i, _ in kd.find_n(c, 60)]; k.sort(key=lambda i: -float(np.dot(V[i] - c, nr))); q = [tuple(np.round(C[i], 3)) for i in k[:14]]; b = max(set(q), key=q.count)
        if np.linalg.norm(c - cara_) < .115 and np.dot(nr, frente) > .30: b = tuple(np.ravel(tez)[:3])      # el rostro siempre es piel
        h = hexa(b); pal += [] if h in pal else [h]; cc.append(pal.index(h))
    ar = {}                                                              # bordes limpios: una cara rodeada de otro color lo adopta
    for i, t in enumerate(T):
        for k in range(3): ar.setdefault(frozenset((t[k], t[(k + 1) % 3])), []).append(i)
    ve = [[j for k in range(3) for j in ar[frozenset((t[k], t[(k + 1) % 3]))] if j != i] for i, t in enumerate(T)]
    for _ in range(5):
        nu = list(cc)
        for i, v in enumerate(ve):
            q = [cc[j] for j in v]; b = max(set(q), key=q.count) if q else cc[i]
            if q.count(b) >= 2 and b != cc[i]: nu[i] = b
        cc = nu
    poses = [P]
    for k in range(1, len(M)):
        D = {b: M[k][b] @ np.linalg.inv(M[0][b]) for b in M[0]}; Q = np.zeros_like(P)
        for i, p in enumerate(P):
            ws = [x for x in W[kd.find(p)[1]] if x[0] in D] or [('Hips', 1.)]; t = sum(x[1] for x in ws); Q[i] = sum((D[b] @ np.append(p, 1))[:3] * w for b, w in ws) / t
        poses.append(Q)
    fr = lambda m_: (lambda q: q / np.linalg.norm(q) * (np.sign(np.dot(q, (m_['LeftEye'][:3, 3] + m_['RightEye'][:3, 3]) / 2 - m_['Head'][:3, 3])) or 1))(np.cross(m_['LeftEye'][:3, 3] - m_['RightEye'][:3, 3], [0, 0, 1.]))
    ojos = [[[round(float(a[0]), 3), round(float(a[2]), 3), round(float(-a[1]), 3)] for a in (m_['LeftEye'][:3, 3], m_['RightEye'][:3, 3], fr(m_))] for m_ in M]      # ojos y hacia dónde mira
    print(os.path.basename(ruta), len(P), 'puntos', len(T), 'caras', pal)
    return dict(p=[[round(float(x), 3) for a in q for x in (a[0], a[2], -a[1])] for q in poses], f=[i for t in T for i in t], c=cc, pal=pal, ojos=ojos)
R = {'guia': personaje(ARCH[0], ['Flota', 'Rapido', 'Izquierda', 'Derecha'], 760, True)}
for a in ARCH[1:]: n = os.path.basename(a)[:-4]; R[n] = personaje(a, ['Talk' if n in ('kenji', 'nadia', 'luis') else 'Idle'], 300)
json.dump(R, open(SAL, 'w'), separators=(',', ':'))
