"""Obra 05, Propone. De noche, en una sala vacía, miles de partículas dispersas giran, se juntan y forman una pieza de vidrio nueva.
Dos placas de Cycles con la misma cámara (mesa sola y mesa con la pieza) y las partículas dibujadas encima con profundidad."""
import os, sys, copy; AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(AQUI, '..', 'shared')]
from comp import *; from comp import _f; import forma
EXPOSICION = 1.0; POSTER = 118; D = os.path.join(RENDERS, 'scene-05'); pr = os.environ.get('PRUEBA'); q = '' if os.path.exists(f'{D}/placa-pieza.exr') and os.path.exists(f'{D}/placa-sola.exr') and not pr else '-p'
a = Placa(f'{D}/placa-sola{q}.exr', f'{D}/camara-sola{q}.json'); b = Placa(f'{D}/placa-pieza{q}.exr', f'{D}/camara-pieza{q}.json'); H, W = a.alto, a.ancho
_in = np.zeros((H, W), bool); _in[round(H * .035):, round(W * .245):round(W * .755)] = True; b.z = _f(np.where(_in, b.z, a.z)); M = b.mascara('pieza'); UP = np.clip(cv2.GaussianBlur(np.where(M > .5, b.mundo[..., 2], 0), (0, 0), 1.5) / np.maximum(cv2.GaussianBlur((M > .5).astype(np.float32), (0, 0), 1.5), 1e-3) / forma.ALTO, 0, 1)
MESA = (np.abs(a.mundo[..., 2]) < .004) & (a.z < 5); espejo = copy.copy(a); espejo.z = _z = np.where(MESA, LEJOS, 0).astype(np.float32)
BORDE = _f(np.clip((np.linspace(0, 1, W) - .25) / .10, 0, 1) * np.clip((.75 - np.linspace(0, 1, W)) / .10, 0, 1))[None] * _f(np.clip((np.linspace(0, 1, H) - .035) / .05, 0, 1))[:, None]
FRES = _r = np.clip((a.z - 1.0) / 1.2, 0, 1)[..., None] * .11 + .04
suave = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); mas = lambda x: np.clip(x, 0, 1) ** 3 * (np.clip(x, 0, 1) * (np.clip(x, 0, 1) * 6 - 15) + 10)

r = np.random.default_rng(5); K = 15000; th, u = r.uniform(0, 2 * np.pi, K * 3), r.uniform(.01, .99, K * 3); k = r.random(K * 3) < forma.radio(u) / .075; th, u = th[k][:K], u[k][:K]; K = len(u)
G = forma.piel(th, u); G[:, :2] *= 1.012; G[:, 2] += .0004
# tres enjambres separados (lo que sabe cada área) alrededor de un centro vacío; cada uno termina en un lóbulo
R3 = r.integers(0, 3, K); _c = np.array([(-.45, .02, .235), (.42, .16, .27), (.04, .78, .335)])[R3]; _e = np.array([(.110, .12, .058), (.105, .13, .062), (.18, .13, .050)])[R3]; _n = r.normal(0, 1, (K, 3)); _n *= (.35 + .65 * r.random((K, 1)) ** .5)
S = _c + _e * _n; S[:, 2] += .22 * (S[:, 0] - _c[:, 0]) * np.array((1, -1, .6))[R3] + .030 * np.sin(S[:, 0] * 16 + S[:, 1] * 9); _l = r.random(K) < .05; S[_l] = np.stack([r.uniform(-.75, .75, _l.sum()), r.uniform(-.3, .9, _l.sum()), r.uniform(.04, .52, _l.sum())], 1); S[:, 2] = np.clip(S[:, 2], .015, .62)
DF = r.uniform(0, 2 * np.pi, (K, 3)); DA = r.uniform(.006, .030, (K, 1)); DK = r.integers(1, 3, (K, 3)); azar = r.random(K); siempre = r.random(K) < .42; vuelta = np.where(r.random(K) < .75, 1., 0.) * 2 * np.pi
ambar = r.random(K) < np.array((.86, .30, .62))[R3]; C0 = np.where(ambar[:, None], np.array(color_lineal('#FF9A30')) * 1.2, np.array((.95, .93, .90))); C1 = np.array(AZUL) * 1.1 + np.array(CIAN) * .35
RAD = .00075 + .0011 * r.random(K) ** 3; FZ = np.where(ambar, 1.9, 1.1) * (.30 + 1.4 * r.random(K) ** 3)
T0, D0 = .75 + 1.35 * u + .65 * azar, 1.65; T1, D1 = 5.95 + .45 * (1 - u) + .55 * azar, 1.75      # llegan de abajo hacia arriba; se sueltan de arriba hacia abajo

def nube(t):
    """Posición y avance (0 dispersa, 1 en la pieza) de cada partícula en el segundo t. Cierra en 8 s."""
    sube = mas((t - T0) / D0); baja = suave((t - T1) / D1); antes = 1 - suave((t + 8 - T1) / D1); e = np.clip(sube - baja + antes, 0, 1); s = S + DA * np.sin(2 * np.pi * DK * t / 8 + DF); x = s + (G - s) * e[:, None]
    g = vuelta * (1 - e) * np.where((t > T1) | (antes > 0), -1, 1); c, n = np.cos(g), np.sin(g); return np.stack([x[:, 0] * c - x[:, 1] * n, x[:, 0] * n + x[:, 1] * c, x[:, 2] + .035 * np.sin(np.pi * e) * np.sin(DF[:, 0])], 1), e
