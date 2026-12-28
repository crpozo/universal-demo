"""Música original de la película, compuesta y sintetizada aquí: 60 s, 120 pulsos por minuto (12 cuadros por pulso), de re menor
inquieto (cada quien por su lado) a re mayor abierto (el futuro). Un motivo de cuatro notas, la-re-mi-fa, aparece roto al principio, nunca llega a la última
nota; se completa cuando se enciende el núcleo y vuelve en mayor sobre la marca.

  SF2=ruta/GeneralUser.sf2 python musica.py     renders/promo/audio/musica.wav
Necesita numpy, scipy, pedalboard, soundfile, tinysoundfont y el banco GeneralUser GS (npm pack generaluser, licencia libre)."""
import os, sys, types, numpy as np, soundfile as sf
sys.modules.setdefault('pyaudio', types.ModuleType('pyaudio'))
import tinysoundfont as tsf
from scipy.signal import butter, sosfilt
from pedalboard import Pedalboard, Reverb, Delay, HighpassFilter, LowpassFilter, Compressor, Chorus, HighShelfFilter, LowShelfFilter
A = os.path.dirname(os.path.abspath(__file__)); AU = os.path.join(os.path.dirname(A), 'cinematics/renders/promo/audio'); SF = os.environ.get('SF2', '/tmp/claude-0/s/268014442079/scratchpad/voz/npm/x-generaluser-1.47.1.tgz/package/GeneralUser.sf2')
SR = 48000; DUR = 60.; N = int(SR * DUR); g = np.random.default_rng(11); TAU = 2 * np.pi
hz = lambda n: 440 * 2 ** ((n - 69) / 12); sua = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def filt(x, f, tipo='low', o=2): return sosfilt(butter(o, np.asarray(f) / (SR / 2), tipo, output='sos'), x)
class Pista:
    def __init__(s): s.b = np.zeros((2, N + SR * 6), np.float64)
    def pon(s, t, x, gan=1., pan=0.):
        i = int(round(t * SR)); x = x if x.ndim == 2 else np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)]) * 2 ** .5; n = min(x.shape[1], s.b.shape[1] - i)
        if i >= 0 and n > 0: s.b[:, i:i + n] += x[:, :n] * gan
    def sale(s, *ef): x = s.b[:, :N].astype(np.float32); return Pedalboard(list(ef))(x, SR) if ef else x
def sierra(f, n, fase=0.):
    """Diente de sierra sin aliasing (polyBLEP)."""
    dt = f / SR; p = (np.arange(n) * dt + fase) % 1; y = 2 * p - 1; a = p < dt; q = p[a] / dt; y[a] -= q + q - q * q - 1; a = p > 1 - dt; q = (p[a] - 1) / dt; y[a] -= q * q + q + q + 1; return y
def pulsada(n, d=.5, brillo=2600, cuerpo=700, cae=.16):
    """Nota corta de sintetizador: arranca clara y se cierra."""
    m = int((d + .5) * SR); t = np.arange(m) / SR; f = hz(n); x = sierra(f, m) + .6 * sierra(f * 1.004, m, .3) + .35 * sierra(f / 2, m, .7); return (filt(x, brillo) * np.exp(-t / (cae * .55)) + filt(x, cuerpo) * np.exp(-t / cae) * .9) * np.minimum(1, t / .003) * .3
def campana(n, d=2.6, idx=1.6, cae=.9):
    t = np.arange(int(d * SR)) / SR; f = hz(n); return (np.sin(TAU * f * t + idx * np.exp(-t / .22) * np.sin(TAU * f * 3.01 * t)) * np.exp(-t / cae) + .25 * np.sin(TAU * f * 2.003 * t) * np.exp(-t / (cae * .5))) * np.minimum(1, t / .002) * .28
def colchon(ns, d, corte=900, abre=1., at=.5, su=.9):
    """Acorde sostenido: seis sierras desafinadas por nota, en estéreo, con filtro que se abre."""
    m = int((d + su) * SR); t = np.arange(m) / SR; o = np.zeros((2, m))
    for n in ns:
        for k, (c, p) in enumerate(((-9, -.9), (-5, .6), (-2, -.3), (2, .3), (5, -.6), (9, .9))): x = sierra(hz(n + c / 100), m, g.random()); o += np.stack([x * (1 - p) / 2, x * (1 + p) / 2])
    o /= len(ns) ** .7 * 6; a = np.stack([filt(q, corte) for q in o]); b = np.stack([filt(q, corte * 3.2) for q in o]); u = np.clip(t / d, 0, 1) * abre; return (a * (1 - u * .6) + b * u * .6) * np.minimum(1, t / at) * np.clip((d + su - t) / su, 0, 1) ** 1.4
