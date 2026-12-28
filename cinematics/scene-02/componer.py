"""Obra 02, Conectada: pulsos azules que recorren las corrientes entre islas. Toda la luz viene de la placa."""
import os, sys
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(os.path.dirname(A), 'shared')]
from comp import *
import flujos
R = os.path.join(estilo.RENDERS, 'scene-02'); S = os.environ.get('PLACA', '' if os.path.exists(f'{R}/placa.exr') else '_p')
p = Placa(f'{R}/placa{S}.exr', f'{R}/camara{S}.json'); EXPOSICION = .15; POSTER = 40; TAU = 2 * np.pi; G = flujos.GRUPOS; RX = p.recorrido(1.4)
MEZCLA = {'cielo': .8, 'artificial': .55, 'ventanal': .62, 'relleno': .55, 'sol_a': 0, 'sol_b': 0}; SOL = np.array([1.1, 1.0, .9])
HAZ = f'{R}/sol{S}.npz'; ESQ = f'{R}/pantallas.npy'; PLANTAS = p.mascara('plantas')

def pesos(f, vueltas=2):
    """Pulsos parejos y sin tropiezos, lo contrario de la 01: cabeza suave, cola media, siempre queda un hilo encendido."""
    w = {}
    for j in range(G):
        x = (vueltas * f - j / G) % 1; c = max(np.exp(-((x - .16) / (.11 if x < .16 else .26)) ** 2), np.exp(-((x - 1.16) / .11) ** 2)); w[f'flujo_{j:02d}'] = .30 + 1.05 * c
    return w

def cuadro(i):
    f = fase(i); n = .5 - .5 * np.cos(TAU * (f - .1)); k = .5 - .5 * np.cos(TAU * f); luz = 1.05 - .20 * n
    w = {**MEZCLA, **pesos(f), 'sol_a': SOL * luz * (1 - k), 'sol_b': SOL * luz * k, 'cielo': MEZCLA['cielo'] * (1 + .05 * n), 'ventanal': MEZCLA['ventanal'] * (1 + .05 * n),
                    'pantallas_a': .85 + .10 * np.sin(TAU * 2 * f + .5), 'pantallas_b': .85 + .12 * np.tanh(4 * np.sin(TAU * f + 2)), 'pantallas_c': .85 + .10 * np.sin(TAU * 3 * f)}
    lin = p.mezcla(w); pantallas(lin, p, ESQ, f, w); vaiven(lin, PLANTAS, 2.0, f, p)
    lin, c = camara_viva(lin, p, RX * np.sin(TAU * f), .30 * RX * np.sin(TAU * f + 1.1), .6 * RX * np.sin(TAU * f - .8))
    polvo(lin, c, HAZ, f, n=420, fuerza=.7 * luz, foco=(2.35, .012), color=(1, .90, .76))
    destello(lin, 1.2, .08); return encuadre(lin)

if __name__ == '__main__':
    for i in sys.argv[1:] or ['0', '48']: ver(cuadro(int(i)), f'{R}/cuadro_{i}.jpg', EXPOSICION)
