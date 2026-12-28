"""Obra 04, Habla. El auricular dice algo en ámbar, la onda cruza el campo de varillas y la esfera contesta en azul.
El campo se dibuja antes con campo_render.py; el auricular y la esfera son una placa de Cycles con grupos de luz."""
import os, sys; AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(AQUI, '..', 'shared')]
from comp import *; import campo
EXPOSICION = .30; D = os.path.join(RENDERS, 'scene-04'); pr = os.environ.get('PRUEBA')
_r = f'{D}/placa.exr'; p = Placa(_r if os.path.exists(_r) and not pr else f'{D}/placa-p.exr', f'{D}/camara.json'); H, W = p.alto, p.ancho
_c = next(d for d in ('campo750', 'campo562', 'campo450') if len([f for f in (os.listdir(f'{D}/{d}') if os.path.isdir(f'{D}/{d}') else []) if f.endswith('.npz')]) >= (192 if not pr else 1)); A3 = p.alfa[..., None]
_y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; FONDO = np.array((.030, .032, .037), np.float32) * (1 + .5 * _y)

def cuadro(i):
    i %= N; t = i / 24; d = np.load(f'{D}/{_c}/{i:04d}.npz'); inter = cv2.INTER_CUBIC if d['c'].shape[0] < H else cv2.INTER_AREA
    c = np.maximum(cv2.resize(d['c'].astype(np.float32), (W, H), interpolation=inter), 0); a = np.clip(cv2.resize(d['a'].astype(np.float32) / 255, (W, H), interpolation=inter), 0, 1)[..., None]; o = c + FONDO * (1 - a)
    na, nb_ = campo.nucleo(t); la, lb = campo.llega(t); ob = p.mezcla({'cielo': .8, 'clave': 1.25, 'nucleo': tuple(np.array(AZUL) * (.10 + 1.15 * nb_) + np.array(color_lineal('#FF9A2E')) * .16 * na), 'ambar_a': 1.15 * la, 'azul_a': 1.25 * lb, 'ambar_b': 1.0 * na})
    # el plato claro va detrás de las varillas que tiene delante: la cobertura del campo manda ahí
    z = p.mundo[..., 2]; plato = (z < .0075).astype(np.float32)[..., None] * a; al = A3 * (1 - plato); o = o * (1 - al) + ob * (1 - plato)
    destello(o, 1.3, .05); f = 2 * np.pi * fase(i); return encuadre(o, 7 * np.sin(f), 3 * np.sin(f + 1), 1.010 - .006 * np.cos(f))
