"""Obra 06, Toda la empresa: amanece; los pulsos corren de la ciudad y de las mesas hacia la azotea, donde despierta un pabellón nuevo."""
import os, sys, json
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(os.path.dirname(A), 'shared'), os.path.join(os.path.dirname(A), 'scene-01')]
from comp import *
import red, vida, papeles
R = os.path.join(estilo.RENDERS, 'scene-06'); S = os.environ.get('PLACA', '' if os.path.exists(f'{R}/placa.exr') else '_p')
p = Placa(f'{R}/placa{S}.exr', f'{R}/camara{S}.json'); EXPOSICION = -.27; POSTER = 118; TAU = 2 * np.pi; G = red.GRUPOS
SOL = np.array([1.86, 1.76, 1.42]); CIELO = np.array([.37, .43, .56]); APARTE = {'sol_a': 0, 'sol_b': 0}
NIEBLA = 1 - np.exp(-np.clip(np.minimum(p.z, 1500) - 145, 0, None) / 215); NIEBLA = np.clip(NIEBLA, 0, .84)[..., None].astype(np.float32); BRUMA = np.array([.62, .54, .485], np.float32)
SOL_A, SOL_B = p.luces['sol_a'], p.luces['sol_b']; q = np.load(f'{R}/sol{S}.npz'); RX = p.recorrido(.8); autos = papeles.Junto(vida.Autos(0), vida.Autos(1)); autos.trans = 0.
pint = papeles.Pintor(autos, {'vista': p.vista, 'proyeccion': p.proy, 'ancho': p.ancho, 'alto': p.alto}, p.z, None, q); agua = vida.Agua(p, p.mascara('agua')); ARBOLES = p.mascara('arboles')
escalon = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
RED = json.load(open(f'{R}/nodos.json')); NODOS = np.array(RED['nodos'], float); FN = np.array(RED['fases']); LLEGA = np.array(RED['llegadas'], float); ARCOS = [(np.array(a['p']), a['fase'], a['grosor'], a['llega']) for a in RED['arcos']]
def fila(P): return (p.proyectar(P)[0][:, 1] * 2000 / p.ancho - 22.5)                       # fila en el cuadro de 1080
def baja(P):
    """El museo recorta a 2,2:1 (filas 104 a 976): aplana el arco hasta que su cresta quede en la fila 150 o, si nace más arriba, apenas sobre su nodo."""
    u = np.hypot(*(P[:, :2] - P[0, :2]).T); u = np.clip(u / u[-1], 0, 1); recta = P[0, 2] + (P[-1, 2] - P[0, 2]) * u; tope = min(150., fila(P[[0, -1]]).min() - 5); Q = P.copy()
    for k in np.linspace(1, .12, 45):
        Q[:, 2] = recta + (P[:, 2] - recta) * k
        if fila(Q).min() >= tope: break
    return Q
ARCOS = [(baja(P), *r) for P, *r in ARCOS]

# Ventanas de la ciudad: cada mancha encendida de la placa es una ventana y tiene su propio azar; unas siguen encendidas y otras se prenden o se apagan.
M = p.mundo; _n, _v = cv2.connectedComponents((p.luces['ciudad'].max(-1) > .45).astype(np.uint8), connectivity=4); _v = np.where(_v > 0, _v, cv2.dilate(_v.astype(np.float32), np.ones((5, 5), np.uint8)).astype(np.int32)); _g = np.random.default_rng(6); _a, _t = _g.random(_n).astype(np.float32), _g.random(_n).astype(np.float32); _a[0] = -1
PISO = np.clip((M[..., 2] - red.PODIO) / red.ALTURA, 0, 3).astype(np.float32); SEDE = (np.abs(M[..., 0]) < 14.5) & (np.abs(M[..., 1] + 2) < 12)
def ventanas(f):
    u = (f - _t) % 1; w = escalon(0, .035, u) * (1 - escalon(.55, .60, u)); return np.where(_a < 0, .8, np.where(_a < .50, 1.15, .06 + 1.35 * w)).astype(np.float32)[_v]

