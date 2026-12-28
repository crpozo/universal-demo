#!/usr/bin/env python3
"""Imagen de la película: recompone las placas de las obras y las placas propias con otros encuadres, otra luz y transiciones.

  pelicula.py A B              cuadros A..B-1 a renders/promo/cuadros/ (1920x1080, PNG sin pérdida)
  pelicula.py A B --escala .5  a media resolución, a renders/promo/cuadros-050/ (JPG)
  pelicula.py --tira 13 16 12 [--escala .3333]     12 cuadros entre esos segundos, en una hoja para mirar
  Opciones: --procesos 4, --rehacer (por defecto salta los que ya existen)

El cuadro k es el segundo k/24. Cada plano es una función del tiempo de la película; la tabla PLANOS dice cuál manda en cada momento.
Letreros y subtítulos no están aquí: los pone montaje.py. Qué usa cada plano y sus alternativas: PLANOS.md."""
import argparse, json, os, sys, time, glob
a = argparse.ArgumentParser(); a.add_argument('rango', type=int, nargs='*'); a.add_argument('--escala', type=float, default=1); a.add_argument('--tira', type=float, nargs=3); a.add_argument('--procesos', type=int, default=4); a.add_argument('--rehacer', action='store_true'); a.add_argument('--salida'); a.add_argument('--cada', type=int, default=1, help='uno de cada N cuadros, para medir')
O = a.parse_args() if __name__ == '__main__' else a.parse_args([])
if __name__ == '__main__': os.environ['COMP_ESCALA'] = str(O.escala)
os.environ.setdefault('NUMBA_THREADING_LAYER', 'workqueue')
if O.procesos > 1: os.environ.setdefault('NUMBA_NUM_THREADS', '1')
A = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(os.path.dirname(A), 'cinematics'); sys.path[:0] = [A, os.path.join(C, 'shared')]
import importlib.util
from comp import *; import comp, papel
from comp import _encuadre, _f
if O.procesos > 1: cv2.setNumThreads(1)
FPS = 24; W, H = SALIDA; TAU = 2 * np.pi; REN = os.path.join(estilo.RENDERS, 'promo'); E = W / 1920
UI = f'{REN}/ui'
s3 = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); paso = lambda a, b, x: s3((x - a) / (b - a)); mz = lambda a, b, u: a + (b - a) * u
AZ, CI, AM = np.array(AZUL, np.float32), np.array(CIAN, np.float32), np.array(color_lineal('#FF9A2E'), np.float32)
def clave(t, *k):
    """Valor suave entre claves (segundo, valor...): curva monótona, sin rebotes."""
    from scipy.interpolate import PchipInterpolator as P
    q = np.array(k, float); v = P(q[:, 0], q[:, 1:])(np.clip(t, q[0, 0], q[-1, 0])); return v if q.shape[1] > 2 else float(v[0])

# ================================================================ Obras y placas propias
class Obra:
    """componer.py de una obra, con la cámara, el recorte y los pesos de luz en nuestras manos. gan: ganancia (o color, o mapa) por grupo."""
    def __init__(s, n):
        d = f'{REN}/obras/scene-{n:02d}'; d = d if os.path.isdir(d) else os.path.join(C, f'scene-{n:02d}'); sys.path.insert(0, d);              # renders/promo/obras: copia congelada, para que la obra no cambie a mitad del render
        q = importlib.util.spec_from_file_location(f'obra{n}', f'{d}/componer.py'); s.m = m = importlib.util.module_from_spec(q); q.loader.exec_module(m); s.n = n
        s.exp = 2. ** getattr(m, 'EXPOSICION', 0); s.extra = (0, 0, 0); s.antes = s.despues = None; s.c = None; s.gan = {}; s.dt = 1.
        m.encuadre = lambda lin, *a, **k: lin                                 # nos quedamos con la placa completa y recortamos aquí
        for p in {id(x): x for x in vars(m).values() if isinstance(x, Placa)}.values():
            p.mezcla = lambda w=None, resto=1.0, _r=p.mezcla, _p=p: _r({**(w or {}), **{k: g * np.asarray((w or {}).get(k, resto), np.float32) for k, g in s.gan.items() if k in _p.luces}}, resto)
        if hasattr(m, 'camara_viva'):
            real = m.camara_viva
            def mueve(lin, p, dx=0., dy=0., dz=0., foco_z=None, **k):
                if s.antes: lin = s.antes(lin, p)
                if k.get('maximo'): k['maximo'] = k['maximo'] + 2.6 * max(getattr(m, 'RX', 0) or getattr(m, 'REC', 0), 1e-9)      # nuestro recorrido es más largo que el de la obra
                s.mov = (dx + s.extra[0], dy + s.extra[1], dz + s.extra[2], foco_z); o, c = real(lin, p, *s.mov, **k); s.c = c
                return (s.despues(o, c) if s.despues else o), c
            m.camara_viva = mueve
        s.orig = {k: getattr(m, k) for k in ('pesos', 'pantallas', 'MEZCLA', 'LUZ', 'FILTRO', 'SOL') if hasattr(m, k)}
    def __call__(s, seg, extra=(0, 0, 0), **k):
        """Imagen lineal de la placa entera en el segundo `seg` de su bucle, con la exposición de la obra ya aplicada."""
        s.extra = extra; i = seg * FPS - getattr(s.m, 'INICIO', 0); i = int(round(i)) % N if s.n in (3, 4) else i % N; return _f(s.m.cuadro(i, **k)) * np.float32(s.exp)
_o = {}
class Provisional:
    """Mientras el campo de varillas de la obra 04 no esté completo se monta con su previa de 960x540. No vale para la entrega."""
    def __init__(s, n):
        import subprocess
        s.n = n; b = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{C}/renders/scene-{n:02d}/previa.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; s.v = np.frombuffer(b, np.uint8).reshape(-1, 540, 960, 3); print(f'AVISO: obra {n} provisional', flush=True)
    def __call__(s, seg, *a, **k): x = (s.v[int(round(seg * FPS)) % N].astype(np.float32) / 255) ** 2.3; o = np.zeros((TAM[1], TAM[0], 3), np.float32); y0, x0 = (TAM[1] - H) // 2, (TAM[0] - W) // 2; return cv2.copyMakeBorder(cv2.resize(x * np.float32(1.25), (W, H), interpolation=cv2.INTER_CUBIC), y0, TAM[1] - H - y0, x0, TAM[0] - W - x0, cv2.BORDER_REPLICATE)
def obra(n):
    if n not in _o: _o[n] = Provisional(4) if n == 4 and not any(len(glob.glob(f'{q}/*.npz')) >= 192 for q in glob.glob(f'{C}/renders/scene-04/campo*')) else Obra(n)
    return _o[n]
def archivo(n):
    """La placa final si ya está; si no, la prueba chica; si no, None."""
    for s in ('', '_p'):
        if os.path.exists(f'{REN}/{n}{s}.exr'):
            c = next((r for r in (f'{REN}/{n}{s}_camara.json', f'{REN}/{n}_camara{s}.json', f'{REN}/{n}_camara.json') if os.path.exists(r)), None)
            if c: return f'{REN}/{n}{s}.exr', c
def placa(n):
    if n not in _o: _o[n] = Placa(*archivo(n))
    return _o[n]
HAY = {n: bool(archivo(n)) for n in ('nucleo', 'cerca', 'futuro', 'perchas')}

def marco(v):
    """Esquina y paso del recorte: v = (cx, cy, zoom); el centro en fracciones de la placa, zoom 1 deja 1920 de sus 2000 pixeles."""
    w, h = TAM; k = 1 / max(v[2], W / w, H / h); return float(np.clip(v[0] * w - W * k / 2, 0, w - W * k)), float(np.clip(v[1] * h - H * k / 2, 0, h - H * k)), k
