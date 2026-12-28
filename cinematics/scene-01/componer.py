"""Obra 01, Sin IA: papeles que vuelan de mesa en mesa y trazos ámbar que se apagan antes de llegar.
La placa trae la luz por grupos; aquí se mueven los pesos, se dibujan los papeles y sus sombras."""
import os, sys
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(os.path.dirname(A), 'shared')]
from comp import *
import rutas, papeles
R = os.path.join(estilo.RENDERS, 'scene-01'); S = os.environ.get('PLACA', '' if os.path.exists(f'{R}/placa.exr') else '_p')
p = Placa(f'{R}/placa{S}.exr', f'{R}/camara{S}.json'); q = np.load(f'{R}/sol{S}.npz'); EXPOSICION = 0; POSTER = 60; MEZCLA = {'sol': np.array([1.85, 1.28, .80]), 'cielo': np.array([.42, .42, .46]), 'artificial': np.array([1.0, .82, .60]), 'pantallas': .6}; TAU = 2 * np.pi
vuelo = papeles.Vuelo([curva(r, 400) for r, n in rutas.PAPELES], [n for r, n in rutas.PAPELES])
zg = cv2.resize(q['con_vidrio'], (p.ancho, p.alto), interpolation=cv2.INTER_NEAREST); zg = np.where(zg < p.z - .05, zg, 1e9)
pint = papeles.Pintor(vuelo, {'vista': p.vista, 'proyeccion': p.proy, 'ancho': p.ancho, 'alto': p.alto}, p.z, zg, q)
resto = p.mezcla({**MEZCLA, **{n: 0 for n in p.nombres if n == 'sol' or n.startswith('trazo')}}); LUZ = pint.calibrar(p.luces['sol'] * MEZCLA['sol'], resto, p.albedo)
G = rutas.GRUPOS

def pesos(f):
    """La luz corre con cabeza nítida y cola larga; dos frecuencias enteras la hacen dudar, sin romper el bucle."""
    w = {}
    for g in range(G):
        x = (f - g / G) % 1; c = np.exp(-x * 5.5) * np.clip(x / .05, 0, 1) + np.clip((x - .93) / .07, 0, 1) * .55; w[f'trazo_{g:02d}'] = .16 + 1.9 * c * (1 + .12 * np.sin(TAU * (7 * f + g * .37)) * np.sin(TAU * (3 * f + g * .21)))
    return w

def cuadro(i, detalle=8):
    f = fase(i); w = pesos(f); s = 1 + .03 * np.sin(TAU * f); capa, som = pint.capa(f, pasadas=detalle, extra=np.array(AMBAR) * .10)
    lin = p.mezcla({**MEZCLA, **w, 'sol': (MEZCLA['sol'] * s * (1 - .93 * som[..., None])).astype(np.float32), 'pantallas': MEZCLA['pantallas'] + .05 * np.sin(TAU * 3 * f) * np.sin(TAU * 2 * f + 1)}); poner(lin, capa)
    destello(lin, 1.4, .09); return encuadre(lin, dx=9 * np.sin(TAU * f), dy=3 * np.sin(TAU * f + .8), zoom=1.012)

if __name__ == '__main__':
    import time
    print('luz', LUZ); a = sys.argv[1:] or ['0', '96']
    for i in a: t = time.time(); im = cuadro(int(i)); print(i, f'{time.time() - t:.2f} s'); ver(im, f'{R}/cuadro_{i}.jpg', EXPOSICION)
