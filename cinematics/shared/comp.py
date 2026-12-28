"""Composición lineal de las obras: placas con grupos de luz, partículas, trazos, capas y revelado AgX.

Todo es float32 lineal (Rec.709). Las funciones que dibujan modifican `lin` en el sitio Y lo devuelven.
Unidades: posiciones y radios en METROS del mundo (el tamaño en pantalla sale de la profundidad); fuerza = luminancia
lineal en el centro (1 = blanco difuso, 5 a 20 = luz). Los colores son lineales: usa estilo.AZUL, estilo.lin('#..').

    from comp import *
    p = Placa('renders/scene-01/placa.exr');  EXPOSICION = 0
    def cuadro(i):
        lin = p.mezcla({'sol': 1, 'flujo_01': pulso(fase(i))})
        puntos(lin, p, xyz, AZUL, .012, 6);  trazo(lin, p, linea, AZUL, .008, 8, nucleo=CIAN, halo=.15)
        destello(lin);  return encuadre(lin, dx=6 * np.sin(2 * np.pi * fase(i)))

Al importar, `estilo` queda reexportado (AZUL, CIAN, AMBAR, fase, N...). Con la variable COMP_ESCALA=.5 (la pone
exportar.py --previa) las placas se cargan a la mitad y cuadro() devuelve 540x960: no escribas 1080/1920 a mano, usa p.alto, p.ancho."""
import json, os, sys
import numpy as np, cv2, numba as nb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import estilo
from estilo import *
from estilo import lin as color_lineal
ESCALA = float(os.environ.get('COMP_ESCALA', 1))
SALIDA = round(ANCHO * ESCALA), round(ALTO * ESCALA)                         # tamaño de cuadro()
TAM = round(PLACA[0] * ESCALA / 2) * 2, round(PLACA[1] * ESCALA)              # tamaño de trabajo de las placas
LEJOS = 1e6
_J = dict(cache=True, fastmath=True, nogil=True)
_f = lambda a: np.ascontiguousarray(a, np.float32)

def _ruta(r): return r if os.path.isabs(r) or os.path.exists(r) else os.path.join(estilo.RAIZ, r)

def _talla(a, tam, inter=None):
    h, w = a.shape[:2]
    if (w, h) == tuple(tam): return a
    return cv2.resize(a, tuple(tam), interpolation=inter if inter is not None else (cv2.INTER_AREA if w > tam[0] else cv2.INTER_LINEAR))

# ---------------------------------------------------------------- Placa
@nb.njit(parallel=True, **_J)
def _suma(o, L, w):
    K, H, W, _ = L.shape
    for y in nb.prange(H):
        for k in range(K):
            a, b, c = w[k, 0], w[k, 1], w[k, 2]
            if a == 0 and b == 0 and c == 0: continue
            for x in range(W): o[y, x, 0] += a * L[k, y, x, 0]; o[y, x, 1] += b * L[k, y, x, 1]; o[y, x, 2] += c * L[k, y, x, 2]

@nb.njit(parallel=True, **_J)
def _suma_mapa(o, L, m):
    H, W, _ = L.shape
    for y in nb.prange(H):
        for x in range(W):
            for c in range(3): o[y, x, c] += m[y, x, c if m.shape[2] == 3 else 0] * L[y, x, c]

