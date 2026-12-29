#!/usr/bin/env python3
"""Imagen del comercial de 2:18. Usa el motor de la primera película (promo/pelicula.py) y sus placas, con la luz de acento en teal.

  comercial.py A B [--escala .5] [--cada N] [--rehacer] [--procesos 4] [--salida dir]    cuadros A..B-1 a cuadros/ o cuadros-050/
  comercial.py --tira t0 t1 n [--capa]                                                   hoja de contactos en tmp/ (--capa: con los gráficos)
  comercial.py --en t1 t2 ... [--capa]                                                   lo mismo, en segundos sueltos

Los tiempos salen de tiempos.json (linea.py): los planos y lo que pasa en ellos se enganchan a palabras de la locución. Los textos fijos van en
graficos.html; aquí solo se pegan las etiquetas que siguen a personas. Qué usa cada plano: PLANOS.md."""
import argparse, json, os, sys, glob, time
a = argparse.ArgumentParser(); a.add_argument('rango', type=int, nargs='*'); a.add_argument('--escala', type=float, default=1); a.add_argument('--tira', type=float, nargs=3); a.add_argument('--en', type=float, nargs='*'); a.add_argument('--capa', action='store_true'); a.add_argument('--procesos', type=int, default=4); a.add_argument('--rehacer', action='store_true'); a.add_argument('--salida'); a.add_argument('--cada', type=int, default=1); a.add_argument('--libres', nargs='*', help='adelanta en canon/ los planos que no dependen de la voz, con un 20 %% de más'); OP = a.parse_args()
A = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(f'{A}/../../..'); os.environ['COMP_ESCALA'] = str(OP.escala); sys.path.insert(0, f'{RAIZ}/promo')
import pelicula as P
from pelicula import *
A = os.path.dirname(os.path.abspath(__file__)); P.O.procesos = OP.procesos; _f = P._f; REN = P.REN; G = f'{A}/graficos'
TI = json.load(open(f'{A}/tiempos.json')); FR = TI['frases']; PL = dict(TI['planos']); NP = [n for n, _ in TI['planos']]; NF = round(TI['duracion'] * FPS)
fin = lambda n: PL[NP[NP.index(n) + 1]] if n != NP[-1] else TI['duracion']
pal = lambda f, w, k=0: [q[1] for q in FR[f]['palabras'] if q[0] == w][k]

# ================================================================ Teal: la luz de acento de este video
TL, CL = np.array((.040, .47, .385), np.float32), np.array((.40, .95, .84), np.float32); P.AZ, P.CI = TL, CL
UNI = np.float32((.085, .62, .52)); ACENTO = ('flujo', 'nucleo', 'onda', 'barrido', 'falta', 'trazo')
def tinta(p, comp=True):
    """Cambia a teal los grupos de acento de una placa. comp: descuenta el tinte azulado que pelicula.py aplica a esos grupos."""
    for n in p.nombres:
        if n.startswith(ACENTO): c = UNI / np.float32((.55, .85, 1.25)) * .85 if comp and not n.startswith('nucleo') else UNI; L = p.luces[n]; L[:] = L.max(-1, keepdims=True) * c
    return p
def archivo(n):
    for d in (A, REN):
        for s in ('', '_p'):
            r = f'{d}/{n}{s}.exr'
            if os.path.exists(r):
                for c in (f'{d}/{n}_camara{s}.json', f'{d}/{n}{s}_camara.json', f'{d}/{n}_camara.json'):
                    if os.path.exists(c): return r, c
def placa(n):
    if n not in P._o: P._o[n] = tinta(Placa(*archivo(n)))
    return P._o[n]
def menos_hojas(o, deja=(.42, .22)):
    """Menos papeles en el aire que en la primera película: no deben tapar etiquetas ni textos."""
    for h, d in zip((o.m.hojas, o.m.cerca.v), deja):
        def m(f, f0=h.malla, d=d): Q, Nn, op = f0(f); return Q, Nn, op * (np.random.default_rng(8).random(len(op)) < d)
        h.malla = m
def obra(n):
    if n not in P._o: o = P._o[n] = P.Obra(n); [tinta(x, False) for x in {id(x): x for x in vars(o.m).values() if isinstance(x, Placa)}.values()]; n == 1 and menos_hojas(o)
    return P._o[n]
def color(lin, satura=1., tinte=(1, 1, 1)):
    """Quita color a todo menos a la luz teal."""
    if satura >= .999: return lin * np.float32(tinte)
    y = (lin @ np.float32((.21, .72, .07)))[..., None]; t = np.clip((np.minimum(lin[..., 1:2], lin[..., 2:]) / np.maximum(lin[..., :1], 1e-4) - 2.0) / 1.6, 0, 1); return lin * t + ((y + (lin - y) * np.float32(satura)) * np.float32(tinte)) * (1 - t)
_ch = P.charla
def charla(*a_, **k): q = _ch(*a_, **k).astype(np.float32); m = np.clip((q[..., :1] - q[..., 2:] - 60) / 160, 0, 1); return (q * (1 - m) + np.float32((141, 151, 80)) * m).astype(np.uint8)
P.placa, P.obra, P.color, P.charla, P.archivo = placa, obra, color, charla, archivo
HAY = {n: bool(archivo(n)) for n in ('nucleo', 'cerca', 'perchas', 'futuro', 'telefono', 'telefono_b', 'maquina', 'bodega', 'papeles', 'conversa')}; P.HAY.update(HAY)
DAT = {n: json.load(open(f'{A}/{n}_datos.json')) for n in HAY if os.path.exists(f'{A}/{n}_datos.json')}

