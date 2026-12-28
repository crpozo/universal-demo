"""Obra 01, Sin IA: papeles que vuelan de mesa en mesa y trazos ámbar que se apagan antes de llegar.
La placa trae la luz por grupos y un segundo sol; aquí respiran las luces, se mueve la cámara y se dibujan papeles, sombras y polvo."""
import os, sys
A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [A, os.path.join(os.path.dirname(A), 'shared')]
from comp import *
import rutas, papeles
R = os.path.join(estilo.RENDERS, 'scene-01'); S = os.environ.get('PLACA', '' if os.path.exists(f'{R}/placa.exr') else '_p'); TAU = 2 * np.pi
p = Placa(f'{R}/placa{S}.exr', f'{R}/camara{S}.json'); q = np.load(f'{R}/sol{S}.npz'); B = Placa(f'{R}/placa_b{S}.exr', f'{R}/camara_b{S}.json') if os.path.exists(f'{R}/placa_b{S}.exr') else None
EXPOSICION = 0; POSTER = 60; MEZCLA = {'sol': np.array([1.18, 1.10, .98]), 'cielo': np.array([.66, .66, .69]), 'artificial': np.array([1.0, .90, .74]), 'pantallas': .6}
SOL_A, SOL_B = p.luces['sol'], B.luces['sol'] if B else p.luces['sol']
CAM = {'vista': p.vista, 'proyeccion': p.proy, 'ancho': p.ancho, 'alto': p.alto}; cur = lambda rs: ([curva(r, 400) for r, n in rs], [n for r, n in rs])
hojas = papeles.Junto(papeles.Vuelo(*cur(rutas.PAPELES), viajes=2), papeles.Vuelo(*cur(rutas.RESBALAN), semilla=5, ancho=.10, abre=.12, viajes=2), papeles.Sueltas(rutas.sueltas()))
zg = cv2.resize(q['con_vidrio'], (p.ancho, p.alto), interpolation=cv2.INTER_NEAREST); zg = np.where(zg < p.z - .05, zg, 1e9).astype(np.float32)
pint = papeles.Pintor(hojas, CAM, p.z, zg, q); cerca = papeles.Pintor(papeles.Vuelo([curva(rutas.CERCA[0], 300)], [rutas.CERCA[1]], semilla=9, ancho=.28), CAM, p.z, None, q)
resto = p.mezcla({**MEZCLA, **{n: 0 for n in p.nombres if n == 'sol' or n.startswith('trazo')}}); LUZ = pint.calibrar(SOL_A * MEZCLA['sol'], resto, p.albedo); LUZ = (LUZ[0] * .35 + LUZ[0].mean() * np.array([.80, .74, .62])) * 1.12, LUZ[1] * 1.25, LUZ[2] * 1.35; cerca.sm = np.full_like(cerca.sm, 1e9); G = rutas.GRUPOS      # las hojas cercanas van siempre al sol: a la sombra se confundían con el piso y borraban los trazos
ISLA = [np.exp(-((p.mundo[..., 0] - x) ** 2 + (p.mundo[..., 1] - y) ** 2) / 2.6 ** 2).astype(np.float32) for x, y in (rutas.A, rutas.B, rutas.C, rutas.D, rutas.E, rutas.F)]
RX = p.recorrido(1.6)

HAZ = {'matriz': q['matriz'], 'z': q['z']}; ESQ = f'{R}/pantallas.npy'; PLANTAS = B.mascara('plantas') if B else None

def pesos(f):
    """La luz de los trazos avanza a tirones, con cabeza nítida y cola larga, y titubea."""
    w = {}; av = f - .8 * np.sin(TAU * 4 * f) / (TAU * 4)
    for g in range(G):
        x = (av - g / G) % 1; u = np.clip((x - .90) / .10, 0, 1); c = max(np.exp(-x * 5.5), u * u * (3 - 2 * u)); w[f'trazo_{g:02d}'] = np.array([1, 1.10, .74]) * (.14 + 1.05 * c * (1 + .16 * np.sin(TAU * (7 * f + g * .37)) * np.sin(TAU * (3 * f + g * .21))))
    return w

def nube(f):
    """Una nube tenue pasa frente al sol: baja la luz directa y sube un poco la del cielo. Devuelve sol y cielo."""
    c = .5 - .5 * np.cos(TAU * (f - .12)); c = c * c * (3 - 2 * c); return 1.06 - .30 * c, 1 + .10 * c

def pantallas_vivas(f):
    """Cada isla cambia de pantalla a su propio ritmo; su luz sobre la mesa cambia con ella."""
    m = np.ones((p.alto, p.ancho), np.float32)
    for k, a in enumerate(ISLA): m += a * (.16 * np.sin(TAU * ((k % 3 + 1) * f + k * .31)) + .10 * np.tanh(6 * np.sin(TAU * ((k % 2 + 2) * f + k * .17))))
    return m[..., None] * MEZCLA['pantallas']

def cuadro(i, detalle=64):
    f = fase(i); sol, cie = nube(f); som = pint.sombra(f); k = np.float32(.5 - .5 * np.cos(TAU * (f + .10)))
    w = {**MEZCLA, **pesos(f), 'sol': 0, 'cielo': MEZCLA['cielo'] * cie, 'pantallas': pantallas_vivas(f)}; lin = p.mezcla(w)
    lin += (SOL_A * (1 - k) + SOL_B * k) * (1 - .93 * som[..., None]) * (MEZCLA['sol'] * sol).astype(np.float32)
    pantallas(lin, p, ESQ, f, w)
    if PLANTAS is not None: vaiven(lin, PLANTAS, 2.0, f, p)
    lin, c = camara_viva(lin, p, RX * np.sin(TAU * f), .30 * RX * np.sin(TAU * f + 1.1), .35 * RX * np.sin(TAU * f - .6))
    for t, e, a in ((pint, 1, 1), (cerca, .92, 2.9)): t.luz(LUZ[0] * sol * e, LUZ[1] * (.6 + .4 * cie) * a, LUZ[2] * a)      # las cercanas llevan más luz de relleno: siempre más claras que el piso
    poner(lin, pint.capa(f, c, c.mover(zg, True), pasadas=detalle, extra=np.array(AMBAR) * .10)); poner(lin, cv2.GaussianBlur(cerca.capa(f, c, np.full_like(zg, 1e9), pasadas=24, extra=np.array(AMBAR) * .06), (0, 0), 5.5 * p.ancho / 2000))
    polvo(lin, c, HAZ, f, n=200, radio=.0042, fuerza=.9 * sol)
    np.power(lin * 5.0, 1.15, out=lin); lin *= .196                # algo más de contraste que el AgX neutro
    destello(lin, 1.0, .13); return encuadre(lin)

if __name__ == '__main__':
    import time
    for i in sys.argv[1:] or ['0', '96']: t = time.time(); im = cuadro(int(i)); print(i, f'{time.time() - t:.2f} s'); ver(im, f'{R}/cuadro_{i}.jpg', EXPOSICION)
