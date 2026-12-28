import sys, os; A = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(A, '..', 'shared')]
import numpy as np, comp, cv2; h = sys.argv[1]; q = sys.argv[2].split(','); f = []
for i in q: d = np.load(f'{comp.RENDERS}/scene-04/campo{h}/{int(i):04d}.npz'); c = d['c'].astype(np.float32); c += .05 * (1 - d['a'][..., None] / 255.); f.append(comp.revelar(c, .3))
cv2.imwrite(f'{comp.RENDERS}/scene-04/mira.jpg', np.vstack([np.hstack(f[i:i + 2]) for i in range(0, len(f), 2)])[..., ::-1], [1, 92])