class Placa:
    """Placa limpia hecha con placa.sacar(). Se reescala sola al tamaño de trabajo: vale componer sobre pruebas a escala .25."""
    def __init__(s, exr, camara=None):
        from placa import leer_exr
        exr = _ruta(exr); e = leer_exr(exr); s.nombre = exr
        camara = _ruta(camara) if camara else os.path.join(os.path.dirname(exr), os.path.basename(exr)[:-4].replace('placa', 'camara') + '.json')
        s.ancho, s.alto = TAM; ox, oy = e['z'].shape[::-1]
        z = e.pop('z'); z = np.where(np.isfinite(z) & (z > 0) & (z < LEJOS), z, LEJOS).astype(np.float32); s.z = _f(cv2.resize(z, TAM, interpolation=cv2.INTER_NEAREST) if (ox, oy) != TAM else z)
        s.albedo, s.normal = (_f(_talla(e.pop(k), TAM)) if k in e else None for k in ('albedo', 'normal'))
        a = e.pop('alfa', None); s.alfa = None if a is None else _f(np.clip(_talla(a, TAM), 0, 1))
        s.mascaras = {k[2:]: _f(np.clip(_talla(e.pop(k), TAM), 0, 1)) for k in list(e) if k.startswith('m_')}
        s.nombres = list(e); s._L = np.empty((len(e), s.alto, s.ancho, 3), np.float32)
        for k, n in enumerate(s.nombres): np.maximum(_talla(e.pop(n)[..., :3], TAM), 0, out=s._L[k])
        s.luces = {n: s._L[k] for k, n in enumerate(s.nombres)}
        d = json.load(open(camara)); s.vista = np.array(d['vista']); s.proy = np.array(d['proyeccion']); s.ojo = np.linalg.inv(s.vista)[:3, 3]
        if s.normal is not None: s.normal = _f((s.normal * np.float32([1, 1, -1])) @ np.linalg.inv(s.vista)[:3, :3].T.astype(np.float32))   # Cycles la guarda en ejes de cámara; aquí queda en los del mundo
        s.focal = s.proy[0, 0] * s.ancho / 2                                  # pixeles por metro a 1 m
    def mascara(s, n): return s.mascaras[n]
    def mezcla(s, pesos=None, resto=1.0):
        """Suma ponderada. Peso: número, color (r, g, b) para teñir, o mapa HxW / HxWx3 para que la luz viaje por la imagen.
        Lo no nombrado vale `resto`."""
        pesos = pesos or {}; w = np.zeros((len(s.nombres), 3), np.float32); mapas = []
        for n in pesos:
            if n not in s.luces: raise KeyError(f'{n!r} no es un grupo de {s.nombres}')
        for k, n in enumerate(s.nombres):
            v = pesos.get(n, resto)
            if np.ndim(v) >= 2: mapas.append((k, _f(v if np.ndim(v) == 3 else v[..., None])))
            else: w[k] = v
        o = np.zeros((s.alto, s.ancho, 3), np.float32); _suma(o, s._L, w)
        for k, m in mapas: _suma_mapa(o, s._L[k], m)
        return o
    def proyectar(s, pts):
        """Mundo a pixeles de la placa. Devuelve xy (N,2) y z (N,) en metros; z <= 0 queda detrás de la cámara."""
        q = np.asarray(pts, np.float64).reshape(-1, 3); v = q @ s.vista[:3, :3].T + s.vista[:3, 3]; z = -v[:, 2]; P = s.proy
        c = v @ P[:, :3].T + P[:, 3]; w = np.where(np.abs(c[:, 3]) < 1e-9, 1e-9, c[:, 3])
        return np.stack([(c[:, 0] / w * .5 + .5) * s.ancho, (.5 - c[:, 1] / w * .5) * s.alto], 1), z
    _m = None
    @property
    def mundo(s):
        """Posición en el mundo de cada pixel (HxWx3), sacada de la profundidad. Útil para barridos: p.mundo[..., 0] < x."""
        if s._m is None:
            P = s.proy; y, x = np.mgrid[0:s.alto, 0:s.ancho].astype(np.float32); z = np.minimum(s.z, 1e4)
            vx = ((x + .5) / s.ancho * 2 - 1 + P[0, 2]) * z / P[0, 0]; vy = (1 - (y + .5) / s.alto * 2 + P[1, 2]) * z / P[1, 1]
            i = np.linalg.inv(s.vista); s._m = _f(np.stack([vx, vy, -z], -1) @ i[:3, :3].T.astype(np.float32) + i[:3, 3].astype(np.float32))
        return s._m

# ---------------------------------------------------------------- Partículas
@nb.njit(**_J)
def _vis(Z, y, x, z, s):
    v = (Z[y, x] - z) / s + 1.0
    return 0.0 if v <= 0 else (1.0 if v >= 1 else v)

