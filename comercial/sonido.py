#!/usr/bin/env python3
"""Música, efectos y mezcla del comercial. Todo se sintetiza aquí y se engancha a tiempos.json: si cambia la voz, se vuelve a ejecutar.
  sonido.py            audio/musica.wav, audio/efectos.wav, audio/mezcla.wav (-14 LUFS) y audio/musica_y_efectos.wav
Instrumentos: los de promo/musica.py y promo/efectos.py. Tempo 120. Carácter: ágil y con humor al principio, luminoso cuando algo se resuelve."""
import json, os, subprocess, sys, numpy as np, soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d, gaussian_filter1d
A = os.path.dirname(os.path.abspath(__file__)); PR = os.path.abspath(f'{A}/../../../promo'); AU = f'{A}/audio'; os.makedirs(AU, exist_ok=True); TI = json.load(open(f'{A}/tiempos.json')); FR = TI['frases']; PL = dict(TI['planos']); NP = [n for n, _ in TI['planos']]
fin = lambda n: PL[NP[NP.index(n) + 1]] if n != NP[-1] else TI['duracion']
pal = lambda f, w, k=0: [q[1] for q in FR[f]['palabras'] if q[0] == w][k]
fte = open(f'{PR}/musica.py').read().split('# ---------------------------------------------------------------- armonía')[0].replace('DUR = 60.', f"DUR = {TI['duracion']}"); M = {'__file__': f'{PR}/musica.py', '__name__': 'inst'}; exec(compile(fte, 'musica.py', 'exec'), M)
globals().update({k: M[k] for k in ('SR', 'N', 'Pista', 'pulsada', 'campana', 'colchon', 'grave', 'bombo', 'soplo', 'subida', 'banco', 'sua', 'hz', 'Pedalboard', 'Reverb', 'Delay', 'HighpassFilter', 'LowpassFilter', 'Compressor', 'Chorus', 'HighShelfFilter', 'LowShelfFilter')})
from pedalboard import PeakFilter
sys.path.insert(0, PR); import efectos as FX
g = np.random.default_rng(5); s = np.arange(N) / SR

# ================================================================ Música
AC = {'Dm': (38, (50, 57, 62, 65)), 'Bb': (34, (53, 58, 62, 65)), 'Gm': (31, (50, 55, 58, 62)), 'A': (33, (52, 57, 61, 64)), 'F': (29, (53, 57, 60, 65)), 'C': (36, (55, 60, 64, 67)), 'D': (38, (54, 57, 62, 66)), 'G': (31, (55, 59, 62, 67)), 'Bm': (35, (54, 59, 62, 66)), 'Em': (40, (55, 59, 64, 67)), 'As': (33, (52, 57, 62, 64)), 'Gm7': (31, (53, 58, 62, 65)), 'D9': (38, (54, 57, 64, 69))}
wa = PL['1d'] + (15.5 - 14.8) / 3.1 * (fin('1d') - PL['1d']); k1, k2 = pal('F4', 'vendas') - .12, pal('F4', 'encuentres') - .12; mudo = FR['F12']['sale'] + .15; vuelve = FR['F13']['entra'] - .25; alerta = pal('F16', 'detectamos'); cita = pal('F16', 'revise') + .05
# tramo: desde, hasta, acordes, estilo. brio: pizzicato con humor; pulso: base ágil; aire: solo colchón; piano: motivo y cuerdas
TR = [(0, pal('F1', 'menos'), 'Dm Gm', 'brio'), (pal('F1', 'menos') + .55, PL['1b'], 'A', 'aire'), (PL['1b'], PL['1c'], 'Bb Gm7', 'aire'), (PL['1c'], PL['1d'], 'Dm Bb F C', 'medio'), (PL['1d'], wa, 'As', 'aire'), (wa, PL['1e'], 'D', 'luz'), (PL['1e'], k1, 'G', 'pulso'), (k1, k2, 'A', 'pulso'), (k2, PL['2a'], 'D Bm', 'pulso'),
      (PL['2a'], PL['2b'], 'Bm G D', 'medio'), (PL['2b'], pal('F6', 'catorce'), 'Em Bm G', 'medio'), (pal('F6', 'catorce'), PL['2c'], 'As', 'aire'), (PL['2c'], PL['2n'], 'G Em', 'pulso'), (PL['2n'], PL['2d'], 'As', 'aire'), (PL['2d'], PL['3a'], 'D G D', 'luz'), (PL['3a'], PL['3b'], 'Gm Dm', 'aire'), (PL['3b'], PL['3c'], 'Bb As', 'medio'), (PL['3c'], pal('F10', 'recomendamos'), 'G Em Bm', 'pulso'), (pal('F10', 'recomendamos'), PL['4a'], 'A D', 'luz'),
      (PL['4a'], PL['4b'], 'Bm G', 'noche'), (PL['4b'], PL['4c'], 'D9', 'aire'), (PL['4c'], mudo, 'Em Gm', 'noche'), (vuelve, pal('F13', 'conectamos'), 'G D', 'pulso'), (pal('F13', 'conectamos'), PL['4e'], 'Em G A D', 'pulso'), (PL['4e'], PL['4f'], 'Bm', 'aire'), (PL['4f'], PL['5a'], 'D', 'luz'), (PL['5a'], PL['5b'], 'G D', 'medio'), (PL['5b'], alerta, 'Bm', 'pulso'), (alerta, PL['5c'], 'Gm', 'noche'), (PL['5c'], cita, 'Em', 'medio'), (cita, PL['5d'], 'D', 'luz'), (PL['5d'], PL['6a'], 'G A D', 'pulso'),
      (PL['6a'], PL['6b'], 'G Bm G', 'piano'), (PL['6b'], PL['6c'], 'D A', 'piano'), (PL['6c'], pal('F20', 'tengas') - .7, 'Bm G D Em', 'piano'), (pal('F20', 'tengas') - .7, PL['6d'], 'As', 'aire'), (PL['6d'], TI['duracion'], 'D', 'fin')]
