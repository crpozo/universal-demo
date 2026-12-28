"""Une las luces horneadas, las limpia y escribe los mapas de la sala en src/museo/sala/.

La sala tiene simetría de 60° y de espejo, así que cada mapa se promedia con sus 12 copias (el ruido baja sin borrar
sombras). La luz del cielo no es simétrica: su diferencia de un lado a otro, que es muy suave, se mide aparte y se devuelve."""
import os, sys, numpy as np, cv2
AQUI = os.path.dirname(os.path.abspath(__file__)); SAL = os.path.join(os.path.dirname(AQUI), 'renders', 'museo'); DEST = os.path.join(os.path.dirname(os.path.dirname(AQUI)), 'src', 'museo', 'sala')
ALB = {'muro': (.76, .705, .675), 'piso': (.44, .415, .40), 'sofito1': (.76, .715, .69), 'sofito2': (.76, .715, .69), 'tiro': (.76, .715, .69)}
# intensidad y color de cada luz (se ajustan aquí, sin volver a hornear)
LUZ = {k: (1, 1, 1) for k in ('cielo', 'foso', 'anillo', 'relleno')}; RETOQUE = {k: (1, 1, 1) for k in ALB}
exec(open(os.path.join(AQUI, 'ajuste.py')).read())
def gira(a, s):       # suavizado en ángulo, cíclico
    m = min(a.shape[1] // 2, int(s * 4) + 1); b = np.concatenate([a[:, -m:], a, a[:, :m]], 1); return cv2.GaussianBlur(b, (0, 0), sigmaX=s, sigmaY=.01)[:, m:-m]
def anillo(a, w, h, sx, sy, asim):
    H, L = a.shape[:2]
    if L % 12: a = cv2.resize(np.concatenate([a, a[:, :1]], 1), (L // 12 * 12 + 12, H), interpolation=cv2.INTER_LINEAR); L = a.shape[1]
    s = L // 6; b = np.roll(a, s // 2, 1).reshape(H, 6, s, 3); m = b.mean(1); m = (m + m[:, ::-1]) / 2; sim = np.roll(np.tile(m, (1, 6, 1)), -(s // 2), 1)
    sim = gira(sim, sx) if sx else sim; sim = cv2.GaussianBlur(sim, (0, 0), sigmaX=.01, sigmaY=sy, borderType=cv2.BORDER_REPLICATE) if sy else sim
    if asim: g = L * 14 / 360; q = lambda x: cv2.GaussianBlur(gira(x, g), (0, 0), sigmaX=.01, sigmaY=H * .3, borderType=cv2.BORDER_REPLICATE); sim = sim * (q(a) / np.maximum(q(sim), 1e-5))
    return cv2.resize(sim, (w, h), interpolation=cv2.INTER_AREA if w <= L else cv2.INTER_LINEAR)
def piso(a, w, s, asim):
    n = a.shape[0]; val = (a.sum(-1, keepdims=True) > 0).astype(np.float32); a = np.concatenate([a, val], -1).astype(np.float32); t = 0
    for k in range(6):
        for e in (0, 1): M = cv2.getRotationMatrix2D((n / 2 - .5, n / 2 - .5), 60 * k, 1); t = t + cv2.warpAffine(a[:, ::-1] if e else a, M, (n, n), flags=cv2.INTER_LINEAR)
    g = lambda x, s: (lambda y: y[..., :3] / np.maximum(y[..., 3:], 1e-4))(cv2.GaussianBlur(x, (0, 0), s)); r = g(t, s)
    if asim: q = n * .09; r = r * g(a, q) / np.maximum(g(np.concatenate([g(t, 1) * val, val], -1), q), 1e-5)
    return cv2.resize(r, (w, w), interpolation=cv2.INTER_AREA if w <= n else cv2.INTER_CUBIC)
def cargar(k, luz):
    a = np.load(f'{SAL}/{luz}_{k}.npy').astype(np.float32); asim = luz == 'cielo'; e = a.shape[1] / (512 if k == 'piso' else 3072 if k == 'muro' else 1024)
    if k == 'piso': return piso(a, 512, 2.2 * e + .4, asim)
    if k == 'muro':                                                  # el zócalo tapa la base del muro: se copia la luz de más arriba
        z = max(1, round(a.shape[0] * .075 / 3.84)); a[:z] = a[z:z + 1]
        return anillo(a, 1536, 128, 2 * e, .7 * e, asim)
    return anillo(a, 1536, {'sofito1': 64, 'sofito2': 16, 'tiro': 32}[k], (40 if k == 'sofito1' else 120) * e, 1.2 * e, asim)
def codifica(c): return np.sqrt(np.clip(c, 0, 1.21)) / 1.1
def guardar(n, c, q=101):
    f = os.path.join(DEST, n); x = codifica(c)[::-1, :, ::-1] * 255; x = np.clip(x + np.random.default_rng(1).uniform(0, 1, x.shape), 0, 255).astype(np.uint8); cv2.imwrite(f, x, [cv2.IMWRITE_WEBP_QUALITY, q]); print(n, x.shape, os.path.getsize(f) // 1024, 'KB')
if __name__ == '__main__':
    M = {}
    for k in ALB:
        S = {l: cargar(k, l) for l in LUZ}; E = sum(S[l] * np.array(LUZ[l], np.float32) for l in LUZ)
        M[k] = E * np.array(ALB[k], np.float32) * np.array(RETOQUE[k], np.float32) if k not in ('piso', 'muro') else {'piso': suelo, 'muro': pared}[k](S)
        if '-v' in sys.argv:
            for l in LUZ:
                a = S[l] * np.array(ALB[k]); f = (lambda y, x: a[min(a.shape[0] - 1, int(y * a.shape[0])), int(x * a.shape[1]) % a.shape[1]].round(4).tolist())
                P = {'muro': {'hueco medio': (.42, 1 / 12), 'hueco alto': (.85, 1 / 12), 'tope': (.925, 0), 'bajo obra': (.05, 0), 'hueco bajo': (.05, 1 / 12)}, 'piso': {'centro': (.5, .5), 'medio 2.5': (.5 + 2.5 / 14.4, .5), 'lejos 5': (.5 + 5 / 14.4, .5), 'pie 6.2': (.5 + 6.2 / 14.4, .5)}, 'sofito1': {'medio': (.5, 0), 'muro': (.97, 0), 'anillo': (.05, 0)}, 'sofito2': {'medio': (.5, 0)}, 'tiro': {'medio': (.5, 0)}}[k]
                for n, q in P.items(): print(f'{k:8s}{l:8s}{n:12s}', f(*q))
    guardar('luz-muro.webp', M['muro']); guardar('luz-piso.webp', M['piso']); t = np.zeros((128, 1536, 3), np.float32); t[:64] = M['sofito1']; t[64:72] = M['sofito1'][-1:]; t[72:88] = M['sofito2']; t[88:92] = M['sofito2'][-1:]; t[92:96] = M['tiro'][:1]; t[96:] = M['tiro']; guardar('luz-techo.webp', t)
