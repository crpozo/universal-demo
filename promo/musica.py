"""Música original de la película, compuesta y sintetizada aquí: 55 s, 120 pulsos por minuto (12 cuadros por pulso), de re menor
inquieto (ámbar) a re mayor abierto (azul). Un motivo de cuatro notas, la-re-mi-fa, aparece roto al principio, nunca llega a la última
nota; se completa al entrar el azul y vuelve en mayor sobre la marca.

  SF2=ruta/GeneralUser.sf2 python musica.py     promo/audio/musica.wav
Necesita numpy, scipy, pedalboard, soundfile, tinysoundfont y el banco GeneralUser GS (npm pack generaluser, licencia libre)."""
import os, sys, types, numpy as np, soundfile as sf
sys.modules.setdefault('pyaudio', types.ModuleType('pyaudio'))
import tinysoundfont as tsf
from scipy.signal import butter, sosfilt
from pedalboard import Pedalboard, Reverb, Delay, HighpassFilter, LowpassFilter, Compressor, Chorus, HighShelfFilter, LowShelfFilter
A = os.path.dirname(os.path.abspath(__file__)); SF = os.environ.get('SF2', '/tmp/claude-0/s/268014442079/scratchpad/voz/npm/x-generaluser-1.47.1.tgz/package/GeneralUser.sf2')
SR = 48000; DUR = 55.; N = int(SR * DUR); g = np.random.default_rng(11); TAU = 2 * np.pi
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
ACORDES = [(0, 2, Re, (50, 57, 62, 65)), (2, 4, Re, (50, 58, 62, 65)), (4, 5, Re, (50, 57, 61, 67)), (5, 7, Re, (50, 57, 62, 65)), (7, 9, Sib, (53, 58, 62, 65)), (9, 10.5, Sol, (50, 55, 58, 65)), (10.5, 12, La, (52, 57, 62, 64)),
    (12, 14, Fa, (53, 60, 65, 67, 69)), (14, 16, Mi, (55, 60, 64, 67)), (16, 18, Re, (53, 57, 60, 65)), (18, 20, Sib, (53, 58, 62, 65, 72)), (20, 22, La, (53, 60, 65, 69)), (22, 24, Sib, (53, 58, 62, 69)), (24, 27, Do, (55, 60, 64, 67, 74)),
    (27, 29, Re, (53, 57, 60, 65)), (29, 31, Sib, (53, 58, 62, 65)), (31, 32.5, Fa, (53, 57, 60, 69)), (32.5, 34, Do, (55, 60, 64, 67)), (34, 36, Sib, (53, 58, 62, 65)), (36, 38, Sib, (52, 55, 60, 64)), (38, 39.5, Re, (53, 57, 62, 65)), (39.5, 40.5, Sol, (53, 58, 62, 69)), (40.5, 42, La, (52, 57, 62, 64)),
    (42, 44, Re, (54, 57, 62, 66, 69)), (44, 45.5, Dos, (52, 57, 61, 64, 69)), (45.5, 47, Si, (54, 59, 62, 69)), (47, 49, Sol, (55, 59, 62, 69)), (49, 50.5, Fas, (54, 57, 62, 69)), (50.5, 53, Sol, (55, 59, 62, 66)), (53, 55, Re, (50, 57, 62, 66, 69, 76))]
en = lambda t: next(a for a in ACORDES if a[0] <= t < a[1])

pad, arp, bajo, perc, cam, res = (Pista() for _ in range(6)); s = np.arange(N) / SR
# colchones: apagados y con la nota de roce en el ámbar; anchos desde el azul
for a, b, r, ns in ACORDES:
    azul = a >= 12; alto = a >= 42; pad.pon(a, colchon(ns, b - a, 520 if not azul else 950 if not alto else 1500, .5 if not azul else 1, (.35 if azul else .12) if a else .02, 1.1 if azul else .35), .30 if not azul else .42 if not alto else .55)
# pulsos: en el ámbar tropiezan (tres contra cuatro, con huecos); en el azul corren parejos
for k in range(int(12 / .25)):
    t = k * .25; a = en(t); hueco = (k * 7 % 16) in (3, 6, 11, 14); tarde = .018 * ((k * 5) % 7 - 3) / 3
    if not hueco: n = a[3][(k * 3) % 3] + 12 * ((k % 3) == 2); arp.pon(max(0, t + tarde), pulsada(n, .2, 1700, 480, .09), .55 if k % 3 == 0 else .34, .55 * np.sin(k * 1.9))
    if k % 6 == 1 and t > 4.9: arp.pon(t, pulsada(a[3][-1] + 13, .15, 2200, 700, .06), .13, -.6)           # segunda menor: el roce
for k in range(int(30 / .125)):
    t = 12 + k * .125
    if t < 14 and k % 2: continue
    a = en(t); q = a[3]; pat = (0, 2, 1, 3, 2, 1, 3, 2); n = q[pat[k % 8] % len(q)] + 12 + 12 * (k % 16 in (7, 14)); e = .20 + .16 * sua(12, 20, t) + .10 * sua(34, 41, t); baja = .55 if 27 <= t < 34 else 1
    arp.pon(t, pulsada(n, .2, 1500 + 1500 * sua(18, 41, t), 620, .10 + .05 * sua(20, 40, t)), e * baja * (1.25 if k % 8 == 0 else .8 + .2 * (k % 2 == 0)), .6 * np.sin(k * .77))