# ================================================================ Piezas comunes
SP = []                                                                           # etiquetas del cuadro en curso: (nombre, x, y, escala, opacidad) en pixeles de 1920
def etiqueta(n):
    if ('e', n) not in P._o: q = cv2.imread(f'{G}/etiquetas/{n}.png', -1).astype(np.float32); q[..., :3] = q[..., 2::-1] * (q[..., 3:] / 255); P._o['e', n] = q
    return P._o['e', n]
def pega(x):
    """Etiquetas sobre la imagen ya revelada. (x, y) es la punta de abajo."""
    for n, px, py, e, op in SP:
        if op <= .01: continue
        q = etiqueta(n); k = e * E / 2; h, w = q.shape[0] * k, q.shape[1] * k
        if k < .6: q = cv2.resize(q, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); k = w / q.shape[1]
        x0, y0 = px * E - w / 2, py * E - h; a0, b0 = int(np.floor(y0)), int(np.floor(x0)); H_, W_ = int(np.ceil(h)) + 2, int(np.ceil(w)) + 2; q = cv2.warpAffine(q, np.float32([[k, 0, x0 - b0], [0, k, y0 - a0]]), (W_, H_), flags=cv2.INTER_LINEAR); u0, v0, u1, v1 = max(0, a0), max(0, b0), min(H, a0 + H_), min(W, b0 + W_)
        if u1 <= u0 or v1 <= v0: continue
        q = q[u0 - a0:u1 - a0, v0 - b0:v1 - b0] * op; z = x[u0:u1, v0:v1].astype(np.float32); x[u0:u1, v0:v1] = np.clip(z * (1 - q[..., 3:] / 255) + q[..., :3] + .5, 0, 255).astype(np.uint8)
    return x
def cabezas():
    """Dónde está la cabeza de cada persona sentada: frente a su monitor (n x 3)."""
    if 'cab' not in P._o:
        c = []
        for q in P.P01:
            m = q.mean(0); e, f = q[1] - q[0], q[3] - q[0]; n = np.cross(e, f); n /= np.linalg.norm(n); x = m + n * .68; x[2] = 1.20
            if all(np.hypot(*(x - y)[:2]) > .75 for y in c): c.append(x)
        P._o['cab'] = np.array(c)
    return P._o['cab']
def firme(lin, g=1.12, k=.200): return np.power(np.maximum(lin * 5, 0), g) * k
def limpia(p, pesos, v, dx=0., dy=0., dz=0., rec=.6, g=1.12, filo_=.4):
    """Una placa propia, con su cámara y su recorte. dx, dy y dz van en recorridos (de -1.5 a 1.5)."""
    R = p.recorrido(rec); lin, c = camara_viva(p.mezcla({k: np.array(np.broadcast_to(q, (p.alto, p.ancho, 3)), np.float32) if np.ndim(q) == 3 else q for k, q in pesos.items() if k in p.luces}, 0.), p, R * dx, R * dy, R * dz, maximo=R * 2.0, borde=12); return nitida(recorta(firme(lin, g), v), v[2], filo_), c
def falta(n):
    """Hueco de una placa que todavía no llega: solo para la maqueta."""
    q = np.full((H, W, 3), .05, np.float32) * (1.4 - (YY / 1080)[..., None]); m = np.zeros((H, W), np.uint8); cv2.putText(m, f'PLACA {n.upper()}', (round(1180 * E), round(560 * E)), 0, 1.5 * E, 255, max(1, round(3 * E)), cv2.LINE_AA); return (q + (m / 255.)[..., None] * .25).astype(np.float32)
def hoja_img(n, t):
    fs = P._o.setdefault(('hs', n), sorted(glob.glob(f'{G}/{n}/*.jpg'))); k = round(t * FPS); i = max([j for j, f in enumerate(fs) if int(os.path.basename(f)[:4]) <= k] or [0]); return cv2.imread(fs[i])
def movil_img(t):
    r = f'{G}/movil/{round(t * FPS):04d}.jpg'; return cv2.imread(r) if os.path.exists(r) else cv2.imread(sorted(glob.glob(f'{G}/movil/*.jpg'))[0])

# ================================================================ 1. La pregunta
def va(u): return clave(u, (0, .5, .515, 1.06), (7, .5, .510, 1.12))              # encuadre de apertura: el cierre repite exactamente este movimiento
ABRE = 4.35                                                                         # segundo en que el alejamiento llega a ese encuadre
def aleja(t):
    """Empieza en la isla de adelante y descubre la oficina entera; llega frenando y sigue con el movimiento de va()."""
    if t >= ABRE: return va(t - ABRE)
    c, u = np.array((*HEROE_V, 2.75 + .10 * min(t, 1.)), float), float(np.clip((t - .95) / (ABRE - .95), 0, 1)); u = u * u * u * (u * (u * 6 - 15) + 10); f = va(0); z = np.exp(mz(np.log(c[2]), np.log(f[2]), u)); w = (1 / z - 1 / c[2]) / (1 / f[2] - 1 / c[2]) if u > 0 else 0.; return np.array((mz(c[0], f[0], w), mz(c[1], f[1], w), z))
HEROE_V = (.485, .735)
def oficina(t, brillo=1.35):
    o = obra(1); R = o.m.RX; o.gan = {}; v = aleja(t); _, ln = P.base01(t, 1.5 + t * .8, v, (R * mz(-.8, .8, t / 9), 0, 0), satura=.40, brillo=brillo); return destello(tenue(firme(ln * np.float32(1.62), 1.20, .200), .16), 1.2, .08), Vista(o.c, v)
