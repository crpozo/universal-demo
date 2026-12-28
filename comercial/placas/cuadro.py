"""python cuadro.py <placa> salida.jpg grupo:peso,...   un cuadro 1920x1080 de la placa final"""
import sys, os; AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQ, '..', '..', '..', 'shared')); from comp import *
S = os.path.join(AQ, '..'); n = sys.argv[1]; p = Placa(f'{S}/{n}.exr', f'{S}/{n}_camara.json'); pe = {k: 0. for k in p.luces}
for x in sys.argv[3].split(','): k, v = x.split(':'); pe[k] = float(v)
v = revelar(encuadre(p.mezcla(pe, resto=0).astype(np.float32))); cv2.imwrite(sys.argv[2], cv2.cvtColor(v, cv2.COLOR_RGB2BGR), [1, 93]); print(sorted(p.luces), p.mascaras.keys(), v.shape, 'quemado %.2f%%' % (100 * (v.min(-1) > 250).mean()))
