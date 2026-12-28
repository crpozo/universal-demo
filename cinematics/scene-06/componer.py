"""Obra 06, Toda la empresa: los pulsos convergen de la ciudad y los pisos hacia la azotea, donde una pieza nueva se enciende nivel por nivel."""
import os, sys, json
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(os.path.dirname(A), 'shared'), os.path.join(os.path.dirname(A), 'scene-01')]
from comp import *
import red, vida, papeles
R = os.path.join(estilo.RENDERS, 'scene-06'); S = os.environ.get('PLACA', '' if os.path.exists(f'{R}/placa.exr') else '_p')
p = Placa(f'{R}/placa{S}.exr', f'{R}/camara{S}.json'); EXPOSICION = -.3; POSTER = 118; TAU = 2 * np.pi; G = red.GRUPOS
SOL = np.array([2.2, 1.6, 1.15]); MEZCLA = {'sol_a': 0, 'sol_b': 0, 'cielo': np.array([.50, .52, .60]), 'ciudad': .8, 'pantallas': 1.0}
NIEBLA = 1 - np.exp(-np.clip(np.minimum(p.z, 1500) - 135, 0, None) / 420); NIEBLA = np.clip(NIEBLA, 0, .72)[..., None].astype(np.float32); BRUMA = np.array([.60, .43, .34], np.float32)
SOL_A, SOL_B = p.luces['sol_a'], p.luces['sol_b']; q = np.load(f'{R}/sol{S}.npz'); RX = p.recorrido(1.5); autos = papeles.Junto(vida.Autos(0), vida.Autos(1)); autos.trans = 0.
pint = papeles.Pintor(autos, {'vista': p.vista, 'proyeccion': p.proy, 'ancho': p.ancho, 'alto': p.alto}, p.z, None, q); agua = vida.Agua(p, p.mascara('agua')); LUZ = pint.calibrar(SOL_A * SOL, p.mezcla({**MEZCLA, **{n: 0 for n in p.nombres if n.startswith(('flujo', 'nuevo'))}}), p.albedo)
escalon = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
g = np.random.default_rng(6); n = 70; ch = dict(a=g.uniform(0, TAU, n), r=g.uniform(2.2, 4.6, n), t=g.uniform(0, 1, n), v=g.integers(1, 3, n), s=g.uniform(.5, 1, n))

RED = json.load(open(f'{R}/nodos.json')); NODOS = np.array(RED['nodos'], float); ESQ = np.array(RED['esquinas'], float); ARCOS = [(np.array(a['p']), a['fase'], a['grosor'], a['llega']) for a in RED['arcos']]
def pulso(x): x = x % 1; return np.maximum(np.exp(-((x - .16) / np.where(x < .16, .05, .17)) ** 2), np.exp(-((x - 1.16) / .05) ** 2))
def fuerza_arco(n, f, q): s = np.linspace(0, 1, n); return (1.1 + 7.5 * pulso(2 * f - s + q)) * np.clip(s / .02, .3, 1)
def crece(f, k): return escalon(.14 + .05 * k, .22 + .05 * k, f) * (1 - escalon(.84 + .010 * (red.NIVELES - k), .93 + .008 * (red.NIVELES - k), f))

def pesos(f):
    w = {}
    for j in range(G):
        x = (2 * f - j / G) % 1; c = max(np.exp(-((x - .16) / (.10 if x < .16 else .24)) ** 2), np.exp(-((x - 1.16) / .10) ** 2)); w[f'flujo_{j:02d}'] = .22 + 1.2 * c
    for k in range(red.NIVELES): w[f'nuevo_{k}'] = .03 + crece(f, k) * (1.7 + .25 * np.sin(TAU * (2 * f - k / red.NIVELES)))
    for k in range(red.PISOS): w[f'piso_{k}'] = 1.35 + .30 * np.exp(-(((2 * f - .30 - k * .14 + .5) % 1 - .5) / .13) ** 2)
    return w

def cuadro(i):
    f = fase(i); n = .5 - .5 * np.cos(TAU * (f - .1)); k = np.float32(.5 - .5 * np.cos(TAU * f)); som = pint.sombra(f); w = pesos(f)
    lin = p.mezcla({**MEZCLA, **w, 'cielo': MEZCLA['cielo'] * (1 + .06 * n)}); lin += (SOL_A * (1 - k) + SOL_B * k) * (1 - .9 * som[..., None]) * (SOL * (1.06 - .22 * n)).astype(np.float32); lin = agua(lin, f); iluminar(lin, p, np.vstack([NODOS, ESQ]), AZUL, 1.2, 3.0, alcance=9)
    lin *= 1 - NIEBLA; lin += NIEBLA * BRUMA; lin, c = camara_viva(lin, p, RX * np.sin(TAU * f), .35 * RX * np.sin(TAU * f + 1.2), .5 * RX * np.sin(TAU * f - .7))
    poner(lin, pint.capa(f, c, np.full_like(c.z, 1e9), pasadas=6)); b, r = autos.v[0].faros(f); puntos(lin, c, b, (1, .86, .62), .22, 3.2); puntos(lin, c, r, (1, .06, .03), .20, 1.6)
    for A, q, r, _ in ARCOS:
        d = .25 / N; trazo(lin, c, A, AZUL, r, fuerza_arco(len(A), f, q), nucleo=(.10, .42, 1), halo=.10, halo_r=7, cubre=.75, antes=(A, fuerza_arco(len(A), f - d * 4, q)), despues=(A, fuerza_arco(len(A), f + d * 4, q)))
    v = np.array([pulso(2 * f + q) for _, q, _, _ in ARCOS[:len(NODOS)]]); puntos(lin, c, NODOS, AZUL, .62 + .20 * v, 4 + 9 * v, cubre=.7); puntos(lin, c, NODOS, CIAN, .24, 3 + 8 * v)
    v = max(pulso(2 * f - 1 + q) for _, q, _, l in ARCOS if l); puntos(lin, c, ESQ, AZUL, .5 + .15 * v, 4 + 7 * v, cubre=.7); puntos(lin, c, ESQ, CIAN, .2, 3 + 6 * v)
    t = (ch['t'] + ch['v'] * f) % 1; a = ch['a'] + TAU * .35 * t; rr = ch['r'] * (1 - .45 * t); alto = red.NIVELES * red.SALTO + 1.5; viva = np.interp(f, [0, .12, .3, .82, .95, 1], [0, 0, 1, 1, 0, 0])
    puntos(lin, c, np.stack([red.CENTRO[0] + rr * np.cos(a), red.CENTRO[1] + rr * np.sin(a), red.AZOTEA + .8 + t * alto], 1), CIAN, .055, 5 * ch['s'] * np.sin(np.pi * t) ** .7 * viva)
    np.power(lin * 5.0, 1.14, out=lin); lin *= .2                    # un poco más de contraste que el AgX neutro
    destello(lin, 1.3, .07); return encuadre(lin)

if __name__ == '__main__':
    for i in sys.argv[1:] or ['0', '110']: ver(cuadro(int(i)), f'{R}/cuadro_{i}.jpg', EXPOSICION)