ANCHO_E = 330.                                                                      # ancho de la etiqueta a escala 1
def elegidos(n=13):
    """Quiénes llevan etiqueta: las que caben sin pisarse en el encuadre abierto. La primera es la de la apertura. (posición, escala)"""
    if 'eleg' not in P._o:
        c = placa('nucleo') if HAY['nucleo'] else obra(1).m.p; q = cabezas(); vis = Vista(c, va(0)); xy, z = vis.proyectar(q + (0, 0, .14)); xy = xy / E; esc = np.clip(16.5 / z, .84, 1.22); h = int(np.argmin(np.hypot(xy[:, 0] - 960, xy[:, 1] - 900))); orden = [h] + [int(i) for i in np.argsort(z) if i != h]; el = []
        for i in orden:
            x, y, w = *xy[i], ANCHO_E * esc[i]
            if len(el) < n and w / 2 + 20 < x < 1900 - w / 2 and y > 90 and all(abs(x - xy[k, 0]) > (w + ANCHO_E * esc[k]) / 2 + 14 or abs(y - xy[k, 1]) > 78 for k in el): el.append(i)
        P._o['eleg'] = [(q[i], float(esc[i])) for i in el]
    return P._o['eleg']
def expertos(vis, t):
    el = elegidos(); xy, z = vis.proyectar(np.array([q for q, _ in el]) + (0, 0, .14)); xy = xy / E; a_, b_ = pal('F1', 'todos') + .1, ABRE - .75; c_ = pal('F1', 'menos'); s = 1 - float(paso(PL['1b'] - .05, PL['1b'] + .30, t)); g = np.r_[0, 1 + np.random.default_rng(3).permutation(len(el) - 1)]
    for i in np.argsort(-z):
        on = .22 if i == 0 else mz(a_, b_, (g[i] - 1) / (len(el) - 2)); e = el[i][1] * (vis.k and (1.45 / el[i][1] if i == 0 else 1.) ** float(1 - paso(1., ABRE, t))); u = float(np.clip((t - on) / .20, 0, 1)); v = t >= c_; p = np.sin(np.pi * np.clip((t - c_) / .22, 0, 1)) if v else np.sin(np.pi * u) * 1.1
        SP.append(('duda' if v else 'experto', xy[i, 0], xy[i, 1], e * (1 + .13 * p) * (.7 + .3 * u), u * s))
def t1a(t): ln, vis = oficina(t); expertos(vis, t); return ln
def t1b(t): ln, vis = oficina(t); expertos(vis, t); return ln * np.float32(1 - .25 * paso(PL['1b'], PL['1b'] + .8, t))
def t1c(t):
    u = (t - PL['1c']) / (fin('1c') - PL['1c']); o = obra(2); R = o.m.RX; P.viste02(o, True); lin = o(1.2 + u * 5, (R * mz(-1.4, 1.4, u), 0, 0)); v = (mz(.54, .57, u), .57, mz(1.5, 1.66, u)); ln = recorta(color(lin, .22, (.97, 1., 1.03)), v); ln = borrosa(ln, 8) * np.float32(1.5); return destello(borrosa(monitores(ln, Vista(o.c, v), [(P.P02[P.AGENTE], charla(t, 1), 1.4), (P.P02[P.DER], charla(t, 2), 1.3), (P.P02[P.IZQ], charla(t, 3), 1.3)]), 6), 1.2, .08)
def t1d(t): u = (t - PL['1d']) / (fin('1d') - PL['1d']); return P.toma_2(14.80 + 3.1 * u)
def t1e(t):
    k = [PL['1e'], pal('F4', 'vendas') - .12, pal('F4', 'encuentres') - .12]
    if t < k[1]: return papeles(t, (.62, .52, 1.55 + .10 * (t - k[0])), .3 * (t - k[0]))
    if t < k[2]: return telefono(t, 'telefono', 0, (.58, .5, 1.10 + .06 * (t - k[1])), -.4 + .5 * (t - k[1]))
    return maquina(t, (.60, .47, 1.32 + .05 * (t - k[2])), -.6 + .35 * (t - k[2]))

# ================================================================ 2. Las facturas
def isla(u): return clave(u, (0, .455, .705, 1.86), (1, .448, .690, 2.02))
def tres():
    """Las personas de la isla de adelante; se etiquetan las tres que se ven mejor."""
    if 'tres' not in P._o: q = cabezas(); d = np.hypot(*(q[:, :2] - (.5, -3.6)).T); P._o['tres'] = q[np.argsort(d)[:4]]
    return P._o['tres']
def pone_horas(vis, t, entra, cambia=None):
    xy, z = vis.proyectar(tres() + (0, 0, .14)); xy = xy / E; o = np.argsort(xy[:, 1])[-3:]
    for j, i in enumerate(o[np.argsort(xy[o, 0])]): u = float(np.clip((t - entra - .28 * j) / .25, 0, 1)); v = 0. if cambia is None else float(paso(cambia + .1 * j, cambia + .1 * j + .15, t)); SP.append(('h2', *xy[i], 1.2 * (.7 + .3 * u), u * (1 - v))); SP.append(('h1', *xy[i], 1.2, u * v))
def t2a(t):
    u = (t - PL['2a']) / 7; o = obra(1); R = o.m.RX; v = isla(u); _, ln = P.base01(t, 3 + (t - PL['2a']) * .8, v, (R * mz(-1.2, 1.2, u), 0, 0), satura=.62, brillo=1.1); pone_horas(Vista(o.c, v), t, pal('F5', 'dos') - .1); return destello(tenue(firme(ln * np.float32(1.75), 1.15, .200), .12), 1.2, .08)
