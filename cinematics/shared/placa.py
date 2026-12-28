"""Lado Blender de la técnica híbrida: configurar, renderizar, limpiar y guardar una placa con grupos de luz.

    import bpy, estilo, placa
    sc = bpy.context.scene;  estilo.preparar(sc, muestras=64, escala=.25)
    placa.grupos(sc, {'sol': [sol], 'pantallas': [obj_pantalla, coleccion], 'flujo_01': [curva]}, mundo='cielo')
    placa.sacar(sc, cam, 'renders/scene-01/placa.exr', mascaras={'mesa': [obj]}, transparentes=[vidrios])

Un grupo es todo lo que emite luz y cambia junto: lámparas, mallas con emisión o el mundo. Renderiza cada luz a su
fuerza MÁXIMA y baja su peso en la composición (sube el ruido si haces lo contrario). Lo que no esté en ningún grupo
cae en 'resto'. Cada luz de un grupo afecta a reflejos y refracciones, así que la suma es física.
Junto a la placa queda la cámara en JSON (camara.json) para que comp.py proyecte puntos encima.
Quien no use Blender puede importar solo `limpiar` (OpenImageDenoise por ctypes)."""
import ctypes, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estilo

def ruta(r):
    return r if os.path.isabs(r) else os.path.join(estilo.RAIZ, r)

# ---------------------------------------------------------------- OpenImageDenoise (la biblioteca que trae bpy)
_o = None
def _oidn(hilos=0):
    global _o
    if _o: return _o
    import importlib.util
    b = os.path.dirname(importlib.util.find_spec('bpy').origin)
    while not os.path.isdir(os.path.join(b, 'lib')): b = os.path.dirname(b)
    L = ctypes.CDLL(os.path.join(b, 'lib', 'libOpenImageDenoise.so.2')); P, S, Z, C = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_int
    for n, res, ar in (('oidnNewDevice', P, [C]), ('oidnSetDeviceInt', None, [P, S, C]), ('oidnCommitDevice', None, [P]), ('oidnNewFilter', P, [P, S]),
                       ('oidnSetSharedFilterImage', None, [P, S, P, C, Z, Z, Z, Z, Z]), ('oidnSetFilterBool', None, [P, S, ctypes.c_bool]), ('oidnSetFilterInt', None, [P, S, C]),
                       ('oidnCommitFilter', None, [P]), ('oidnExecuteFilter', None, [P]), ('oidnReleaseFilter', None, [P]), ('oidnGetDeviceError', C, [P, ctypes.POINTER(S)])):
        f = getattr(L, n); f.restype, f.argtypes = res, ar
    d = L.oidnNewDevice(1)
    if hilos: L.oidnSetDeviceInt(d, b'numThreads', hilos)
    L.oidnCommitDevice(d); _o = (L, d); return _o

def _filtro(ims, hdr=False, auxlimpio=False, calidad=6):
    L, d = _oidn(); f = L.oidnNewFilter(d, b'RT'); h, w = ims['output'].shape[:2]
    for n, a in ims.items(): L.oidnSetSharedFilterImage(f, n.encode(), a.ctypes.data, 3, w, h, 0, 0, 0)
    if hdr: L.oidnSetFilterBool(f, b'hdr', True)
    if auxlimpio: L.oidnSetFilterBool(f, b'cleanAux', True)
    L.oidnSetFilterInt(f, b'quality', calidad); L.oidnCommitFilter(f); L.oidnExecuteFilter(f); m = ctypes.c_char_p(); e = L.oidnGetDeviceError(d, ctypes.byref(m)); L.oidnReleaseFilter(f)
    if e: raise RuntimeError(f'OIDN: {m.value}')

def _c(a): return np.ascontiguousarray(a, np.float32)

def limpiar(color, albedo=None, normal=None, calidad=6, auxlimpio=False):
    """Quita el ruido de una imagen lineal HxWx3. albedo y normal (0..1 y -1..1) conservan texturas y cantos.
    calidad: 6 alta, 5 media, 4 rápida. auxlimpio=True si albedo y normal ya pasaron por limpiar_guias."""
    ims = {'color': _c(color)}
    if albedo is not None: ims['albedo'] = _c(albedo)
    if normal is not None: ims['normal'] = _c(normal)
    ims['output'] = np.empty_like(ims['color']); _filtro(ims, True, auxlimpio, calidad); return ims['output']

