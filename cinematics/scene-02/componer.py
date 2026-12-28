"""Obra 02, Conectada: pulsos azules que recorren las corrientes entre islas. Toda la luz viene de la placa."""
import os, sys
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(os.path.dirname(A), 'shared')]
from comp import *
import flujos
R = os.path.join(estilo.RENDERS, 'scene-02'); S = os.environ.get('PLACA', '' if os.path.exists(f'{R}/placa.exr') else '_p')
p = Placa(f'{R}/placa{S}.exr', f'{R}/camara{S}.json'); EXPOSICION = .2; TAU = 2 * np.pi; G = flujos.GRUPOS

def pesos(f, vueltas=2):
    w = {}
    for g in range(G):
        x = (vueltas * f - g / G) % 1; c = max(np.exp(-((x - .16) / (.11 if x < .16 else .26)) ** 2), np.exp(-((x - 1.16) / .11) ** 2)); w[f'flujo_{g:02d}'] = .30 + 1.15 * c
    return w

def cuadro(i):
    f = fase(i); lin = p.mezcla({**pesos(f), 'sol': 1 + .035 * np.sin(TAU * f), 'pantallas': 1 + .06 * np.sin(TAU * 2 * f + .5)})
    destello(lin, 1.5, .06); return encuadre(lin, dx=11 * np.sin(TAU * f), dy=3.5 * np.cos(TAU * f), zoom=1.014)

if __name__ == '__main__':
    for i in sys.argv[1:] or ['0', '48']: ver(cuadro(int(i)), f'{R}/cuadro_{i}.jpg', EXPOSICION)