def impresas(ln, vis, lista, blanco=(.965, .955, .93)):
    """Imprime en las hojas siguiendo su curva: multiplica la luz que ya reciben, así conservan sombras y dobleces. lista: (rejilla de filas x columnas x 3,
    de abajo hacia arriba; imagen)."""
    for q, im in lista:
        f, c = q.shape[:2]; xy = vis.proyectar(q.reshape(-1, 3))[0].reshape(f, c, 2); an = np.linalg.norm(xy[-1, -1] - xy[-1, 0]); k = an / im.shape[1]
        if k < .95: im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        h, w = im.shape[:2]; x0, y0 = np.floor(xy.reshape(-1, 2).min(0)).astype(int) - 2; x1, y1 = np.ceil(xy.reshape(-1, 2).max(0)).astype(int) + 3; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 - x0 < 4 or y1 - y0 < 4: continue
        mx = np.full((y1 - y0, x1 - x0), -1, np.float32); my = mx.copy(); X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
        for i in range(f - 1):
            for j in range(c - 1):
                p = np.float32([xy[i, j], xy[i, j + 1], xy[i + 1, j + 1], xy[i + 1, j]]); a0, b0 = np.maximum(np.floor(p.min(0)).astype(int) - (x0, y0), 0); a1, b1 = np.ceil(p.max(0)).astype(int) + 1 - (x0, y0)
                if a1 <= a0 or b1 <= b0 or a0 >= x1 - x0 or b0 >= y1 - y0: continue
                M = cv2.getPerspectiveTransform(p, np.float32([[j, i], [j + 1, i], [j + 1, i + 1], [j, i + 1]])); Xs, Ys = X[b0:b1, a0:a1], Y[b0:b1, a0:a1]; d = M[2, 0] * Xs + M[2, 1] * Ys + M[2, 2]; u = (M[0, 0] * Xs + M[0, 1] * Ys + M[0, 2]) / d; v = (M[1, 0] * Xs + M[1, 1] * Ys + M[1, 2]) / d; e = .02
                on = (u >= j - e) & (u <= j + 1 + e) & (v >= i - e) & (v <= i + 1 + e); mx[b0:b1, a0:a1][on] = u[on] / (c - 1) * w - .5; my[b0:b1, a0:a1][on] = (1 - v[on] / (f - 1)) * h - .5
        m = cv2.GaussianBlur((mx > -1).astype(np.float32), (0, 0), .7)[..., None]; t = cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[..., ::-1].astype(np.float32) / 255; t = np.where(t <= .04045, t / 12.92, ((t + .055) / 1.055) ** 2.4) / np.float32(blanco); z = ln[y0:y1, x0:x1]; ln[y0:y1, x0:x1] = z * (1 - m) + z * t.astype(np.float32) * m
    return ln
def papeles(t, v, dx, desenfoque=0., marca=0., limpias=False, barre=None):
    if not HAY['papeles']: return falta('papeles')
    p = placa('papeles'); ln, c = limpia(p, {'clave': np.array((1.05, 1., .93)) * .74, 'ambiente': .80, 'relleno': .8, 'lampara': .30, 'marca': TL * 1.1 * marca if barre is None else _f(np.repeat((marca * .8 + 2.4 * np.exp(-((np.linspace(0, 1, TAM[0], dtype=np.float32) - barre) / .055) ** 2) + .5 * np.exp(-np.clip(barre - np.linspace(0, 1, TAM[0], dtype=np.float32), 0, 9) / .16) * (np.linspace(0, 1, TAM[0], dtype=np.float32) < barre))[None, :, None], TAM[1], 0)) * TL}, v, dx); D = DAT.get('papeles', {}).get('metros', {}); vis = Vista(c, v); ln = impresas(np.array(ln), vis, [(np.array(D[n + '_rejilla']), hoja_img(n, -1 if limpias else t)) for n in ('pedido', 'factura') if n in D]); P._o['pv'] = vis; return borrosa(ln, desenfoque)
def t2b(t): u = (t - PL['2b']) / (fin('2b') - PL['2b']); return papeles(t, (mz(.52, .56, u), mz(.52, .50, u), mz(1.04, 1.14, u)), mz(-1.2, 1.2, u), 5., limpias=True)
def t2c(t):
    """La revisión recorre las dos hojas; luego aparecen las cantidades y el trazo que las compara."""
    a_ = PL['2c']; u = (t - a_) / (fin('2c') - a_); k = pal('F7', 'sesenta') + .15; b_ = pal('F7', 'automatizamos') - .1; x = float(clave(t, (b_, .30), (pal('F7', 'si') - .1, 1.12))) if b_ < t < pal('F7', 'si') + .1 else -1.
    ln = papeles(t, (mz(.505, .515, u), mz(.50, .485, u), mz(1.06, 1.12, u)), mz(-1, 1, u), float(clave(t, (a_, 5), (a_ + .5, 0))), float(paso(k - .4, k, t)), barre=x); D = DAT.get('papeles', {}).get('metros', {})
    if t > k and 'pedido' in D:                                                    # el trazo que une las dos cantidades
        w = lambda n, x, y: (lambda q: q[0] * (1 - x) * (1 - y) + q[1] * x * (1 - y) + q[2] * x * y + q[3] * (1 - x) * y)(np.array(D[n])); p0, p1 = w('pedido', .97, .665) + (0, 0, .004), w('factura', .72, .665) + (0, 0, .004); s = np.linspace(0, float(paso(k, k + .45, t)), 60)[:, None]; R = p0 + (p1 - p0) * s; R[:, 2] += .03 * np.sin(np.pi * s[:, 0]); trazo(ln, P._o['pv'], R, TL, .0021, np.full(60, 3.4), nucleo=CL, halo=.12, halo_r=6, cubre=.9)
    return destello(ln, 1.2, .05)
