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
def _puntos(o, Z, xy, z, col, r, f, disco, cubre, suave, est):
    H, W, _ = o.shape; B = max(1, min(64, H // 16)); n = len(z)
    for b in nb.prange(B):
        a0, a1 = b * H // B, (b + 1) * H // B
        for i in range(n):
            if z[i] <= .01 or f[i] == 0: continue
            R = r[i] * (2.4 - 1.35 * disco[i]) + 1; X, Y = xy[i, 0], xy[i, 1]; eu, ev = est[i, 0], est[i, 1]; e2 = eu * eu + ev * ev; Rx, Ry = R + abs(eu), R + abs(ev)
            y0, y1 = max(a0, int(np.floor(Y - Ry))), min(a1, int(np.ceil(Y + Ry)) + 1)
            if y0 >= y1: continue
            x0, x1 = max(0, int(np.floor(X - Rx))), min(W, int(np.ceil(X + Rx)) + 1); k = 1 / (r[i] * r[i]); s = suave
            for y in range(y0, y1):
                qy = y + .5 - Y
                for x in range(x0, x1):
                    dx, dy = x + .5 - X, qy
                    if e2 > .01: t = (dx * eu + dy * ev) / e2; t = -1. if t < -1 else (1. if t > 1 else t); dx -= t * eu; dy -= t * ev
                    d2 = (dx * dx + dy * dy) * k; g = np.exp(-d2) if d2 < 8 else 0.0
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

def _estela(p, antes, despues, n, obturador):
    """Media estela en pixeles por punto. Un salto (la partícula volvió al inicio de su ciclo) no deja estela."""
    a, za = p.proyectar(antes); b, zb = p.proyectar(despues); e = (b - a) * obturador / 4; e[(np.linalg.norm(e, axis=1) > p.ancho * .05) | (za < .01) | (zb < .01)] = 0; return e

def puntos(lin, p, xyz, color, radio, fuerza, foco=None, cubre=0., suave=.02, antes=None, despues=None, obturador=.5):
    """Partículas de luz con oclusión por profundidad. color, radio (m) y fuerza: uno solo o uno por punto.
    foco=(distancia_m, diafragma_m) las desenfoca en discos conservando la energía. cubre 0..1 tapa el fondo en vez de
    solo sumar: úsalo (.6 a 1) sobre fondos claros, donde la luz sumada se lava. suave: metros de transición al tocar una superficie.
    antes, despues: posiciones en los cuadros i-1 e i+1; dejan la estela de un obturador de 180 grados (.5) con la misma energía."""
    xyz = np.asarray(xyz, np.float64).reshape(-1, 3)
    if not len(xyz): return lin
    n = len(xyz); xy, z = p.proyectar(xyz); zz = np.maximum(z, .01); r = np.broadcast_to(radio, n) * p.focal / zz; m = .62; f = np.broadcast_to(fuerza, n).astype(np.float64)
    c = _borroso(p, z, foco); R = np.sqrt(r * r + c * c); R2 = np.maximum(R, m); f = f * (r / R2) ** 2; disco = np.clip((c / np.maximum(R, 1e-6) - .5) * 3, 0, 1) * np.clip((R2 - 1.2) / 1.5, 0, 1)
    ok = (z > .01) & (xy[:, 0] > -4 * R2 - 99) & (xy[:, 0] < p.ancho + 4 * R2 + 99) & (xy[:, 1] > -4 * R2 - 99) & (xy[:, 1] < p.alto + 4 * R2 + 99) & (f > 1e-6)
    est = np.zeros((n, 2)) if antes is None or despues is None else _estela(p, antes, despues, n, obturador); f = f / (1 + 2 * np.linalg.norm(est, axis=1) / (1.77 * R2)); ok &= f > 1e-6
    _puntos(lin, p.z, _f(xy[ok]), _f(z[ok]), _f(np.broadcast_to(np.asarray(color, np.float32), (n, 3))[ok]), _f(R2[ok]), _f(f[ok]), _f(disco[ok]), cubre, suave, _f(est[ok]))
    return lin

# ---------------------------------------------------------------- Trazos
@nb.njit(parallel=True, **_J)
def _trazo(o, Z, xy, z, r, f, col, nuc, halo, hr, cubre, suave, esc):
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
                k = min(1.0, g * esc); q = 1 - cubre * k; k = k * k * k
                for c in range(3): o[y, x, c] = o[y, x, c] * q + g * (col[c] + (nuc[c] - col[c]) * k) + h * col[c]

def trazo(lin, p, xyz, color, radio, fuerza, foco=None, nucleo=None, halo=0., halo_r=6., cubre=0., suave=.02, antes=None, despues=None, obturador=.5, sub=5, _esc=1):
    """Línea luminosa por los puntos Mx3 (pásale de 60 a 300 puntos para curvas). radio (m) y fuerza: uno o uno por punto:
    una fuerza que viaja a lo largo hace correr un pulso. nucleo=CIAN aclara el centro; halo 0..1 suma un resplandor de halo_r radios.
    cubre 0..1 tapa el fondo (úsalo sobre blanco). Donde la línea se cruza consigo misma toma el máximo, no se quema.
    antes, despues: la misma línea en los cuadros i-1 e i+1, o tuplas (puntos, fuerza) si también corre un pulso; promedia
    `sub` posiciones dentro del obturador (.5 = 180 grados)."""
    if antes is not None and despues is not None:
        g = lambda q: (np.asarray(q[0], float), np.broadcast_to(q[1], len(q[0]))) if isinstance(q, tuple) else (np.asarray(q, float), np.broadcast_to(fuerza, len(q)))
        (a, fa), (b, fb), (x, fx) = g(antes), g(despues), g((np.asarray(xyz, float).reshape(-1, 3), fuerza))
        for t in (np.arange(sub) + .5) / sub * obturador - obturador / 2:
            u, v, w = max(-t, 0), 1 - abs(t), max(t, 0); trazo(lin, p, a * u + x * v + b * w, color, radio, (fa * u + fx * v + fb * w) / sub, foco, nucleo, halo, halo_r, 1 - (1 - min(cubre, .99)) ** (1 / sub), suave, _esc=sub)
        return lin
    xyz = np.asarray(xyz, np.float64).reshape(-1, 3); n = len(xyz)
    if n < 2: return lin
    xy, z = p.proyectar(xyz); r = np.broadcast_to(radio, n) * p.focal / np.maximum(z, .02); c = _borroso(p, z, foco); R = np.maximum(np.sqrt(r * r + c * c), .6); f = np.broadcast_to(fuerza, n) * (r / R)
    _trazo(lin, p.z, _f(np.clip(xy, -1e5, 1e5)), _f(z), _f(R), _f(f), _f(color), _f(color if nucleo is None else nucleo), halo, halo_r, cubre, suave, float(_esc))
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

def obturador(capa, i, sub=5, grados=180):
    """Desenfoque de movimiento para cualquier capa: promedia capa(i + t) dentro del obturador. `capa` recibe un cuadro con
    decimales y devuelve RGBA premultiplicado (o una tupla de imágenes). La placa no se vuelve a mezclar."""
    o = None
    for t in ((np.arange(sub) + .5) / sub - .5) * grados / 360:
        x = capa(i + t); x = x if isinstance(x, tuple) else (x,); o = [np.array(a, np.float32) for a in x] if o is None else [np.add(b, a, out=b) for b, a in zip(o, x)]
    o = [b / np.float32(sub) for b in o]; return o[0] if len(o) == 1 else tuple(o)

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

# ================================================================ Escena viva
# Orden dentro de cuadro(): mezcla -> pantallas, vaiven, iluminar (pegados a la placa) -> camara_viva -> papeles, trazos,
# puntos, polvo (con la vista `c` que devuelve camara_viva) -> destello -> encuadre(lin) sin dx, dy ni zoom.

# ---------------------------------------------------------------- Cámara con paralaje
@nb.njit(parallel=True, **_J)
def _franja(iz, zmax, F, K, src, pes, Z2, dist):
    """Para cada pixel cercano a un salto de profundidad busca el fondo que tiene al lado: es lo que asomará al mover la cámara.
    Guarda hasta 6 orígenes con su peso; con uno solo quedaban pixeles sueltos."""
    H, W = iz.shape; D = 16
    for y in nb.prange(H):
        yy = np.int64(y); rs = np.empty(D, np.int64); im = np.empty(D, np.int64)
        for x in range(W):
            a = iz[yy, x]; Z2[yy, x] = 0.; dif = (a - 1 / zmax[yy, x]) * F
            if dif < .7: continue
            tope = min(K, int(dif * 1.3) + 4); mejor = tope + 1; bi = 0.
            for k in range(D):
                ux, uy = np.cos(k * 2 * np.pi / D), np.sin(k * 2 * np.pi / D); rs[k] = 0
                for r in range(1, min(tope, 3 * mejor + 3) + 1):
                    i, j = int(np.floor(x + ux * r + .5)), int(np.floor(yy + uy * r + .5))
                    if i < 0 or j < 0 or i >= W or j >= H: break
                    if (a - iz[j, i]) * F > .7:
                        for e in (2, 1, 0):                                    # se aleja del borde, que trae color mezclado
                            ii, jj = int(np.floor(x + ux * (r + e) + .5)), int(np.floor(yy + uy * (r + e) + .5))
                            if ii >= 0 and jj >= 0 and ii < W and jj < H and (a - iz[jj, ii]) * F > .7: rs[k] = r; im[k] = jj * W + ii; break
                        if rs[k] > 0 and r < mejor: mejor = r; bi = iz[j, i]
                        break
            if mejor > tope: continue
            n = 0; t = 0.
            for vuelta in range(6):
                q = -1
                for k in range(D):
                    if rs[k] > 0 and (q < 0 or rs[k] < rs[q]): q = k
                if q < 0: break
                m = im[q]
                if abs(iz[m // W, m % W] - bi) * F < .6: w = 1. / (rs[q] * rs[q]); src[yy, x, n] = m; pes[yy, x, n] = w; t += w; n += 1
                rs[q] = 0
            if n == 0: continue
            for q in range(6): pes[yy, x, q] = pes[yy, x, q] / t if q < n else 0.
            Z2[yy, x] = 1 / max(bi, 1e-7); dist[yy, x] = min(mejor, 250)

@nb.njit(parallel=True, **_J)
def _rellena(A, B, i2, s2, w2):
    H, W, C = A.shape
    for n in nb.prange(len(i2)):
        y, x = i2[n] // W, i2[n] % W
        for c in range(C):
            t = 0.
            for k in range(6):
                if w2[n, k] > 0: t += w2[n, k] * A[s2[n, k] // W, s2[n, k] % W, c]
            B[y, x, c] = t

@nb.njit(parallel=True, **_J)
def _reproyecta(Z1, Z2, q, M, Zo, Id, Zb, F):
    """Lleva cada pixel de las dos capas a la vista nueva y guarda las dos superficies más cercanas (Zo y, detrás, Zb)."""
    H, W = Z1.shape; a, b, e, g, dx, dy, dz, k = q; B = max(1, min(32, H // 32))
    for t in nb.prange(B):
        y0, y1 = np.int64(t) * H // B, (np.int64(t) + 1) * H // B
        for y in range(y0, y1):
            for x in range(W): Zo[y, x] = 1e9; Zb[y, x] = 1e9; Id[y, x] = 0
        for y in range(max(0, y0 - M), min(H, y1 + M)):
            ny = 1 - (y + .5) / H * 2 + g
            for x in range(W):
                nx = (x + .5) / W * 2 - 1 + e
                for c in range(2):
                    z = Z1[y, x] if c == 0 else Z2[y, x]
                    if z <= 0: continue
                    zz = z - dz
                    if zz <= .001: continue
                    r = z / zz; w = k - 1 / zz; u = ((nx * r - e + a * dx * w) * .5 + .5) * W - .5; v = (.5 - (ny * r - g + b * dy * w) * .5) * H - .5
                    i, j = int(np.floor(u)), int(np.floor(v)); fu, fv = u - i, v - j
                    for jj in range(j if fv < .9 else j + 1, j + (2 if fv > .1 else 1)):
                        if jj < y0 or jj >= y1: continue
                        for ii in range(i if fu < .9 else i + 1, i + (2 if fu > .1 else 1)):
                            if ii < 0 or ii >= W: continue
                            zo = Zo[jj, ii]
                            if zz < zo:
                                if (1 / zz - 1 / zo) * F > .7: Zb[jj, ii] = zo
                                Zo[jj, ii] = zz; Id[jj, ii] = c
                            elif zz < Zb[jj, ii] and (1 / zo - 1 / zz) * F > .7: Zb[jj, ii] = zz

@nb.njit(parallel=True, **_J)
def _huecos(Zo, Id, S):
    """Lo que quedó sin cubrir toma la profundidad del vecino más lejano, o sea, del fondo."""
    H, W = Zo.shape
    for y in nb.prange(H):
        yy = np.int64(y)
        for x in range(W):
            S[yy, x] = Zo[yy, x]
            if Zo[yy, x] < 1e8: continue
            m = 0.
            for k in range(4):
                for r in range(1, 60):
                    i, j = x + (r if k == 0 else -r if k == 1 else 0), yy + (r if k == 2 else -r if k == 3 else 0)
                    if i < 0 or j < 0 or i >= W or j >= H: break
                    if Zo[j, i] < 1e8: m = max(m, Zo[j, i]); break
            S[yy, x] = m if m > 0 else 1e6; Id[yy, x] = 2

@nb.njit(parallel=True, **_J)
def _grietas(S, Id, F, o):
    """Cierra huecos de un pixel dentro de una superficie: si los dos vecinos opuestos están delante y a la misma distancia, era una grieta."""
    H, W = S.shape
    for y in nb.prange(H):
        yy = np.int64(y)
        for x in range(W):
            z = S[yy, x]; o[yy, x] = z
            if x == 0 or yy == 0 or x == W - 1 or yy == H - 1: continue
            i = 1 / z
            for a, b in ((1 / S[yy, x - 1], 1 / S[yy, x + 1]), (1 / S[yy - 1, x], 1 / S[yy + 1, x])):
                if (a - i) * F > .7 and (b - i) * F > .7 and abs(a - b) * F < .7: o[yy, x] = 2 / (a + b); Id[yy, x] = 0; break

@nb.njit(parallel=True, **_J)
def _origen(Zo, q, U, V):
    H, W = Zo.shape; a, b, e, g, dx, dy, dz, k = q
    for y in nb.prange(H):
        yy = np.int64(y); ny = 1 - (yy + .5) / H * 2 + g
        for x in range(W):
            zz = Zo[yy, x]; r = zz / (zz + dz); w = k - 1 / zz
            U[yy, x] = ((((x + .5) / W * 2 - 1 + e - a * dx * w) * r - e) * .5 + .5) * W - .5; V[yy, x] = (.5 - ((ny - b * dy * w) * r - g) * .5) * H - .5

@nb.njit(parallel=True, **_J)
def _muestra(A, B, iz, Z2, liso, F, Zo, dz, Id, U, V, o):
    """Toma el color: cúbico donde la superficie es continua; junto a un borde, sin mezclar lo que está delante."""
    H, W, C = A.shape
    for y in nb.prange(H):
        yy = np.int64(y)
        for x in range(W):
            u, v = min(max(U[yy, x], 0.), W - 1.001), min(max(V[yy, x], 0.), H - 1.001); i, j = int(u), int(v); fu, fv = u - i, v - j
            if Id[yy, x] == 1:                                                 # fondo oculto: cada muestra sale de la capa que esté a esta profundidad
                yo = 1 / (Zo[yy, x] + dz); w = np.float32(0.); s0, s1, s2, s3 = 0., 0., 0., 0.; n0 = 0; d0 = 1e9
                for n in range(4):
                    ii, jj = i + (n & 1), j + (n >> 1); t = (fu if n & 1 else 1 - fu) * (fv if n >> 1 else 1 - fv) + 1e-5; e1 = abs(iz[jj, ii] - yo) * F; e2 = abs(1 / Z2[jj, ii] - yo) * F if Z2[jj, ii] > 0 else 1e9
                    if min(e1, e2) < d0: d0 = min(e1, e2); n0 = n
                    if min(e1, e2) > .7: continue
                    Q = A if e1 <= e2 else B; w += t; s0 += t * Q[jj, ii, 0]
                    if C > 1: s1 += t * Q[jj, ii, 1]; s2 += t * Q[jj, ii, 2]
                    if C > 3: s3 += t * Q[jj, ii, 3]
                if w <= 0: ii, jj = i + (n0 & 1), j + (n0 >> 1); w = 1.; s0 = B[jj, ii, 0]; s1, s2, s3 = (B[jj, ii, 1] if C > 1 else 0.), (B[jj, ii, 2] if C > 1 else 0.), (B[jj, ii, 3] if C > 3 else 0.)
                o[yy, x, 0] = s0 / w
                if C > 1: o[yy, x, 1] = s1 / w; o[yy, x, 2] = s2 / w
                if C > 3: o[yy, x, 3] = s3 / w
            elif liso[j, i] and i > 0 and j > 0 and i < W - 2 and j < H - 2:
                p0, p1, p2, p3 = _pesos(fu); q0, q1, q2, q3 = _pesos(fv)
                for c in range(C):
                    h0 = A[j - 1, i - 1, c] * p0 + A[j - 1, i, c] * p1 + A[j - 1, i + 1, c] * p2 + A[j - 1, i + 2, c] * p3; h1 = A[j, i - 1, c] * p0 + A[j, i, c] * p1 + A[j, i + 1, c] * p2 + A[j, i + 2, c] * p3
                    h2 = A[j + 1, i - 1, c] * p0 + A[j + 1, i, c] * p1 + A[j + 1, i + 1, c] * p2 + A[j + 1, i + 2, c] * p3; h3 = A[j + 2, i - 1, c] * p0 + A[j + 2, i, c] * p1 + A[j + 2, i + 1, c] * p2 + A[j + 2, i + 2, c] * p3
                    s = h0 * q0 + h1 * q1 + h2 * q2 + h3 * q3; m = min(A[j, i, c], A[j, i + 1, c], A[j + 1, i, c], A[j + 1, i + 1, c]) * .75; k = max(A[j, i, c], A[j, i + 1, c], A[j + 1, i, c], A[j + 1, i + 1, c]) * 1.25; o[yy, x, c] = m if s < m else (k if s > k else s)
            else:
                yo = 1 / (Zo[yy, x] + dz); w = np.float32(0.); s0, s1, s2, s3 = 0., 0., 0., 0.
                for n in range(4):
                    ii, jj = i + (n & 1), j + (n >> 1); t = (fu if n & 1 else 1 - fu) * (fv if n >> 1 else 1 - fv) + 1e-5
                    if (iz[jj, ii] - yo) * F > .7: continue
                    w += t; s0 += t * A[jj, ii, 0]
                    if C > 1: s1 += t * A[jj, ii, 1]; s2 += t * A[jj, ii, 2]
                    if C > 3: s3 += t * A[jj, ii, 3]
                if w <= 0: w = 1.; s0 = B[j, i, 0]; s1, s2, s3 = (B[j, i, 1] if C > 1 else 0.), (B[j, i, 2] if C > 1 else 0.), (B[j, i, 3] if C > 3 else 0.)
                o[yy, x, 0] = s0 / w
                if C > 1: o[yy, x, 1] = s1 / w; o[yy, x, 2] = s2 / w
                if C > 3: o[yy, x, 3] = s3 / w

@nb.njit(parallel=True, **_J)
def _mate(L, iz, dist, src, pes, F, peso, a):
    """Cobertura del frente en los pixeles de borde (a 1 o 2 del salto). El color de la placa ahí es frente * a + fondo * (1 - a):
    se conocen el frente puro (hacia adentro) y el fondo puro (hacia afuera), y se despeja a con todos los grupos de luz a la vez."""
    K, H, W, _ = L.shape
    for y in nb.prange(H):
        yy = np.int64(y)
        for x in range(W):
            d = dist[yy, x]; a[yy, x] = 1.
            if d == 0 or d > 2: continue
            num, den, esc = 0., 0., 0.; hay = False; geo = .15 if d == 1 else .8
            for minimo in (3, 2):
                t = 0.; qs = np.zeros(3, np.int64)
                for k in range(K):
                    f0, f1, f2, t = 0., 0., 0., 0.
                    for j in range(-3, 4):
                        for i in range(-3, 4):
                            jj, ii = yy + j, x + i
                            if ii < 0 or jj < 0 or ii >= W or jj >= H or abs(iz[jj, ii] - iz[yy, x]) * F > .7: continue
                            e = dist[jj, ii]
                            if e != 0 and e < minimo or e != 0 and e <= d: continue
                            w = 1. / (i * i + j * j); f0 += w * L[k, jj, ii, 0]; f1 += w * L[k, jj, ii, 1]; f2 += w * L[k, jj, ii, 2]; t += w
                    if t == 0: break
                    f0 /= t; f1 /= t; f2 /= t; b0, b1, b2 = 0., 0., 0.
                    for n in range(6):
                        w = pes[yy, x, n]
                        if w > 0: m = src[yy, x, n]; j, i = m // W, m % W; b0 += w * L[k, j, i, 0]; b1 += w * L[k, j, i, 1]; b2 += w * L[k, j, i, 2]
                    c0, c1, c2 = L[k, yy, x, 0], L[k, yy, x, 1], L[k, yy, x, 2]; g = peso[k]
                    num += g * ((c0 - b0) * (f0 - b0) + (c1 - b1) * (f1 - b1) + (c2 - b2) * (f2 - b2)); den += g * ((f0 - b0) ** 2 + (f1 - b1) ** 2 + (f2 - b2) ** 2); esc += g * (f0 * f0 + f1 * f1 + f2 * f2 + b0 * b0 + b1 * b1 + b2 * b2)
                if t > 0: hay = True; break
            if not hay: a[yy, x] = 1. if d == 2 else .35; continue                           # hojas y cables de 1 o 2 pixeles
            v = num / den if den > 0 else geo; v = min(max(v, 0.), 1.); q = den / (den + .004 * esc + 1e-12); v = v * q + geo * (1 - q)
            a[yy, x] = 0. if v < .04 else (1. if v > .97 else v)

@nb.njit(parallel=True, **_J)
def _frente(A, B, a, iz, dist, F, i2, o):
    """Quita del borde la parte de fondo que traía pegada: queda el frente premultiplicado por su cobertura. El color despejado se
    acota al del frente puro de alrededor; sin esa cota, un error pequeño en la cobertura da pixeles negros o de color."""
    H, W, C = A.shape
    for n in nb.prange(len(i2)):
        y, x = i2[n] // W, i2[n] % W; t = a[y, x]
        if t >= 1: continue
        if t <= 0:
            for c in range(C): o[y, x, c] = 0.
            continue
        for c in range(C):
            lo, hi = 1e9, -1.
            for j in range(max(0, y - 3), min(H, y + 4)):
                for i in range(max(0, x - 3), min(W, x + 4)):
                    if (dist[j, i] == 0 or dist[j, i] >= 3) and abs(iz[j, i] - iz[y, x]) * F <= .7: v = A[j, i, c]; lo = min(lo, v); hi = max(hi, v)
            v = (A[y, x, c] - (1 - t) * B[y, x, c]) / t
            if hi < 0: v = A[y, x, c]
            else: v = min(max(v, lo * .85), hi * 1.15)
            o[y, x, c] = t * v

@nb.njit(**_J)
def _toma(A, B, iz, Z2, F, yo, u, v, C, out):
    """Color de una superficie a la profundidad 1/yo: cada una de las 4 muestras sale de la capa (visible u oculta) que está ahí."""
    H, W = iz.shape; u, v = min(max(u, 0.), W - 1.001), min(max(v, 0.), H - 1.001); i, j = int(u), int(v); fu, fv = u - i, v - j; w = 0.; n0 = 0; d0 = 1e9; capa0 = 1
    for c in range(C): out[c] = 0.
    for n in range(4):
        ii, jj = i + (n & 1), j + (n >> 1); t = (fu if n & 1 else 1 - fu) * (fv if n >> 1 else 1 - fv) + 1e-5; e1 = abs(iz[jj, ii] - yo) * F; e2 = abs(1 / Z2[jj, ii] - yo) * F if Z2[jj, ii] > 0 else 1e9; e = min(e1, e2)
        if e < d0: d0 = e; n0 = n; capa0 = 0 if e1 <= e2 else 1
        if e > .7: continue
        w += t
        for c in range(C): out[c] += t * (A[jj, ii, c] if e1 <= e2 else B[jj, ii, c])
    if w > 0:
        for c in range(C): out[c] /= w
    else:
        ii, jj = i + (n0 & 1), j + (n0 >> 1)
        for c in range(C): out[c] = A[jj, ii, c] if capa0 == 0 else B[jj, ii, c]

@nb.njit(parallel=True, **_J)
def _compon(A, B, P, a, iz, Z2, liso, F, S, Zb, q, Id, U, V, o, cob):
    """Imagen en la vista nueva. En los bordes: frente premultiplicado + (1 - cobertura) * fondo de la vista nueva."""
    H, W, C = A.shape; ka, kb, e, g, dx, dy, dz, k = q
    for y in nb.prange(H):
        yy = np.int64(y); ny = 1 - (yy + .5) / H * 2 + g; f = np.empty(3, np.float32)
        for x in range(W):
            cob[yy, x] = 1.; u, v = min(max(U[yy, x], 0.), W - 1.001), min(max(V[yy, x], 0.), H - 1.001); i, j = int(u), int(v); fu, fv = u - i, v - j; yo = 1 / (S[yy, x] + dz)
            if Id[yy, x] == 0 and liso[j, i] and i > 0 and j > 0 and i < W - 2 and j < H - 2:
                p0, p1, p2, p3 = _pesos(fu); q0, q1, q2, q3 = _pesos(fv)
                for c in range(3):
                    h0 = A[j - 1, i - 1, c] * p0 + A[j - 1, i, c] * p1 + A[j - 1, i + 1, c] * p2 + A[j - 1, i + 2, c] * p3; h1 = A[j, i - 1, c] * p0 + A[j, i, c] * p1 + A[j, i + 1, c] * p2 + A[j, i + 2, c] * p3
                    h2 = A[j + 1, i - 1, c] * p0 + A[j + 1, i, c] * p1 + A[j + 1, i + 1, c] * p2 + A[j + 1, i + 2, c] * p3; h3 = A[j + 2, i - 1, c] * p0 + A[j + 2, i, c] * p1 + A[j + 2, i + 1, c] * p2 + A[j + 2, i + 2, c] * p3
                    s = h0 * q0 + h1 * q1 + h2 * q2 + h3 * q3; m = min(A[j, i, c], A[j, i + 1, c], A[j + 1, i, c], A[j + 1, i + 1, c]) * .75; h = max(A[j, i, c], A[j, i + 1, c], A[j + 1, i, c], A[j + 1, i + 1, c]) * 1.25; o[yy, x, c] = m if s < m else (h if s > h else s)
                continue
            if Id[yy, x] != 0:
                _toma(A, B, iz, Z2, F, yo, u, v, 3, f)
                for c in range(3): o[yy, x, c] = f[c]
                continue
            w, t0, t1, t2, al = 0., 0., 0., 0., 0.
            for n in range(4):
                ii, jj = i + (n & 1), j + (n >> 1); t = (fu if n & 1 else 1 - fu) * (fv if n >> 1 else 1 - fv) + 1e-5; r = (iz[jj, ii] - yo) * F
                if abs(r) <= .7: w += t; al += t * a[jj, ii]; t0 += t * P[jj, ii, 0]; t1 += t * P[jj, ii, 1]; t2 += t * P[jj, ii, 2]
                elif r > .7:                                                    # algo lo tapa en la placa: usa el fondo prolongado
                    if Z2[jj, ii] > 0 and abs(1 / Z2[jj, ii] - yo) * F <= .7: w += t; al += t; t0 += t * B[jj, ii, 0]; t1 += t * B[jj, ii, 1]; t2 += t * B[jj, ii, 2]
                else: w += t                                                    # más allá del borde: cobertura cero
            if w <= 0:
                _toma(A, B, iz, Z2, F, yo, u, v, 3, f)
                for c in range(3): o[yy, x, c] = f[c]
                continue
            t0 /= w; t1 /= w; t2 /= w; al /= w; zb = Zb[yy, x]
            if al < .995 and zb < 1e8 and (1 / S[yy, x] - 1 / zb) * F > .35:
                r = zb / (zb + dz); h = k - 1 / zb; ub = ((((x + .5) / W * 2 - 1 + e - ka * dx * h) * r - e) * .5 + .5) * W - .5; vb = (.5 - ((ny - kb * dy * h) * r - g) * .5) * H - .5
                _toma(A, B, iz, Z2, F, 1 / (zb + dz), ub, vb, 3, f); cob[yy, x] = al; o[yy, x, 0] = t0 + (1 - al) * f[0]; o[yy, x, 1] = t1 + (1 - al) * f[1]; o[yy, x, 2] = t2 + (1 - al) * f[2]
            else:
                _toma(A, B, iz, Z2, F, yo, u, v, 3, f)
                for c in range(3): o[yy, x, c] = f[c]

def _capas_z(p):
    """Se calcula una vez por placa: profundidad con los bordes engrosados 1 px, franja de fondo oculto y zonas lisas."""
    if not hasattr(p, '_pz'):
        z = np.minimum(p.z, 1e5); z1 = _f(cv2.erode(z, np.ones((3, 3), np.uint8))); iz = _f(1 / z1); a, b = np.percentile(iz[::4, ::4], (95, 5)); F = np.float32(p.ancho * .02 / max(a - b, 1e-6)); K = round(p.ancho * .024)
        src = np.zeros(z.shape + (6,), np.int64); pes = np.zeros(z.shape + (6,), np.float32); z2 = np.zeros_like(z1); dist = np.zeros(z.shape, np.uint8); _franja(iz, _f(cv2.dilate(z1, np.ones((2 * K + 1, 2 * K + 1), np.uint8))), F, K, src, pes, z2, dist)
        k = np.ones((5, 5), np.uint8); liso = ((cv2.dilate(iz, k) - cv2.erode(iz, k)) * F < .7).astype(np.uint8); i = np.flatnonzero(z2 > 0); mate = np.ones_like(z1); med = p._L[:, ::8, ::8].mean((1, 2, 3)); _mate(p._L, iz, dist, src, pes, F, _f(1 / (med + .02 * med.max() + 1e-9) ** 2), mate); p._pz = z1, iz, F, z2, i, (src.reshape(-1, 6)[i], pes.reshape(-1, 6)[i]), liso, mate, dist
    return p._pz

@nb.njit(parallel=True, **_J)
def _suave_uv(iz, q, U, V):
    """Origen de cada pixel de la vista nueva cuando la profundidad es una superficie continua: punto fijo, sin huecos posibles."""
    H, W = iz.shape; a, b, e, g, dx, dy, dz, k = q
    for y in nb.prange(H):
        yy = np.int64(y); u, v = 0., 0.
        for x in range(W):
            tx, ty = (x + .5) / W * 2 - 1 + e, 1 - (yy + .5) / H * 2 + g; u, v = float(x), float(yy)
            for _ in range(7):
                uu, vv = min(max(u, 0.), W - 1.001), min(max(v, 0.), H - 1.001); i, j = int(uu), int(vv); fu, fv = uu - i, vv - j
                w = (iz[j, i] * (1 - fu) + iz[j, i + 1] * fu) * (1 - fv) + (iz[j + 1, i] * (1 - fu) + iz[j + 1, i + 1] * fu) * fv; z = 1 / w; zz = max(z - dz, z * .2); r = zz / z; h = k - 1 / zz
                u = (((tx - a * dx * h) * r - e) * .5 + .5) * W - .5; v = (.5 - ((ty - b * dy * h) * r - g) * .5) * H - .5
            U[yy, x] = u; V[yy, x] = v

@nb.njit(parallel=True, **_J)
def _cubico(A, U, V, o):
    H, W, C = A.shape
    for y in nb.prange(H):
        yy = np.int64(y)
        for x in range(W):
            u, v = min(max(U[yy, x], 1.), W - 2.001), min(max(V[yy, x], 1.), H - 2.001); i, j = min(int(u), W - 3), min(int(v), H - 3); p0, p1, p2, p3 = _pesos(u - i); q0, q1, q2, q3 = _pesos(v - j)
            for c in range(C):
                s = (A[j - 1, i - 1, c] * p0 + A[j - 1, i, c] * p1 + A[j - 1, i + 1, c] * p2 + A[j - 1, i + 2, c] * p3) * q0 + (A[j, i - 1, c] * p0 + A[j, i, c] * p1 + A[j, i + 1, c] * p2 + A[j, i + 2, c] * p3) * q1
                s += (A[j + 1, i - 1, c] * p0 + A[j + 1, i, c] * p1 + A[j + 1, i + 1, c] * p2 + A[j + 1, i + 2, c] * p3) * q2 + (A[j + 2, i - 1, c] * p0 + A[j + 2, i, c] * p1 + A[j + 2, i + 1, c] * p2 + A[j + 2, i + 2, c] * p3) * q3
                m = min(A[j, i, c], A[j, i + 1, c], A[j + 1, i, c], A[j + 1, i + 1, c]) * .75; h = max(A[j, i, c], A[j, i + 1, c], A[j + 1, i, c], A[j + 1, i + 1, c]) * 1.25; o[yy, x, c] = m if s < m else (h if s > h else s)

@nb.njit(**_J)
def _cono(D, s):
    """Envolvente superior con pendiente máxima s: cada objeto influye alrededor solo hasta (salto / s) pixeles. Barridos de ida y vuelta."""
    H, W = D.shape; d = s * 1.41421
    for _ in range(2):
        for y in range(H):
            for x in range(W):
                m = D[y, x]
                if x > 0: m = max(m, D[y, x - 1] - s)
                if y > 0:
                    m = max(m, D[y - 1, x] - s)
                    if x > 0: m = max(m, D[y - 1, x - 1] - d)
                    if x < W - 1: m = max(m, D[y - 1, x + 1] - d)
                D[y, x] = m
        for y in range(H - 1, -1, -1):
            for x in range(W - 1, -1, -1):
                m = D[y, x]
                if x < W - 1: m = max(m, D[y, x + 1] - s)
                if y < H - 1:
                    m = max(m, D[y + 1, x] - s)
                    if x > 0: m = max(m, D[y + 1, x - 1] - d)
                    if x < W - 1: m = max(m, D[y + 1, x + 1] - d)
                D[y, x] = m

PEND, SG = .12, 14.          # pendiente máxima del estirado y ancho de la transición (px a 2000). Más corto dobla menos lejos, pero quiebra las líneas rectas junto al objeto
def _viva_suave(lin, p, c, q, escala, borde):
    """El frente, con un margen de `borde` pixeles, se mueve rígido; el fondo se estira junto a él. El estirado alcanza unas ocho veces el
    salto de ESE borde, repartido para que las líneas rectas del fondo se curven poco: unos 4 px en la 02 con recorrido de 1 %. escala: pixeles por (1/metro)."""
    k = round(float(escala), 3), borde; guarda = p.__dict__.setdefault('_ps', {})
    if k not in guarda:
        e = p.ancho / 2000; sg = SG * e; n = max(1, round(borde * e + 1.6 * sg)); iz = _f(1 / np.minimum(p.z, 1e5)); b = _f(cv2.dilate(iz, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1)))); _cono(b, PEND / escala)
        guarda[k] = _f(cv2.GaussianBlur(b, (0, 0), sg))
    U, V = np.empty_like(p.z), np.empty_like(p.z); _suave_uv(guarda[k], q, U, V)
    def mover(A, cerca=False):
        A = _f(A); d = A.ndim
        if cerca: return A[np.clip(np.rint(V), 0, p.alto - 1).astype(np.int32), np.clip(np.rint(U), 0, p.ancho - 1).astype(np.int32)]
        A = A[..., None] if d == 2 else A; o = np.empty_like(A); _cubico(A, U, V, o); return o[..., 0] if d == 2 else o
    c.mover = mover; c.z = _f(np.maximum(mover(p.z, True) - q[6], 1e-3)); c.base = getattr(p, 'base', p)
    c._zj = lambda jx, jy: _f(np.maximum(p.z[np.clip(np.rint(V + jy), 0, p.alto - 1).astype(np.int32), np.clip(np.rint(U + jx), 0, p.ancho - 1).astype(np.int32)] - q[6], 1e-3)); return mover(lin), c

def camara_viva(lin, p, dx=0., dy=0., dz=0., foco_z=None, modo='suave', maximo=None, borde=6):
    """Mueve la cámara de verdad, con paralaje por profundidad. Devuelve (lin, c): la imagen y la vista desplazada.
    dx derecha, dy arriba, dz hacia adelante, en metros. Lo que está a foco_z metros queda quieto; lo cercano y lo lejano se
    mueven en sentidos opuestos (por defecto, la mediana de la escena). Usa p.recorrido(porcentaje) para saber cuántos metros son 1 a 2 %.
    Dibuja después con `c` en lugar de `p`: puntos(lin, c, ...), trazo(lin, c, ...), poner(lin, capa, z, c). c.vista, c.proy y c.z son
    los de la cámara movida; c.mover(mapa) lleva a la vista nueva cualquier imagen o profundidad hecha sobre la placa.
    modo='suave' (por defecto): sin cortes ni huecos; el fondo se estira un poco junto a los objetos. Obligado si la placa tiene desenfoque de lente.
      borde: ancho en pixeles del desenfoque del borde, que se mueve con el objeto (6; sube a 12 o 20 si hay primeros planos muy borrosos).
      maximo: el mayor dx en metros que usará la animación; por defecto, el equivalente a 1,5 % del ancho.
    modo='corte': recorta cada objeto y rellena lo que asoma. Más fiel, pero solo para placas nítidas de borde a borde, como la 01."""
    import copy
    foco_z = foco_z or p.centro; P = p.proy; k = 1 / (foco_z - dz)
    q = np.array([P[0, 0], P[1, 1], P[0, 2], P[1, 2], dx, dy, dz, k], np.float32); c = copy.copy(p); c.__dict__.pop('_pz', None); c.__dict__.pop('_ch', None); c.__dict__.pop('_ps', None); c.__dict__.pop('_mx', None); c._m = None
    c.vista = p.vista.copy(); c.vista[:3, 3] -= (dx, dy, -dz); c.proy = P.copy(); c.proy[0, 2] -= P[0, 0] * dx * k; c.proy[1, 2] -= P[1, 1] * dy * k; c.ojo = np.linalg.inv(c.vista)[:3, 3]; c.albedo = c.normal = None
    if modo == 'suave':
        if maximo is None: maximo = p.__dict__.get('_mx') or p.__dict__.setdefault('_mx', p.recorrido(1.5))
        return _viva_suave(lin, p, c, q, p.focal * max(maximo, abs(dx)), borde)
    z1, iz, F, z2, i2, s2, liso, mate, dist = _capas_z(p); n = float(min(z1.min(), z2.ravel()[i2].min() if len(i2) else 1e9)); M = int(np.ceil(abs(P[1, 1] * dy) * max(abs(k - 1 / (n - dz)), k) * p.alto / 2 + abs(dz) / max(n - dz, 1e-3) * p.alto / 2)) + 3
    Zo, S, Zb, cob, Id = np.empty_like(z1), np.empty_like(z1), np.empty_like(z1), np.empty_like(z1), np.empty(z1.shape, np.uint8); _reproyecta(z1, z2, q, M, Zo, Id, Zb, F); _huecos(Zo, Id, S); _grietas(S, Id, F, Zo); S = Zo; U, V = np.empty_like(z1), np.empty_like(z1); _origen(S, q, U, V)
    def mover(A, cerca=False):
        A = _f(A); d = A.ndim
        if cerca: return A[np.clip(np.rint(V), 0, p.alto - 1).astype(np.int32), np.clip(np.rint(U), 0, p.ancho - 1).astype(np.int32)]
        A = A[..., None] if d == 2 else A; B = A.copy(); C = A.shape[2]; _rellena(A, B, i2, *s2); o = np.empty_like(A); _muestra(A, B, iz, z2, liso, F, S, dz, Id, U, V, o); return o[..., 0] if d == 2 else o
    A = _f(lin); B = A.copy(); _rellena(A, B, i2, *s2); Fr = A.copy(); _frente(A, B, mate, iz, dist, F, i2, Fr); o = np.empty_like(A); _compon(A, B, Fr, mate, iz, z2, liso, F, S, Zb, q, Id, U, V, o, cob)
    c.cobertura = cob; c.z_frente = S; c.z_fondo = np.where(Zb < 1e8, Zb, S); c.z = np.where(cob >= .5, S, c.z_fondo).astype(np.float32); c.mover = mover; c.hueco = Id; c.base = getattr(p, 'base', p); return o, c

def _centro(p):
    if not hasattr(p, '_cz'): h, w = p.z.shape; p._cz = float(np.median(np.minimum(p.z[h // 4:3 * h // 4, w // 5:4 * w // 5], 1e4)))
    return p._cz
Placa.centro = property(_centro)

def _z_pasada(c, k, n):
    """Profundidad para la pasada k de n de una capa acumulada: en los bordes, una fracción de las pasadas ve el frente y el resto el fondo,
    y el promedio sale con el borde suavizado en vez de dentado."""
    if hasattr(c, '_zj'): return c._zj((k * .618034) % 1 - .5, (k * .381966 + .25) % 1 - .5)
    if not hasattr(c, 'cobertura'): return c.z
    return np.where(c.cobertura > ((k * .618034) % 1 * (n - 1) + .5) / n, c.z_frente, c.z_fondo).astype(np.float32)
Placa.z_pasada = _z_pasada

def _recorrido(p, porcentaje=1.5, foco_z=None):
    """Metros de deriva lateral que mueven los extremos de profundidad de la escena ese porcentaje del ancho, uno contra otro."""
    a, b = np.percentile(1 / np.minimum(p.z[::4, ::4], 1e5), (95, 5)); return porcentaje / 100 * p.ancho / (p.focal * max(a - b, 1e-6))
Placa.recorrido = _recorrido

# ---------------------------------------------------------------- Plantas
@nb.njit(parallel=True, **_J)
def _ondula(a, o, yx, w, fc, zp, Z, A, t, hayz):
    H, W, _ = a.shape; T = 2 * np.pi
    for n in nb.prange(len(yx)):
        y, x = yx[n, 0], yx[n, 1]; q = x * .045 + y * .06 + fc[n] * 5; m = A * w[n]
        u = x - m * (.6 * np.sin(T * (t + fc[n])) + .3 * np.sin(T * (2 * t + fc[n] * 1.7) + x * .012) + .28 * np.sin(T * 3 * t + q)); v = y - m * .35 * np.sin(T * 2 * t + q * 1.3)
        u, v = min(max(u, 1.), W - 2.001), min(max(v, 1.), H - 2.001); i, j = int(u), int(v); fu, fv = u - i, v - j
        if hayz and min(Z[j, i], Z[j, i + 1], Z[j + 1, i], Z[j + 1, i + 1]) < zp[n]: continue                # no arrastra lo que tapa a la planta
        i, j = min(i, W - 3), min(j, H - 3); p0, p1, p2, p3 = _pesos(fu); q0, q1, q2, q3 = _pesos(fv)
        for c in range(3):
            s = (a[j - 1, i - 1, c] * p0 + a[j - 1, i, c] * p1 + a[j - 1, i + 1, c] * p2 + a[j - 1, i + 2, c] * p3) * q0 + (a[j, i - 1, c] * p0 + a[j, i, c] * p1 + a[j, i + 1, c] * p2 + a[j, i + 2, c] * p3) * q1
            s += (a[j + 1, i - 1, c] * p0 + a[j + 1, i, c] * p1 + a[j + 1, i + 1, c] * p2 + a[j + 1, i + 2, c] * p3) * q2 + (a[j + 2, i - 1, c] * p0 + a[j + 2, i, c] * p1 + a[j + 2, i + 1, c] * p2 + a[j + 2, i + 2, c] * p3) * q3
            o[y, x, c] = s if s > 0 else 0.

_vv = {}
def vaiven(lin, mascara, amplitud, fase, p=None, base=.35):
    """Mece las hojas: `amplitud` en pixeles de la placa de 2000 (1 a 2,5 basta) en la punta de la planta y nada en la maceta
    (`base`: parte baja que no se mueve). fase 0..1, bucle exacto. Pasa p para no arrastrar lo que tapa a la planta. Va antes de camara_viva."""
    k = id(mascara), base
    if k not in _vv:
        m = (mascara > .3).astype(np.uint8); n, L, st, _ = cv2.connectedComponentsWithStats(m); w = np.zeros(m.shape, np.float32); fc = np.zeros_like(w); esc = lin.shape[1] / 2000
        for c in range(1, n):
            x, y, an, al, ar = st[c]
            if ar < 80 * esc * esc: continue
            q = L[y:y + al, x:x + an] == c; h = np.clip(((al - np.arange(al)) / al - base) / (1 - base), 0, 1)[:, None] ** 1.3 * np.clip(al / (200 * esc), .35, 1.4); w[y:y + al, x:x + an][q] = np.broadcast_to(h, q.shape)[q]; fc[y:y + al, x:x + an][q] = c * .381966 % 1
        e = np.ones((5, 5), np.uint8); w2 = cv2.GaussianBlur(cv2.dilate(w, e), (0, 0), 1.6 * max(esc, .5)); w2 = np.maximum(w2, w * .0); fc = np.where(w > 0, fc, cv2.dilate(fc, np.ones((9, 9), np.uint8))); zp = np.zeros_like(w)
        if p is not None: zp = np.where(m > 0, p.z, 1e9).astype(np.float32); zp = cv2.erode(zp, np.ones((9, 9), np.uint8)); zp = zp - .02 * zp - .05; w2[(p.z < zp)] = 0
        yx = np.argwhere(w2 > .01).astype(np.int32); i = tuple(yx.T); _vv[k] = mascara, yx, _f(w2[i]), _f(fc[i]), _f(zp[i])
    _, yx, w, fc, zp = _vv[k]
    if len(yx): _ondula(lin.copy(), lin, yx, w, fc, zp, p.z if p is not None else np.zeros((1, 1), np.float32), amplitud * lin.shape[1] / 2000, fase, p is not None)
    return lin

# ---------------------------------------------------------------- Monitores
@nb.njit(**_J)
def _azar(a, b): x = np.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - np.floor(x)

@nb.njit(**_J)
def _suave(a, b, x): t = min(max((x - a) / (b - a), 0.), 1.); return t * t * (3 - 2 * t)

@nb.njit(**_J)
def _paso(t, n): x = t * n; i = np.floor(x); return i + _suave(.55, 1., x - i)        # avanza a saltos suaves, como quien lee y pasa de página

@nb.njit(**_J)
def _contenido(u, v, k, t):
    """Interfaz abstracta sin letras. Devuelve (brillo relativo, acento 0..1). u derecha, v arriba, t fase del bucle."""
    T = 2 * np.pi; tipo = int(_azar(k, 1.) * 4); a, b = _azar(k, 2.), _azar(k, 3.); t = (t + a) % 1
    if v > .93: return (.55 if u > .12 else .8), 0.
    if tipo == 0:                                                                      # documento que se desplaza
        if u < .2: i = np.floor(v * 9); s = np.floor(_paso(t, 3)) % 3 + 4; return (.62 if .12 < (v * 9) % 1 < .7 and .03 < u < .05 + .12 * _azar(i, k) else .92), (.75 if i == s and .02 < u < .185 and .05 < (v * 9) % 1 < .8 else 0.)
        y = (1 - v) * 12 + _paso(t, 4) * 3; f = np.floor(y) % 12; g = y - np.floor(y); tinta = .3 < g < .62 and .26 < u < .3 + .62 * _azar(f, k + .5) and f % 6 != 5
        return (.42 if tinta else 1.22), (.8 if f == 3 and tinta else 0.)
    if tipo == 1:                                                                      # barras y curva
        if u < .06 or v < .08: return .95, 0.
        c = np.floor(u * 9); n = 1 + int(_azar(c, k) * 2); h = .22 + .2 * _azar(c, b) + .10 * np.sin(T * (n * t + _azar(c, a))); y = .66 + .09 * np.sin(u * 7 + T * t) + .05 * np.sin(u * 15 - T * 2 * t)
        if abs(v - y) < .016: return 1.3, 1.
        return (.55 if v < h and .16 < (u * 9) % 1 < .84 else 1.12), (.7 if v < h and .16 < (u * 9) % 1 < .84 and c == np.floor(_paso(t, 9)) % 9 else 0.)
    if tipo == 2:                                                                      # tarjetas; una se activa por turno
        c, f = np.floor(u * 3), np.floor(v / .93 * 3); x, y = u * 3 - c, v / .93 * 3 - f; n = c + 3 * f; z = (t * 9 - n) % 9; on = _suave(0., .3, z) * (1 - _suave(1., 1.5, z))
        if not (.07 < x < .93 and .1 < y < .9): return .72, 0.
        if y > .55 and .15 < x < .4: return .7, on
        return (.6 if .2 < y < .3 and .15 < x < .3 + .5 * _azar(n, k) or .38 < y < .46 and .15 < x < .3 + .5 * _azar(n, k + 1) else 1.15 + .35 * on), 0.
    r, ac = 1.05, 0.                                                                    # red de nodos con un pulso que la recorre
    for n in range(5):
        x0, y0 = .14 + .18 * n, .46 + .27 * np.sin(n * 2.1 + a * 6) + .02 * np.sin(T * (t + n * .3)); m = (n + 1) % 5; x1, y1 = .14 + .18 * m, .46 + .27 * np.sin(m * 2.1 + a * 6) + .02 * np.sin(T * (t + m * .3)); dx, dy = (u - x0) * 1.78, v - y0
        if dx * dx + dy * dy < .0036: r = .62; ac = .4 + .6 * (np.floor(t * 5) == n)
        ex, ey = (x1 - x0) * 1.78, y1 - y0; q = min(max((dx * ex + dy * ey) / (ex * ex + ey * ey), 0.), 1.)
        if n < 4 and (dx - q * ex) ** 2 + (dy - q * ey) ** 2 < .00009: r = min(r, .7); z = (t * 5 - n); ac = max(ac, 1. if 0 <= z <= 1 and abs(q - z) < .16 else 0.)
    return r, ac

@nb.njit(parallel=True, **_J)
def _pantallas(o, L, Z, Hm, zi, bb, t, ac, sub):
    for k in nb.prange(len(bb)):
        x0, x1, y0, y1 = bb[k]; h = Hm[k]; s0, s1, s2, n = 0., 0., 0., 0.
        for pasada in range(2):
            if pasada == 1:
                if n <= 0: break
                s0 /= n; s1 /= n; s2 /= n
            for y in range(y0, y1):
                for x in range(x0, x1):
                    q = zi[k, 0] * (x + .5) + zi[k, 1] * (y + .5) + zi[k, 2]
                    if q <= 1e-6: continue
                    zq = 1 / q
                    if abs(Z[y, x] - zq) > .02 + zq * .006: continue
                    cub, r, a = 0., 0., 0.
                    for j in range(sub):
                        for i in range(sub):
                            X, Y = x + (i + .5) / sub, y + (j + .5) / sub; w = h[2, 0] * X + h[2, 1] * Y + h[2, 2]; u, v = (h[0, 0] * X + h[0, 1] * Y + h[0, 2]) / w, (h[1, 0] * X + h[1, 1] * Y + h[1, 2]) / w
                            if u < 0 or v < 0 or u > 1 or v > 1: continue
                            cub += 1
                            if pasada == 1: e, f = _contenido(u, v, float(k), t); r += e; a += f
                    if cub == 0: continue
                    c = cub / (sub * sub)
                    if pasada == 0: s0 += L[y, x, 0] * c; s1 += L[y, x, 1] * c; s2 += L[y, x, 2] * c; n += c
                    else:
                        r /= cub; a /= cub; lu = (s0 + s1 + s2) / 3 * 1.5
                        o[y, x, 0] = max(0., o[y, x, 0] + c * ((s0 * (1 - a) + lu * ac[0] * a) * r - L[y, x, 0])); o[y, x, 1] = max(0., o[y, x, 1] + c * ((s1 * (1 - a) + lu * ac[1] * a) * r - L[y, x, 1])); o[y, x, 2] = max(0., o[y, x, 2] + c * ((s2 * (1 - a) + lu * ac[2] * a) * r - L[y, x, 2]))

def pantallas(lin, p, esquinas, fase, pesos=None, acento=AZUL):
    """Contenido abstracto en movimiento en cada monitor, con su perspectiva y su brillo medio original; los reflejos del vidrio quedan.
    esquinas: (K,4,3) en metros o el .npy de placa.esquinas_pantallas (abajo izq., abajo der., arriba der., arriba izq.).
    pesos: los MISMOS que diste a p.mezcla (se usan los grupos cuyo nombre empieza por 'pantallas'). Va antes de camara_viva."""
    Q = np.load(_ruta(esquinas)) if isinstance(esquinas, str) else np.asarray(esquinas, float); g = [k for k in p.nombres if k.startswith('pantallas')]
    if not g or not len(Q): return lin
    xy, z = p.proyectar(Q.reshape(-1, 3)); xy, z = xy.reshape(-1, 4, 2), z.reshape(-1, 4); Hm, zi, bb = [], [], []
    for a, d in zip(xy, z):
        e, f = a[1] - a[0], a[3] - a[0]
        if (d < .05).any() or e[0] * f[1] - e[1] * f[0] > -4: continue                  # detrás de la cámara o vista de espaldas
        x0, y0 = np.maximum(np.floor(a.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(a.max(0)).astype(int) + 1, (p.ancho, p.alto))
        if x1 <= x0 or y1 <= y0: Hm.append(np.eye(3)); zi.append((0, 0, 0)); bb.append((0, 0, 0, 0)); continue
        Hm.append(cv2.getPerspectiveTransform(a.astype(np.float32), np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]))); zi.append(np.linalg.lstsq(np.c_[a, np.ones(4)], 1 / d, rcond=None)[0]); bb.append((x0, x1, y0, y1))
    if not bb: return lin
    pesos = pesos or {}; L = 0
    for k in g:
        w = pesos.get(k, 1.); w = np.asarray(w, np.float32); L = L + p.luces[k] * (w[..., None] if w.ndim == 2 else w)
    gr = max(b[1] - b[0] for b in bb); acc = np.asarray(acento, np.float64) / max(np.mean(acento), 1e-6); _pantallas(lin, _f(L), p.z, np.array(Hm, np.float64), np.array(zi, np.float64), np.array(bb, np.int64), fase % 1, acc, 4 if gr < 250 * p.ancho / 2000 else 2); return lin

# ---------------------------------------------------------------- Aire
def _sol(haz, X, blando=1):
    """Fracción de sol 0..1 en cada punto, según el mapa de profundidad visto desde el sol."""
    if haz is None: return np.ones(len(X), np.float32)
    M, S = np.asarray(haz['matriz']), np.asarray(haz['z']); q = X @ M[:, :3].T + M[:, 3]; l = 0.
    for dy in range(-blando, blando + 1):
        for dx in range(-blando, blando + 1): i, j = np.clip(np.floor(q[:, 0]).astype(int) + dx, 0, S.shape[1] - 1), np.clip(np.floor(q[:, 1]).astype(int) + dy, 0, S.shape[0] - 1); l = l + (S[j, i] > q[:, 2] - .05)
    return np.float32(l / (2 * blando + 1) ** 2)

_haz, _pol = {}, {}
def _lee_haz(haz):
    if isinstance(haz, str):
        if haz not in _haz: d = np.load(_ruta(haz)); _haz[haz] = {k: d[k] for k in ('matriz', 'z')}
        return _haz[haz]
    return haz

def polvo(lin, p, haz, fase, n=600, color=(1, .80, .56), radio=None, fuerza=1.4, vuelo=None, semilla=5, foco=None):
    """Motas que flotan y solo brillan dentro de los haces de sol, con oclusión y estela. haz: el .npz de mapa_sol (o None: todo el aire).
    radio y vuelo (amplitud del vaivén) en metros; por defecto salen del tamaño de la escena. Pasa la vista `c` de camara_viva."""
    haz = _lee_haz(haz); b = getattr(p, 'base', p); k = b.nombre, n, semilla; e = b.centro; radio = radio or e * .00055; vuelo = vuelo or e * .022
    if k not in _pol:
        g = np.random.default_rng(semilla); u, v = g.integers(0, b.ancho, n), g.integers(0, b.alto, n); z = np.minimum(b.z[v, u], 1e3); z0 = np.percentile(b.z, 2) * .45; z = z0 + (np.maximum(z, z0) - z0) * g.random(n) ** .7
        vx, vy = ((u + .5) / b.ancho * 2 - 1 + b.proy[0, 2]) * z / b.proy[0, 0], (1 - (v + .5) / b.alto * 2 + b.proy[1, 2]) * z / b.proy[1, 1]; I = np.linalg.inv(b.vista); X = np.stack([vx, vy, -z], 1) @ I[:3, :3].T + I[:3, 3]
        _pol[k] = X, g.uniform(0, 2 * np.pi, (n, 4)), g.integers(1, 3, (n, 3)), g.uniform(.35, 1, (n, 3)) * (1, 1, .7), g.uniform(.5, 1.25, n), g.uniform(.3, 1, n), g.integers(1, 4, n)
    X, f, v, a, r, br, w = _pol[k]; T = 2 * np.pi; pos = lambda t: X + vuelo * a * np.sin(T * v * t + f[:, :3]); x = pos(fase); s = _sol(haz, x) * br * (.55 + .45 * np.sin(T * w * fase + f[:, 3])) * fuerza
    return puntos(lin, p, x, color, radio * r, s, foco=foco, antes=pos(fase - 1 / N), despues=pos(fase + 1 / N), suave=e * .003)