def recorta(lin, v): ox, oy, k = marco(v); o = np.empty((H, W, 3), np.float32); _encuadre(_f(lin), o, ox, oy, k); return o
def mapa(m, v): ox, oy, k = marco(v); return cv2.warpAffine(_f(m), np.float32([[k, 0, ox + (k - 1) / 2], [0, k, oy + (k - 1) / 2]]), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
def nitida(lin, zoom, cuanto=.5):
    """Devuelve algo de filo a un acercamiento; trabaja en pasos de luz y acotado, para no dejar halos."""
    if cuanto <= 0 or zoom < 1.12: return lin
    l = np.log2(np.maximum(lin @ np.float32((.21, .72, .07)), 0) + .03); d = np.clip(l - cv2.GaussianBlur(l, (0, 0), .75 * zoom * ESCALA), -.45, .45); return lin * np.exp2(d * cuanto)[..., None].astype(np.float32)
def borrosa(lin, r):
    """Desenfoque de lente (disco): los puntos brillantes se vuelven círculos. r en pixeles de 1920."""
    r *= E
    if r < .6: return lin
    e = 1 if r < 5 else 2; q = lin if e == 1 else cv2.resize(lin, (W // 2, H // 2), interpolation=cv2.INTER_AREA); q = cv2.filter2D(q, -1, papel.disco(r / e), borderType=cv2.BORDER_REPLICATE); return q if e == 1 else cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR)
def color(lin, satura=1., tinte=(1, 1, 1)):
    """Quita color a todo menos a la luz azul, que es la que cuenta la historia."""
    if satura >= .999: return lin * np.float32(tinte)
    y = (lin @ np.float32((.21, .72, .07)))[..., None]; az = np.clip((lin[..., 2:] / np.maximum(y, 1e-4) - 1.7) / 1.5, 0, 1); return lin * az + ((y + (lin - y) * np.float32(satura)) * np.float32(tinte)) * (1 - az)
_y, _x = np.mgrid[0:H, 0:W].astype(np.float32); XX, YY = (_x + .5) / E, (_y + .5) / E                      # pixeles de 1920x1080
def tenue(lin, k): """Oscurece los bordes con suavidad: concentra la mirada."""; q = ((XX / 960 - 1) ** 2 * .62 + (YY / 540 - 1) ** 2 * .55); return lin * (1 - k * np.clip(q, 0, 1) ** 1.5).astype(np.float32)[..., None]

class Lente:
    """Espacio de cámara en metros para dibujar en primer plano con puntos() y trazo() a resolución completa."""
    def __init__(s, focal=.9): s.ancho, s.alto, s.focal, s.z = W, H, focal * W, np.full((H, W), LEJOS, np.float32)
    def proyectar(s, q): q = np.asarray(q, float).reshape(-1, 3); z = np.maximum(q[:, 2], 1e-3); return np.stack([q[:, 0] / z * s.focal + W / 2, H / 2 - q[:, 1] / z * s.focal], 1), q[:, 2].copy()
CAM = Lente()
class Vista:
    """La cámara de una placa vista a través del recorte: permite dibujar trazos y puntos ya a resolución de salida, nítidos aunque haya zoom."""
    def __init__(s, c, v): s.c, (s.ox, s.oy, s.k) = c, marco(v); s.ancho, s.alto, s.focal = W, H, c.focal / s.k; s.z = cv2.warpAffine(c.z, np.float32([[s.k, 0, s.ox], [0, s.k, s.oy]]), (W, H), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    def proyectar(s, q): xy, z = s.c.proyectar(q); return (xy - (s.ox, s.oy)) / s.k, z

# ================================================================ Pantallas
_im = {}
def ui(n, t):
    """Cuadro de una pantalla HTML (promo/ui) en el segundo t, en luz lineal."""
    d = f'{UI}/{n}'; k = int(np.clip(round(t * FPS), 0, len(glob.glob(f'{d}/*.jpg')) - 1)); return cv2.imread(f'{d}/{k:03d}.jpg')
def charla(t, semilla=0, w=800, h=460, oscura=False):
    """Un chat sin letras: burbujas que entran, renglones que se escriben y un cursor de espera."""
    k = (semilla, round(t * 24)); g = np.random.default_rng(semilla + 5); a = np.full((h, w, 3), (252, 248, 246), np.uint8); r = lambda x, y, q, z, c, rr: _caja(a, x, y, q, z, c, rr); cv2.rectangle(a, (0, 0), (w, 44), (243, 236, 232), -1); r(18, 14, 150, 30, (214, 200, 192), 8); y = 66.; bur = []
    for i in range(14): yo = i % 2 == 0; bur.append((yo, int(g.integers(1, 3)) if yo else int(g.integers(2, 5)), g.uniform(.35, .55) if yo else g.uniform(.5, .72), g.random(6)))
    av = t * 1.05 + 2.2 + g.random(); n = int(av); tot = 0; alt = [30 + 26 * b[1] for b in bur]; corre = max(0, sum(alt[:n + 1]) + 16 * (n + 1) - (h - 90)) if n < len(alt) else 0; falta = max(0, sum(alt[:n]) + 16 * n - (h - 90)); u = s3((av - n) / .35); corre = falta + (corre - falta) * u; y -= corre
    for i, (yo, nl, an, q) in enumerate(bur[:n + 1]):
        e = 1. if i < n else float(np.clip((av - n) / .85, 0, 1)); al = 30 + 26 * nl; x0 = w - 24 - int(an * w) if yo else 24; x1 = w - 24 if yo else 24 + int(an * w)
        if y + al > 46: r(x0, max(46, y), x1, y + al, (238, 66, 12) if yo else (238, 230, 226), 16)
        for f in range(nl):
            v = np.clip(e * nl - f, 0, 1); yy = int(y + 17 + 26 * f)
            if v > 0 and yy > 48: r(x0 + 18, yy, x0 + 18 + int((x1 - x0 - 36) * (1 if f < nl - 1 else .35 + .5 * q[f])) * v, yy + 9, (255, 214, 196) if yo else (176, 160, 150), 4)
        y += al + 16
    r(24, h - 40, w - 24, h - 12, (240, 233, 230), 14); return a
def _caja(a, x0, y0, x1, y1, c, r):
    x0, y0, x1, y1 = (int(round(q)) for q in (x0, y0, x1, y1)); r = min(r, max(0, (x1 - x0) // 2), max(0, (y1 - y0) // 2))
    if x1 <= x0 or y1 <= y0: return
    cv2.rectangle(a, (x0 + r, y0), (x1 - r, y1), c, -1); cv2.rectangle(a, (x0, y0 + r), (x1, y1 - r), c, -1)
    for x, y in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)): cv2.circle(a, (x, y), r, c, -1, cv2.LINE_AA)
def apagada(w=160, h=92): return np.full((h, w, 3), 6, np.uint8)
def monitores(lin, vis, lista, z_tol=.012):
    """Pone imágenes en los monitores con su perspectiva y tapadas por lo que tengan delante. lista: (esquinas 4x3 en metros: abajo izq.,
    abajo der., arriba der., arriba izq.; imagen BGR de 8 bits; brillo)."""
    for q, im, br in lista:
        xy, z = vis.proyectar(q); e, f = xy[1] - xy[0], xy[3] - xy[0]
        if (z < .05).any() or e[0] * f[1] - e[1] * f[0] > -4 or br <= 0: continue
        x0, y0 = np.floor(xy.min(0)).astype(int) - 2; x1, y1 = np.ceil(xy.max(0)).astype(int) + 3; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 - x0 < 2 or y1 - y0 < 2: continue
        an = np.linalg.norm(e); h_, w_ = im.shape[:2]; k = an / w_
        if k < .8: im = cv2.resize(im, (max(2, round(w_ * k)), max(2, round(h_ * k))), interpolation=cv2.INTER_AREA); h_, w_ = im.shape[:2]
        L = (im[..., ::-1].astype(np.float32) / 255); L = np.where(L <= .04045, L / 12.92, ((L + .055) / 1.055) ** 2.4).astype(np.float32); M = cv2.getPerspectiveTransform(np.float32([[0, h_], [w_, h_], [w_, 0], [0, 0]]) - .5, (xy - (x0, y0)).astype(np.float32) - .5); t = (x1 - x0, y1 - y0)
        c = cv2.warpPerspective(np.dstack([L, np.ones((h_, w_), np.float32)]), M, t, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); pl = np.linalg.lstsq(np.c_[xy, np.ones(4)], 1 / z, rcond=None)[0]; zq = 1 / np.maximum(pl[0] * (_x[y0:y1, x0:x1] + .5) + pl[1] * (_y[y0:y1, x0:x1] + .5) + pl[2], 1e-6); v = (vis.z[y0:y1, x0:x1] > zq - z_tol - .004 * zq).astype(np.float32)
        q_ = 2 * max(1, round(1.3 / vis.k)) + 1; v = cv2.GaussianBlur(cv2.dilate(v, np.ones((q_, q_), np.uint8)), (0, 0), max(.6, .5 / vis.k));            # el borde de lo que está delante trae pegado el blanco de la pantalla original
        a_ = c[..., 3:] * v[..., None]; lin[y0:y1, x0:x1] = lin[y0:y1, x0:x1] * (1 - a_) + c[..., :3] * np.float32(br) * v[..., None]
    return lin

# ================================================================ 1. Cada quien con su IA
GRIS = {'sol': (1.45, 1.42, 1.40), 'hacia': (-.55, .52, .45), 'arriba': (.50, .53, .58), 'abajo': (.16, .17, .19), 'trans': .35}
T1 = papel.tormenta(30, 4, (-2.0, .25, -.45), ((-2.9, 2.9), (-1.5, 1.6), (.8, 4.4)), (.27, .36)); T2 = papel.tormenta(9, 33, (-.9, .15, -.12), ((-2.6, 2.6), (-1.4, 1.4), (1.1, 3.4)), (.24, .30)); T3 = papel.tormenta(12, 21, (-1.0, .35, -.2), ((-2.6, 2.6), (-1.2, 1.5), (1.3, 4.6)), (.22, .30))
HEROE = dict(P=lambda t: (.40 - .60 * t, .06 + .06 * np.sin(1.7 * t + .4), 1.02 - .33 * t), giro=(.35, -.35, .22), vel=(-.75, .55, -.35), curva=2.4, tuerce=-1.2, late=.4, doc=1, alto=.30, vive=(-1, 1.9))
PRIMERA = dict(P=lambda t: (.62 - 2.5 * t, .03 - .10 * t, .34 + .30 * t), giro=(.25, .15, .35), vel=(-1.6, .7, .8), curva=1.8, tuerce=.8, doc=4, alto=.42, cara=1, vive=(-1, .9))            # la hoja que abre: cruza la lente antes del medio segundo
def cruza(tc, z=.17, sentido=-1, v=2.1, alto=.55, giro=0., doc=0, sube=.0, cara=1):
    """La hoja que tapa la lente justo en el corte `tc`."""
    return dict(P=lambda t: (sentido * v * (t - tc), sube * (t - tc) + .01, z + .5 * abs(t - tc) ** 1.2), giro=(.12, .1, giro), vel=(.8 * sentido, .5, .6), curva=.9, tuerce=.5, doc=doc, alto=alto, cara=cara, vive=(tc - .6, tc + .6))
C1, C2, C3 = 5.50, 8.25, 10.70; CORTE = [cruza(C1, giro=.4, doc=3), cruza(C3, sentido=-1, giro=.2, doc=0, sube=-.35, v=1.7)]
P02 = np.load(f'{C}/renders/scene-02/pantallas.npy'); P01 = np.load(f'{C}/renders/scene-01/pantallas.npy'); AGENTE, DER, IZQ = 4, 5, 3
CEN2 = (.508, .664)                                                        # centro del monitor del agente en la placa 02
def viste02(o, gris, t=0., prende=(1, 1, 1)):
    """La misma mesa en dos estados: gris y suelta (antes) o conectada (después)."""
    m = o.m; m.pantallas = lambda lin, *a, **k: lin; a_, b_, c_ = prende
    if gris: o.gan = {'pantallas_a': 1.1 * a_, 'pantallas_b': 1.1 * b_, 'pantallas_c': 1.3 * c_, 'cielo': .62, 'ventanal': np.array((.42, .46, .52)), 'artificial': .10, 'relleno': .30, 'sol_a': .05, 'sol_b': .05, **{f'flujo_{j:02d}': 0. for j in range(m.G)}}; m.FILTRO = np.float32(1.)
    else: o.gan = {f'flujo_{j:02d}': .55 for j in range(m.G)}; m.FILTRO = o.orig['FILTRO']
def toma_1a(t):
    """Del chat de Ana al de Luis y a casi toda la oficina, en un solo movimiento hacia atrás."""
    o = obra(2); R = o.m.RX; on = lambda a: float(paso(a, a + .10, t) * (1 - .35 * np.exp(-((t - a - .16) / .05) ** 2))); a_, b_, c_ = 1., on(3.05), on(4.15); viste02(o, True, t, (b_, a_, c_)); lin = o(1.2 + t * .9, (R * clave(t, (0, -1.6), (5.6, 1.4)), 0, R * clave(t, (0, 1.6), (5.6, 0))))
    v = clave(t, (0, CEN2[0] - .012, CEN2[1], 2.95), (1.7, CEN2[0], CEN2[1] - .005, 2.60), (3.2, .57, .63, 1.95), (4.6, .52, .56, 1.22), (5.7, .505, .525, 1.06)); ln = recorta(color(lin, .42, (.93, .98, 1.08)), v); ln = nitida(ln, v[2], .45); ln = borrosa(ln, clave(t, (0, 7), (1.6, 4.5), (3.4, 1.2), (4.2, 0), (6, 0))) * np.float32(clave(t, (0, 1.45), (2.6, 1.45), (4.5, 1.5))); ln = ln * np.exp2(.40 * np.clip(np.log2(np.maximum(ln @ np.float32((.21, .72, .07)), 1e-4) / .16), -2.2, 1.0))[..., None].astype(np.float32); vis = Vista(o.c, v)
    monitores(ln, vis, [(P02[AGENTE], charla(t, 1), 1.55), (P02[DER], charla(t - 3, 2) if b_ > 0 else apagada(), max(1.45 * b_, .25)), (P02[IZQ], charla(t - 4, 3) if c_ > 0 else apagada(), max(1.45 * c_, .25)), (P02[2], apagada(), .25)]); ln = tenue(ln, .5); papel.pintar(ln, T1 + [HEROE, PRIMERA, CORTE[0]], t, .9, foco=1.02, apertura=.020, luz=GRIS); return destello(ln, 1.35, .06)
def viste01(o, t, gris=1., pant=1.):
    m = o.m
    if not hasattr(o, 'luz0'): o.luz0 = m.LUZ; o.m0 = dict(m.MEZCLA); m.pesos = lambda f: {f'trazo_{g:02d}': 0 for g in range(m.G if isinstance(m.G, int) else 10)}; m.pantallas = lambda *a, **k: a[0]
    m.MEZCLA = {**o.m0, 'sol': np.array((.40, .40, .42)), 'cielo': np.array((.60, .66, .76)), 'artificial': np.array((.20, .21, .23)), 'pantallas': 1.0}; m.LUZ = tuple(np.array((.97, 1., 1.05)) * (np.asarray(q) @ (.21, .72, .07)) * k for q, k in zip(o.luz0, (.60, 1.25, 1.0))); m.AMBAR = (.30, .31, .33); o.gan = {'pantallas': pant}
def islas(o): return o.m.ISLA
ENCIENDE = np.array([1, 1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1], bool)      # las apagadas: donde se sigue copiando a mano
def chats01(ln, vis, t, brillo=1.): return monitores(ln, vis, [(q, charla(t + k * .37, k % 9, 400, 230) if ENCIENDE[k] else apagada(), (brillo * (.95 + .1 * np.sin(k * 7)) if np.ndim(brillo) == 0 else brillo[k]) if ENCIENDE[k] else .25) for k, q in enumerate(P01)], .12)
def base01(t, seg, v, ex, pant=1., satura=.26, detalle=None, brillo=1.3):
    o = obra(1); viste01(o, t, pant=pant); lin = o(seg, ex, detalle=detalle or 20); ln = nitida(recorta(color(lin * np.float32(1.18), satura, (.95, .99, 1.07)), v), v[2], .55); return o, chats01(ln, Vista(o.c, v), t, brillo)
def toma_1c(t): o = obra(1); R = o.m.RX; v = clave(t, (5.5, .5, .55, 1.30), (6.4, .5, .515, 1.10), (8.3, .5, .505, 1.04)); _, ln = base01(t, 2.3 + (t - 5.5), v, (R * .8 * (t - 6.4), R * .4 * (6 - t), 0), 3.6); papel.pintar(ln, T2 + CORTE[:1], t, .9, foco=5., apertura=.03, luz=GRIS); return destello(tenue(ln, .30), 1.0, .10)
def toma_1d(t): o = obra(1); R = o.m.RX; v = clave(t, (8.25, .29, .47, 1.95), (10.7, .235, .455, 1.70)); _, ln = base01(t, 5.2 + (t - 8.25), v, (-R * 1.2 * (t - 9.2), 0, 0), 2.8); papel.pintar(ln, T3 + CORTE[1:], t, .9, foco=2.6, apertura=.022, luz=GRIS); return tenue(ln, .42)

# ================================================================ 2. El núcleo
T_LUZ, T_ARMA, T_OLA = 13.25, 14.55, 15.5; CENTRO = np.array((0., -.35)); BASE_N = [.36]
def rutas():
    """Seis recorridos de isla a núcleo (n x 3, en metros)."""
    if 'rutas' not in _o:
        r = f'{REN}/nucleo.json'; q = None
        if os.path.exists(r):
            j = json.load(open(r)); q = j.get('rutas'); c = j.get('centro')
            if c: CENTRO[:] = c[:2]; BASE_N[0] = c[2]
        if not q: q = [curva([(x, y, .80), (x + (0 - x) * .22 + sx, y + (-.35 - y) * .18 + sy, .35), (x * .45 + sx, y * .45 - .2 + sy, .22), (x * .14, -.35 + (y + .35) * .14, .24)], 200) for (x, y), (sx, sy) in zip(((-6.2, 4.4), (-5.7, -.7), (0., 2.6), (4.7, 5.5), (5.9, .3), (.45, -2.9)), ((.6, -.6), (.2, -.6), (.5, 0), (-.4, -.5), (-.3, -.7), (.5, .3)))]
        _o['rutas'] = [np.array(k['puntos'] if isinstance(k, dict) else k, float) for k in q]
    return _o['rutas']
def pulsos(ln, vis, u, fuerza=9., ancho=.028, cola=.35, color_=None):
    """La luz de las pantallas corre por el piso hacia el centro; u de 0 a 1 es la cabeza (mayor que 1: la cola termina de llegar)."""
    c = AZ * 1.05 + CI * .10 if color_ is None else color_
    for k, R in enumerate(rutas()):
        s = np.linspace(0, 1, len(R)); uu = u * 1.0 - .05 * ((k * 5) % 6) / 6; f = lambda uu: fuerza * np.where(s < uu, np.exp(-(uu - s) / cola), 0) * np.clip((uu - s) / .015, 0, 1)
        if f(uu).max() > .02: trazo(ln, vis, R, c, ancho, f(uu), nucleo=CI, halo=.20, halo_r=7, cubre=.3, antes=(R, f(uu - .02)), despues=(R, f(uu + .02)))
    return ln
def tinta_luz(lin, p, u, fuerza=2.2):
    """Resplandor de esos pulsos sobre piso y muebles."""
    x = []; f = []
    for k, R in enumerate(rutas()): uu = u - .05 * ((k * 5) % 6) / 6; s = np.linspace(0, 1, 14); i = (s * (len(R) - 1)).astype(int); x.append(R[i]); f.append(fuerza * np.where(s < uu, np.exp(-(uu - s) / .35), 0))
    f = np.concatenate(f); return iluminar(lin, p, np.concatenate(x)[f > .01], AZ, .30, f[f > .01], alcance=1.7) if (f > .01).any() else lin
def isla_sola(o, t):
    """Peso de las pantallas por zona: en 2a solo vive la isla de adelante; luego vuelven todas."""
    I = islas(o); f = float(1 - .85 * paso(10.7, 10.9, t) * (1 - paso(13.0, 13.5, t))); m = np.full(I[0].shape, f, np.float32) + I[5] * (1 - f); return m * (3.2 + 1.6 * float(paso(12.9, 13.3, t))) * float(1 - .7 * paso(13.6, 15.2, t))
def brillo_isla(t):
    f = 1 - .80 * paso(10.7, 10.9, t) * (1 - paso(13.0, 13.5, t)); d = np.array([np.hypot(*(q.mean(0)[:2] - (.5, -3.6))) for q in P01]); return np.where(d < 2.2, 1., f) * (1 - .55 * paso(13.6, 15.2, t)) * 1.3
def vista2(t): return clave(t, (10.7, .455, .735, 1.95), (12.9, .445, .70, 1.72), (14.4, .49, .53, 1.12), (15.5, .5, .515, 1.05), (18.0, .5, .50, 1.20))
def arma(ln, vis, t):
    """El núcleo se forma: miles de puntos suben por los seis prismas antes de encenderse."""
    if 'polvo' not in _o:
        rutas(); sys.path.insert(0, f'{C}/scene-05'); import forma; g = np.random.default_rng(3); P, K = forma.puntos(5200, g); esc = 1.6 / forma.ALTO; X = P * esc; X[:, :2] += CENTRO; X[:, 2] += BASE_N[0]; a = g.uniform(0, TAU, len(X)); r = g.uniform(.8, 2.6, len(X)); _o['polvo'] = X, a, r, g.random(len(X)), g.uniform(.05, 1.8, len(X))
    X, a, r, q, z0 = _o['polvo']
    def pos(t): u = s3((t - T_ARMA + .25 - q * .55 - (X[:, 2] - .8) * .12) / .75)[:, None]; g = a + 2.2 * (1 - u[:, 0]); S = np.stack([CENTRO[0] + r * np.cos(g), CENTRO[1] + r * np.sin(g), z0], 1); return S + (X - S) * u, u[:, 0]
    x, u = pos(t); f = 5.5 * np.clip((t - T_ARMA + .35) / .3, 0, 1) * (.25 + .75 * u) * (1 - paso(T_OLA, T_OLA + .8, t)); c = AZ * .9 + CI * .35
    return puntos(ln, vis, x, c, .011, f * (.4 + q), antes=pos(t - 1 / 24)[0], despues=pos(t + 1 / 24)[0]) if f.max() > .01 else ln
radio_ola = lambda t: 17.5 * s3((t - T_OLA) / 2.2) ** .92 + 1.0 * float(paso(T_OLA, T_OLA + .12, t)) + 6 * float(paso(T_OLA + 1.45, T_OLA + 1.95, t))
def flujos(t):
    """Peso de los seis tramos: una onda sale de las islas (0) y llega al núcleo (5); al encenderse, vuelve del 5 al 0; después pasa
    una cada 2,4 s. Nunca están todos encendidos: queda un rastro tenue."""
    o = []
    for j in range(6):
        a_ = T_LUZ + .12 + .30 * j; b_ = T_OLA + .10 + .24 * (5 - j); ida = np.exp(-((t - a_) / (.16 if t < a_ else .34)) ** 2); vuelta = np.exp(-((t - b_) / (.13 if t < b_ else .32)) ** 2); x = (t / 2.4 + j / 7) % 1; sigue = float(paso(T_OLA + 1.6, T_OLA + 2.4, t)) * np.exp(-((x - .5) / .13) ** 2)
        o.append(.70 * max(ida, vuelta) + .13 * float(paso(a_ - .1, a_ + .3, t)) + .34 * sigue)
    return {f'flujo_{j}': np.array((.55, .85, 1.25)) * x for j, x in enumerate(o)}
def hilos(ln, vis, t):
    """Núcleo cian, fino y nítido, que corre dentro de cada corriente al mismo paso que los tramos de la placa."""
    if t < T_LUZ - .1: return ln
    s = np.linspace(0, 1, 90); f = np.zeros(90); dt = lambda c, a_, b_: np.exp(-(c / np.where(c < 0, a_, b_)) ** 2)
    ida, vuelta = t - (T_LUZ + .12 + .30 * (s * 6 - .5)), t - (T_OLA + .10 + .24 * (5 - (s * 6 - .5))); f = 2.6 * np.maximum(dt(ida, .06, .30), dt(vuelta, .05, .28)); f += 1.5 * float(paso(T_OLA + 1.6, T_OLA + 2.4, t)) * np.exp(-((((t / 2.4 + (s * 6 - .5) / 7) % 1) - .5) / .09) ** 2)
    if f.max() > .02: [trazo(ln, vis, R[np.linspace(0, len(R) - 1, 90).astype(int)] + (0, 0, .015), CI * .75 + AZ * .3, .0045, f, halo=.05, halo_r=5) for R in rutas()]
    return ln
def luz_nucleo(p, t, solo_flujos=False):
    """Pesos de la placa del núcleo en el segundo t: apagada y gris, encendida, y con sol cuando ya todo está en orden."""
    fl = {k: v for k, v in flujos(t).items() if k in p.luces}
    if solo_flujos: return p.mezcla({**{n: 0. for n in p.nombres}, **fl})
    v = float(paso(T_OLA + .75, T_OLA + 2.35, t)); en = float(paso(T_OLA - .30, T_OLA + .10, t)); go = float(np.exp(-((t - T_OLA - .06) / .15) ** 2)); b = 1 + .08 * np.sin(TAU * t / 2.6)
    w = {'sol': np.array((1.20, .99, .76)) * (.05 + .95 * v), 'cielo': np.array((.42, .46, .52)) * (1 - v) + np.array((.70, .73, .78)) * v, 'artificial': .25 + .65 * v, 'pantallas_a': .8 + .2 * v, 'pantallas_b': 1.05 * float(paso(T_OLA + .9, T_OLA + 1.5, t)), 'nucleo_int': (1.25 * en * b + 1.0 * go), 'nucleo_halo': (.85 * en * b + .9 * go), **fl}; return p.mezcla({k: x for k, x in w.items() if k in p.luces})
def toma_2(t):
    """La luz de las pantallas corre al centro, el núcleo se enciende y su onda deja la oficina en orden."""
    o = obra(1); R = o.m.RX; v = vista2(t); viste01(o, t); o.gan = {'pantallas': isla_sola(o, t)[..., None]}; u = (t - T_LUZ) / (T_OLA - .55 - T_LUZ); r = float(radio_ola(t)) if t > T_OLA - .02 else 0.; ex = (R * .7 * (t - 13) * (1 - paso(14, 15.4, t)), 0, 0); hay = HAY['nucleo'] and t > T_LUZ - .3; g = {}
    if t > T_LUZ - .1 and not HAY['nucleo']: o.antes = lambda lin, p: tinta_luz(lin, p, u, 2.0 * float(1 - paso(T_OLA, T_OLA + .6, t)))
    if r > 0 or hay:
        p2 = placa('nucleo') if HAY['nucleo'] else None
        for h, f0 in ((h, h.__dict__.setdefault('_m0', h.malla)) for h in (o.m.hojas, o.m.cerca.v)):
            def m(f, f0=f0): Q, Nn, op = f0(f); c = Q.mean(1); return Q, Nn, op * np.clip((np.hypot(c[:, 0] - CENTRO[0], c[:, 1] - CENTRO[1]) - r) / .5, 0, 1)
            h.malla = m
    if hay:
        if not hasattr(p2, 'dist'): X = p2.mundo; p2.dist = np.where(p2.z > 100, 13.5, np.hypot(X[..., 0] - CENTRO[0], X[..., 1] - CENTRO[1]) + .25 * np.maximum(X[..., 2], 0)).astype(np.float32); p2.alb = _f(np.clip(p2.albedo.mean(-1), .04, 1) ** .6); p2.nuc = p2.mascaras.get('nucleo', np.zeros_like(p2.z))
        def despues(lin, c):
            lin = color(lin * np.float32(1.18), .26, (.95, .99, 1.07)); g['c'] = c
            if r < 15: lin = lin + camara_viva(luz_nucleo(p2, t, True), p2, *o.mov, modo='corte')[0] * np.float32(.9)            # antes de la onda, la luz de las corrientes ya cae sobre la oficina revuelta
            if t < T_ARMA + .3: return lin
            q, c2 = camara_viva(luz_nucleo(p2, t), p2, *o.mov, modo='corte'); d = c2.mover(p2.dist, True); m = np.clip((r - d) / .9 + .5, 0, 1) if r > 0 else np.zeros_like(d); n = np.clip(c2.mover(p2.nuc), 0, 1) * float(paso(T_ARMA + .30, T_ARMA + .80, t)); m = np.maximum(m, n); k = float(1 - paso(T_OLA + 1.0, T_OLA + 1.7, t)) * (r > 0); g['c'] = c2; q = np.power(np.maximum(q * 5, 0), 1.12) * .200; lin = lin * (1 - m[..., None]) + q * m[..., None]
            if k <= 0: return lin
            an = (np.exp(-((d - r) / .09) ** 2) + .16 * np.exp(-np.maximum(r - d, 0) / .9) * (d < r)) * c2.mover(p2.alb, True) * k; return lin + (an[..., None] * (AZ * 1.5 + CI * .40)).astype(np.float32)
        o.despues = despues
    try: lin = o(2.0 + (t - 10.7), ex, detalle=18)
    finally:
        o.antes = o.despues = None
        for h in (o.m.hojas, o.m.cerca.v):
            if hasattr(h, '_m0'): h.malla = h._m0
    ln = nitida(recorta(lin if hay else color(lin * np.float32(1.18), .26, (.95, .99, 1.07)), v), v[2], .5); vis = Vista(g.get('c', o.c), v)
    if r < 9: b = brillo_isla(t); chats01(ln, Vista(o.c, v), t, np.where(np.hypot(*(P01.mean(1)[:, :2] - CENTRO).T) > r, b, 0.))
    if r > 0 and not HAY['nucleo']: ln *= 1 + 1.5 * np.exp(-((t - T_OLA) / .15) ** 2)
    if HAY['nucleo']: hilos(ln, vis, t)
    elif u < 1.9: pulsos(ln, vis, u)
    arma(ln, vis, t)
    if t < 12: papel.pintar(ln, CORTE[1:], t, .9, foco=5., apertura=.03, luz=GRIS)
    if r > 0: x, z = vis.proyectar(np.array([[*CENTRO, BASE_N[0] + .8]])); d = np.hypot(XX - x[0, 0] / E, YY - x[0, 1] / E); ln = ln + ((np.exp(-(d / 210) ** 2) * 2.0 + np.exp(-(d / 620) ** 2) * .13) * np.exp(-((t - T_OLA - .05) / .18) ** 2))[..., None] * (AZ * 1.2 + CI * .6)
    return destello(tenue(ln, .35 * (1 - float(paso(15, 17, t)))), 1.3, .10)
def toma_cerca(t, habla=False):
    """El núcleo de cerca, con la oficina detrás. Al hablarle, contesta con una onda por el piso."""
    if not HAY['cerca']: return toma_pieza(t) if not habla else toma_04(t, True)
    p = placa('cerca'); R = p.recorrido(.40); u = (t - 17.9) / 2.5 if not habla else (t - 37.6) / 2.8; no = float(paso(39.7, 40.45, t)) if habla else 0.; d = 1 - no; L = p.luces
    w = {'sol': np.array((.48, .42, .34)) * d, 'cielo': np.array((.62, .65, .70)) * d, 'artificial': .72 * d + np.array((.17, .115, .06)) * no, 'pantallas': .9 + .3 * no, 'resto': 0}; go = np.exp(-((t - 38.95) / .16) ** 2) if habla else 0; b = .92 + .10 * np.sin(TAU * t / 2.4) + .8 * go + (.35 * float(paso(38.8, 39.2, t)) * (.6 + .4 * np.sin(TAU * 2.6 * t)) * d if habla else 0)
    w.update(nucleo_int=1.15 * b, nucleo_halo=.75 * b, flujo_a=np.array((.55, .85, 1.2)) * (.14 + .46 * np.sin(np.pi * t / 1.8) ** 8), flujo_b=np.array((.55, .85, 1.2)) * (.14 + .46 * np.sin(np.pi * (t - .45) / 1.8) ** 8))
    for j in range(4): w[f'onda_{j}'] = 0. if not habla else 1.15 * sum(np.exp(-((t - 38.92 - .19 * j - h) / .11) ** 2) * k for h, k in ((0, 1), (.80, .7)))
    lin, c = camara_viva(p.mezcla({k: q for k, q in w.items() if k in L}), p, R * mz(-1.3, 1.3, u), 0, R * .8 * u, maximo=R * 1.4, borde=12); v = (mz(.50, .565, u), .5, mz(1.05, 1.19, u)) if not habla else (mz(.47, .535, u), .5, mz(1.15, 1.04, u)); lin = np.power(np.maximum(lin * 5, 0), 1.14) * .198; return destello(recorta(lin, v), 1.15, .08)
def toma_pieza(t): o = obra(5); viste05(o, t); s = mz(5.05, 5.9, (t - 17.0) / 3.6); v = clave(t, (17.0, .5, .50, 1.75), (20.6, .5, .50, 1.40)); return nitida(recorta(o(s, (o.m.REC * mz(-1.8, 1.8, (t - 17) / 3.6), 0, 0)), v), v[2], .5)

# ================================================================ 3. El núcleo trabaja
def pantalla3(t):
    if t < 21.92: return ui('facturas', .10 + (t - 20.3) * .45)
    if t < 22.52: return ui('banco', (t - 21.92) * 1.6)
    if t < 23.38: return ui('correo', (t - 22.52) * .05)
    if t < 25.42: return ui('facturas', (t - 23.38) * 1.15)
    return ui('correo', (t - 25.42) * 1.02)
def toma_3(t):
    o = obra(2); viste02(o, False); R = o.m.RX; lin = o(1.0 + (t - 20.2) * .75 % 8, (R * clave(t, (20.2, -1.8), (30.2, 1.8)), 0, R * clave(t, (20.2, 1.5), (27.9, 1.5), (30.2, 0)))); cx, cy = CEN2
    if t < 23.38: v = clave(t, (20.2, cx + .012, cy + .008, 2.55), (23.4, cx + .004, cy, 2.95))
    elif t < 25.42: v = clave(t, (23.38, cx + .012, cy - .004, 4.35), (25.45, cx + .028, cy - .010, 4.75))                    # salto adentro: la fila incompleta
    else: v = clave(t, (25.42, cx - .010, cy - .012, 4.55), (26.9, cx + .004, cy - .018, 4.10), (27.8, cx, cy - .006, 3.1), (29.2, .53, .545, 1.18), (30.2, .52, .53, 1.06))
    f = clave(t, (20.2, 5.), (23.3, 5.), (23.4, 8), (26.9, 8.), (27.8, 5.), (28.9, 0), (31, 0)); ln = borrosa(nitida(recorta(lin, v), v[2], .4), f)
    return destello(monitores(ln, Vista(o.c, v), [(P02[AGENTE], pantalla3(t), .98), (P02[IZQ], ui('banco', 1.5), .8), (P02[DER], ui('cotiza', 3.1), .8)]), 1.1, .06)
def toma_cotiza(t):
    o = obra(2); viste02(o, False); R = o.m.RX; lin = o(5.6 + (t - 32.7) * .75, (R * clave(t, (32.5, 2.0), (35.5, -1.4)), 0, R * 1.5)); v = clave(t, (32.5, CEN2[0] + .02, CEN2[1], 2.75), (35.5, CEN2[0] - .008, CEN2[1] - .002, 3.10)); ln = borrosa(nitida(recorta(lin, v), v[2], .4), 5.); return destello(monitores(ln, Vista(o.c, v), [(P02[AGENTE], ui('cotiza', t - 32.75), .98), (P02[IZQ], ui('banco', 1.5), .8), (P02[DER], ui('facturas', 3), .8)]), 1.1, .06)

# ================================================================ 4. Ve y habla
def toma_04(t, respuesta=False):
    o = obra(4)
    if not respuesta: s = clave(t, (29.8, -.1), (30.3, .25), (31.3, 1.55), (31.75, 3.35), (33.0, 4.9)) % 8; v = clave(t, (29.9, .485, .50, 1.18), (31.3, .495, .505, 1.10), (32.9, .52, .51, 1.17))
    else: s = clave(t, (37.4, 1.4), (38.6, 3.1), (38.9, 3.5), (40.6, 5.6)) % 8; v = clave(t, (37.4, .70, .52, 1.75), (40.6, .60, .52, 1.12))
    return nitida(recorta(o(s), v), v[2], .35)
def barrido(ln, X, x, suave_, fuerza):
    """Lámina de luz azul a la distancia x a lo largo de X (mapa de posición)."""
    d = X - x; return ln + ((np.exp(-(d / suave_) ** 2) + .10 * np.exp(-np.abs(d) / (suave_ * 9)))[..., None] * (AZ * 1.1 + CI * .35) * fuerza)
def toma_perchas(t):
    u = (t - 35.25) / 2.35
    if HAY['perchas']:
        p = placa('perchas'); R = p.recorrido(.55); fa = float(paso(36.62, 36.82, t)); B = sum(n.startswith('barrido') for n in p.nombres); x = mz(-1.2, B - 1, float(np.clip((t - 35.15) / 1.45, 0, 1)) ** .9); w = {'clave': np.array((1.05, 1., .94)), 'ambiente': np.array((.9, .94, 1.)), 'falta': np.array((.7, .9, 1.15)) * fa * (.55 + .6 * np.exp(-((t - 36.75) / .14) ** 2) + .12 * np.sin(TAU * 1.6 * t))}
        w.update({f'barrido_{k}': np.array((.6, .85, 1.15)) * .85 * np.exp(-((x - k) / (.50 if x < k else .75)) ** 2) for k in range(B)}); lin = p.mezcla({k: q for k, q in w.items() if k in p.luces})
        lin, c = camara_viva(lin, p, R * mz(-1.4, 1.4, u), 0, 0, maximo=R * 1.5, borde=14); v = clave(t, (35.0, .40, .5, 1.10), (36.5, .47, .495, 1.20), (37.9, .53, .49, 1.38)); lin = np.power(np.maximum(lin * 5, 0), 1.12) * .200; ln = recorta(lin, v)
        if t > 36.55:                                                             # la caja que falta, dibujada con luz en su sitio
            q = np.array([(x_, y_, z_) for z_ in (1.302, 1.632) for x_, y_ in ((1.115, -.215), (1.485, -.215), (1.485, .055), (1.115, .055))]); vis = Vista(c, v); g = float(paso(36.55, 37.0, t)); fz = 1.3 + 1.6 * np.exp(-((t - 36.85) / .16) ** 2)
            for k, (a_, b_) in enumerate(((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7))): n = np.linspace(0, float(np.clip(g * 1.6 - .05 * k, 0, 1)), 24)[:, None]; trazo(ln, vis, q[a_] * (1 - n) + q[b_] * n, AZ * 1.1 + CI * .15, .0026, fz * (1. if k in (0, 4, 8, 9) else .55), nucleo=CI, halo=.10, halo_r=6, cubre=.6, suave=.03)
        return destello(ln, 1.2, .08)
    o = obra(1); viste01(o, t); o.m.MEZCLA = {**o.m0, 'sol': np.array((1.0, .94, .86)), 'cielo': np.array((.9, .93, 1.0)), 'artificial': np.array((.9, .88, .84)), 'pantallas': .5}; o.gan = {}
    for h in (o.m.hojas, o.m.cerca.v): h.__dict__.setdefault('_m0', h.malla); h.malla = lambda f, h=h: (lambda q: (q[0], q[1], q[2] * 0))(h._m0(f))
    X = o.m.p.mundo; x = mz(-13, -4.4, paso(35.2, 36.9, t)); o.antes = lambda lin, p: barrido(lin, X[..., 0], x, .05, 2.0 * np.clip(p.albedo.mean(-1), .1, 1)[..., None])
    try: lin = o(3 + u, (o.m.RX * mz(-1.4, 1.4, u), 0, 0), detalle=8)
    finally:
        o.antes = None
        for h in (o.m.hojas, o.m.cerca.v): h.malla = h._m0
    v = clave(t, (35.2, .20, .10, 2.35), (37.7, .27, .10, 2.10)); ln = nitida(recorta(lin, v), v[2], .8)
    q = float(paso(36.6, 36.85, t))
    if q > 0: vis = Vista(o.c, v); P, _ = vis.proyectar(np.array([(-4.75, 9.0, 1.86), (-4.05, 9.0, 1.86), (-4.05, 9.0, 1.50), (-4.75, 9.0, 1.50)])); m = np.zeros((H, W), np.float32); cv2.polylines(m, [np.int32(P * 16)], True, 1., max(1, round(4 * E)), cv2.LINE_AA, 4); ln = ln + (m[..., None] + .5 * cv2.GaussianBlur(m, (0, 0), 9 * E)[..., None]) * (AZ * 2.4 + CI * .5) * q
    return destello(tenue(ln, .4), 1.2, .08)

# ================================================================ 5. El núcleo propone, y amanece
def viste05(o, t):
    """De noche a la mañana: la ventana se llena de cielo, la luna se vuelve sol bajo y las luces de la ciudad se apagan."""
    m = o.m; k = float(paso(46.9, 48.9, t)); o.gan = {'noche': 1 - .75 * k, 'luna': np.array((1, 1, 1)) * (1 - k) + np.array((9.0, 5.2, 2.7)) * k, 'canto': np.array((1, 1, 1)) * (1 - k) + np.array((3.0, 2.3, 1.7)) * k, 'colgante': 1 - .5 * k, 'lampara': 1 - .6 * k, 'cielo': 1 + 5 * k}; o.antes = None
    if k > 0:
        if not hasattr(o, 'cielo'):
            y = np.linspace(0, 1, m.a.alto, dtype=np.float32)[:, None]; ve = _f(m.VENT) if hasattr(m, 'VENT') else _f(m.a.z > 5); n_ = 2 * max(1, round(9 * ESCALA)) + 1; ve = cv2.medianBlur((ve > .5).astype(np.uint8), n_).astype(np.float32); ve = cv2.GaussianBlur(cv2.erode(ve, np.ones((max(1, round(9 * ESCALA)),) * 2)), (0, 0), 8 * ESCALA); ve = ve * (1 - np.clip(m.M, 0, 1));          # lo de adelante está fuera de foco: el borde también
            q = np.clip((y - .02) / .52, 0, 1); g = np.stack([mz(.17, .95, q ** 1.3), mz(.22, .52, q ** 1.2), mz(.36, .30, q)], -1); sol = np.exp(-(((np.linspace(0, 1, m.a.ancho, dtype=np.float32)[None] - .23) / .16) ** 2 + ((y - .47) / .22) ** 2))[..., None] * np.float32((2.6, 1.25, .42)); o.cielo = _f((g * .85 + sol) * ve[..., None])
        o.antes = lambda lin, p: lin + o.cielo * np.float32(k * .62)
def toma_05(t):
    o = obra(5); viste05(o, t); s = clave(t, (39.9, .03), (40.8, .45), (42.2, 1.45), (45.7, 4.85), (47.0, 5.45), (49.8, 5.98)); v = clave(t, (39.9, .5, .43, 1.28), (41.8, .5, .47, 1.03), (45.0, .5, .49, 1.10), (47.0, .5, .50, 1.42), (49.8, .5, .50, 1.22)); return nitida(recorta(o(s % 8, (o.m.REC * clave(t, (39.9, -2.2), (49.8, 2.2)), 0, 0)), v), v[2], .5)

# ================================================================ 6. El futuro
NIEB = np.array((1.0, 1.02, 1.06), np.float32) * 1.30
def nubes(t, esc=1.):
    """Textura de niebla que avanza, en 0..1, a baja resolución y ampliada."""
    if 'nub' not in _o: g = np.random.default_rng(12); q = [cv2.GaussianBlur(np.tile(g.random((64, 128)).astype(np.float32), (3, 3)), (0, 0), s)[64:128, 128:256] for s in (9, 4.5, 2.2)]; _o['nub'] = [(k - k.mean()) / k.std() for k in q]
    o = 0; h, w = 90, 160; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    for k, (n, a) in enumerate(zip(_o['nub'], (1, .55, .28))): o = o + a * cv2.remap(np.tile(n, (2, 2)), (x * .5 * esc + t * (2.2 + 1.7 * k)) % 128, (y * .5 * esc + 5 * k - t * .5) % 64, cv2.INTER_LINEAR)
    return cv2.resize(np.clip(.5 + o * .24, 0, 1), (W, H), interpolation=cv2.INTER_CUBIC)
def niebla(ln, z, t, dens, z0, tope=1., frente=0.):
    """Niebla por profundidad, con cuerpo: más espesa donde la textura es densa. frente: 0..1, la que ya está sobre la lente."""
    n = nubes(t); f = (1 - np.exp(-np.clip(np.minimum(cv2.medianBlur(_f(np.minimum(z, 200)), 5), 200) - z0, 0, None) * dens * (.45 + 1.1 * n))) * tope; f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), max(.6, 1.8 * E));         # la profundidad no trae el desenfoque: sin esto los bordes se dentellan
    f = 1 - (1 - f) * (1 - np.clip(frente * (1 + .9 * (n - .5) * 4 * frente * (1 - frente) * 1.6), 0, 1)); sol = np.exp(-(((XX - 1420) / 900) ** 2 + ((YY - 60) / 620) ** 2))[..., None]; c = NIEB * (.62 + .50 * n[..., None]) * (1 - .22 * (YY / 1080)[..., None]) * (1 - .10 * (1 - sol)) + sol * np.float32((.62, .46, .30)) * (.7 + .6 * n[..., None]); return ln * (1 - f[..., None]) + c * f[..., None]
def frente6(t): return clave(t, (49.0, .92), (50.0, .20), (51.2, .10), (51.72, .46), (52.2, .06), (55.4, .08), (56.6, .66), (57.3, .92), (58.2, 1.), (60, 1.))
def toma_6a(t):
    if HAY['nucleo']: p = placa('nucleo'); u = (t - 49) / 3.4; R = p.recorrido(1.6); lin, c = camara_viva(np.power(np.maximum(luz_nucleo(p, 30 + t) * 5, 0), 1.12) * .200, p, R * mz(1.4, -1.4, u), 0, 0); v = (.5, mz(.50, .49, u), mz(1.35, 1.10, u)); return niebla(nitida(recorta(lin, v), v[2], .4), mapa(c.z, v), t, clave(t, (49, .24), (50.6, .11), (52, .17)), 16., .92, frente6(t))
    o = obra(2); viste02(o, False); lin = o(2 + (t - 49), (o.m.RX * mz(1.6, -1.6, (t - 49) / 7), 0, 0)); v = clave(t, (49, .5, .5, 1.25), (57.5, .52, .51, 1.05)); ln = recorta(lin, v); vis = Vista(o.c, v); ln = monitores(ln, vis, [(P02[q], ui('banco', 1.5) if q != DER else ui('facturas', 3), .7) for q in (AGENTE, IZQ, DER)]); return niebla(ln, vis.z, t, clave(t, (49, .5), (51, .22), (56, .30)), 2.2, .94, frente6(t))
BR = f'{REN}/brazos' if len(glob.glob(f'{REN}/brazos/[0-9]*.exr')) >= 36 else f'{REN}/brazos_p'; _br = {}
PASOS = sorted(int(os.path.basename(f)[:4]) for f in glob.glob(f'{BR}/[0-9][0-9][0-9][0-9].exr'))
def _lee_brazo(k):
    if k not in _br:
        if len(_br) > 3: _br.pop(next(iter(_br)))
        _br[k] = cv2.resize(leer_capa(f'{BR}/{k:04d}.exr'), TAM, interpolation=cv2.INTER_CUBIC)
    return _br[k]
def brazos(q):
    """Capa de los brazos en el paso q (con decimales), siguiendo el movimiento entre los dos pasos vecinos que existan."""
    q = float(np.clip(q, PASOS[0], PASOS[-1])); a_ = max(k for k in PASOS if k <= q); b_ = min(k for k in PASOS if k >= q); return _lee_brazo(a_) if a_ == b_ else interpolar(_lee_brazo(a_), _lee_brazo(b_), (q - a_) / (b_ - a_))
def toma_6b(t):
    if not HAY['futuro']: return toma_6a(t)
    p = placa('futuro'); R = p.recorrido(.65); u = (t - 51.5) / 6; w = {'contraluz': np.array((1.12, 1.04, .92)), 'cielo': np.array((.92, .93, .95)), 'pieza': 1.0 + .4 * float(paso(54.4, 54.9, t)) + .15 * np.sin(TAU * t / 2)}; lin = p.mezcla({k: q for k, q in w.items() if k in p.luces}); mov = (R * mz(-1.2, 1.2, u), 0, R * .5 * u); lin, c = camara_viva(lin, p, *mov); ln = niebla(np.ascontiguousarray(lin), c.z, t, 0, 0) if False else lin; v = clave(t, (51.4, .488, .5, 1.03), (57.5, .528, .5, 1.17)); ln = niebla(recorta(lin, v), mapa(c.z, v), t, .115, 5.2, .93, 0.)
    if PASOS:
        a_ = brazos((t - 51.15) * 12); ox, oy, k = marco(v); d = p.focal * mov[0] * (1 / 4.7 - 1 / p.centro); ca = cv2.warpAffine(a_, np.float32([[k, 0, ox + d], [0, k, oy]]), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT); ca[..., :3] = ca[..., :3] * .95 + NIEB * .05 * ca[..., 3:]; ln = ln * (1 - ca[..., 3:]) + ca[..., :3]
    return niebla(destello(ln, 1.3, .06), np.zeros((H, W), np.float32), t, 0, 1, 1, frente6(t))

# ================================================================ Montaje
def funde(a_, b_, t, t0, t1, luz=0.): u = float(paso(t0, t1, t)); return a_ * (1 - u) + b_ * u + (np.sin(np.pi * u) * luz) * (AZ * 1.1 + CI * .3)
def abre(a_, b_, u, x, y):
    """La luz azul de algo que hay en (x, y) crece hasta llenar el cuadro, y adentro ya está el plano siguiente."""
    d = np.hypot(XX - x, YY - y) / 1100; m = np.clip((u * 1.9 - d) / .4, 0, 1)[..., None]; return a_ * (1 - m) + b_ * m + np.exp(-((d - u * 1.9 + .2) / .18) ** 2)[..., None] * np.sin(np.pi * u) * (AZ * .9 + CI * .25)
def azul_a_pantalla(t): u = float(paso(20.0, 20.45, t)); return abre(toma_cerca(t), toma_3(t), u, 1180, 520)
def filo(a_, b_, t, t0, t1, inclina=.12):
    """Barrido con una línea de luz: a la izquierda ya está el plano nuevo."""
    u = np.clip((t - t0) / (t1 - t0), 0, 1); x = mz(-200, 2120, u ** .9); d = (XX - x) + (YY - 540) * inclina; g = np.exp(-(d / 3.) ** 2) * 3.2 + np.exp(-np.abs(d) / 22) * .32 + np.exp(-np.abs(d) / 150) * .10; m = np.clip(-d / 3 + .5, 0, 1)[..., None]; return a_ * (1 - m) + b_ * m + g[..., None] * (AZ * 1.1 + CI * .3)
PLANOS = [  # (desde, función, obras y placas que usa)
    (0, toma_1a, (2,)), (C1, toma_1c, (1,)), (C2, toma_1d, (1,)), (C3, toma_2, (1, 'nucleo')), (17.95, toma_cerca, ('cerca', 5)), (20.0, azul_a_pantalla, ('cerca', 5, 2)), (20.45, toma_3, (2,)),
    (30.0, toma_04, (4,)), (32.42, lambda t: abre(toma_04(t), toma_cotiza(t), float(paso(32.42, 32.80, t)), 1520, 560), (4, 2)), (32.80, toma_cotiza, (2,)), (35.0, lambda t: filo(toma_cotiza(t), toma_perchas(t), t, 35.0, 35.45), (2, 'perchas', 1)), (35.45, toma_perchas, ('perchas', 1)),
    (37.40, lambda t: abre(toma_perchas(t), toma_cerca(t, True), float(paso(37.40, 37.78, t)), 1480, 640), ('perchas', 1, 'cerca', 4)), (37.78, lambda t: toma_cerca(t, True), ('cerca', 4)), (40.05, lambda t: funde(toma_cerca(t, True), toma_05(t), t, 40.05, 40.75), ('cerca', 4, 5)), (40.75, toma_05, (5,)),
    (49.0, lambda t: funde(toma_05(t), toma_6a(t), t, 49.0, 49.6), (5, 'nucleo', 2)), (49.6, toma_6a, ('nucleo', 2)), (51.5, lambda t: funde(toma_6a(t), toma_6b(t), t, 51.5, 51.9), ('nucleo', 'futuro', 2)), (51.9, toma_6b, ('futuro', 2))]
def plano(t): return [p for p in PLANOS if t >= p[0] - 1e-6][-1]
def cuadro(k):
    """Cuadro k listo (uint8 sRGB)."""
    lin = plano(k / FPS)[1](k / FPS); return revelar(np.maximum(np.nan_to_num(lin, nan=0, posinf=60, neginf=0), 0).astype(np.float32), 0)
def carga(ks):
    q = {x for k in ks for x in plano(k / FPS)[2]}; u = set()
    for x in q:
        if isinstance(x, str): u |= {x} if HAY[x] else set()
        elif not (x == 5 and HAY['cerca'] and all(not 40 <= k / FPS < 50 for k in ks) or x == 4 and HAY['cerca'] and all(k / FPS > 37 for k in ks) or x == 1 and HAY['perchas'] and all(k / FPS > 30 for k in ks) or x == 2 and HAY['nucleo'] and HAY['futuro'] and all(k / FPS > 48 for k in ks)): u.add(x)
    for x in sorted(u, key=str): placa(x) if isinstance(x, str) else obra(x)
    return u
def obrero(cu, fi):
    while (q := cu.get()) is not None:
        try: k, r = q; x = cuadro(k); fi.put((k, guardar(x, r) if r else cv2.resize(x, (640, 360), interpolation=cv2.INTER_AREA)))
        except Exception: import traceback; fi.put((k, traceback.format_exc()))
def guardar(x, r): t = f'{r[:-4]}.{os.getpid()}{r[-4:]}'; cv2.imwrite(t, x[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1] if r.endswith('png') else [cv2.IMWRITE_JPEG_QUALITY, 95]); os.replace(t, r); return None
def lote(ks, rutas):
    from multiprocessing import get_context
    t0 = time.time(); u = carga(ks); cuadro(ks[0]); t1 = time.time(); print(f'carga {t1 - t0:.0f} s: {sorted(u, key=str)}; placas propias {[n for n in HAY if HAY[n]]}', flush=True); c = get_context('fork'); cu, fi = c.Queue(), c.Queue(); n = min(O.procesos, len(ks)); ps = [c.Process(target=obrero, args=(cu, fi), daemon=True) for _ in range(n)]; [p.start() for p in ps]; [cu.put(q) for q in zip(ks, rutas)]; [cu.put(None) for _ in ps]; r = {}
    while len(r) < len(ks):
        try: k, x = fi.get(timeout=5)
        except Exception:
            if not any(p.is_alive() for p in ps): raise SystemExit('se murieron los procesos: ¿memoria?')
            continue
        if isinstance(x, str): print('cuadro', k, x); [p.terminate() for p in ps]; raise SystemExit(1)
        r[k] = x
    print(f'{len(ks)} cuadros en {time.time() - t1:.0f} s', flush=True); return r
if __name__ == '__main__':
    if O.tira:
        a_, b_, n = O.tira; ks = sorted({int(round(x * FPS)) for x in np.linspace(a_, b_, int(n))}); r = lote(ks, [None] * len(ks)); fs = []
        for k in ks: x = r[k].copy(); cv2.putText(x, f'{k / FPS:.2f}', (8, 24), 0, .7, (0, 0, 0), 4); cv2.putText(x, f'{k / FPS:.2f}', (8, 24), 0, .7, (255, 255, 255), 2); fs.append(x)
        while len(fs) % 3: fs.append(fs[-1] * 0)
        s = O.salida or f'{REN}/tira-{a_:g}-{b_:g}.jpg'; cv2.imwrite(s, np.vstack([np.hstack(fs[i:i + 3]) for i in range(0, len(fs), 3)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); print(s)
    else:
        d = O.salida or f'{REN}/cuadros' + ('' if O.escala == 1 else f'-{round(O.escala * 100):03d}'); os.makedirs(d, exist_ok=True); e = 'png' if O.escala == 1 else 'jpg'; ks = [k for k in range(*O.rango[:2], O.cada) if O.rehacer or not os.path.exists(f'{d}/{k:04d}.{e}')]
        if ks: lote(ks, [f'{d}/{k:04d}.{e}' for k in ks])