aparece = lambda t, v: suave((t - 3.05 - 1.30 * v) / .75) * (1 - suave((t - 5.80 - .45 * (1 - v)) / .55))

# la ciudad respira: cada grupo de ventanas sube y baja a su ritmo, y por la avenida pasan luces de autos
_v = np.random.default_rng(4); VENT = (a.z > 5) & (a.mundo[..., 1] > 5.5); _n = lambda q: (lambda g: _f(np.clip((g - g.mean()) / (g.std() * 2.2), -1, 1)))(cv2.resize(cv2.GaussianBlur(_v.random((23, 40)).astype(np.float32), (0, 0), q), (W, H), interpolation=cv2.INTER_CUBIC)); _F, _F2 = _n(.8), _n(.8)
def CIUDAD(i): return _f(np.where(VENT, 1 + .22 * _F * np.sin(2 * np.pi * fase(i)) + .22 * _F2 * np.sin(2 * np.pi * (2 * fase(i) + .2)) + .05 * np.sin(2 * np.pi * (3 * fase(i) + .6)), 1))
AUTOS = [(x, d, z, c) for x, d, z, c in zip(np.linspace(0, 1, 9) + _v.uniform(-.05, .05, 9), _v.choice((-1, 1), 9), _v.uniform(-.40, -.10, 9), _v.random(9))]

REC = a.recorrido(1.3, 1.46)
def SIN(c, mv):
    """La vista movida con la profundidad de la mesa sola: el vidrio no tapa las partículas que tiene detrás."""
    d = copy.copy(c); d.z = np.where(c.mover(M, True) > .5, LEJOS, c.z).astype(np.float32); return d

def cuadro(i):
    t = fase(i) * 8; m = M * aparece(t, UP); V = np.linspace(0, 1, 12); mg = float(np.mean([aparece(t, v) for v in V])); m = (np.where(M > .02, m, mg * (1 - M)) * BORDE)[..., None]
    luz = float(suave((t - 3.7) / 1.1) * (1 - suave((t - 5.75) / .7))); x, e = nube(t); en = float(e.mean()); cerca = float(np.exp(-(np.linalg.norm(x - (0, 0, .15), axis=1) / .22) ** 2).mean())
    res = lambda k, f0=0: np.sin(2 * np.pi * (k * fase(i) + f0)); w = {'noche': .55 * CIUDAD(i), 'luna': 1 + .16 * res(1), 'canto': 1 + .10 * res(1, .3), 'colgante': 1 + .06 * res(2, .6), 'nube': (np.array((1, .95, .9)) * (1 - en) + np.array((.35, .62, 1.5)) * en) * (.10 + 1.3 * cerca) * (1 - .75 * mg)}
    fondo = a.mezcla(w)
    for x0, d, z, c in AUTOS:                          # luces lejanas que cruzan detrás de las sillas y los marcos
        xa = ((x0 + d * fase(i)) % 1 - .5) * 7.4; puntos(fondo, a, [(xa, 6.1, z)], np.array((1, .80, .55)) if d > 0 else np.array((1, .17, .07)), .016, (.35 + .45 * c) * np.clip((3.7 - abs(xa)) * 3, 0, 1) * 4, foco=(1.42, .0156))
    o = fondo * (1 - m) + b.mezcla({**w, 'nucleo': .10 * mg + .42 * luz * (.92 + .08 * np.sin(2 * np.pi * t / 2))}) * m
    # la cámara orbita muy poco: paralaje real entre la pieza, las sillas y la ciudad
    f = 2 * np.pi * fase(i); mv = dict(dx=REC * np.sin(f), dy=REC * .30 * np.sin(f + 1.2), dz=REC * .8 * (1 - np.cos(f)) / 2, foco_z=1.46); v1 = float(suave((mg - .25) / .5))
    if v1 < 1: o0, c = camara_viva(o, a, **mv)
    if v1 > 0: o1, c1 = camara_viva(o, b, **mv); o, c = (o1, c1) if v1 == 1 else (o0 * (1 - v1) + o1 * v1, c)
    else: o = o0
    esp = copy.copy(c); esp.z = np.where(c.mover(MESA.astype(np.float32), True) > .5, LEJOS, 0).astype(np.float32); vista = c if v1 < 1 else SIN(c, mv)
    ref = np.zeros_like(o); ee = e[:, None]; BL = np.array((.90, .93, 1.)) * .9; col = np.where(ee < .55, C0 + (BL - C0) * suave(ee / .55), BL + (C1 - BL) * suave((ee - .55) / .4))        # ámbar, blanco, azul: sin pasar por rosa
    f0 = FZ * np.where(siempre, 1, suave((e - .04) / .3)) * (1 - .55 * e ** 3) * (1 - np.where(azar < .03, .55, .997) * aparece(t, u)) * (1 + .5 * np.sin(2 * np.pi * DK[:, 0] * t / 2 + DF[:, 1]))
    x, x0_, x1_ = x, nube((t - 1 / 24) % 8)[0], nube((t + 1 / 24) % 8)[0]; Z = np.array((1, 1, -1)); puntos(o, vista, x, col, RAD, f0, foco=(1.42, .0156), antes=x0_, despues=x1_); puntos(ref, esp, x * Z, col, RAD * 1.5, f0, foco=(1.42, .0156), antes=x0_ * Z, despues=x1_ * Z)
    s = W / 2000; o += cv2.GaussianBlur(ref, (0, 0), 2.2 * s, sigmaY=7 * s) * FRES
    destello(o, 1.2, .07); return encuadre(o)
