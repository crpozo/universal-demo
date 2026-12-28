"""Obra 02, Conectada: pulsos azules que recorren las corrientes entre islas. Toda la luz viene de la placa."""
import os, sys
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(os.path.dirname(A), 'shared')]
from comp import *
import flujos
R = os.path.join(estilo.RENDERS, 'scene-02'); S = os.environ.get('PLACA', '' if os.path.exists(f'{R}/placa.exr') else '_p')
p = Placa(f'{R}/placa{S}.exr', f'{R}/camara{S}.json'); EXPOSICION = .15; POSTER = 40; TAU = 2 * np.pi; G = flujos.GRUPOS; RX = p.recorrido(.7)
MEZCLA = {'cielo': .8, 'artificial': .42, 'ventanal': .62, 'relleno': .55, 'sol_a': 0, 'sol_b': 0}; SOL = np.array([1.9, 1.65, 1.35])
HAZ = f'{R}/sol{S}.npz'; ESQ = f'{R}/pantallas.npy'; PLANTAS = p.mascara('plantas')

_g = np.random.default_rng(7); NV = 90; VF, VQ, VR = _g.random(NV), _g.uniform(0, TAU, (NV, 3)), _g.uniform(.6, 1.3, NV)
# El pelo del protagonista tiene pocos lados y de cerca se le notan: se redondea su contorno sobre la placa, una sola vez, y se mezcla en cada cuadro.
def _contorno():
    k = p.ancho / 2000; y0, y1, x0, x1 = (round(v * k) for v in (640, 840, 1310, 1520)); z = p.z[y0:y1, x0:x1]; M = (z < 2.62).astype(np.uint8); n, L, st, _ = cv2.connectedComponentsWithStats(M); M = (L == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
    e = np.ones((3, 3), np.uint8); a = np.clip((cv2.GaussianBlur(M.astype(np.float32), (0, 0), 6.5 * k) - .5) * 9 * k + .5, 0, 1); borde = cv2.dilate(M, e, iterations=max(1, round(5 * k))) - cv2.erode(M, e, iterations=max(1, round(5 * k)))
    def cerca(m): _, q = cv2.distanceTransformWithLabels(1 - m, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); i = np.zeros(q.max() + 1, np.int64); i[q[m > 0]] = np.flatnonzero(m.ravel()); return i[q]
    d, f = cerca(cv2.erode(M, e, iterations=max(1, round(2 * k)))), cerca(1 - cv2.dilate(M, e, iterations=max(1, round(3 * k)))); y = np.arange(y1 - y0)[:, None] / (y1 - y0); w = (np.clip((.80 - y) / .12, 0, 1) * (borde > 0)).astype(np.float32); return (y0, y1, x0, x1), a, w, d, f
PELO = _contorno()
def pelo(lin):
    (y0, y1, x0, x1), a, w, d, f = PELO; q = lin[y0:y1, x0:x1]; r = q.reshape(-1, 3); q += ((r[d] * a[..., None] + r[f] * (1 - a[..., None])) - q) * w[..., None]; return lin

def vapor(lin, c, taza, f):
    """Vaho de una taza de café: volutas anchas y casi transparentes que suben y se abren. Tres vueltas por bucle."""
    pos = lambda f: (lambda u: np.stack([taza[0] + (.010 + .030 * u) * np.sin(TAU * (u * 1.1 + f) + VQ[:, 0] * .35), taza[1] + (.008 + .022 * u) * np.cos(TAU * (u * .9 - f) + VQ[:, 1] * .35), taza[2] + .015 + .19 * u], 1))((VF + 2 * f) % 1); u = (VF + 2 * f) % 1
    return puntos(lin, c, pos(f), (.95, .97, 1), (.008 + .022 * u) * VR, .055 * np.clip(u / .12, 0, 1) * (1 - u) ** 1.6, foco=(2.65, .010))

# Sobre una mesa blanca la luz sumada se lava: el hilo también filtra lo que tiene detrás, como vidrio azul.
_F = sum(p.luces[f'flujo_{j:02d}'][..., 2] for j in range(G)); HILO = np.clip((_F - .55) / 1.3, 0, 1); HILO = (HILO * HILO * (3 - 2 * HILO))[..., None].astype(np.float32); FILTRO = 1 - HILO * (1 - np.array([.16, .34, .86], np.float32)); print('hilo', np.percentile(_F, (50, 90, 98, 99.5)).round(2)) if __name__ == '__main__' else None

def pesos(f, vueltas=3):
    """Pulsos cortos y parejos, sin tropiezos, lo contrario de la 01: entre uno y otro el hilo queda tenue, para que se vea correr la luz."""
    w = {}
    for j in range(G):
        x = (vueltas * f - j / G) % 1; c = max(np.exp(-((x - .16) / (.08 if x < .16 else .15)) ** 2), np.exp(-((x - 1.16) / .08) ** 2)); w[f'flujo_{j:02d}'] = np.array([.50, .82, 1.25]) * (.17 + 1.75 * c)
    return w

def cuadro(i):
    f = fase(i); n = .5 - .5 * np.cos(TAU * (f - .1)); k = .5 - .5 * np.cos(TAU * f); luz = 1.05 - .20 * n
    w = {**MEZCLA, **pesos(f), 'sol_a': SOL * luz * (1 - k), 'sol_b': SOL * luz * k, 'cielo': MEZCLA['cielo'] * (1 + .05 * n), 'ventanal': MEZCLA['ventanal'] * (1 + .05 * n),
                    'pantallas_a': .85 + .10 * np.sin(TAU * 2 * f + .5), 'pantallas_b': .85 + .12 * np.tanh(4 * np.sin(TAU * f + 2)), 'pantallas_c': .85 + .10 * np.sin(TAU * 3 * f)}
    fl = {k: v for k, v in w.items() if k.startswith('flujo')}; no = {n: 0 for n in p.nombres if not n.startswith('flujo')}
    lin = p.mezcla({**w, **{k: 0 for k in fl}}); pantallas(lin, p, ESQ, f, w); lin *= FILTRO; lin += p.mezcla({**no, **fl}); vaiven(lin, PLANTAS, 2.0, f, p); pelo(lin)
    lin, c = camara_viva(lin, p, RX * np.sin(TAU * f), .30 * RX * np.sin(TAU * f + 1.1), .6 * RX * np.sin(TAU * f - .8), maximo=RX, borde=12)
    vapor(lin, c, (.262, -4.11, .845), f)
    polvo(lin, c, HAZ, f, n=420, fuerza=.7 * luz, foco=(2.65, .010), color=(1, .90, .76))
    np.power(lin * 5.0, 1.17, out=lin); lin *= .195
    destello(lin, 1.0, .10); return encuadre(lin)

if __name__ == '__main__':
    for i in sys.argv[1:] or ['0', '48']: ver(cuadro(int(i)), f'{R}/cuadro_{i}.jpg', EXPOSICION)