def grave(n, d, corte=260):
    m = int((d + .08) * SR); t = np.arange(m) / SR; f = hz(n); return (filt(sierra(f, m), corte, o=3) * .8 + np.sin(TAU * f * t) * .75) * np.minimum(1, t / .012) * np.clip((d + .08 - t) / .08, 0, 1) * .5
def bombo(dura=.32, f0=46, golpe=1.): t = np.arange(int(.9 * SR)) / SR; return np.sin(TAU * (f0 * t + 34 * .035 * (1 - np.exp(-t / .035)))) * np.exp(-t / dura * 1.6) * golpe * np.minimum(1, t / .002) * np.minimum(1, (.9 - t) / .1)
def soplo(d, a, b, cae): t = np.arange(int(d * SR)) / SR; return filt(g.normal(0, 1, len(t)), (a, b), 'band') * np.exp(-t / cae) * np.minimum(1, t / .001)
def subida(d, a=300, b=6000):
    """Ruido que crece y se abre hasta el golpe siguiente."""
    m = int(d * SR); u = np.arange(m) / m; x = np.zeros((2, m)); B = 4096; w = np.hanning(B); q = np.fft.rfftfreq(B, 1 / SR)
    for c in range(2):
        r = g.normal(0, 1, m + B)
        for i in range(0, m - B, B // 2): f = a * (b / a) ** (i / m); x[c, i:i + B] += np.fft.irfft(np.fft.rfft(r[i:i + B] * w) * np.exp(-(np.log((q + 1) / f) / .6) ** 2)) * w
    return x * u ** 2.4 * .5
def banco(prog, ev, b=0):
    """Notas (t, dura, nota, fuerza) con un instrumento del banco de sonidos."""
    s = tsf.Synth(samplerate=SR, gain=-6); s.program_select(0, s.sfload(SF), b, prog); ops = sorted([(t, 1, n, v) for t, d, n, v in ev] + [(t + d, 0, n, 0) for t, d, n, v in ev], key=lambda o: (o[0], o[1])); o = []; c = 0
    for t, on, n, v in ops:
        k = min(N, int(t * SR))
        if k > c: o.append(np.frombuffer(bytes(s.generate(k - c)), np.float32).reshape(-1, 2).copy()); c = k
        s.noteon(0, int(n), int(np.clip(v, 1, 127))) if on else s.noteoff(0, int(n))
    if c < N: o.append(np.frombuffer(bytes(s.generate(N - c)), np.float32).reshape(-1, 2).copy())
    return np.concatenate(o)[:N].T

# ---------------------------------------------------------------- armonía: (desde, hasta, bajo, notas del acorde)
Do, Dos, Re, Mi, Fa, Fas, Sol, La, Sib, Si = 36, 37, 38, 40, 41, 42, 31, 33, 34, 35
ACORDES = [(0, 2, Re, (50, 57, 62, 65)), (2, 4, Re, (50, 58, 62, 65)), (4, 5.5, Re, (50, 57, 61, 67)), (5.5, 7.5, Re, (50, 57, 62, 65)), (7.5, 9.5, Sib, (53, 58, 62, 65)), (9.5, 11, Sol, (50, 55, 58, 65)), (11, 13, Re, (50, 57, 62, 64)), (13, 14.5, Sol, (50, 55, 58, 62, 65)), (14.5, 15.5, La, (52, 57, 62, 64)),
    (15.5, 17.5, Fa, (53, 60, 65, 67, 69)), (17.5, 19, Mi, (55, 60, 64, 67)), (19, 20.5, Re, (53, 57, 60, 65)), (20.5, 22.5, Sib, (53, 58, 62, 65, 72)), (22.5, 24.5, La, (53, 60, 65, 69)), (24.5, 26.5, Sib, (53, 58, 62, 69)), (26.5, 28, Do, (55, 60, 64, 67, 74)), (28, 30, Fa, (53, 57, 60, 65, 72)),
    (30, 32, Re, (53, 57, 60, 65)), (32, 34, Sib, (53, 58, 62, 65)), (34, 35.5, Fa, (53, 57, 60, 69)), (35.5, 37.5, Do, (55, 60, 64, 67)), (37.5, 39, Re, (53, 57, 62, 65)), (39, 40.5, Do, (52, 55, 60, 67)),
    (40.5, 42.5, Sib, (53, 58, 62, 65)), (42.5, 44, Sib, (52, 55, 60, 64)), (44, 45.5, Re, (53, 57, 62, 65)), (45.5, 46.5, Sol, (53, 58, 62, 69)), (46.5, 47, La, (52, 57, 62, 64)), (47, 49, Re, (54, 57, 62, 66, 69)),
    (49, 50.5, Si, (54, 59, 62, 66)), (50.5, 52.5, Sol, (55, 59, 62, 69)), (52.5, 54, Re, (54, 57, 62, 66, 69)), (54, 55, Dos, (52, 57, 61, 64, 69)), (55, 56, Si, (54, 59, 62, 69)), (56, 58.5, Sol, (55, 59, 62, 66)), (58.5, 60, Re, (50, 57, 62, 66, 69, 76))]
en = lambda t: next(a for a in ACORDES if a[0] <= t < a[1])
NUC, VOZ, NOCHE, ALBA, FUT, ROB, PREG, MARCA = 15.5, 30, 40.5, 47, 49, 52.5, 56, 58.5                       # se enciende el núcleo, voz, noche, amanece, futuro, robots, pregunta, marca
azul = lambda a: a >= NUC; alto = lambda a: ROB <= a < PREG

pad, arp, bajo, perc, cam, res = (Pista() for _ in range(6)); s = np.arange(N) / SR
# colchones: apagados y con la nota de roce al principio; anchos desde que se enciende el núcleo
for a, b, r, ns in ACORDES: pad.pon(a, colchon(ns, b - a, 520 if not azul(a) else 1500 if alto(a) or a >= MARCA else 700 if NOCHE <= a < ALBA else 950, .5 if not azul(a) else 1, (.35 if azul(a) else .12) if a else .02, 1.1 if azul(a) else .35), .30 if not azul(a) else .55 if alto(a) else .42)
# pulsos: al principio tropiezan (tres contra cuatro, con huecos); después corren parejos
for k in range(int(14.5 / .25)):
    t = k * .25; a = en(t); hueco = (k * 7 % 16) in (3, 6, 11, 14); tarde = .018 * ((k * 5) % 7 - 3) / 3; f = 1 if t < 11 else .6
    if not hueco: n = a[3][(k * 3) % 3] + 12 * ((k % 3) == 2); arp.pon(max(0, t + tarde), pulsada(n, .2, 1700, 480, .09), (.55 if k % 3 == 0 else .34) * f, .55 * np.sin(k * 1.9))
    if k % 6 == 1 and 5.4 < t < 11: arp.pon(t, pulsada(a[3][-1] + 13, .15, 2200, 700, .06), .13, -.6)           # segunda menor: el roce
for k in range(int((PREG - 13) / .125)):
    t = 13 + k * .125
    if t < NUC + 2 and k % 2 or NOCHE <= t < 43.5 and k % 4 or 50 <= t < ROB and k % 2: continue
    a = en(t); q = a[3]; pat = (0, 2, 1, 3, 2, 1, 3, 2); n = q[pat[k % 8] % len(q)] + 12 + 12 * (k % 16 in (7, 14)); e = np.interp(t, [13, 15.4, 15.5, 20, 29.9, 30, 40.4, 40.5, 46.9, 47, 49, 52.4, 52.5, 56], [.05, .30, .22, .34, .36, .20, .24, .14, .36, .30, .22, .34, .44, .40])
    arp.pon(t, pulsada(n, .2, np.interp(t, [13, 30, 40, 47, 52.5, 56], [1500, 2500, 1600, 2800, 3400, 3000]), 620 if t < ROB else 900, .10 + .05 * sua(20, 45, t)), e * (1.25 if k % 8 == 0 else .8 + .2 * (k % 2 == 0)), .6 * np.sin(k * .77))
# bajo
for a, b, r, ns in ACORDES:
    if a < 13:
        for k in range(int((b - a) / .5)):
            if (int(a * 2) + k) % 4 != 3: bajo.pon(a + k * .5, grave(r, .30, 210), .62)
    elif alto(a):
        for k in range(int((b - a) / .25)): bajo.pon(a + k * .25, grave(r + 12 * (k % 4 == 3), .21, 520), .62)
    elif 13 <= a < NUC or 43 <= a < ALBA:
        for k in range(int((b - a) / .25)): u = (a + k * .25 - (13 if a < NUC else 43)) / (2.5 if a < NUC else 4); bajo.pon(a + k * .25, grave(r, .2, 220 + 500 * u ** 1.6), .34 + .24 * u)
    elif NUC <= a < NOCHE:
        for k in range(int((b - a) / .5)): bajo.pon(a + k * .5, grave(r, .42, 300 if a >= 20 else 230), .5 if VOZ <= a < 35 else .58)
    else: x = grave(r, b - a - .05, 240); bajo.pon(a, x * np.linspace(1, .55, len(x)), .5 if a < MARCA else .6)
# percusión: tictac nervioso y golpes sueltos, luego pulso limpio; la noche casi calla; los robots traen el pulso completo
for k in range(26): perc.pon(k * .5 + (.02 if k % 5 == 3 else 0), soplo(.05, 2600, 7000, .006), .30 if k % 2 == 0 else .16, .35 * (-1) ** k)
for t in (.0, 5.5, NUC, 40.5, ALBA, ROB): perc.pon(t, bombo(.62, 38), .95 if t in (NUC, ROB) else .6)
for t in (2.0, 3.25, 7.25, 7.75, 9.5, 10.75, 11.0): perc.pon(t, bombo(.3, 52), .38)
for k in range(int((40 - 19.5) / .5)): t = 19.5 + k * .5; perc.pon(t, bombo(.26, 48), (.34 + .22 * sua(20, 27, t)) * (.6 if VOZ <= t < 35 else 1))
for k in range(int((40 - 19.5) / .125)):
    t = 19.5 + k * .125
    if k % 4 == 2: perc.pon(t, soplo(.05, 6000, 14000, .012), .10, .3)
    if 35.5 <= t < 37.5 and k % 2: perc.pon(t, soplo(.03, 7000, 15000, .006), .06, -.35)
for a, n in ((14.25, 10), (45.75, 10), (51.5, 8)): [perc.pon(a + k * .125, soplo(.12, 700, 5200, .03), .05 + .02 * k) for k in range(n)]                 # redobles cortos
for k in range(14):
    t = ROB + k * .25
    if k % 2 == 0: perc.pon(t, bombo(.3, 48), .78)
    if k % 4 == 2: perc.pon(t, soplo(.25, 900, 6500, .05) + soplo(.25, 1500, 9000, .012), .22)
    perc.pon(t, soplo(.06, 6500, 15000, .014 if k % 2 else .008), .17 if k % 2 else .09, .3); perc.pon(t + .125, soplo(.03, 7500, 15000, .006), .07, -.35)
for t, d, v in ((13.4, 2.1, .5), (18.9, 1.6, .26), (44.0, 3.0, .40), (51.0, 1.5, .42), (57.3, 1.2, .25)): res.pon(t, subida(d, 350, 6200), v)
# motivo la-re-mi-fa: roto, entero, pregunta y respuesta, y en mayor sobre la marca
piano, cuerdas, clar = [], [], []
def motivo(t, ns, paso=.5, v=74, lista=piano, d=1.4): lista.extend((t + k * paso, d, n, v + 3 * k) for k, n in enumerate(ns))
motivo(1.0, (69, 74, 76), .375, 60); motivo(6.0, (69, 74, 76), .5, 64); motivo(9.75, (69, 74, 76), .375, 58); motivo(11.5, (69, 74, 76), .5, 52)
motivo(NUC, (69, 74, 76, 77, 81), .5, 74, d=2.2); motivo(19.0, (81, 79, 77, 76), .375, 62, d=2); motivo(28.0, (72, 77, 79, 81), .5, 66, d=2)
for k, (t, n) in enumerate(((20.75, 84), (21.92, 81), (22.52, 86), (23.5, 82), (24.75, 88), (25.5, 84), (27.25, 91), (36.25, 86), (36.75, 89))): cam.pon(t, campana(n, 2.4, 1.2, .7), .17, (-1) ** k * .45)
motivo(30.25, (57, 62, 64, 65), .3, 78, clar, .34)
for t0 in (31.75, 39.0): [cam.pon(t0 + k * .1875, campana(n, 3, 1.5, 1.), .26, .35) for k, n in enumerate((69, 74, 76, 77, 81))]
for k, (t, n) in enumerate(((40.75, 74), (41.75, 77), (42.5, 72), (43.25, 79), (44, 77), (44.5, 81), (45, 77), (45.25, 84), (45.5, 82), (45.75, 86), (46, 84), (46.25, 88), (46.5, 86), (46.75, 88))): cam.pon(t, campana(n, 1.8, 1.1, .5), .13 + .008 * k, .7 * np.sin(k * 2.1))
motivo(ALBA, (69, 74, 76, 78), .5, 66, d=2.4); motivo(49.5, (74, 78, 76), .75, 58, d=2.2); motivo(ROB, (69, 74, 76, 78), .375, 88, d=1.6); motivo(54.0, (76, 73, 69), .375, 82, d=1.4); motivo(55.0, (78, 81), .5, 80, d=1.6); motivo(56.0, (79, 74), 1.0, 58, d=2.2)
for k, (n, v) in enumerate(((69, .30), (74, .30), (76, .28), (78, .36))): cam.pon(MARCA + k * .125, campana(n, 3, 1.3, 1.7), v, -.3 + .2 * k); piano.append((MARCA + k * .125, 1.4, n, 74))
for n in (38, 50, 57): piano.append((MARCA, 1.45, n, 62))
for a, b, r, ns in ACORDES:
    if a >= 19: v = 40 + 10 * sua(19, 28, a) - 10 * (VOZ <= a < 35) - 8 * (NOCHE <= a < 44) + 8 * (ALBA <= a < FUT) + 34 * alto(a) - 4 * (a >= PREG); cuerdas.extend((a, b - a + .1, n + (12 if alto(a) and n < 58 else 0), v) for n in ns[-4:])
esp = lambda *e: Pedalboard(list(e)); con = lambda e, x: e(x.astype(np.float32), SR)
m = {'pad': pad.sale(HighpassFilter(150), Chorus(.35, .25, 7, 0, .35), Reverb(.75, .5, .28, .8, 1.)), 'arp': arp.sale(HighpassFilter(170), Delay(.375, .28, .20), Reverb(.6, .55, .18, .85, 1.)), 'bajo': bajo.sale(HighpassFilter(30), LowpassFilter(1400)), 'perc': perc.sale(Reverb(.35, .7, .10, .92, 1.)),
     'campanas': cam.sale(HighpassFilter(300), Delay(.375, .30, .22), Reverb(.85, .4, .38, .75, 1.)), 'subidas': res.sale(HighpassFilter(200), Reverb(.6, .5, .25, .8, 1.)),
     'piano': con(esp(HighpassFilter(120), Reverb(.8, .45, .34, .75, 1.)), banco(0, piano)), 'cuerdas': con(esp(HighpassFilter(170), Reverb(.8, .5, .3, .8, 1.)), banco(49, cuerdas)), 'clarinete': con(esp(Reverb(.7, .5, .3, .8, 1.)), banco(71, clar))}
NIVEL = {'pad': -21, 'arp': -22.5, 'bajo': -19.5, 'perc': -21, 'campanas': -25, 'subidas': -30, 'piano': -23, 'cuerdas': -24.5, 'clarinete': -28}          # dB medios de cada familia en toda la pieza
bomba = np.ones(N)                                                                                                    # el bombo abre un hueco leve en lo sostenido
for k in range(7): i = int((ROB + k * .5) * SR); q = np.arange(int(.42 * SR)) / SR; bomba[i:i + len(q)] = np.minimum(bomba[i:i + len(q)], 1 - .38 * np.exp(-q / .13))
tot = np.zeros((2, N), np.float32)
for k, x in m.items():
    r = np.sqrt((x ** 2).mean()) + 1e-9; x = x * 10 ** (NIVEL[k] / 20) / r * (bomba if k in ('pad', 'bajo', 'cuerdas', 'arp') else 1); tot += x.astype(np.float32); print(f'{k:10s} pico {abs(x).max():.2f}')
forma = np.interp(s, [0, 5.5, 11, 13, 15.4, 15.5, 20.5, 29.8, 30, 40, 40.5, 46.9, 47, 49, 52.4, 52.5, 55.9, 56.6, 57.8, 58.5, 59.2, 60], [.80, .86, .82, .80, 1.0, 1.0, .96, 1., .84, .90, .76, 1.0, .98, .84, .98, 1.18, 1.18, .84, .62, .95, .85, .0]) * np.minimum(1, s / .004); forma *= 1 - .5 * np.exp(-((s - NUC + .14) / .07) ** 2) - .45 * np.exp(-((s - ROB + .14) / .07) ** 2)      # un respiro antes de los dos golpes
tot = Pedalboard([Compressor(-15, 1.8, 15, 180), HighShelfFilter(6500, 1.0), LowShelfFilter(90, -1.)])((tot * forma).astype(np.float32), SR); tot *= .8 / abs(tot).max(); os.makedirs(AU, exist_ok=True); sf.write(f'{AU}/musica.wav', tot.T, SR, subtype='PCM_24')
for a, b in ((0, 11), (11, 15), (15, 20), (20, 30), (30, 40), (40, 47), (47, 52), (52, 56), (56, 60)): x = tot[:, a * SR:b * SR]; print(f'{a}-{b} s: {20 * np.log10(np.sqrt((x ** 2).mean())):.1f} dB')