def t2n(t):
    """El aviso que recibe el cliente, antes de pagar: el teléfono al centro, de mañana."""
    a_ = PL['2n']; u = (t - a_) / (fin('2n') - a_); return telefono(t, 'telefono', 1, clave(u, (0, .676, .485, 1.52), (.28, .680, .475, 1.60), (1, .680, .47, 1.67)), mz(-.8, .8, u), brillo=2.3)
def noc(t, v, dx, lin=None):
    """La oficina en orden, con el núcleo."""
    p = placa('nucleo'); lin = P.luz_nucleo(p, 30 + t) if lin is None else lin; R = p.recorrido(1.2); lin, c = camara_viva(firme(lin), p, R * dx, 0, 0); return nitida(recorta(lin, v), v[2], .5), Vista(c, v)
def t2d(t): u = (t - PL['2d']) / (fin('2d') - PL['2d']); ln, vis = noc(t, (.448, .775, mz(2.22, 2.12, u)), mz(-1, 1, u)); pone_horas(vis, t, PL['2d'] - 1, pal('F8', 'mitad')); return destello(ln, 1.2, .08)

# ================================================================ 3. El inventario
def bodega(t, v, dx, quieto=0., hueco=0., f=0.):
    if not HAY['bodega']: return falta('bodega')
    ln, c = limpia(placa('bodega'), {'clave': np.array((1.04, 1., .95)), 'ambiente': 1., 'relleno': 1., 'quieto': np.array((.85, .95, 1.1)) * quieto, 'hueco': TL * 3. * hueco}, v, dx); return borrosa(ln, f)
def t3a(t): u = (t - PL['3a']) / (fin('3a') - PL['3a']); return bodega(t, (mz(.33, .37, u), mz(.66, .63, u), mz(1.60, 1.44, u)), mz(1.2, -1.2, u), .9)
def t3b(t): u = (t - PL['3b']) / (fin('3b') - PL['3b']); return P.toma_perchas(35.42 + 1.95 * min(1, u * 1.05))
def t3c(t): u = (t - PL['3c']) / (fin('3c') - PL['3c']); return bodega(t, (.5, .475, mz(1.05, 1.10, u)), mz(-1.2, 1.2, u), .35, float(paso(pal('F10', 'recomendamos') - .2, pal('F10', 'recomendamos') + .5, t)))

# ================================================================ 4. Las ventas
def telefono(t, n, dia, v, dx, brillo=None, f=0., tinta_=None):
    """dia: 0 de noche, 1 de mañana. La luz de la mesa hace el cambio, no solo el reloj."""
    n = n if HAY[n] else 'telefono'
    if not HAY[n]: return falta('telefono')
    d = float(dia); brillo = mz(1.7, 2.2, d) if brillo is None else brillo; tinta_ = mz(1.3, 1.35, d) if tinta_ is None else tinta_; p = placa(n); w = {'noche': np.float32((.9, .95, 1.1)) * (1 - d), 'lampara': np.float32((1.05, .93, .78)) * (1 - d) ** 1.5 * .95, 'manana': np.float32((1.12, .98, .82)) * d ** 1.3, 'cielo': .95 * d, 'relleno': .3 + .7 * d, 'pantalla': np.float32((.92, .97, 1.)) * mz(1.7, .55, d)}
    ln, c = limpia(p, w, v, dx, rec=.5, g=1.08); q = np.array(DAT[n]['metros']['pantalla']); m = np.clip(mapa(c.mover(p.mascaras['pantalla']), v) * 1.15, 0, 1)[..., None]; ln = np.array(destello(borrosa(ln, f), 1.2, .06)); a0 = np.array(ln)
    monitores(ln, Vista(c, v), [(q, (255 * (movil_img(t) / 255.) ** tinta_).astype(np.uint8), brillo)], .004); return a0 * (1 - m) + ln * m          # la pantalla va después del resplandor: así el texto queda negro y no gris
def t4a(t): u = (t - PL['4a']) / (fin('4a') - PL['4a']); return telefono(t, 'telefono_b', 0, clave(u, (0, .50, .51, 1.06), (.35, .525, .485, 1.24), (1, .570, .425, 1.72)), mz(-1.2, 1.2, u))
def t4b(t): a_ = PL['4b']; u = (t - a_) / (fin('4b') - a_); return telefono(t, 'telefono_b', paso(a_ + .0, a_ + .7, t), clave(u, (0, .570, .425, 1.72), (.5, .535, .47, 1.26), (1, .54, .46, 1.32)), mz(1.2, .4, u))
def t4c(t):
    a_, c = PL['4c'], FR['F12']['entra'] - .2
    if t < c: u = (t - a_) / (c - a_); return telefono(t, 'telefono', 0, (mz(.60, .61, u), mz(.40, .39, u), mz(1.42, 1.55, u)), mz(-1, 1, u))
    u = (t - c) / (fin('4c') - c); return telefono(t, 'telefono_b', 1, (mz(.585, .592, u), mz(.42, .41, u), mz(2.0, 2.2, u)), mz(-.6, .6, u))