def limpiar_guias(albedo, normal):
    """Limpia primero las guías: con pocas muestras evita que su ruido pase a todos los grupos."""
    a, n = _c(np.clip(albedo, 0, 1)), _c(normal); oa, on = np.empty_like(a), np.empty_like(n)
    _filtro({'albedo': a, 'output': oa}); _filtro({'normal': n, 'output': on}); return oa, on

# ---------------------------------------------------------------- EXR
def leer_exr(r, solo=None):
    """{nombre: matriz float32 HxW o HxWxC} de un EXR de Blender o nuestro. Junta canales X/Y/Z y R/G/B(/A)."""
    import OpenEXR
    g = {}
    with OpenEXR.File(ruta(r), separate_channels=True) as f:
        for p in f.parts:
            pre = (p.header.get('name') or '') if len(f.parts) > 1 else ''
            for n, c in p.channels.items():
                n = n if '.' in n or not pre else f'{pre}.{n}'
                b, k = n.rsplit('.', 1) if '.' in n else ('', n)
                if solo and not solo(b): continue
                g.setdefault(b, {})[k] = np.asarray(c.pixels, np.float32)
    o = {}
    for b, d in g.items():
        for ks in ('RGBA', 'RGB', 'XYZ', 'XYZW', 'rgba', 'rgb'):
            if set(ks) == set(d): o[b] = np.stack([d[k] for k in ks], -1); break
        else:
            if len(d) == 1: o[b] = next(iter(d.values()))
            else: o.update({f'{b}.{k}': v for k, v in d.items()})
    return o

def guardar_exr(r, capas, medio=True):
    """Guarda {nombre: HxW o HxWx3/4}. Media precisión salvo la profundidad ('z')."""
    import OpenEXR
    ch = {}
    for n, a in capas.items():
        t = np.float32 if n == 'z' or not medio else np.float16
        a = np.clip(a, -65000, 65000).astype(t) if t is np.float16 else np.asarray(a, t)
        if a.ndim == 2: ch[f'{n}.V'] = np.ascontiguousarray(a)
        else:
            for k, c in enumerate('RGBA'[:a.shape[2]]): ch[f'{n}.{c}'] = np.ascontiguousarray(a[..., k])
    r = ruta(r); os.makedirs(os.path.dirname(r), exist_ok=True)
    with OpenEXR.File({'compression': OpenEXR.ZIPS_COMPRESSION, 'type': OpenEXR.scanlineimage}, ch) as f: f.write(r + '.tmp.exr')
    os.replace(r + '.tmp.exr', r)

# ---------------------------------------------------------------- Blender
def _objetos(x):
    import bpy
    if isinstance(x, str): x = bpy.data.collections.get(x) or bpy.data.objects[x]
    if isinstance(x, (list, tuple, set)): return [o for y in x for o in _objetos(y)]
    return list(x.all_objects) if isinstance(x, bpy.types.Collection) else [x]

def grupos(sc, luces, mundo=None):
    """Reparte las luces en grupos. luces={'nombre': [objetos, colecciones o sus nombres]}; mundo='cielo' le da grupo al mundo.
    Las colecciones instanciadas también cuentan: marca los objetos originales de la colección."""
    vl = sc.view_layers[0]
    for g in list(vl.lightgroups): vl.lightgroups.remove(g)
    for n in list(luces) + ([mundo] if mundo else []): vl.lightgroups.add(name=n)
    for n, xs in luces.items():
        for o in _objetos(xs): o.lightgroup = n
    if mundo: sc.world.lightgroup = mundo

