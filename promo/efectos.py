"""Diseño sonoro de la película: sintetiza cada efecto y lo pone donde dice linea.json (lista "sonidos": t, tipo, fuerza, lado, dura).
  python efectos.py     renders/promo/audio/efectos.wav"""
import json, os, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
from pedalboard import Pedalboard, Reverb, HighpassFilter, Delay
A = os.path.dirname(os.path.abspath(__file__)); AU = os.path.join(os.path.dirname(A), 'cinematics/renders/promo/audio'); L = json.load(open(f'{A}/linea.json')); SR = 48000; N = int(SR * L['duracion']); g = np.random.default_rng(23); TAU = 2 * np.pi
T = lambda d: np.arange(int(d * SR)) / SR; nz = lambda d: g.normal(0, 1, int(d * SR)); hz = lambda n: 440 * 2 ** ((n - 69) / 12)
def bp(x, a, b, o=2): return sosfilt(butter(o, (a / (SR / 2), b / (SR / 2)), 'band', output='sos'), x)
def lp(x, a, o=2): return sosfilt(butter(o, a / (SR / 2), output='sos'), x)
def nm(x, p=1.): return x / (np.abs(x).max() + 1e-9) * p
def est(x, pan=0.): """Mono a estéreo; pan puede ser una curva."""; q = (np.broadcast_to(pan, x.shape) + 1) * np.pi / 4; return np.stack([x * np.cos(q), x * np.sin(q)]) * 2 ** .5
def rv(x, wet=.25, room=.6, damp=.5, cola=1.2): x = np.concatenate([x, np.zeros((2, int(cola * SR)))], 1); return Pedalboard([Reverb(room, damp, wet, 1 - wet * .5, 1.)])(x.astype(np.float32), SR)
def barre(d, f, ancho=.55):
    """Ruido con una banda que se mueve: f es una función de 0..1 a Hz."""
    B = 2048; m = int(d * SR); r = g.normal(0, 1, m + B); o = np.zeros(m + B); w = np.hanning(B); q = np.fft.rfftfreq(B, 1 / SR)
    for i in range(0, m, B // 2): o[i:i + B] += np.fft.irfft(np.fft.rfft(r[i:i + B] * w) * np.exp(-(np.log((q + 1) / f(min(1, i / m))) / ancho) ** 2)) * w
    return o[:m]
def roce(d, n, a=1300, b=8000):
    """Papel: muchos roces cortos y ásperos."""
    o = np.zeros(int(d * SR))
    for _ in range(n): l = g.uniform(.03, .13); t = T(l); x = bp(nz(l), a * g.uniform(.7, 1.4), b) * np.sin(np.pi * t / l) ** 2 * (1 + .8 * np.sin(TAU * g.uniform(30, 85) * t)); i = int(g.beta(1.7, 2) * (len(o) - len(x))); o[i:i + len(x)] += x * g.uniform(.3, 1)
    return o
def hoja(d=.9, lado=1):
    """Una hoja grande que cruza la cámara de un lado al otro: aire grave, aleteo y roce."""
    t = T(d); u = t / d; e = np.exp(-((u - .5) / .19) ** 2); x = nm(barre(d, lambda k: 260 + 1500 * np.exp(-((k - .5) / .2) ** 2), .8)) * e * (1 + .45 * np.sin(TAU * 17 * t + 3 * np.sin(TAU * 2 * t))) + .5 * nm(roce(d, 16)) * e; return rv(est(x, lado * np.tanh((u - .5) * 4)), .14, .3)
def papeles(d=2.5, lado=0): t = T(d); u = t / d; x = nm(roce(d, int(26 * d))) * np.sin(np.pi * u) ** .6 + .35 * nm(barre(d, lambda k: 420 + 200 * np.sin(k * 20), .7)) * np.sin(np.pi * u); return rv(est(x, .7 * np.sin(TAU * u * .8 + lado)), .2, .45)
def chispa(d=.5, lado=0):
    """Un trazo ámbar que se corta: zumbido que titubea y se apaga."""
    t = T(d); f = 98 * (1 - .25 * t / d); x = sum(np.sin(TAU * k * np.cumsum(f) / SR) / k for k in range(1, 12)); co = (lp(g.random(len(t)) > .5, 60) > .5) * 1.; x = bp(x * np.clip(lp(co, 200), 0, 1), 200, 3500) * np.exp(-t / (d * .4)) + .25 * bp(nz(d), 3000, 9000) * np.exp(-t / .03); return rv(est(nm(x), lado), .25, .5)
def ola(d=2.2, lado=0):
    """El frente azul que ordena la oficina: soplo ancho que sube, con un acorde de vidrio adentro."""
    t = T(d); u = t / d; e = np.where(u < .35, (u / .35) ** 1.6, ((1 - u) / .65) ** 1.3); x = nm(barre(d, lambda k: 220 * (3600 / 220) ** min(1, k * 1.5), .7)) * e; ac = sum(np.sin(TAU * hz(n) * t * (1 + .0008 * np.sin(TAU * 4 * t + n))) for n in (65, 72, 77, 81, 84)) / 5 * e ** 1.5; return rv(est(x * .8 + ac * .5, np.interp(u, [0, 1], [-.8, .8])), .35, .8, cola=2)
def barrido(d=1.6, lado=0):
    """Lámina óptica: tono puro que se desliza, con batido fino y un clic suave al llegar."""
    t = T(d); u = t / d; f = 520 + 620 * u; x = np.sin(TAU * np.cumsum(f) / SR) * (.6 + .4 * np.sin(TAU * 31 * t)) + .35 * np.sin(TAU * np.cumsum(f * 2.01) / SR); x = x * np.sin(np.pi * u) ** 1.2 + .5 * nm(barre(d, lambda k: 2400 + 2600 * k, .25)) * np.sin(np.pi * u) ** 1.5; return rv(est(x, np.interp(u, [0, 1], [-.85, .85])), .28, .5)
def activa(d=.8, lado=0, n=84): t = T(d); x = np.sin(TAU * hz(n) * t + .8 * np.exp(-t / .05) * np.sin(TAU * hz(n) * 2 * t)) * np.exp(-t / .16) * np.minimum(1, t / .003) + .3 * np.sin(TAU * hz(n + 7) * t) * np.exp(-t / .1) + .12 * bp(nz(d), 4000, 10000) * np.exp(-t / .008); return rv(est(x, lado), .3, .6)
def onda(d=2.4, lado=0, f0=110, hablada=True):
    """Voz sin palabras que recorre el campo de varillas: sílabas graves (ámbar) o claras (azul) y muchas varillas que chocan."""
    t = T(d); u = t / d; f = f0 * (1 + .06 * np.sin(TAU * 1.3 * t) + .02 * np.sin(TAU * 5 * t)); fz = TAU * np.cumsum(f) / SR; fu = sum(np.sin(k * fz) / k ** 1.1 for k in range(1, 26)); sil = np.clip(np.sin(TAU * 2.1 * t) + .5 * np.sin(TAU * 3.3 * t + 1), 0, 1); v = bp(fu, 380 * f0 / 110, 780 * f0 / 110) + .5 * bp(fu, 1100, 1900); x = lp(nm(v) * lp(sil, 14), 2600) * np.sin(np.pi * np.clip(u * 1.25, 0, 1)) ** .5
    r = np.zeros(len(t))
    for i in np.sort((g.random(int(90 * d)) ** .8 * (len(t) - 2000)).astype(int)): q = np.arange(1800) / SR; r[i:i + 1800] += np.sin(TAU * g.uniform(1900, 4200) * q) * np.exp(-q / .006) * g.uniform(.2, 1)
    return rv(est(x * .7 * hablada + nm(r) * .30 * np.sin(np.pi * u), np.interp(u, [0, 1], [lado, -lado])), .35, .7, cola=1.8)
def particulas(d=5., lado=0):
    """Miles de granos que se acercan: primero dispersos, luego densos y agudos."""
    o = np.zeros((2, int(d * SR))); esc = np.array((62, 65, 69, 72, 74, 77, 81, 84, 86, 89))
    for _ in range(int(130 * d)): u = g.random() ** .55; l = int(g.uniform(.02, .09) * SR); q = np.arange(l) / SR; x = np.sin(TAU * hz(g.choice(esc) + 12) * q) * np.hanning(l) * g.uniform(.1, 1) * (.25 + u); i = int(u * (o.shape[1] - l)); p = (g.random() * 2 - 1) * (1.05 - u); o[:, i:i + l] += est(x, p)
    return rv(nm(o), .4, .85, cola=1.5)
def cristal(d=2.6, lado=0):
    t = T(d); x = sum(a * np.sin(TAU * f * t) * np.exp(-t / c) for f, a, c in ((1174.7, 1, .9), (1760, .6, .7), (2349.3, .5, .5), (3951, .3, .3), (5920, .2, .15), (293.7, .7, 1.1))) * np.minimum(1, t / .002); return rv(est(x, lado), .4, .85, cola=2)
def espacio(d=2.6, lado=0):
    """La cámara sale del cuadro: aire que se abre hacia la sala."""
    t = T(d); u = t / d; x = nm(barre(d, lambda k: 1800 * (160 / 1800) ** k, .8)) * np.where(u < .3, (u / .3) ** 2, ((1 - u) / .7) ** 1.2); y = nm(barre(d, lambda k: 1500 * (190 / 1500) ** k, .8)) * np.where(u < .3, (u / .3) ** 2, ((1 - u) / .7) ** 1.2); return rv(np.stack([x, y]) * .8, .45, .95, .3, cola=2)
def golpe(d=2., lado=0): t = T(d); return rv(est(np.sin(TAU * (36 * t + 26 * .12 * (1 - np.exp(-t / .12)))) * np.exp(-t / .42) + .10 * lp(nz(d), 300) * np.exp(-t / .1)), .25, .7)
def oficina(d=12., lado=0):
    """Fondo de oficina: aire, murmullo sin palabras y teclas."""
    t = T(d); o = nm(lp(nz(d), 420)) * .25
    for v in range(6): f = g.choice([108, 122, 138, 190, 212]) * (1 + .05 * np.sin(TAU * g.uniform(.3, .7) * t + v)); p = TAU * np.cumsum(f) / SR; s = sum(np.sin(h * p) / h for h in range(1, 12)); sil = np.clip(np.sin(TAU * g.uniform(2.6, 4.2) * t + v) + .6 * np.sin(TAU * g.uniform(.2, .5) * t + v * 2), 0, 1); o += lp(bp(s, 350 + 60 * v, 720 + 60 * v), 1300) * sil * .10
    k = 0
    while k < len(t) - 4000: q = np.arange(3000) / SR; o[k:k + 3000] += bp(g.normal(0, 1, 3000), 1800, 6000) * np.exp(-q / .004) * g.uniform(.1, .4); k += int(g.choice([.09, .12, .16, .5, .9]) * SR * g.uniform(.8, 1.2))
    e = np.clip(t / .3, 0, 1) * np.clip((d - t) / 1.2, 0, 1); return rv(np.stack([o * e, np.roll(o, 700) * e]), .2, .5)
def teclas(d=1.6, lado=0):
    """Un texto que se escribe solo: tecleo parejo y liviano."""
    o = np.zeros(int(d * SR)); k = 0
    while k < len(o) - 3000: q = np.arange(2600) / SR; o[k:k + 2600] += bp(g.normal(0, 1, 2600), 2600, 9000) * np.exp(-q / .003) * g.uniform(.5, 1); k += int(.052 * SR * g.uniform(.85, 1.15))
    return rv(est(o, lado), .1, .2)
def motor(d=2.2, lado=0):
    """Brazo industrial: servomotor que sube, sostiene y frena, con un leve engranaje."""
    t = T(d); u = t / d; v = np.sin(np.pi * u) ** .8 * (1 + .25 * np.sin(TAU * 1.1 * t)); f = 150 + 330 * v; fz = TAU * np.cumsum(f) / SR; x = (np.sin(fz) + .5 * np.sin(2.01 * fz) + .25 * np.sin(5.03 * fz)) * v ** .7; x = bp(x, 120, 3200) * .6 + .35 * nm(barre(d, lambda k: 900 + 1500 * np.sin(np.pi * k), .35)) * v; return rv(est(x * np.minimum(1, (d - t) / .12), lado), .25, .6)
def sala(d=6., lado=0): t = T(d); e = np.clip(t / 1.5, 0, 1) * np.clip((d - t) / 1, 0, 1); return np.stack([lp(nz(d), 260) * e, lp(nz(d), 260) * e])
FAB = {k: globals()[k] for k in ('hoja', 'papeles', 'chispa', 'ola', 'barrido', 'activa', 'onda', 'particulas', 'cristal', 'espacio', 'golpe', 'oficina', 'sala', 'teclas', 'motor')}
if __name__ == '__main__':
    o = np.zeros((2, N + SR * 8))
    for s in L['sonidos']:
        k = {a: b for a, b in s.items() if a not in ('t', 'tipo', 'fuerza')}; x = nm(FAB[s['tipo']](**({'d': k.pop('dura')} if 'dura' in k else {}), **k)) * 10 ** (s['fuerza'] / 20); i = int(s['t'] * SR); a = max(0, -i); o[:, i + a:i + x.shape[1]] += x[:, a:]
    o = Pedalboard([HighpassFilter(35)])(o[:, :N].astype(np.float32), SR); o[:, -int(.35 * SR):] *= np.linspace(1, 0, int(.35 * SR)); sf.write(f'{AU}/efectos.wav', o.T * .5, SR, subtype='PCM_24'); print('efectos', len(L['sonidos']), 'pico', round(float(abs(o).max()), 2))