def t4d(t): a_ = PL['4d']; u = (t - a_) / (fin('4d') - a_); return telefono(t, 'telefono', 0, clave(u, (0, .54, .50, 1.05), (.35, .55, .46, 1.12), (1, .565, .47, 1.24)), mz(-1.3, 1.3, u))
def t4e(t):
    """El local cierra: es una placa sin gente y las luces se apagan en tres golpes. Queda la última claridad de la tarde."""
    a_ = PL['4e']; n = 'bodega' if HAY['bodega'] else 'perchas'; p = placa(n); u = (t - a_) / (fin('4e') - a_); k = lambda x0: float(paso(a_ + x0, a_ + x0 + .10, t)); luz = 1 - .40 * k(.45) - .34 * k(.80) - .26 * k(1.15); X = np.linspace(0, 1, TAM[0], dtype=np.float32)[None, :, None]; lado = 1 - .5 * k(.45) * np.clip(X * 1.6 - .3, 0, 1) * (1 - k(1.15))
    ln, _ = limpia(p, {'clave': np.float32((1., .90, .74)) * luz * lado * .9 + np.float32((.10, .055, .04)), 'ambiente': np.float32((1., .92, .82)) * .75 * luz + np.float32((.10, .13, .21)), 'relleno': .25 + .5 * luz}, (.5, mz(.5, .49, u), mz(1.04, 1.12, u)), mz(-.9, .9, u)); return destello(ln, 1.1, .06)
def t4f(t): a_ = PL['4f']; u = (t - a_) / (fin('4f') - a_); return telefono(t, 'telefono', 0, (mz(.60, .605, u), .42, mz(1.38, 1.48, u)), mz(-.8, .8, u))