def _hash(n):
    """MurmurHash3 de 32 bits a flotante, como manda Cryptomatte."""
    d = n.encode(); h = 0; M = 0xffffffff; c1, c2 = 0xcc9e2d51, 0x1b873593; k4 = len(d) // 4 * 4
    for i in range(0, k4, 4):
        k = int.from_bytes(d[i:i + 4], 'little') * c1 & M; k = (k << 15 | k >> 17) & M; h ^= k * c2 & M; h = (h << 13 | h >> 19) & M; h = (h * 5 + 0xe6546b64) & M
    k = int.from_bytes(d[k4:], 'little')
    if d[k4:]: k = k * c1 & M; k = (k << 15 | k >> 17) & M; h ^= k * c2 & M
    h ^= len(d); h ^= h >> 16; h = h * 0x85ebca6b & M; h ^= h >> 13; h = h * 0xc2b2ae35 & M; h ^= h >> 16
    e = h >> 23 & 255
    if e in (0, 255): h ^= 1 << 23
    return np.array([h], np.uint32).view(np.float32)[0]

def _cobertura(e, xs):
    """Cobertura 0..1 de unos objetos a partir de las capas Cryptomatte de un EXR."""
    ids = [_hash(o.name) for o in _objetos(xs)]; m = 0
    for k, v in e.items():
        if 'CryptoObject' in k and v.ndim == 3:
            for a in (0, 2): m = m + np.where(np.isin(v[..., a], ids), v[..., a + 1], 0)
    return np.clip(m, 0, 1).astype(np.float32)

def _exr_salida(sc, r):
    s = sc.render.image_settings
    if hasattr(s, 'media_type'): s.media_type = 'MULTI_LAYER_IMAGE'
    s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '32'; s.exr_codec = 'ZIPS'; sc.render.filepath = r; sc.render.use_file_extension = False

def _es_vidrio(o):
    """Solo cuenta como transparente lo que deja ver a través. Los perfiles y marcos de una colección de vidrios se quedan en la profundidad."""
    for h in o.material_slots:
        m = h.material
        if m is None: continue
        if m.name.lower().startswith(('vidrio', 'cristal')): return True
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type in ('BSDF_GLASS', 'BSDF_REFRACTION', 'BSDF_TRANSPARENT') or n.type == 'BSDF_PRINCIPLED' and (n.inputs['Transmission Weight'].default_value > .3 or n.inputs['Transmission Weight'].is_linked): return True
    return False

def profundidad(sc, salida, transparentes=None):
    """Profundidad en metros, sin vidrios. La renderiza a doble resolución (una muestra en el centro de cada cuarto de pixel) y la guarda
    en <placa>.z2.npy: con ella comp.py sabe qué parte de cada pixel de borde es frente y cuál fondo. Devuelve la de tamaño normal."""
    import bpy
    salida = ruta(salida); tmp = salida[:-4] + '.z.exr'; vl, c, r = sc.view_layers[0], sc.cycles, sc.render; todos = [o for o in _objetos(transparentes or []) if o.visible_camera]; ocultos = [o for o in todos if _es_vidrio(o)]
    if len(ocultos) < len(todos): print('profundidad: se quedan, por no ser vidrio:', sorted({o.name for o in todos if o not in ocultos})[:12], flush=True)
    g = c.samples, c.pixel_filter_type, c.filter_width, c.max_bounces, c.use_adaptive_sampling, c.use_denoising, r.resolution_percentage, vl.cycles.denoising_store_passes, vl.use_pass_cryptomatte_object, vl.use_pass_z
    for o in ocultos: o.visible_camera = False
    c.samples, c.pixel_filter_type, c.filter_width, c.max_bounces, c.use_adaptive_sampling, c.use_denoising, r.resolution_percentage, vl.cycles.denoising_store_passes, vl.use_pass_cryptomatte_object, vl.use_pass_z = 1, 'BOX', .01, 0, False, False, 200, False, False, True
    _exr_salida(sc, tmp); bpy.ops.render.render(write_still=True); z = next(v for k, v in leer_exr(tmp).items() if k.endswith(('Depth', '.Z')) or k == 'Z'); os.remove(tmp)
    for o in ocultos: o.visible_camera = True
    c.samples, c.pixel_filter_type, c.filter_width, c.max_bounces, c.use_adaptive_sampling, c.use_denoising, r.resolution_percentage, vl.cycles.denoising_store_passes, vl.use_pass_cryptomatte_object, vl.use_pass_z = g
    z = np.minimum(z, 1e6).astype(np.float32); np.save(salida[:-4] + '.z2.npy', z); h, w = z.shape[0] // 2, z.shape[1] // 2; q = np.sort(z[:2 * h, :2 * w].reshape(h, 2, w, 2).transpose(0, 2, 1, 3).reshape(h, w, 4), -1); return q[..., 1]