for k in range(int(7.5 / .125)):
    t = 42 + k * .125; a = en(t); q = a[3]; n = q[(0, 2, 4, 3, 1, 3, 2, 4)[k % 8] % len(q)] + 12 + 12 * (k % 4 == 3); arp.pon(t, pulsada(n, .25, 3400, 900, .15), .40 * (1.2 if k % 4 == 0 else .85) * (1 - .8 * sua(48.8, 49.5, t)), .7 * np.sin(k * .77))
# bajo
for a, b, r, ns in ACORDES:
    if a < 12:
        for k in range(int((b - a) / .5)):
            if (int(a * 2) + k) % 4 != 3: bajo.pon(a + k * .5, grave(r, .30, 210), .62)
    elif a < 34:
        for k in range(int((b - a) / .5)): bajo.pon(a + k * .5, grave(r, .42, 230 + 90 * (a >= 20)), .5 if 27 <= a else .58)
    elif a < 42:
        for k in range(int((b - a) / .25)): bajo.pon(a + k * .25, grave(r, .2, 260 + 16 * (a - 34 + k * .25) ** 1.6), .40 + .024 * (a - 34))
    elif a < 49:
        for k in range(int((b - a) / .25)): bajo.pon(a + k * .25, grave(r + 12 * (k % 4 == 3), .21, 520), .62)
    else: x = grave(r, b - a - .05, 240); bajo.pon(a, x * np.linspace(1, .55, len(x)), .55 if a < 53 else .6)
# percusión: tictac nervioso y golpes sueltos, luego pulso limpio, clímax completo y silencio
for k in range(24): perc.pon(k * .5 + (.02 if k % 5 == 3 else 0), soplo(.05, 2600, 7000, .006), .30 if k % 2 == 0 else .16, .35 * (-1) ** k)
for t in (.0, 5.0, 12.0, 42.0): perc.pon(t, bombo(.62, 38), .95 if t in (12, 42) else .75)
for t in (2.0, 3.25, 6.75, 7.0, 9.0, 10.25, 10.5): perc.pon(t, bombo(.3, 52), .38)
for k in range(16, 58): t = 12 + k * .5; perc.pon(t, bombo(.26, 48), (.34 + .22 * sua(20, 27, t)) * (.6 if 27 <= t < 34 else 1))
for k in range(32, 240):
    t = 12 + k * .125
    if t < 40.8 and k % 4 == 2: perc.pon(t, soplo(.05, 6000, 14000, .012), .10 + .06 * sua(34, 41, t), .3)
    if 34 <= t < 40.8 and k % 2: perc.pon(t, soplo(.03, 7000, 15000, .006), .05 + .05 * sua(34, 41, t), -.35)
for k in range(11): perc.pon(40.5 + k * .125, soplo(.12, 700, 5200, .03), .08 + .02 * k)                      # redoble corto
for k in range(28):
    t = 42 + k * .25
    if k % 2 == 0: perc.pon(t, bombo(.3, 48), .78)
    if k % 4 == 2: perc.pon(t, soplo(.25, 900, 6500, .05) + soplo(.25, 1500, 9000, .012), .22)
    perc.pon(t, soplo(.06, 6500, 15000, .014 if k % 2 else .008), .17 if k % 2 else .09, .3); perc.pon(t + .125, soplo(.03, 7500, 15000, .006), .07, -.35)