def pulso(x): x = x % 1; return np.maximum(np.exp(-((x - .16) / np.where(x < .16, .05, .17)) ** 2), np.exp(-((x - 1.16) / .05) ** 2))
def fuerza_arco(n, f, q): s = np.linspace(0, 1, n); return 2.2 + 7.5 * pulso(2 * f - s + q)
def despierta(f, a): return escalon(a, a + .20, f) * (1 - escalon(.86, .985, f))

def pesos(f):
    w = {f'flujo_{j:02d}': np.array([.9, .95, 1.]) * (.20 + .62 * max(0, np.cos(TAU * (2 * f - j / G))) ** 1.6) for j in range(G)}
    w['pabellon'] = np.array([2.25, 1.74, .58]) * (.40 + .60 * despierta(f, .12) + .05 * np.sin(TAU * 3 * f)); w['filo_a'] = .10 + .24 * despierta(f, .10); w['filo_b'] = .10 + .24 * despierta(f, .20)
    w['pisos'] = np.where(SEDE, 1.05 + .28 * np.exp(-(((2 * f - .30 - np.floor(PISO) * .14 + .5) % 1 - .5) / .13) ** 2), 1.05).astype(np.float32); w['pantallas'] = 1.1 + .25 * np.sin(TAU * 3 * f) * np.sin(TAU * 2 * f + 1); w['ciudad'] = ventanas(f); return w
LUZ = pint.calibrar(SOL_A * SOL, p.mezcla({**APARTE, **{k: v for k, v in pesos(.5).items() if not k.startswith('flujo')}, 'cielo': CIELO}), p.albedo)

def cuadro(i):
    f = fase(i); n = .5 - .5 * np.cos(TAU * (f - .1)); k = np.float32(.5 - .5 * np.cos(TAU * f)); som = pint.sombra(f)
    lin = p.mezcla({**APARTE, **pesos(f), 'cielo': CIELO * (1 + .07 * n)}); lin += (SOL_A * (1 - k) + SOL_B * k) * (1 - .9 * som[..., None]) * (SOL * (1.06 - .20 * n)).astype(np.float32); lin = agua(lin, f)
    v = pulso(2 * f + FN); iluminar(lin, p, NODOS, AZUL, 1.0, 1.5 + 3 * v, alcance=8); vaiven(lin, ARBOLES, .9 * p.ancho / 2000, f, p)
    lin *= 1 - NIEBLA; lin += NIEBLA * BRUMA; lin, c = camara_viva(lin, p, RX * np.sin(TAU * f), .35 * RX * np.sin(TAU * f + 1.2), .5 * RX * np.sin(TAU * f - .7), modo='corte')      # la placa es nítida: 'corte' mueve cada edificio rígido y no dobla las fachadas
    poner(lin, pint.capa(f, c, np.full_like(c.z, 1e9), pasadas=6)); b, r = autos.v[0].faros(f); puntos(lin, c, b, (1, .86, .62), .18, 2.6); puntos(lin, c, r, (1, .06, .03), .16, 1.3)
    d = 1 / N
    for P, q, r, _ in ARCOS: trazo(lin, c, P, AZUL, r, fuerza_arco(len(P), f, q), nucleo=(.13, .46, 1), halo=.09, halo_r=7, cubre=.8, antes=(P, fuerza_arco(len(P), f - d, q)), despues=(P, fuerza_arco(len(P), f + d, q)))
    puntos(lin, c, NODOS, AZUL, .50 + .14 * v, 3.5 + 7 * v, cubre=.8); puntos(lin, c, NODOS, CIAN, .21, 3 + 7 * v)
    puntos(lin, c, LLEGA, AZUL, .22, 4, cubre=.7)
    np.power(lin * 5.0, 1.26, out=lin); lin *= .186; y = lin @ np.array([.2126, .7152, .0722], np.float32); t = (y / (y + .22))[..., None]; lin *= np.array([.93, .99, 1.12], np.float32) * (1 - t) + np.array([1.05, 1.0, .90], np.float32) * t      # contraste, sombras frías y luces doradas
    destello(lin, 1.3, .06); return encuadre(lin)

if __name__ == '__main__':
    for i in sys.argv[1:] or ['0', '110']: ver(cuadro(int(i)), f'{R}/cuadro_{i}.jpg', EXPOSICION)