def rehacer_profundidad(sc, cam, salida, transparentes=None):
    """Cambia solo la profundidad de una placa ya hecha (unos segundos): misma cámara y misma escena."""
    if cam: sc.camera = cam
    q = leer_exr(salida); q['z'] = profundidad(sc, salida, transparentes); guardar_exr(salida, q)

def sacar(sc, cam, salida, mascaras=None, transparentes=None, camara=None, calidad=6, crudo=False):
    """Renderiza y deja `salida` (EXR lineal limpio) y su cámara.  Capas: cada grupo, 'resto', albedo, normal, z, m_<máscara>.
    mascaras={'mesa': [objetos o colecciones]}: cobertura suave 0..1 (Cryptomatte), para p.mascara('mesa').
    transparentes=[...]: objetos que NO deben tapar partículas (vidrios); se quitan solo del pase de profundidad.
    crudo=True conserva el EXR sin limpiar al lado."""
    import bpy
    salida = ruta(salida); os.makedirs(os.path.dirname(salida), exist_ok=True); tmp = salida[:-4] + '.crudo.exr'; vl = sc.view_layers[0]; t0 = time.time()
    if cam: sc.camera = cam
    estilo.guardar_camara(sc, sc.camera, ruta(camara) if camara else os.path.join(os.path.dirname(salida), os.path.basename(salida)[:-4].replace('placa', 'camara') + '.json'))
    antes = sc.cycles.use_denoising; sc.cycles.use_denoising = False; sc.render.use_compositing = False; vl.use_pass_combined = True; vl.cycles.denoising_store_passes = True; vl.use_pass_z = False
    vl.use_pass_cryptomatte_object = bool(mascaras); vl.pass_cryptomatte_depth = 6; _exr_salida(sc, tmp); bpy.ops.render.render(write_still=True); t1 = time.time()
    e = leer_exr(tmp); q = lambda s: next(v for k, v in e.items() if k.endswith(s)); g = [l.name for l in vl.lightgroups]
    alb, nor = limpiar_guias(q('Denoising Albedo'), q('Denoising Normal')); comb = q('Combined'); luz = {n: q(f'Combined_{n}')[..., :3] for n in g}
    luz['resto'] = comb[..., :3] - sum(luz.values()) if g else comb[..., :3]
    capas = {}
    for n, a in luz.items():
        if n == 'resto' and g and np.abs(a).max() < 1e-3: continue
        capas[n] = np.maximum(limpiar(np.maximum(a, 0), alb, nor, calidad, True), 0)
    capas |= {'albedo': alb, 'normal': nor}
    if sc.render.film_transparent: capas['alfa'] = comb[..., 3]
    for n, xs in (mascaras or {}).items():
        capas['m_' + n] = _cobertura(e, xs)
    t2 = time.time()
    os.remove(tmp); capas['z'] = profundidad(sc, salida, transparentes); sc.cycles.use_denoising = antes
    if crudo: guardar_exr(salida[:-4] + '.ruido.exr', {**luz, 'combinado': comb[..., :3]})
    guardar_exr(salida, capas)
    print(f'placa {os.path.basename(salida)}: render {t1 - t0:.1f} s, limpieza {t2 - t1:.1f} s ({len(luz)} grupos), profundidad y guardado {time.time() - t2:.1f} s; capas {list(capas)}', flush=True)
    return salida

