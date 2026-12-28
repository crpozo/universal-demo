"""Obra 06, Toda la empresa: amanece; los pulsos corren de la ciudad y de las mesas hacia la azotea, donde despierta un pabellón nuevo."""
import os, sys, json
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(os.path.dirname(A), 'shared'), os.path.join(os.path.dirname(A), 'scene-01')]
from comp import *
import red, vida, papeles
R = os.path.join(estilo.RENDERS, 'scene-06'); S = os.environ.get('PLACA', '' if os.path.exists(f'{R}/placa.exr') else '_p')
p = Placa(f'{R}/placa{S}.exr', f'{R}/camara{S}.json'); EXPOSICION = -.15; POSTER = 118; TAU = 2 * np.pi; G = red.GRUPOS
SOL = np.array([1.86, 1.76, 1.42]); CIELO = np.array([.37, .43, .56]); APARTE = {'sol_a': 0, 'sol_b': 0}
NIEBLA = 1 - np.exp(-np.clip(np.minimum(p.z, 1500) - 138, 0, None) / 330); NIEBLA = np.clip(NIEBLA, 0, .80)[..., None].astype(np.float32); BRUMA = np.array([.56, .50, .47], np.float32)
SOL_A, SOL_B = p.luces['sol_a'], p.luces['sol_b']; q = np.load(f'{R}/sol{S}.npz'); RX = p.recorrido(1.5); autos = papeles.Junto(vida.Autos(0), vida.Autos(1)); autos.trans = 0.
pint = papeles.Pintor(autos, {'vista': p.vista, 'proyeccion': p.proy, 'ancho': p.ancho, 'alto': p.alto}, p.z, None, q); agua = vida.Agua(p, p.mascara('agua')); ARBOLES = p.mascara('arboles')
escalon = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
RED = json.load(open(f'{R}/nodos.json')); NODOS = np.array(RED['nodos'], float); FN = np.array(RED['fases']); LLEGA = np.array(RED['llegadas'], float); ARCOS = [(np.array(a['p']), a['fase'], a['grosor'], a['llega']) for a in RED['arcos']]

# Ventanas de la ciudad: cada una tiene su azar, sacado de su sitio en el mundo; unas siguen encendidas y otras se prenden o se apagan.
M = p.mundo; _c = [np.floor(M[..., i] / d) for i, d in ((0, 5.2), (1, 5.2), (2, 3.7))]; _h = lambda a, b, c, d: (lambda x: x - np.floor(x))(np.sin(_c[0] * a + _c[1] * b + _c[2] * c + d) * 43758.5453)
AZAR, TURNO = _h(12.98, 78.23, 37.72, .3).astype(np.float32), _h(39.34, 11.13, 83.15, 1.7).astype(np.float32); FIJAS = AZAR < .50; PISO = np.clip((M[..., 2] - red.PODIO) / red.ALTURA, 0, 3).astype(np.float32); SEDE = (np.abs(M[..., 0]) < 14.5) & (np.abs(M[..., 1] + 2) < 12)
def ventanas(f):
    u = (f - TURNO) % 1; w = escalon(0, .035, u) * (1 - escalon(.55, .60, u)); return np.where(FIJAS, 1.15, .06 + 1.35 * w).astype(np.float32)

def pulso(x): x = x % 1; return np.maximum(np.exp(-((x - .16) / np.where(x < .16, .05, .17)) ** 2), np.exp(-((x - 1.16) / .05) ** 2))
def fuerza_arco(n, f, q): s = np.linspace(0, 1, n); return 2.2 + 7.5 * pulso(2 * f - s + q)
def despierta(f, a): return escalon(a, a + .20, f) * (1 - escalon(.86, .985, f))

def pesos(f):
    w = {f'flujo_{j:02d}': np.array([.9, .95, 1.]) * (.20 + .62 * max(0, np.cos(TAU * (2 * f - j / G))) ** 1.6) for j in range(G)}
    w['pabellon'] = np.array([1.75, 1.32, .66]) * (.42 + .85 * despierta(f, .12) + .05 * np.sin(TAU * 3 * f)); w['filo_a'] = .10 + .24 * despierta(f, .10); w['filo_b'] = .10 + .24 * despierta(f, .20)
    w['pisos'] = np.where(SEDE, 1.05 + .28 * np.exp(-(((2 * f - .30 - np.floor(PISO) * .14 + .5) % 1 - .5) / .13) ** 2), 1.05).astype(np.float32); w['pantallas'] = 1.1 + .25 * np.sin(TAU * 3 * f) * np.sin(TAU * 2 * f + 1); w['ciudad'] = ventanas(f); return w
LUZ = pint.calibrar(SOL_A * SOL, p.mezcla({**APARTE, **{k: v for k, v in pesos(.5).items() if not k.startswith('flujo')}, 'cielo': CIELO}), p.albedo)

def cuadro(i):
    f = fase(i); n = .5 - .5 * np.cos(TAU * (f - .1)); k = np.float32(.5 - .5 * np.cos(TAU * f)); som = pint.sombra(f)
    lin = p.mezcla({**APARTE, **pesos(f), 'cielo': CIELO * (1 + .07 * n)}); lin += (SOL_A * (1 - k) + SOL_B * k) * (1 - .9 * som[..., None]) * (SOL * (1.06 - .20 * n)).astype(np.float32); lin = agua(lin, f)
    v = pulso(2 * f + FN); iluminar(lin, p, NODOS, AZUL, 1.0, 1.5 + 3 * v, alcance=8); vaiven(lin, ARBOLES, .9 * p.ancho / 2000, f, p)
    lin *= 1 - NIEBLA; lin += NIEBLA * BRUMA; lin, c = camara_viva(lin, p, RX * np.sin(TAU * f), .35 * RX * np.sin(TAU * f + 1.2), .5 * RX * np.sin(TAU * f - .7))
    poner(lin, pint.capa(f, c, np.full_like(c.z, 1e9), pasadas=6)); b, r = autos.v[0].faros(f); puntos(lin, c, b, (1, .86, .62), .18, 2.6); puntos(lin, c, r, (1, .06, .03), .16, 1.3)
    d = 1 / N
    for P, q, r, _ in ARCOS: trazo(lin, c, P, AZUL, r, fuerza_arco(len(P), f, q), nucleo=(.13, .46, 1), halo=.09, halo_r=7, cubre=.8, antes=(P, fuerza_arco(len(P), f - d, q)), despues=(P, fuerza_arco(len(P), f + d, q)))
    puntos(lin, c, NODOS, AZUL, .50 + .14 * v, 3.5 + 7 * v, cubre=.8); puntos(lin, c, NODOS, CIAN, .21, 3 + 7 * v)
    puntos(lin, c, LLEGA, AZUL, .22, 4, cubre=.7)
    np.power(lin * 5.0, 1.26, out=lin); lin *= .186; y = lin @ np.array([.2126, .7152, .0722], np.float32); t = (y / (y + .22))[..., None]; lin *= np.array([.93, .99, 1.12], np.float32) * (1 - t) + np.array([1.05, 1.0, .90], np.float32) * t      # contraste, sombras frías y luces doradas
    destello(lin, 1.3, .06); return encuadre(lin)

if __name__ == '__main__':
    for i in sys.argv[1:] or ['0', '110']: ver(cuadro(int(i)), f'{R}/cuadro_{i}.jpg', EXPOSICION)