@nb.njit(parallel=True, **_J)
def _puntos(o, Z, xy, z, col, r, f, disco, cubre, suave):
    H, W, _ = o.shape; B = max(1, min(64, H // 16)); n = len(z)
    for b in nb.prange(B):
        a0, a1 = b * H // B, (b + 1) * H // B
        for i in range(n):
            if z[i] <= .01 or f[i] == 0: continue
            R = r[i] * (2.4 - 1.35 * disco[i]) + 1; X, Y = xy[i, 0], xy[i, 1]
            y0, y1 = max(a0, int(np.floor(Y - R))), min(a1, int(np.ceil(Y + R)) + 1)
            if y0 >= y1: continue
            x0, x1 = max(0, int(np.floor(X - R))), min(W, int(np.ceil(X + R)) + 1); k = 1 / (r[i] * r[i]); s = max(suave, r[i] * z[i] * 0 + suave)
            for y in range(y0, y1):
                dy = y + .5 - Y
                for x in range(x0, x1):
                    dx = x + .5 - X; d2 = (dx * dx + dy * dy) * k; g = np.exp(-d2) if d2 < 8 else 0.0
                    if disco[i] > 0:
                        t = (r[i] - np.sqrt(dx * dx + dy * dy)) / max(1.0, r[i] * .12) + .5; t = 0.0 if t <= 0 else (1.0 if t >= 1 else t); g = g * (1 - disco[i]) + t * disco[i]
                    if g < 1e-4: continue
                    g *= _vis(Z, y, x, z[i], s)
                    if g <= 0: continue
                    q = 1 - cubre * min(1.0, g * min(1.0, f[i]))
                    for c in range(3): o[y, x, c] = o[y, x, c] * q + col[i, c] * f[i] * g

def _borroso(p, z, foco):
    """Radio del círculo de confusión en pixeles. foco=(distancia_m, diafragma_m): un 35 mm f/2 tiene diafragma .0175."""
    if foco is None: return np.zeros_like(z)
    d, a = foco; return a / 2 * np.abs(z - d) / np.maximum(z, .01) * p.focal / d

def puntos(lin, p, xyz, color, radio, fuerza, foco=None, cubre=0., suave=.02):
    """Partículas de luz con oclusión por profundidad. color, radio (m) y fuerza: uno solo o uno por punto.
    foco=(distancia_m, diafragma_m) las desenfoca en discos conservando la energía. cubre 0..1 tapa el fondo en vez de
    solo sumar: úsalo (.6 a 1) sobre fondos claros, donde la luz sumada se lava. suave: metros de transición al tocar una superficie."""
    xyz = np.asarray(xyz, np.float64).reshape(-1, 3)
    if not len(xyz): return lin
    n = len(xyz); xy, z = p.proyectar(xyz); zz = np.maximum(z, .01); r = np.broadcast_to(radio, n) * p.focal / zz; m = .62; f = np.broadcast_to(fuerza, n).astype(np.float64)
    c = _borroso(p, z, foco); R = np.sqrt(r * r + c * c); R2 = np.maximum(R, m); f = f * (r / R2) ** 2; disco = np.clip((c / np.maximum(R, 1e-6) - .5) * 3, 0, 1) * np.clip((R2 - 1.2) / 1.5, 0, 1)
    ok = (z > .01) & (xy[:, 0] > -4 * R2 - 2) & (xy[:, 0] < p.ancho + 4 * R2 + 2) & (xy[:, 1] > -4 * R2 - 2) & (xy[:, 1] < p.alto + 4 * R2 + 2) & (f > 1e-6)
    _puntos(lin, p.z, _f(xy[ok]), _f(z[ok]), _f(np.broadcast_to(np.asarray(color, np.float32), (n, 3))[ok]), _f(R2[ok]), _f(f[ok]), _f(disco[ok]), cubre, suave)
    return lin

# ---------------------------------------------------------------- Trazos
@nb.njit(parallel=True, **_J)
def _trazo(o, Z, xy, z, r, f, col, nuc, halo, hr, cubre, suave):
    H, W, _ = o.shape; n = len(z); E = 2.6 if halo <= 0 else max(2.6, hr * 2.6); R = r * E + 1
    ya = max(0, int(np.floor((xy[:, 1] - R).min()))); yb = min(H, int(np.ceil((xy[:, 1] + R).max())) + 1); xa = max(0, int(np.floor((xy[:, 0] - R).min()))); xb = min(W, int(np.ceil((xy[:, 0] + R).max())) + 1)
    if yb <= ya or xb <= xa: return
    B = max(1, min(64, (yb - ya) // 8))
    for b in nb.prange(B):
        a0, a1 = ya + b * (yb - ya) // B, ya + (b + 1) * (yb - ya) // B; T = np.zeros((a1 - a0, xb - xa, 2), np.float32)
        for i in range(n - 1):
            if z[i] <= .02 or z[i + 1] <= .02 or (f[i] <= 0 and f[i + 1] <= 0): continue
            X, Y, U, V = xy[i, 0], xy[i, 1], xy[i + 1, 0] - xy[i, 0], xy[i + 1, 1] - xy[i, 1]; Q = max(R[i], R[i + 1]); l2 = U * U + V * V
            y0, y1 = max(a0, int(np.floor(min(Y, Y + V) - Q))), min(a1, int(np.ceil(max(Y, Y + V) + Q)) + 1)
            if y0 >= y1: continue
            x0, x1 = max(xa, int(np.floor(min(X, X + U) - Q))), min(xb, int(np.ceil(max(X, X + U) + Q)) + 1); iz, jz = 1 / z[i], 1 / z[i + 1]
            for y in range(y0, y1):
                py = y + .5 - Y
                for x in range(x0, x1):
                    px = x + .5 - X; t = (px * U + py * V) / l2 if l2 > 1e-9 else 0.0; t = 0.0 if t < 0 else (1.0 if t > 1 else t); dx, dy = px - t * U, py - t * V
                    rr = r[i] + (r[i + 1] - r[i]) * t; d2 = (dx * dx + dy * dy) / (rr * rr); F = f[i] + (f[i + 1] - f[i]) * t
                    g = np.exp(-d2) if d2 < 7 else 0.0; h = 0.0
                    if halo > 0:
                        e2 = d2 / (hr * hr); h = halo * np.exp(-e2 * 1.2) * (1 - min(1.0, e2 / 6.76)) if e2 < 6.76 else 0.0
                    if (g + h) * F <= 1e-4: continue
                    v = _vis(Z, y, x, 1 / (iz + (jz - iz) * t), suave) * F; g *= v; h *= v; q = y - a0; w = x - xa
                    if g > T[q, w, 0]: T[q, w, 0] = g
                    if h > T[q, w, 1]: T[q, w, 1] = h
        for y in range(a0, a1):
            for x in range(xa, xb):
                g, h = T[y - a0, x - xa, 0], T[y - a0, x - xa, 1]
                if g + h <= 0: continue
                k = min(1.0, g); q = 1 - cubre * k; k = k * k * k
                for c in range(3): o[y, x, c] = o[y, x, c] * q + g * (col[c] + (nuc[c] - col[c]) * k) + h * col[c]

def trazo(lin, p, xyz, color, radio, fuerza, foco=None, nucleo=None, halo=0., halo_r=6., cubre=0., suave=.02):
    """Línea luminosa por los puntos Mx3 (pásale de 60 a 300 puntos para curvas). radio (m) y fuerza: uno o uno por punto:
    una fuerza que viaja a lo largo hace correr un pulso. nucleo=CIAN aclara el centro; halo 0..1 suma un resplandor de halo_r radios.
    cubre 0..1 tapa el fondo (úsalo sobre blanco). Donde la línea se cruza consigo misma toma el máximo, no se quema."""
    xyz = np.asarray(xyz, np.float64).reshape(-1, 3); n = len(xyz)
    if n < 2: return lin
    xy, z = p.proyectar(xyz); r = np.broadcast_to(radio, n) * p.focal / np.maximum(z, .02); c = _borroso(p, z, foco); R = np.maximum(np.sqrt(r * r + c * c), .6); f = np.broadcast_to(fuerza, n) * (r / R)
    _trazo(lin, p.z, _f(np.clip(xy, -1e5, 1e5)), _f(z), _f(R), _f(f), _f(color), _f(color if nucleo is None else nucleo), halo, halo_r, cubre, suave)
    return lin

def curva(control, n=200, cerrada=False):
    """Curva suave (Catmull-Rom centrípeta) por los puntos de control Kx3, con n puntos a distancia pareja."""
    from scipy.interpolate import CubicSpline
    c = np.asarray(control, float); c = np.vstack([c, c[:1]]) if cerrada else c; t = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(c, axis=0), axis=1), 1e-9) ** .5)]
    q = CubicSpline(t, c, bc_type='periodic' if cerrada else 'natural')(np.linspace(0, t[-1], max(n * 4, 400))); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, q[:, k]) for k in range(3)], 1)