# ---------------------------------------------------------------- Datos para comp.pantallas, comp.vaiven y comp.polvo
def esquinas_pantallas(xs, salida=None):
    """Esquinas (K,4,3) en metros de cada pantalla plana con UV: abajo izq., abajo der., arriba der., arriba izq. Guarda .npy si das ruta."""
    o = []
    for x in _objetos(xs):
        if x.type != 'MESH' or not x.data.uv_layers: continue
        d = x.data; uv = np.empty(len(d.loops) * 2); d.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); vi = np.empty(len(d.loops), int); d.loops.foreach_get('vertex_index', vi); M = np.array(x.matrix_world)
        o.append([M[:3, :3] @ np.array(d.vertices[vi[np.argmin(((uv - c) ** 2).sum(1))]].co) + M[:3, 3] for c in ((0, 0), (1, 0), (1, 1), (0, 1))])
    o = np.array(o)
    if salida: np.save(ruta(salida), o)
    return o

def agregar_mascaras(sc, salida, mascaras, muestras=16):
    """Agrega máscaras a una placa ya hecha sin repetir la luz: mismo encuadre, sin rebotes, unas pocas muestras."""
    import bpy
    salida = ruta(salida); vl = sc.view_layers[0]; c = sc.cycles; tmp = salida[:-4] + '.masc.exr'; g = c.samples, c.max_bounces, c.use_denoising, c.use_adaptive_sampling
    c.samples, c.max_bounces, c.use_denoising, c.use_adaptive_sampling = muestras, 0, False, False; vl.use_pass_cryptomatte_object = True; vl.pass_cryptomatte_depth = 6; _exr_salida(sc, tmp); bpy.ops.render.render(write_still=True); e = leer_exr(tmp); os.remove(tmp); q = leer_exr(salida)
    for n, xs in mascaras.items(): q['m_' + n] = _cobertura(e, xs)
    guardar_exr(salida, q); vl.use_pass_cryptomatte_object = False; c.samples, c.max_bounces, c.use_denoising, c.use_adaptive_sampling = g

def mapa_sol(sc, sol, salida, transparentes=None, lado=30, pix=1500, centro=(0, 0, 1)):
    """Profundidad vista desde el sol (mismo formato que la obra 01): dice qué puntos del aire reciben luz directa."""
    import bpy; from mathutils import Vector as V
    d = (sol.matrix_world.to_3x3() @ V((0, 0, -1))).normalized(); k = bpy.data.cameras.new('desde_sol'); k.type = 'ORTHO'; k.ortho_scale = lado; k.clip_end = 20 * lado; o = bpy.data.objects.new('desde_sol', k); sc.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('-Z', 'Y'); o.location = V(centro) - d * lado * 2; bpy.context.view_layer.update(); r, c, vl = sc.render, sc.cycles, sc.view_layers[0]; tmp = ruta(salida) + '.exr'
    g = sc.camera, r.resolution_x, r.resolution_y, c.samples, c.use_denoising, c.pixel_filter_type, c.filter_width, c.max_bounces, c.use_adaptive_sampling, vl.use_pass_z; oc = [x for x in _objetos(transparentes or []) if x.visible_camera]
    for x in oc: x.visible_camera = False
    sc.camera, r.resolution_x, r.resolution_y, c.samples, c.use_denoising, c.pixel_filter_type, c.filter_width, c.max_bounces, c.use_adaptive_sampling, vl.use_pass_z = o, pix, pix, 1, False, 'BOX', .01, 0, False, True
    _exr_salida(sc, tmp); bpy.ops.render.render(write_still=True); z = next(v for n, v in leer_exr(tmp).items() if n.endswith(('Depth', '.Z')) or n == 'Z'); os.remove(tmp)
    for x in oc: x.visible_camera = True
    sc.camera, r.resolution_x, r.resolution_y, c.samples, c.use_denoising, c.pixel_filter_type, c.filter_width, c.max_bounces, c.use_adaptive_sampling, vl.use_pass_z = g; W = np.array(o.matrix_world.inverted()); e = pix / lado; bpy.data.objects.remove(o)
    np.savez_compressed(ruta(salida), z=np.minimum(z, 1e4).astype(np.float32), matriz=np.array([W[0] * e + [0, 0, 0, pix / 2], -W[1] * e + [0, 0, 0, pix / 2], -W[2]]), dir=np.array(d))