# ================================================================ 5. Los nuevos ingresos
def maquina(t, v, dx, sensor=.5, alerta=0., f=0.):
    if not HAY['maquina']: return falta('maquina')
    al = alerta * (.55 + .45 * np.sin(TAU * 1.5 * t)); p = placa('maquina'); ln, c = limpia(p, {'clave': np.array((1.04, 1., .95)) * (1 - .42 * alerta), 'cielo': 1 - .40 * alerta, 'relleno': 1., 'sensor': (TL * 3.2 * (1 - alerta) + np.float32((1., .28, .03)) * 2.6 * alerta) * sensor, 'alerta': 1.05 * al, 'calma': TL * 2.2 * (1 - alerta)}, v, dx)
    if alerta > .01 and 'vibra' in p.mascaras:                                   # el motor tiembla uno o dos pixeles: se ve antes de que se entienda
        m = mapa(cv2.GaussianBlur(c.mover(p.mascaras['vibra']), (0, 0), 1.2), v)[..., None]; q = 1.5 * E * v[2] * alerta; ln = ln * (1 - m) + cv2.warpAffine(ln, np.float32([[1, 0, q * np.sin(t * 143)], [0, 1, q * .8 * np.sin(t * 171 + 1)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * m
    return destello(borrosa(ln, f), 1.1, .08)
def t5a(t): u = (t - PL['5a']) / (fin('5a') - PL['5a']); return maquina(t, (mz(.5, .53, u), .5, mz(1.03, 1.16, u)), mz(-1.3, 1.3, u), .25)
def t5b(t): a_ = PL['5b']; u = (t - a_) / (fin('5b') - a_); f = pal('F16', 'detectamos') - .2; return maquina(t, (mz(.54, .56, u), mz(.43, .42, u), mz(1.38, 1.52, u)), mz(-1.1, 1.1, u), .45 + .55 * np.sin(np.pi * t * 1.25) ** 8, float(paso(f + .2, f + .55, t)))
def t5c(t): a_ = PL['5c']; u = (t - a_) / (fin('5c') - a_); return telefono(t, 'telefono', 1, (mz(.56, .575, u), mz(.44, .43, u), mz(1.16, 1.30, u)), mz(-1, 1, u))
def t5d(t): u = (t - PL['5d']) / (fin('5d') - PL['5d']); return maquina(t, (mz(.53, .50, u), .5, mz(1.16, 1.05, u)), mz(1.2, -1.2, u), .4, 0., 2.5)

# ================================================================ 6. El cierre
def hoja_cuaderno(p):
    """Rejilla de la página derecha del cuaderno, en metros, con la curva real de la placa (de abajo hacia arriba)."""
    if 'cuad' not in P._o:
        X, Y = np.meshgrid(np.linspace(.004, .134, 11), np.linspace(-.330, -.126, 11)); Z = np.full(X.shape, .7294); m = p.mundo
        for _ in range(3):
            xy, _z = p.proyectar(np.stack([X, Y, Z], -1).reshape(-1, 3)); q = m[np.clip(xy[:, 1].round().astype(int), 0, p.alto - 1), np.clip(xy[:, 0].round().astype(int), 0, p.ancho - 1), 2].reshape(X.shape); Z = np.where((q > .7255) & (q < .7325), q, .7294)          # lo que tapa la mano no cuenta
        P._o['cuad'] = np.stack([X, Y, cv2.GaussianBlur(Z.astype(np.float32), (3, 3), 0)], -1)
    return P._o['cuad']
def nota_img(t):
    fs = P._o.setdefault('nota', sorted(glob.glob(f'{G}/nota/*.png'))); k = round(t * FPS); i = max([j for j, f in enumerate(fs) if int(os.path.basename(f)[:4]) <= k] or [0]); q = cv2.imread(fs[i], -1).astype(np.float32); a = q[..., 3:] / 255; return (q[..., :3] * a + 255 * (1 - a)).clip(0, 255).astype(np.uint8)
def t6a(t):
    """Escuchar: la cámara baja al cuaderno mientras se anota lo que cuenta el cliente."""
    a_ = PL['6a']; u = (t - a_) / (fin('6a') - a_); q = pal('F18', 'quita') - .5; e = pal('F18', 'crecer') + .6; v = clave(t, (a_, .50, .50, 1.03), (q - 1.2, .492, .52, 1.16), (q + .5, .455, .60, 1.72), (e, .452, .612, 1.90), (fin('6a') + 1, .452, .612, 1.98)); p = placa('conversa')
    ln, c = limpia(p, {'clave': np.array((1.08, .98, .85)), 'cielo': 1., 'ambiente': 1., 'relleno': 1., 'acento': TL * 1.2}, v, mz(-1.1, 1.1, u), rec=.45)
    if t > q - .1:
        vis = Vista(c, v); R = hoja_cuaderno(p); o = impresas(np.array(ln), vis, [(R, nota_img(t))], (1, 1, 1)); xy, z = vis.proyectar(R.reshape(-1, 3)); A_ = np.c_[xy, np.ones(len(xy))]; pl = np.linalg.lstsq(A_, 1 / z, rcond=None)[0]; zq = 1 / np.maximum(pl[0] * (P._x + .5) + pl[1] * (P._y + .5) + pl[2], 1e-6)
        m = cv2.GaussianBlur(cv2.erode((vis.z > zq - .006).astype(np.float32), np.ones((3, 3), np.uint8)), (0, 0), 1.4 * E)[..., None]; ln = ln * (1 - m) + o * m                                                         # la mano y la manga quedan delante de la tinta
        es = max(float(paso(x - .62, x - .45, t) * (1 - paso(x + .02, x + .20, t))) for x in (pal('F18', 'quita') - .05, pal('F18', 'tiempo') + .10, pal('F18', 'impidiendo') - .15, pal('F18', 'crecer') + .05))                    # escribe, y la línea queda
        if es > .01: g_ = cv2.GaussianBlur(mapa(c.mover(p.mascaras['personas']), v), (0, 0), 2.2 * E)[..., None] * np.clip((XX / 1920 - .02) / .2, 0, 1)[..., None]; q_ = 5.5 * E * es; ln = ln * (1 - g_) + cv2.warpAffine(ln, np.float32([[1, 0, q_ * (.7 * np.sin(t * 21) + .5 * np.sin(t * 34 + 1))], [0, 1, q_ * (.8 * np.sin(t * 27 + 2) + .4 * np.sin(t * 39))]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * g_      # la mano se mueve apenas mientras se escribe
    return destello(ln, 1.2, .06)
def t6b(t): u = (t - PL['6b']) / (fin('6b') - PL['6b']); return P.toma_cerca(18.0 + 2.0 * u)
def t6c(t): u = t - PL['6c']; ln, _ = noc(t, clave(u, (0, .5, .515, 1.06), (16, .5, .510, 1.13)), mz(-.8, .8, u / 16)); return destello(ln, 1.3, .08)

FUN = {n: globals()['t' + n] for n in NP if 't' + n in globals()}; FUN['6d'] = t6c
USA = {'2n': ('telefono',), '1a': (1,), '1b': (1,), '1c': (2,), '1d': (1, 'nucleo'), '1e': ('papeles', 'telefono', 'maquina'), '2a': (1,), '2b': ('papeles',), '2c': ('papeles',), '2d': ('nucleo',), '3a': ('bodega',), '3b': ('perchas',), '3c': ('bodega',), '4a': ('telefono_b',), '4b': ('telefono_b',), '4c': ('telefono', 'telefono_b'), '4d': ('telefono',), '4e': ('bodega', 'perchas'), '4f': ('telefono',), '5a': ('maquina',), '5b': ('maquina',), '5c': ('telefono',), '5d': ('maquina',), '6a': ('conversa',), '6b': ('cerca',), '6c': ('nucleo',), '6d': ('nucleo',)}
# Los planos LIBRES no dependen de ninguna palabra, solo de cuándo empiezan. Se calculan siempre sobre la misma línea de tiempo (canon.json, la de
# la primera maqueta) y se guardan por plano en canon/. Si cambia la voz, sus cuadros se reutilizan corridos y solo se rehacen los demás.
LIBRES = ('1c', '1d', '2b', '3a', '3b', '4e', '5a', '5d', '6b', '6c', '6d')
if not os.path.exists(f'{A}/canon.json'): json.dump(TI, open(f'{A}/canon.json', 'w'), ensure_ascii=False)
CA = json.load(open(f'{A}/canon.json')); REAL, CANON = (TI, FR, PL, NP), (CA, CA['frases'], dict(CA['planos']), [n for n, _ in CA['planos']])
def usa(q): global TI, FR, PL, NP; TI, FR, PL, NP = q
def dura(q, n): m = q[3]; b = '6d' if n == '6c' else n; return (q[2][m[m.index(b) + 1]] if b != m[-1] else q[0]['duracion']) - q[2][n]
LIBRES = tuple(n for n in LIBRES if n == '6d' and dura(REAL, '6c') <= 1.2 * dura(CANON, '6c') or n != '6d' and n in CANON[2] and dura(REAL, n) <= 1.2 * dura(CANON, n))              # si se alarga más de un 20 %, el movimiento se quedaría corto
def saca(n, t):
    """El plano n en el segundo t de la película."""
    if n not in LIBRES: return FUN[n](t)
    b = '6c' if n == '6d' else n; t = CANON[2][b] + t - PL[b]                        # el final es un solo movimiento
    try: usa(CANON); return FUN[n](t)
    finally: usa(REAL)
def suelto(k):
    """Si el cuadro k es de un plano libre y no cae en un fundido, su nombre en canon/."""
    t = k / FPS; n = cual(t); b = '6c' if n == '6d' else n; return f'{b}/{round((t - PL[b]) * FPS):04d}.png' if n in LIBRES and not (cruce(n) and t < PL[n] + cruce(n)) else None
def cual(t): return [n for n in NP if t >= PL[n] - 1e-4][-1]
def cruce(n):
    """Paso de un plano al siguiente: casi todo es corte; solo se funde donde cambia el tiempo o el ánimo."""
    return {'1c': .4, '1d': .35, '6a': .6, '6b': .5, '6c': .6}.get(n, 0)
def cuadro(k):
    if isinstance(k, tuple): SP.clear(); n, j = k; usa(CANON); return revelar(np.maximum(np.nan_to_num(FUN[n](PL[n] + j / FPS), nan=0, posinf=60, neginf=0), 0).astype(np.float32), 0)
    SP.clear(); t = k / FPS; n = cual(t); ln = saca(n, t); d = cruce(n)
    if d and t < PL[n] + d: m = NP[NP.index(n) - 1]; u = float(paso(PL[n], PL[n] + d, t)); q = list(SP); ln = saca(m, t) * (1 - u) + ln * u; SP[:] = q
    x = revelar(np.maximum(np.nan_to_num(ln, nan=0, posinf=60, neginf=0), 0).astype(np.float32), 0); x = pega(np.array(x))
    return con_capa(x, k) if OP.capa else x
def con_capa(x, k):
    r = f'{G}/capa/{k:04d}.png'
    if not os.path.exists(r): return x
    q = cv2.imread(r, -1).astype(np.float32); al = q[..., 3:] / 255; q = np.dstack([q[..., 2::-1] * al, al]); q = cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA) if W != 1920 else q; return np.clip(x * (1 - q[..., 3:]) + q[..., :3] + .5, 0, 255).astype(np.uint8)
def carga(ks):
    u = set()
    for k in ks:
        if isinstance(k, tuple): u |= set(USA[k[0]]); continue
        n = cual(k / FPS); u |= {x for q in [n] + ([NP[NP.index(n) - 1]] if cruce(n) and k / FPS < PL[n] + 1 else []) for x in USA[q]}
    for x in sorted(u, key=str):
        if isinstance(x, str): HAY[x] and placa(x)
        else: obra(x)
    return u
P.cuadro, P.carga = cuadro, carga
if __name__ == '__main__':
    if OP.libres is not None:
        for n in OP.libres or [q for q in LIBRES if q != '6d']:
            q = CANON[2]; i = NP.index(n); f = CA['duracion'] if n == '6c' else q[NP[i + 1]]; ks = [(n, j) for j in range(round(cruce(n) * FPS), int(np.ceil((f - q[n]) * 1.2 * FPS)))]; ks = [k for k in ks if OP.rehacer or not os.path.exists(f'{A}/canon/{n}/{k[1]:04d}.png')]; os.makedirs(f'{A}/canon/{n}', exist_ok=True); print(n, len(ks), flush=True); ks and P.lote(ks, [f'{A}/canon/{n}/{j:04d}.png' for _, j in ks])
    elif OP.tira or OP.en:
        ks = sorted({int(round(x * FPS)) for x in (np.linspace(OP.tira[0], OP.tira[1], int(OP.tira[2])) if OP.tira else OP.en)}); r = P.lote(ks, [None] * len(ks)); fs = []
        for k in ks: x = r[k].copy(); [cv2.putText(x, f'{cual(k / FPS)} {k / FPS:.2f}', (8, 350), 0, .6, c, g) for c, g in (((0, 0, 0), 4), ((255, 255, 255), 1))]; fs.append(x)
        while len(fs) % 3: fs.append(fs[-1] * 0)
        s = OP.salida or f'{A}/tmp/tira.jpg'; cv2.imwrite(s, np.vstack([np.hstack(fs[i:i + 3]) for i in range(0, len(fs), 3)])[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 90]); print(s)
    else:
        d = OP.salida or f'{A}/cuadros' + ('' if OP.escala == 1 else f'-{round(OP.escala * 100):03d}'); os.makedirs(d, exist_ok=True); ks = [k for k in range(OP.rango[0], min(OP.rango[1], NF)) if k % OP.cada == 0]; e = 'png' if OP.escala == 1 else 'jpg'; ks = [k for k in ks if OP.rehacer or not os.path.exists(f'{d}/{k:04d}.{e}')]; ca = {k: suelto(k) for k in ks} if OP.escala == 1 and not OP.salida else {}
        def enlaza(k):
            f, g_ = f'{d}/{k:04d}.{e}', f'{A}/canon/{ca[k]}'
            if os.path.exists(f): os.remove(f)
            os.link(g_, f)
        if not OP.rehacer: ya = [k for k in ks if ca.get(k) and os.path.exists(f'{A}/canon/{ca[k]}')]; [enlaza(k) for k in ya]; ks = [k for k in ks if k not in set(ya)]; ya and print(f'{len(ya)} cuadros reutilizados')
        if ks:
            for k in ks: ca.get(k) and os.makedirs(os.path.dirname(f'{A}/canon/{ca[k]}'), exist_ok=True)
            P.lote(ks, [f'{A}/canon/{ca[k]}' if ca.get(k) else f'{d}/{k:04d}.{e}' for k in ks]); [enlaza(k) for k in ks if ca.get(k)]