# ---------------------------------------------------------------- Luz sobre la placa
@nb.njit(parallel=True, **_J)
def _ilumina(o, M, Nn, A, L, col, f, r2, alc):
    H, W, _ = o.shape
    for y in nb.prange(H):
        for x in range(W):
            a, b, c = 0.0, 0.0, 0.0; nx, ny, nz = Nn[y, x, 0], Nn[y, x, 1], Nn[y, x, 2]; mx, my, mz = M[y, x, 0], M[y, x, 1], M[y, x, 2]
            for i in range(len(f)):
                dx, dy, dz = L[i, 0] - mx, L[i, 1] - my, L[i, 2] - mz; d2 = dx * dx + dy * dy + dz * dz
                if d2 > alc * alc: continue
                k = (nx * dx + ny * dy + nz * dz) / np.sqrt(d2 + 1e-9); k = k * .85 + .15
                if k <= 0: continue
                t = 1 - d2 / (alc * alc); e = f[i] * r2[i] * k * t * t / (d2 + r2[i]); a += e * col[i, 0]; b += e * col[i, 1]; c += e * col[i, 2]
            o[y, x, 0] += a * A[y, x, 0]; o[y, x, 1] += b * A[y, x, 1]; o[y, x, 2] += c * A[y, x, 2]

