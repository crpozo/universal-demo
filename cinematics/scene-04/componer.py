"""Obra 04, Habla. El auricular dice algo en ámbar, la onda cruza el campo de varillas y la esfera contesta en azul.
El campo se dibuja antes con campo_render.py; el auricular y la esfera son una placa de Cycles con grupos de luz."""
import os, sys; AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(AQUI, '..', 'shared')]
from comp import *; from comp import _f; import campo
EXPOSICION = .95; POSTER = 112; D = os.path.join(RENDERS, 'scene-04'); pr = os.environ.get('PRUEBA')
_r = f'{D}/placa.exr'; p = Placa(_r if os.path.exists(_r) and not pr else f'{D}/placa-p.exr', f'{D}/camara.json'); H, W = p.alto, p.ancho
_c = next(d for d in ('campo750', 'campo562', 'campo450', 'campo394', 'campo338') if len([f for f in (os.listdir(f'{D}/{d}') if os.path.isdir(f'{D}/{d}') else []) if f.endswith('.npz')]) >= (192 if not pr else 1))
_y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; _x = np.linspace(-1, 1, W, dtype=np.float32)[None, :, None]; FONDO = np.array((.046, .0385, .031), np.float32) * (1 + 2.4 * np.exp(-((_x - .25) / .8) ** 2 - ((_y - .10) / .20) ** 2) * np.clip((.205 - _y) / .18, 0, 1) ** 1.5)

# volumen de la esfera: la luz se concentra en un corazón, cae hacia la mitad (ahí se ve la refracción) y vuelve en el borde
_ce, _zc = p.proyectar([(*campo.B_, .084)]); _yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32); _R = .060 * p.focal / _zc[0]; _rho = np.hypot(_xx - _ce[0, 0], _yy - _ce[0, 1]) / _R; _rn = np.hypot(_xx - _ce[0, 0] - .10 * _R, _yy - _ce[0, 1] - .16 * _R) / _R
CORAZON = _f(.12 + 1.75 * np.exp(-(_rn / .40) ** 2) + .50 * np.clip(_rho, 0, 1) ** 7)[..., None]; DENTRO = _f(np.clip((1.02 - _rho) / .22, 0, 1))[..., None]; LEJOS_ = np.clip((.425 - _y) / .09, 0, 1)

def cuadro(i):
    i %= N; t = i / 24; d = np.load(f'{D}/{_c}/{i:04d}.npz'); inter = cv2.INTER_CUBIC if d['c'].shape[0] < H else cv2.INTER_AREA
    c = np.maximum(cv2.resize(d['c'].astype(np.float32), (W, H), interpolation=inter), 0); a = np.clip(cv2.resize(d['a'].astype(np.float32) / 255, (W, H), interpolation=inter), 0, 1)[..., None]; o = c + FONDO * (1 - a); o = o * (1 - LEJOS_) + cv2.GaussianBlur(o, (0, 0), 2.6 * W / 2000) * LEJOS_      # las varillas del fondo, fuera de foco
    q_, I_ = campo.luz_en(t); na, nb_ = campo.nucleo(t); la, lb = campo.llega(t); ob = p.mezcla({'cielo': .8, 'clave_a': 1.15 * (1 - q_) * I_, 'clave_b': 1.15 * q_ * I_, 'contra': 1., 'nucleo': CORAZON * np.float32(np.array(AZUL) * (.11 * max(0., 1 - 1.6 * na) + 1.0 * nb_) + np.array(color_lineal('#FF9A2E')) * .24 * na), 'ambar_a': 1.15 * la, 'azul_a': 1.25 * lb, 'ambar_b': na * (1 - .82 * DENTRO)})
    hs = campo.planos(W, H, p.vista, p.proy, t); ob = np.maximum(campo.mover(ob, hs, cv2.INTER_CUBIC), 0); A3 = np.clip(campo.mover(p.alfa, hs, cv2.INTER_CUBIC), 0, 1)[..., None]
    # fuera de la silueta, 'delante' se copia del objeto vecino: si no, el borde pierde su suavizado y sale con sierra
    fr = d['d'].astype(np.float32) / 255; hf, wf = fr.shape; me = (campo.mover(cv2.resize(p.z, (wf, hf), interpolation=cv2.INTER_NEAREST), campo.planos(wf, hf, p.vista, p.proy, t), cv2.INTER_NEAREST, 1e6) < 1e5).astype(np.float32)
    cu = cv2.blur(me, (7, 7)); fr = _f(np.where(me > 0, fr, np.where(cu > 0, cv2.blur(fr * me, (7, 7)) / np.maximum(cu, 1e-6), 0)))
    fr = np.clip(cv2.resize(fr, (W, H), interpolation=inter), 0, 1)[..., None]; o = o * (1 - A3 * (1 - fr)) + ob * (1 - fr)       # varillas delante de los objetos
    # etalonaje: más contraste alrededor del gris medio y un punto de calor, para que la porcelana se lea blanca y el fondo caiga
    l = np.maximum(o @ np.array((.2126, .7152, .0722), np.float32), 1e-5)[..., None]; o = np.maximum(l + (o - l) * 1.10, 0) * (l / .20) ** .42 * np.array((1.055, 1., .925), np.float32)
    destello(o, 1.6, .018); f = 2 * np.pi * fase(i); return encuadre(o, 3 * np.sin(f + 2), 2 * np.sin(f + 1), 1.004)