pad, arp, baj, per, cam, res = (Pista() for _ in range(6)); piano, cuerdas, pizz, mar = [], [], [], []
for a, b, cs, e in TR:
    cs = cs.split(); L = (b - a) / len(cs)
    for i, c in enumerate(cs):
        r, ns = AC[c]; t0 = a + i * L; t1 = t0 + L; vivo = e in ('luz', 'pulso', 'fin')
        pad.pon(t0, colchon(ns, L, {'brio': 480, 'noche': 420, 'aire': 700, 'medio': 760, 'pulso': 1000, 'luz': 1500, 'piano': 800, 'fin': 1300}[e], 1. if vivo else .6, .12 if vivo or i else .35, .9), {'brio': .10, 'noche': .34, 'aire': .34, 'medio': .30, 'pulso': .34, 'luz': .52, 'piano': .36, 'fin': .50}[e])
        n = max(1, round(L / .25)); q = L / n
        for k in range(n):                                                         # la rejilla se ajusta al largo del acorde: nunca queda un compás cojo contra el corte
            t = t0 + k * q
            if e == 'brio' and k % 8 in (0, 2, 3, 5, 6): pizz.append((t, .22, ns[(0, 0, 2, 1, 0, 3, 1)[k % 7]] + (0 if k % 8 else -12), 84 if k % 8 == 0 else 66)); k % 8 in (2, 6) and per.pon(t, soplo(.05, 1700, 6000, .012), .34, .3)
            if e in ('pulso', 'medio'):
                pt = (0, 2, 1, 3, 2, 1, 3, 2)[k % 8]; arp.pon(t, pulsada(ns[pt] + 12, .2, 2700 if e == 'pulso' else 1900, 700, .11), (.36 if e == 'pulso' else .22) * (1.2 if k % 4 == 0 else .9), .6 * np.sin(k * .8))
                if e == 'pulso': arp.pon(t + q / 2, pulsada(ns[(pt + 1) % 4] + 12, .15, 2300, 620, .08), .16, -.5 * np.sin(k * .8)); k % 2 == 0 and per.pon(t, bombo(.24, 48), .52); per.pon(t + q / 2, soplo(.04, 7000, 15000, .009), .12, .3); k % 4 == 2 and per.pon(t, soplo(.2, 1000, 7000, .04), .20)
                elif k % 4 == 0: per.pon(t, bombo(.24, 48), .30)
                if e == 'medio' and k % 2: per.pon(t, soplo(.04, 6500, 14000, .008), .10, -.3)
            if e in ('luz', 'fin') and k < 5: cam.pon(t0 + k * .125, campana((ns[k % 4] + 12 if k < 4 else ns[2] + 24), 2.6, 1.3, 1.1), .24, -.4 + .2 * k)
            if e == 'noche' and k % 2 == 0: per.pon(t, soplo(.05, 2600, 7000, .006), .20 if k % 4 == 0 else .11, .3); k % 6 == 0 and cam.pon(t, campana(ns[(k // 2) % 4] + 12, 2.2, 1.1, .8), .12, .4)
        if e != 'brio':
            if e in ('pulso', 'medio'):
                m = max(1, round(L / .5)); [baj.pon(t0 + k * L / m, grave(r, L / m * .8, 320 if e == 'pulso' else 240), .56 if e == 'pulso' else .44) for k in range(m)]
            else: x = grave(r, L - .04, 230); baj.pon(t0, x * np.linspace(1, .5, len(x)), .48)
            cuerdas.extend((t0, L + .1, x, {'luz': 66, 'fin': 60, 'piano': 52, 'pulso': 46}.get(e, 36)) for x in ns)
        if e == 'piano': [piano.append((t0 + k * L / 4, 1.5, ns[(2, 3, 1, 2)[k]] + 12, (62, 56, 50, 54)[k])) for k in range(4)]; piano.append((t0, L, ns[0] - 12, 50))
        if e == 'fin': [piano.append((t0 + k * .125, 3, x, 74)) for k, x in enumerate((62, 66, 69, 74, 78))]; piano.append((t0, 3.2, 38, 64))
for t, v in ((wa, .95), (PL['1c'], .5), (k2, .6), (pal('F6', 'catorce'), .7), (PL['2d'], .5), (PL['4f'], .8), (PL['6d'], .55)): per.pon(t, bombo(.6, 38), v)
for t, d, v in ((wa, 1.4, .5), (PL['2d'], 1.0, .28), (PL['4f'], .9, .30), (PL['5d'], 1.0, .25), (PL['6d'], 1.3, .30)): res.pon(t - d, subida(d, 350, 6200), v)
con = lambda x, *e: Pedalboard(list(e))(x.astype(np.float32), SR)
m = {'pad': pad.sale(HighpassFilter(150), Chorus(.35, .25, 7, 0, .35), Reverb(.75, .5, .28, .8, 1.)), 'arp': arp.sale(HighpassFilter(180), Delay(.375, .22, .16), Reverb(.5, .55, .16, .86, 1.)), 'bajo': baj.sale(HighpassFilter(32), LowpassFilter(1400)), 'perc': per.sale(Reverb(.3, .7, .09, .93, 1.)), 'campanas': cam.sale(HighpassFilter(300), Delay(.375, .28, .2), Reverb(.85, .4, .36, .76, 1.)), 'subidas': res.sale(HighpassFilter(200), Reverb(.6, .5, .25, .8, 1.)),
     'piano': con(banco(0, piano), HighpassFilter(110), Reverb(.75, .45, .30, .78, 1.)), 'cuerdas': con(banco(49, cuerdas), HighpassFilter(170), Reverb(.8, .5, .3, .8, 1.)), 'pizz': con(banco(45, pizz), HighpassFilter(90), Reverb(.45, .5, .2, .88, 1.))}
NIV = {'pad': -22, 'arp': -23, 'bajo': -20.5, 'perc': -22, 'campanas': -27, 'subidas': -32, 'piano': -26, 'cuerdas': -26, 'pizz': -30}; tot = np.zeros((2, N), np.float32)
for k, x in m.items(): tot += (x * 10 ** (NIV[k] / 20) / (np.sqrt((x ** 2).mean()) + 1e-9)).astype(np.float32)
calla = np.ones(N)                                                                  # silencios escritos: tras la burla de las etiquetas, tras "¿a quién crees que le compró?" y antes de "queremos"
for a, b, v in ((pal('F1', 'menos') - .04, pal('F1', 'menos') + .5, .05), (mudo, vuelve, .03), (wa - .16, wa - .01, .25), (pal('F20', 'tengas') - .75, pal('F20', 'tengas') + .1, .45)): calla = np.minimum(calla, 1 - (1 - v) * np.clip(np.minimum((s - a + .10) / .10, (b + .15 - s) / .15), 0, 1))
D = TI['duracion']; tot = con(tot * calla * np.minimum(1, s / .01) * np.clip((D - .15 - s) / 1.3, 0, 1), Compressor(-15, 1.8, 15, 180), HighShelfFilter(6500, 1.), LowShelfFilter(90, -1.)); tot *= .8 / abs(tot).max(); sf.write(f'{AU}/musica.wav', tot.T, SR, subtype='PCM_24')

# ================================================================ Efectos
E = np.zeros((2, N + SR * 8))
def pon(t, x, db, lado=None): x = np.asarray(x); x = FX.est(x) if x.ndim == 1 else x; x = x / (abs(x).max() + 1e-9) * 10 ** (db / 20); i = int(t * SR); a = max(0, -i); n = min(x.shape[1], E.shape[1] - i); E[:, i + a:i + n] += x[:, a:n]
def toque(n=72, cae=.05): t = FX.T(.35); f = hz(n); return FX.rv(FX.est((np.sin(2 * np.pi * f * t + 1.2 * np.exp(-t / .02) * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t / cae) + .3 * FX.bp(FX.nz(.35), 1500, 6000) * np.exp(-t / .006)) * np.minimum(1, t / .001)), .12, .3)
def aviso(ns=(81, 88)): t = FX.T(.7); return FX.rv(FX.est(sum(np.where(t > k * .09, np.sin(2 * np.pi * hz(n) * (t - k * .09)) * np.exp(-np.clip(t - k * .09, 0, 9) / .13), 0) for k, n in enumerate(ns))), .2, .5)
def llave(): t = FX.T(.5); return FX.rv(FX.est(FX.bp(FX.nz(.5), 300, 3000) * np.exp(-t / .012) + .8 * np.sin(2 * np.pi * 70 * t) * np.exp(-t / .05)), .22, .75)
def tecla(): t = FX.T(.08); return FX.bp(FX.nz(.08), 1800, 7000) * np.exp(-t / .006)
pon(.22, toque(74), -9); [pon(t, toque(n, .04), -17) for t, n in zip(np.linspace(pal('F1', 'todos') + .1, 3.6, 12), (76, 77, 79, 81, 76, 82, 77, 84, 79, 86, 81, 88))]
pon(pal('F1', 'menos'), toque(57, .10), -7); pon(pal('F1', 'menos') + .14, toque(50, .14), -8); pon(.9, FX.papeles(3.2), -22)
pon(PL['1c'], FX.activa(n=74), -14); pon(PL['1c'] + 1.3, FX.activa(n=81), -13); pon(wa - .25, FX.ola(2.2), -10); pon(wa, FX.golpe(), -8)
for t in (PL['1e'], k1, k2): pon(t - .16, FX.nm(FX.barre(.35, lambda k: 500 + 3200 * k, .7)) * np.hanning(int(.35 * SR)), -17); pon(t, toque(62, .08), -14)
for k, t in enumerate((pal('F5', 'dos') - .1, pal('F5', 'dos') + .18, pal('F5', 'dos') + .46, PL['2b'] + .05, pal('F6', 'veinte') - .05, pal('F6', 'diez') - .1, pal('F6', 'diez') + .25, pal('F6', 'tarea') - .1)): pon(t, toque((74, 76, 79, 69, 74, 71, 73, 74)[k], .05), -17)
pon(pal('F6', 'catorce') - .05, FX.activa(n=86), -12); pon(PL['2c'] - .1, FX.hoja(.8), -17); pon(pal('F7', 'automatizamos') - .1, FX.barrido(2.0), -19); pon(pal('F7', 'cincuenta') - .15, toque(76), -17); pon(pal('F7', 'sesenta') - .15, toque(79), -17); pon(pal('F7', 'sesenta') + .15, FX.activa(n=81), -13); pon(PL['2n'] + .15, aviso((81, 86)), -12); pon(pal('F8', 'mitad'), FX.activa(n=78), -14); pon(pal('F8', 'recupera'), FX.activa(n=86), -15)
[pon(PL['3a'] + .7 + k * .24, tecla(), -20) for k in range(8)]; pon(PL['3b'] + .1, FX.barrido(1.5), -19); pon(PL['3b'] + 1.3, FX.activa(n=69), -15); [pon(pal('F10', w) - .2, toque(n), -16) for w, n in (('ventas', 74), ('inventario', 78), ('plazos', 81))]; pon(pal('F10', 'recomendamos') - .2, FX.barrido(1.2), -21); [pon(pal('F10', w) - .1, FX.activa(n=n), -15) for w, n in (('pedir', 78), ('cuanto', 81))]; pon(max(pal('F10', 'cuanto') + .3, min(pal('F10', 'cuando') - .05, PL['4a'] - 1.7)), FX.activa(n=86), -13)
pon(PL['4a'], FX.sala(FR['F12']['sale'] - PL['4a']), -30); pon(pal('F11', 'cliente') - .1, aviso((76, 83)), -14); pon(PL['4b'] + .05, FX.nm(FX.barre(1., lambda k: 300 + 2500 * k, .8)) * np.hanning(SR), -21); pon(PL['4b'] + .80, aviso((72, 76)), -17); pon(pal('F11', 'diez', 1) - .1, aviso((81, 88)), -13); pon(FR['F12']['entra'] + .55, aviso((67, 62)), -13)
pon(pal('F13', 'respondes') + .35, aviso((79, 86)), -15); pon(pal('F13', 'inventario') - .25, toque(76), -16); pon(pal('F13', 'precios') - .25, toque(81), -16); pon(pal('F13', 'inventario') + .1, FX.barrido(.8), -24); pon(pal('F13', 'precios') + .1, FX.barrido(.8), -24); pon(pal('F13', 'cotizacion') - .2, aviso((79, 86)), -14); pon(pal('F13', 'enlace') - .1, FX.activa(n=86), -14)
[pon(PL['4e'] + x, llave(), -8) for x in (.45, .80, 1.15)]; pon(PL['4f'] + .35, FX.cristal(), -13); pon(PL['4f'] + .55, aviso((86, 93)), -15)
pon(PL['5a'], FX.motor(PL['5c'] - PL['5a']), -27); [pon(alerta + k * .42, FX.activa(.4, 0, 70 if k % 2 else 71), -14) for k in range(int((PL['5c'] - alerta) / .42) + 1)]; pon(PL['5c'] + .12, aviso((76, 76)), -14); pon(cita, FX.activa(n=86), -14); pon(cita + .35, aviso((79, 84)), -17)
pon(pal('F17', 'maquina') - .1, FX.golpe(1.2), -13); [pon(pal('F17', 'servicio') - .15 + k * .17, toque(n, .06), -15) for k, n in enumerate((62, 64, 66, 67, 69, 71, 73, 74, 76, 78, 81))]
llena = pal('F20', 'tengas') - .95; tl = FX.T(1.0); pon(llena, FX.rv(FX.est(sum(np.sin(2 * np.pi * np.cumsum(hz(n) * 2 ** (np.clip(tl / .8, 0, 1) * 5 / 12)) / SR) for n in (62, 69, 74)) * np.sin(np.pi * np.clip(tl / 1., 0, 1)) ** .8), .35, .7), -17); pon(llena + .78, FX.activa(1., 0, 86), -13); [pon(pal('F18', w) + d, FX.nm(FX.roce(l, int(l * 18), 2200, 9000)), -25) for w, d, l in (('quita', -.65, .7), ('tiempo', -.5, .7), ('impidiendo', -.75, .7), ('crecer', -.55, .7))]; pon(PL['6d'], FX.cristal(), -14); E = con(E[:, :N], HighpassFilter(35)); E[:, -int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR)); sf.write(f'{AU}/efectos.wav', E.T * .5, SR, subtype='PCM_24')

# ================================================================ Mezcla
def medir(x): f = f'{AU}/_m.wav'; sf.write(f, x.T, SR, subtype='FLOAT'); t = subprocess.run(['ffmpeg', '-nostats', '-hide_banner', '-i', f, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; os.remove(f); t = t[t.rindex('Summary'):]; c = lambda k: float(t.split(k)[1].split()[0]); return c('I:'), c('Peak:'), c('LRA:')
def techo(x, lim=10 ** (-1.25 / 20)): p = np.abs(resample_poly(x, 4, 1, axis=1)).max(0).reshape(-1, 4).max(1)[:x.shape[1]]; k = np.minimum(1, lim / np.maximum(p, 1e-9)); n = int(.004 * SR); k = -maximum_filter1d(-k, 2 * n + 1); return x * gaussian_filter1d(k, n / 2.5)
def cede(v, cuanto, ataque=.09, suelta=.40):
    e = np.sqrt(np.convolve(v[0] ** 2, np.ones(1440) / 1440, 'same'))[::48]; on = maximum_filter1d((e > .012).astype(np.float32), 260); a, b = 1 - np.exp(-1 / (ataque * 1000)), 1 - np.exp(-1 / (suelta * 1000)); y = 0.; o = np.empty(len(on))
    for i, x in enumerate(np.r_[on[90:], np.zeros(90)]): y += (x - y) * (a if x > y else b); o[i] = y
    return 10 ** (-cuanto * np.interp(np.arange(N), np.arange(len(o)) * 48, o) / 20)
if not TI.get('voz'):                                                               # sin voz: música y efectos solos, algo más bajos
    x = tot * 10 ** ((-20 - medir(tot)[0]) / 20) + E * .5 * 10 ** (1.5 / 20); x = x.astype(np.float32); LU = -18
    for _ in range(4): i, p, r = medir(techo(x)); x = x * 10 ** ((LU - i) / 20) if abs(i - LU) > .05 else x
    y = techo(x); i, p, r = medir(y); [sf.write(f'{AU}/{n}.wav', y.T, SR, subtype='PCM_24') for n in ('mezcla', 'musica_y_efectos')]; print(f'sin voz: {i:.1f} LUFS, pico real {p:.1f} dBTP, margen {r:.1f} LU'); sys.exit()
v = sf.read(f'{A}/voces/narracion.wav', dtype='float32')[0]; v = np.r_[v, np.zeros(max(0, N - len(v)), np.float32)][:N]; v = v * 10 ** (-20 / 20) / np.sqrt((v[np.abs(v) > .01] ** 2).mean()); v = con(v[None], HighpassFilter(75), PeakFilter(240, -1.5, .9), PeakFilter(3400, 1.2, .8), Compressor(-21, 2.4, 6, 110)); v = np.vstack([v, v]); v = v * .97 + con(v, HighpassFilter(300), Reverb(.18, .6, 1., 0., .8)) * .035
mu, ef = tot, E * .5; v = v * 10 ** ((-15.5 - medir(v)[0]) / 20); mu = mu * 10 ** ((-17.5 - medir(mu)[0]) / 20); ef = ef * 10 ** (2.5 / 20); d1, d2 = cede(v, 8.5), cede(v, 3.); hu = con(mu, PeakFilter(2400, -5., .7)); u = (1 - d1) / (1 - 10 ** (-8.5 / 20)); solo = mu; mu = (mu * (1 - u) + hu * u) * d1; efs = ef; ef = ef * d2
for n, x in (('musica_y_efectos', solo + efs), ('mezcla', v + mu + ef)):
    x = x.astype(np.float32)
    for _ in range(4): i, p, r = medir(techo(x)); x = x * 10 ** ((-14 - i) / 20) if abs(i + 14) > .05 else x
    y = techo(x); i, p, r = medir(y); sf.write(f'{AU}/{n}.wav', y.T, SR, subtype='PCM_24'); print(f'{n}: {i:.1f} LUFS, pico real {p:.1f} dBTP, margen {r:.1f} LU')
db = lambda x, a, b: 20 * np.log10(np.sqrt((x[:, a:b] ** 2).mean()) + 1e-9)
print('voz sobre música y efectos:', ' '.join(f"{k}:{db(v, *(a := (int(f['entra'] * SR), int(f['sale'] * SR)))) - db(mu + ef, *a):.0f}" for k, f in FR.items()), 'dB')