def iluminar(lin, p, xyz, color, radio, fuerza, alcance=2.):
    """Luces móviles que tiñen las superficies cercanas (usa profundidad, normal y albedo de la placa; no da sombras).
    Para partículas pasa 5 a 40 luces representativas, no todas. fuerza: la misma que la del punto o trazo; alcance en metros."""
    x = np.asarray(xyz, np.float32).reshape(-1, 3); n = len(x); g = max(1, round(p.ancho / 1000)) if n else 1
    if not n: return lin
    if not hasattr(p, '_ch'): p._ch = [_f(a[g // 2::g, g // 2::g]) for a in (p.mundo, p.normal)]                  # la luz es suave: se calcula a menor resolución
    b = np.zeros_like(p._ch[0]); _ilumina(b, *p._ch, np.ones_like(b), x, _f(np.broadcast_to(np.asarray(color, np.float32), (n, 3))), _f(np.broadcast_to(fuerza, n)), _f(np.broadcast_to(radio, n) ** 2), alcance)
    lin += _talla(b, TAM, cv2.INTER_LINEAR) * p.albedo; return lin

# ---------------------------------------------------------------- Capas
@nb.njit(parallel=True, **_J)
def _poner(o, c, Z, zc, hay, suave, op):
    H, W, _ = o.shape; my, mx = np.int64(zc.shape[0] > 1), np.int64(zc.shape[1] > 1)
    for y in nb.prange(H):
        for x in range(W):
            a = c[y, x, 3]
            if a <= 0 and c[y, x, 0] + c[y, x, 1] + c[y, x, 2] <= 0: continue
            v = op * (_vis(Z, y, x, zc[np.int64(y) * my, np.int64(x) * mx], suave) if hay else 1.0)
            for k in range(3): o[y, x, k] = o[y, x, k] * (1 - a * v) + c[y, x, k] * v

def poner(lin, rgba, z=None, p=None, opacidad=1., suave=.02):
    """Capa premultiplicada encima. Con z (número o HxW en metros) y p, la placa la tapa donde esté más cerca."""
    h, w = lin.shape[:2]; c = _f(_talla(rgba, (w, h), cv2.INTER_LINEAR)); hay = z is not None and p is not None
    zc = np.zeros((1, 1), np.float32) if not hay else (np.full((1, 1), z, np.float32) if np.ndim(z) == 0 else _f(_talla(np.asarray(z, np.float32), (w, h), cv2.INTER_NEAREST)))
    _poner(lin, c, p.z if hay else zc, zc, hay, suave, opacidad); return lin

def leer_capa(r):
    """RGBA lineal premultiplicado de un EXR o un PNG (de 8 o 16 bits; el PNG se toma como sRGB con alfa directo)."""
    r = _ruta(r)
    if r.lower().endswith('.exr'):
        from placa import leer_exr
        e = leer_exr(r); return next(v for k, v in sorted(e.items(), key=lambda t: 'Combined' not in t[0]) if v.ndim == 3 and v.shape[2] == 4)
    a = cv2.imread(r, cv2.IMREAD_UNCHANGED); a = a.astype(np.float32) / (65535 if a.dtype == np.uint16 else 255); a = a if a.shape[2] == 4 else np.dstack([a, np.ones(a.shape[:2], np.float32)])
    c = a[..., 2::-1]; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) * a[..., 3:]; return _f(np.dstack([c, a[..., 3]]))

def interpolar(a, b, t=.5):
    """Cuadro intermedio de dos capas RGBA premultiplicadas, siguiendo el movimiento (flujo óptico en los dos sentidos)."""
    g = lambda c: np.clip((c[..., :3].mean(-1) / (1 + c[..., :3].mean(-1)) * .6 + c[..., 3] * .4) * 255, 0, 255).astype(np.uint8)
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(0); ga, gb = g(a), g(b); ab, ba = d.calc(ga, gb, None), d.calc(gb, ga, None); h, w = ga.shape
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32); m = lambda c, f, k: cv2.remap(c, X - f[..., 0] * k, Y - f[..., 1] * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return _f(m(a, ab, t) * (1 - t) + m(b, ba, 1 - t) * t)

class Capas:
    """Secuencia de capas en bucle. Capas('renders/scene-01/papeles/{:04d}.exr', cada=2): el archivo k es el cuadro k*cada
    (o usa indice=lambda i: número de archivo). capas(i) devuelve el RGBA del cuadro i, interpolado si no se renderizó."""
    def __init__(s, patron, cada=1, n=N, desde=0): s.pat, s.cada, s.n, s.desde, s._c = _ruta(patron) if os.path.isabs(patron) else os.path.join(estilo.RAIZ, patron), cada, n, desde, {}
    def _lee(s, k):
        k %= s.n // s.cada
        if k not in s._c:
            if len(s._c) > 3: s._c.pop(next(iter(s._c)))
            s._c[k] = leer_capa(s.pat.format(k + s.desde))
        return s._c[k]
    def __call__(s, i):
        i %= s.n; k, t = i // s.cada, i % s.cada / s.cada
        return s._lee(k) if t == 0 else interpolar(s._lee(k), s._lee(k + 1), t)

# ---------------------------------------------------------------- Lente
@nb.njit(parallel=True, **_J)
def _brillo(o, q, u):
    H, W, _ = q.shape; g = 4
    for y in nb.prange(H):
        for x in range(W):
            a, b, c = 0.0, 0.0, 0.0
            for j in range(g):
                for i in range(g):
                    Y, X = min(o.shape[0] - 1, y * g + j), min(o.shape[1] - 1, x * g + i); r, v, z = o[Y, X, 0], o[Y, X, 1], o[Y, X, 2]; m = max(r, v, z)
                    if m > u: k = min(1.0, 24.0 / m) * (m - u) / m; a += r * k; b += v * k; c += z * k
            q[y, x, 0], q[y, x, 1], q[y, x, 2] = a / 16, b / 16, c / 16

def destello(lin, umbral=1.0, cantidad=.08, radio=1.):
    """Resplandor de lente: solo lo que pasa del umbral, en tres anchos. Discreto por defecto."""
    h, w = lin.shape[:2]; q = np.empty(((h + 3) // 4, (w + 3) // 4, 3), np.float32); _brillo(lin, q, umbral); s = w / 2000 * radio
    a = cv2.GaussianBlur(q, (0, 0), 2.2 * s); b = cv2.resize(q, (q.shape[1] // 4, q.shape[0] // 4), interpolation=cv2.INTER_AREA); c = cv2.GaussianBlur(b, (0, 0), 3.2 * s); d = cv2.GaussianBlur(b, (0, 0), 11 * s)
    a = a * .5 + cv2.resize(c * .32 + d * .18, (q.shape[1], q.shape[0]), interpolation=cv2.INTER_CUBIC); lin += cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR) * cantidad * 4; return lin

@nb.njit(**_J)
def _pesos(t):
    t2, t3 = t * t, t * t * t; return -.5 * t3 + t2 - .5 * t, 1.5 * t3 - 2.5 * t2 + 1, -1.5 * t3 + 2 * t2 + .5 * t, .5 * t3 - .5 * t2

@nb.njit(**_J)
def _cubica(a, b, c, d, p, q, r, s):
    """Conserva la nitidez pero acota el rebote: junto a un brillo de valor 50 dejaría pixeles negros."""
    v = a * p + b * q + c * r + d * s; m, M = min(a, b, c, d) * .75, max(b, c) * 1.25; return m if v < m else (M if v > M else v)

@nb.njit(parallel=True, **_J)
def _encuadre(a, o, ox, oy, k):
    H, W, _ = o.shape; h, w, _ = a.shape; ix = np.empty(W, np.int64); px = np.empty((W, 4), np.float32)
    for x in range(W): u = ox + (x + .5) * k - .5; i = int(np.floor(u)); ix[x] = min(max(i, 1), w - 3); px[x] = _pesos(min(max(u - ix[x], 0.), 1.))
    for y in nb.prange(H):
        v = oy + (y + .5) * k - .5; j = min(max(int(np.floor(v)), 1), h - 3); q = _pesos(min(max(v - j, 0.), 1.)); f = np.empty((w, 3), np.float32)
        for x in range(w):
            for c in range(3): f[x, c] = _cubica(a[j - 1, x, c], a[j, x, c], a[j + 1, x, c], a[j + 2, x, c], q[0], q[1], q[2], q[3])
        for x in range(W):
            i = ix[x]
            for c in range(3): o[y, x, c] = _cubica(f[i - 1, c], f[i, c], f[i + 1, c], f[i + 2, c], px[x, 0], px[x, 1], px[x, 2], px[x, 3])

def encuadre(lin, dx=0, dy=0, zoom=1):
    """Recorta 1920x1080 de la placa con precisión de subpixel. dx, dy en pixeles de salida: hay 40 y 22 de margen a zoom 1."""
    h, w = lin.shape[:2]; o = np.empty((SALIDA[1], SALIDA[0], 3), np.float32); k = 1 / zoom; _encuadre(_f(lin), o, (w - SALIDA[0] * k) / 2 + dx * ESCALA * k, (h - SALIDA[1] * k) / 2 + dy * ESCALA * k, k); return o

# ---------------------------------------------------------------- Revelado AgX
_E0, _E1, _NL, _BM = -12.47393, 12.5260688117, 129, 11                         # rango en pasos de luz, nodos, bits de mantisa
_lut = None
def _agx():
    """LUT 3D del AgX de Blender (config.ocio de bpy) en eje logarítmico; se calcula una vez y queda en renders/."""
    global _lut
    if _lut is None:
        r = os.path.join(estilo.RENDERS, f'agx_{_NL}.npy')
        if not os.path.exists(r):
            import PyOpenColorIO as O, importlib.util, glob
            b = os.path.dirname(importlib.util.find_spec('bpy').origin)
            while not glob.glob(os.path.join(b, '5*', 'datafiles')): b = os.path.dirname(b)
            cfg = O.Config.CreateFromFile(glob.glob(os.path.join(b, '5*/datafiles/colormanagement/config.ocio'))[0]); g = 2. ** np.linspace(_E0, _E1, _NL)
            a = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).astype(np.float32).reshape(-1, 3).copy()
            cfg.getProcessor(O.DisplayViewTransform(src='scene_linear', display='sRGB', view='AgX')).getDefaultCPUProcessor().applyRGB(a)
            np.save(r[:-4] + f'.{os.getpid()}.npy', a.reshape(_NL, _NL, _NL, 3)); os.replace(r[:-4] + f'.{os.getpid()}.npy', r)
        t = np.load(r).astype(np.float32); ex = np.arange(27 << _BM); v = ((ex >> _BM) - 13).astype(float) + np.log2(1 + ((ex & (1 << _BM) - 1) + .5) / (1 << _BM))
        _lut = t, _f(np.clip((v - _E0) / (_E1 - _E0) * (_NL - 1), 0, _NL - 1.0001)), _trama()
    return _lut

def _trama(n=128):
    """Tramado de ruido azul fijo (alta frecuencia, sin patrón visible y barato de codificar)."""
    g = np.random.default_rng(3).random((n, n)); yy, xx = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing='ij'); F = 1 - np.exp(-(xx ** 2 + yy ** 2) / (2 * .19 ** 2))
    for _ in range(40): g = np.fft.ifft2(np.fft.fft2(g) * F).real; g = (g.ravel().argsort().argsort().reshape(n, n) + .5) / n / n
    return _f(g)

@nb.njit(**_J)
def _tetra(r, g, z):
    if r >= g:
        if g >= z: return 1, 0, 0, 1, 1, 0, r, g, z
        if r >= z: return 1, 0, 0, 1, 0, 1, r, z, g
        return 0, 0, 1, 1, 0, 1, z, r, g
    if z >= g: return 0, 0, 1, 0, 1, 1, z, g, r
    if z >= r: return 0, 1, 0, 0, 1, 1, g, z, r
    return 0, 1, 0, 1, 1, 0, g, r, z

@nb.njit(parallel=True, **_J)
def _revelar(a, b, k, T, S, D, o, dither):
    H, W, _ = a.shape; n = T.shape[0]; e0 = (127 - 13) << _BM; m = len(S) - 1; s = 23 - _BM; h = D.shape[0]
    for y in nb.prange(H):
        fila = np.empty(W * 3, np.float32); bits = fila.view(np.int32)
        for x in range(W):
            for c in range(3): v = a[y, x, c] * k; fila[x * 3 + c] = v if v > 1e-30 else 1e-30
        for x in range(W):
            i = min(max((bits[x * 3] >> s) - e0, 0), m); r = S[i]; i = min(max((bits[x * 3 + 1] >> s) - e0, 0), m); g = S[i]; i = min(max((bits[x * 3 + 2] >> s) - e0, 0), m); z = S[i]
            I, J, K = int(r), int(g), int(z); r -= I; g -= J; z -= K; d = D[y % h, x % h] if dither else np.float32(.5)
            a0, a1, a2, b0, b1, b2, w1, w2, w3 = _tetra(r, g, z)
            for c in range(3):
                v = T[I, J, K, c] * (1 - w1) + T[I + a0, J + a1, K + a2, c] * (w1 - w2) + T[I + b0, J + b1, K + b2, c] * (w2 - w3) + T[I + 1, J + 1, K + 1, c] * w3
                v = v * 255 + d; o[y, x, c] = np.uint8(0 if v < 0 else (255 if v > 255 else v))

def revelar(lin, exposicion=0, tramado=True):
    """AgX de Blender (aspecto 'None') a uint8 sRGB. exposicion en pasos, como en Blender."""
    T, S, D = _agx(); a = _f(lin); o = np.empty(a.shape[:2] + (3,), np.uint8); _revelar(a, 0, np.float32(2. ** exposicion), T, S, D, o, tramado); return o

def ver(img, r, exposicion=0):
    """Guarda un PNG o JPG para mirarlo (lineal se revela; uint8 se guarda tal cual)."""
    a = img if img.dtype == np.uint8 else revelar(img, exposicion); r = r if os.path.isabs(r) else os.path.join(estilo.RAIZ, r); os.makedirs(os.path.dirname(r), exist_ok=True)
    cv2.imwrite(r, a[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93]); return r