for t, d in ((10.4, 1.6), (18.6, 1.4), (39.0, 3.0), (47.6, 1.4)): res.pon(t, subida(d, 350, 5200 if t != 39 else 7500), .34 if t != 39 else .55)
# motivo la-re-mi-fa: roto, entero, pregunta y respuesta, y en mayor sobre la marca
piano, cuerdas, clar = [], [], []
def motivo(t, ns, paso=.5, v=74, lista=piano, d=1.4): lista.extend((t + k * paso, d, n, v + 3 * k) for k, n in enumerate(ns))
motivo(1.0, (69, 74, 76), .375, 60); motivo(6.0, (69, 74, 76), .5, 64); motivo(9.25, (69, 74, 76), .375, 58)
motivo(12.0, (69, 72, 77, 79, 81), .5, 70, d=2.2); motivo(16.0, (81, 79, 77, 76), .5, 66, d=2); motivo(18.0, (74, 77, 82), .5, 68, d=2.4)
for k, (t, n) in enumerate(((20.25, 84), (21.25, 81), (22.25, 86), (23.25, 82), (24.25, 88), (25.25, 84), (26, 91))): cam.pon(t, campana(n, 2.4, 1.2, .7), .17, (-1) ** k * .45)
motivo(27.0, (57, 62, 64, 65), .375, 78, clar, .42)
for k, n in enumerate((69, 74, 76, 77, 81)): cam.pon(30.5 + k * .25, campana(n, 3, 1.5, 1.), .30, .35)
for k, (t, n) in enumerate(((34.5, 77), (35.5, 74), (36.5, 79), (37.25, 76), (38, 81), (38.5, 77), (39, 84), (39.5, 82), (40, 86), (40.25, 84), (40.5, 88), (40.75, 86), (41, 89), (41.25, 88), (41.5, 93))): cam.pon(t, campana(n, 1.8, 1.1, .5), .13 + .008 * k, .7 * np.sin(k * 2.1))
motivo(42.0, (69, 74, 76, 78), .5, 88, d=1.6); motivo(44.0, (76, 73, 69), .5, 82, d=1.6); motivo(45.5, (78, 76, 74), .5, 84, d=1.6); motivo(47.0, (74, 79, 81, 83), .5, 86, d=1.8)
motivo(49.0, (81, 78), .75, 60, d=2.4); motivo(50.5, (79, 74), .75, 56, d=2.2)
for k, (n, v) in enumerate(((69, .30), (74, .30), (76, .28), (78, .36))): cam.pon(53 + k * .1875, campana(n, 3, 1.3, 1.7), v, -.3 + .2 * k); piano.append((53 + k * .1875, 2.5, n, 74))
for n in (38, 50, 57): piano.append((53, 2.6, n, 62))
for a, b, r, ns in ACORDES:
    if a >= 18: v = 34 + 18 * sua(18, 27, a) + 14 * sua(34, 41, a) + 26 * (42 <= a < 49) - 10 * (27 <= a < 34) - 14 * (a >= 49); cuerdas.extend((a, b - a + .1, n + (12 if a >= 42 and n < 58 else 0), v) for n in ns[-4:])
esp = lambda *e: Pedalboard(list(e)); con = lambda e, x: e(x.astype(np.float32), SR)
m = {'pad': pad.sale(HighpassFilter(150), Chorus(.35, .25, 7, 0, .35), Reverb(.75, .5, .28, .8, 1.)), 'arp': arp.sale(HighpassFilter(170), Delay(.375, .28, .20), Reverb(.6, .55, .18, .85, 1.)), 'bajo': bajo.sale(HighpassFilter(30), LowpassFilter(1400)), 'perc': perc.sale(Reverb(.35, .7, .10, .92, 1.)),
     'campanas': cam.sale(HighpassFilter(300), Delay(.375, .30, .22), Reverb(.85, .4, .38, .75, 1.)), 'subidas': res.sale(HighpassFilter(200), Reverb(.6, .5, .25, .8, 1.)),
     'piano': con(esp(HighpassFilter(120), Reverb(.8, .45, .34, .75, 1.)), banco(0, piano)), 'cuerdas': con(esp(HighpassFilter(170), Reverb(.8, .5, .3, .8, 1.)), banco(49, cuerdas)), 'clarinete': con(esp(Reverb(.7, .5, .3, .8, 1.)), banco(71, clar))}
NIVEL = {'pad': -21, 'arp': -22.5, 'bajo': -19.5, 'perc': -21, 'campanas': -25, 'subidas': -30, 'piano': -23, 'cuerdas': -24.5, 'clarinete': -28}          # dB medios de cada familia en toda la pieza
bomba = np.ones(N)                                                                                                    # el bombo abre un hueco leve en lo sostenido
for k in range(14): i = int((42 + k * .5) * SR); q = np.arange(int(.42 * SR)) / SR; bomba[i:i + len(q)] = np.minimum(bomba[i:i + len(q)], 1 - .38 * np.exp(-q / .13))
tot = np.zeros((2, N), np.float32)
for k, x in m.items():
    r = np.sqrt((x ** 2).mean()) + 1e-9; x = x * 10 ** (NIVEL[k] / 20) / r * (bomba if k in ('pad', 'bajo', 'cuerdas', 'arp') else 1); tot += x.astype(np.float32); print(f'{k:10s} pico {abs(x).max():.2f}')
forma = np.interp(s, [0, 5, 11.9, 12, 20, 27, 27.2, 34, 41.6, 42, 48.8, 49.6, 52, 53, 54.2, 55], [.80, .84, .92, .92, .98, 1., .84, .90, 1.06, 1.16, 1.16, .92, .78, .95, .9, .0]) * np.minimum(1, s / .004); forma *= 1 - .5 * np.exp(-((s - 11.86) / .07) ** 2) - .45 * np.exp(-((s - 41.86) / .07) ** 2)      # un respiro antes de los dos golpes
tot = Pedalboard([Compressor(-15, 1.8, 15, 180), HighShelfFilter(6500, 1.0), LowShelfFilter(90, -1.)])((tot * forma).astype(np.float32), SR); tot *= .8 / abs(tot).max(); os.makedirs(f'{A}/audio', exist_ok=True); sf.write(f'{A}/audio/musica.wav', tot.T, SR, subtype='PCM_24')
for a, b in ((0, 5), (5, 12), (12, 20), (20, 27), (27, 34), (34, 42), (42, 49), (49, 55)): x = tot[:, a * SR:b * SR]; print(f'{a}-{b} s: {20 * np.log10(np.sqrt((x ** 2).mean())):.1f} dB')
