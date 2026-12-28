"""Música ambiental del museo: 72 s que se repiten sin corte (la pista dura 80: los 8 últimos se funden con el comienzo de la vuelta siguiente).
Re mayor, sin percusión. El motivo la-re-mi-fa sostenido es el mismo de la película, muy espaciado.
  SF2=ruta/GeneralUser.sf2 python musica_sala.py SALIDA.wav      (necesita lo mismo que promo/musica.py, de donde toma los instrumentos)"""
import os, sys, numpy as np
A = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(A, '../../promo/musica.py'); C = open(P).read(); C = C[:C.index('# ---------------------------------------------------------------- armonía')]
C = C.replace('DUR = 60.', 'DUR = 80.').replace('__file__', repr(P)); exec(C)
VUELTA, COLA = 72., 8.
# (bajo, notas del acorde), nueve segundos cada uno: re, si menor, sol, la suspendido y vuelta
AC = [(38, (57, 62, 66, 69, 76)), (35, (54, 57, 62, 66, 69)), (31, (55, 59, 62, 66, 69)), (33, (57, 59, 62, 64, 69)), (38, (57, 62, 64, 66, 73)), (30, (54, 57, 61, 64, 69)), (31, (55, 59, 62, 64, 71)), (33, (57, 62, 64, 67, 71))]
D = VUELTA / len(AC); pad, aire, cam = Pista(), Pista(), Pista()
for v in (0, 1):                                                                                    # la segunda vuelta solo llena la cola
    for k, (b, ns) in enumerate(AC):
        t = v * VUELTA + k * D
        if t > DUR - 1: break
        pad.pon(max(0, t - (1.2 if t else 0)), colchon(ns[:4], D + 1.2, 560, .8, 3.2, 3.6), .34); pad.pon(t, colchon((b + 12,), D, 260, .3, 2.5, 3.), .30)
        aire.pon(t + 1.5, colchon((ns[-1] + 12,), D - 2.5, 1500, 1, 3.5, 3.5), .055, .3 * (-1) ** k)
notas = []; g2 = np.random.default_rng(4); MOT = (69, 74, 76, 78)
for v in (0, 1):
    for k, (b, ns) in enumerate(AC):
        t = v * VUELTA + k * D
        if t > DUR - 2: break
        if k in (0, 4): notas += [(t + 1.6 + i * 1.35 + (.5 if i == 3 else 0), 3.8, n, 44 - i * 2) for i, n in enumerate(MOT if k == 0 else (78, 76, 74, 69))]
        else:
            for i, q in enumerate(sorted(g2.choice(np.arange(1, 8), 3, replace=False))): notas.append((t + q * 1.05 + g2.uniform(-.05, .05), 3.4, ns[(i * 2 + k) % len(ns)] + (12 if i == 1 else 0), int(g2.integers(28, 40))))
        notas.append((t + .02, 6.5, b + 12, 30))
        if k % 2: cam.pon(t + 4.3, campana(ns[2] + 24, 3.4, .8, 1.3), .05, .6 * (-1) ** (k // 2))
piano = banco(0, [n for n in notas if n[0] < DUR - .5]); piano = Pedalboard([HighpassFilter(90), LowpassFilter(2300), Reverb(.82, .55, .42, .7, 1.)])(piano.astype(np.float32), SR)
fondo = Pedalboard([HighpassFilter(45), Chorus(.18, .25, 9, .1, .3), LowpassFilter(3200), Reverb(.9, .6, .38, .8, 1.)])((pad.b[:, :N] + aire.b[:, :N]).astype(np.float32), SR)
campanas = Pedalboard([Reverb(.93, .45, .7, .5, 1.)])(cam.b[:, :N].astype(np.float32), SR)
rm = lambda x: x / (np.sqrt((x ** 2).mean()) + 1e-9); x = rm(fondo) * .055 + rm(piano) * .040 + rm(campanas) * .007
s = np.arange(N) / SR; x *= np.sin(np.clip(s / COLA, 0, 1) * np.pi / 2) ** 2 * np.cos(np.clip((s - VUELTA) / COLA, 0, 1) * np.pi / 2) ** 2   # las dos partes son la misma música: suma constante
x *= .5 / max(.5, np.abs(x).max()); sf.write(sys.argv[1], x.T, SR, subtype='PCM_24')
v = x[:, :int(VUELTA * SR)].copy(); v[:, :int(COLA * SR)] += x[:, int(VUELTA * SR):int(VUELTA * SR) + int(COLA * SR)]; r = [20 * np.log10(np.sqrt((v[:, i:i + SR * 3] ** 2).mean()) + 1e-9) for i in range(0, v.shape[1] - SR * 2, SR * 3)]; print('nivel cada 3 s en la vuelta:', ' '.join(f'{q:.0f}' for q in r)); print('pico %.2f' % np.abs(x).max())
