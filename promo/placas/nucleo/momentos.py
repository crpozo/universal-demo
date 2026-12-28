"""Pesos de los tres momentos de la placa "núcleo" y una hoja para verlos.
  from momentos import placa_nucleo, imagen;  p = placa_nucleo();  lin = imagen(p, a)     a: 0 gris y apagada ... 1 oficina despierta
  0 a .45 la luz va de las pantallas al núcleo, que se enciende; .45 a 1 vuelve a las islas y despiertan las pantallas que faltaban.
  python momentos.py            renders/promo/nucleo_momentos.jpg (usa la placa de prueba si no está la final)"""
import os, sys
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(AQ))), 'cinematics', 'shared')]
from comp import *
R = os.path.join(estilo.RENDERS, 'promo'); T = 6
s = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def placa_nucleo(suf=None):
    suf = suf if suf is not None else ('' if os.path.exists(f'{R}/nucleo.exr') else '_p'); return Placa(f'{R}/nucleo{suf}.exr', f'{R}/nucleo_camara{suf}.json')
def pesos(a):
    """Pesos de los 13 grupos en el instante a (0..1)."""
    w = {}; vida = s(.42, .95, a)                                           # ambiente: de día nublado y luz de techo floja a mañana con sol
    w['sol'] = np.array([1.05, 1.0, .92]) * (.04 + .96 * vida); w['cielo'] = np.array([.42, .45, .50]) * (1 - vida) + np.array([.70, .72, .76]) * vida; w['artificial'] = .22 + .68 * vida
    w['pantallas_a'] = .80 + .25 * vida; w['pantallas_b'] = 1.05 * s(.62, .74, a); w['nucleo_int'] = 1.25 * s(.30, .48, a) + .55 * np.exp(-((a - .47) / .05) ** 2); w['nucleo_halo'] = .95 * s(.36, .52, a) + .5 * np.exp(-((a - .48) / .05) ** 2)
    for k in range(T):
        ida = np.exp(-((a - (.08 + .055 * k)) / .055) ** 2); vuelta = np.exp(-((a - (.68 - .036 * k)) / .05) ** 2); w[f'flujo_{k}'] = 1.35 * max(ida, vuelta) + .42 * s(.05 + .055 * k, .16 + .055 * k, a)
    return w
def imagen(p, a):
    lin = p.mezcla(pesos(a)); g = 1 - s(.40, .80, a); y = (lin @ np.array([.2126, .7152, .0722], np.float32))[..., None]; azul = np.clip((lin[..., 2:] / np.maximum(y, 1e-4) - 1.7) / 1.5, 0, 1)
    lin = lin + (y * np.array([.97, 1.0, 1.05], np.float32) - lin) * (.72 * g * (1 - azul)); np.power(lin * 5, 1.12, out=lin); lin *= .2; destello(lin, 1.2, .09); return lin       # gris salvo la luz azul
# ---------- vista cerca ----------
CERCA_BASE = {'sol': .8, 'cielo': .62, 'artificial': .45, 'pantallas': .9, 'nucleo_int': 1.6, 'nucleo_halo': .9, 'flujo_a': .5, 'flujo_b': .7}
def placa_cerca(suf=None):
    suf = suf if suf is not None else ('' if os.path.exists(f'{R}/cerca.exr') else '_p'); return Placa(f'{R}/cerca{suf}.exr', f'{R}/cerca_camara{suf}.json')
def imagen_cerca(p, onda=None, base=CERCA_BASE):
    """onda: posición de la respuesta en aros (0 en el pedestal, 3 en el aro de afuera; None apagada)."""
    w = {**base, **{f'onda_{k}': 0 if onda is None else 1.5 * float(np.exp(-((onda - k) / .55) ** 2)) for k in range(4)}}; lin = p.mezcla(w); np.power(lin * 5, 1.15, out=lin); lin *= .195; destello(lin, 1.1, .09); return lin
if __name__ == '__main__':
    p = placa_nucleo(); L = [0, .16, .30, .47, .62, 1]; f = [cv2.resize(revelar(encuadre(imagen(p, a)), .1), (960, 540), interpolation=cv2.INTER_AREA) for a in L]; cv2.imwrite(f'{R}/nucleo_momentos.jpg', np.vstack([np.hstack(f[i:i + 2]) for i in (0, 2, 4)])[..., ::-1], [1, 92]); print('listo', p.nombres)
