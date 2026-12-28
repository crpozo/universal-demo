"""Mezcla final: voz, música que cede bajo la voz y efectos, a -14 LUFS y -1 dBTP. No toca la imagen.
  python mezcla.py     renders/promo/audio/mezcla.wav, y renders/promo/audio/musica_y_efectos.wav (sin voz, por si la voz se graba en otro lado)"""
import json, os, re, subprocess, numpy as np, soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d, gaussian_filter1d
from pedalboard import Pedalboard, HighpassFilter, Compressor, PeakFilter, HighShelfFilter, Reverb
import voz
A = os.path.dirname(os.path.abspath(__file__)); AU = os.path.join(os.path.dirname(A), 'cinematics/renders/promo/audio'); L = json.load(open(f'{A}/linea.json')); SR = 48000; N = int(SR * L['duracion'])
CEDE = 8.5                                                                                                   # dB que baja la música bajo la voz
lee = lambda n: sf.read(f'{AU}/{n}.wav', dtype='float32')[0].T[:, :N]
def medir(x):
    f = f'{AU}/_m.wav'; sf.write(f, x.T, SR, subtype='FLOAT'); t = subprocess.run(['ffmpeg', '-nostats', '-hide_banner', '-i', f, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; os.remove(f); t = t[t.rindex('Summary'):]; g = lambda p: float(re.search(p + r'\s*(-?[\d.]+|-inf)', t).group(1)); return g('I:'), g('Peak:'), g('LRA:')
def techo(x, lim=10 ** (-1.25 / 20)):
    """Limitador de pico real: mira 4 veces la frecuencia y anticipa 4 ms."""
    p = np.abs(resample_poly(x, 4, 1, axis=1)).max(0).reshape(-1, 4).max(1)[:x.shape[1]]; k = np.minimum(1, lim / np.maximum(p, 1e-9)); n = int(.004 * SR); k = -maximum_filter1d(-k, 2 * n + 1); return x * gaussian_filter1d(k, n / 2.5)
def narracion():
    v = np.zeros(N + SR * 2, np.float32)
    for f in L['frases']: x, d = voz.frase(L, f); i = int((f['entra'] - d) * SR); a = max(0, -i); v[i + a:i + len(x)] += x[a:]
    v = v[:N]; v *= 10 ** (-20 / 20) / np.sqrt((v[np.abs(v) > .01] ** 2).mean()); v = Pedalboard([HighpassFilter(75), PeakFilter(240, -1.5, .9), PeakFilter(3400, 1.5, .8), HighShelfFilter(9000, 1.), Compressor(-21, 2.4, 6, 110)])(v[None], SR); aire = Pedalboard([HighpassFilter(300), Reverb(.32, .6, 1., 0., .9)])(np.repeat(v, 2, 0), SR); return np.repeat(v, 2, 0) + aire * .035
def cede(v, cuanto, ataque=.09, suelta=.45):
    """Curva de ganancia de la música: baja `cuanto` dB mientras hay voz, empieza un poco antes y vuelve despacio."""
    e = np.sqrt(np.convolve(v[0] ** 2, np.ones(1440) / 1440, 'same'))[::48]; on = maximum_filter1d((e > .012).astype(np.float32), 260); a, b = 1 - np.exp(-1 / (ataque * 1000)), 1 - np.exp(-1 / (suelta * 1000)); y = 0.; o = np.empty(len(on))
    for i, x in enumerate(np.r_[on[90:], np.zeros(90)]): y += (x - y) * (a if x > y else b); o[i] = y
    return 10 ** (-cuanto * np.interp(np.arange(N), np.arange(len(o)) * 48, o) / 20)
if __name__ == '__main__':
    v, m, e = narracion(), lee('musica'), lee('efectos'); lv = medir(v)[0]; v *= 10 ** ((-15.5 - lv) / 20); m *= 10 ** ((-17.0 - medir(m)[0]) / 20); e = e * 10 ** (2.5 / 20); d1, d2 = cede(v, CEDE), cede(v, 3.)
    # con la voz encima, la música también abre un hueco en la zona de las consonantes
    hueco = Pedalboard([PeakFilter(2400, -5., .7)])(m, SR); u = (1 - d1) / (1 - 10 ** (-CEDE / 20)); m = (m * (1 - u) + hueco * u) * d1; e = e * d2
    for n, x in (('musica_y_efectos', m / d1 + e / d2), ('mezcla', v + m + e)):
        x = x.astype(np.float32)
        for _ in range(4): i, p, r = medir(techo(x)); x *= 10 ** ((-14 - i) / 20) if abs(i + 14) > .05 else 1
        y = techo(x); i, p, r = medir(y); sf.write(f'{AU}/{n}.wav', y.T, SR, subtype='PCM_24'); print(f'{n}: {i:.1f} LUFS, pico real {p:.1f} dBTP, margen dinámico {r:.1f} LU')
    for f in L['frases']: a, b = int(f['entra'] * SR), int((f['entra'] + f['corte'][1] - f['corte'][0]) * SR); q = lambda x: 20 * np.log10(np.sqrt((x[:, a:b] ** 2).mean()) + 1e-9); print(f['id'], f"voz {q(v):.1f}, música {q(m):.1f}, efectos {q(e):.1f} dB; la voz queda {q(v) - 10 * np.log10(10 ** (q(m) / 10) + 10 ** (q(e) / 10)):.1f} dB arriba")
