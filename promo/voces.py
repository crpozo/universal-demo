"""Voz guía con modelos neuronales locales y gratuitos (sherpa-onnx). No usa ningún servicio de pago.

  voces.py muestras              la frase del gancho con cada voz candidata, en promo/voces/muestra-*.mp3, y sus medidas
  voces.py guia NOMBRE [ritmo]   las ocho frases con esa voz, en promo/voces/guia/01.wav ... 08.wav

MODELOS: carpeta con los modelos descomprimidos de https://github.com/k2-fsa/sherpa-onnx/releases/tag/tts-models
Para usar otra voz (un locutor, otro servicio) basta poner 01.wav a 08.wav en promo/voces/final/ y correr mezcla.py."""
import json, os, re, subprocess, sys, time
import numpy as np, soundfile as sf
A = os.path.dirname(os.path.abspath(__file__)); L = json.load(open(f'{A}/linea.json')); M = os.environ.get('MODELOS', '/tmp/claude-0/s/268014442079/scratchpad/voz/x')
# nombre: (carpeta, locutor, idioma para el motor, licencia)
VOCES = {
    'kokoro-dora': ('kokoro-multi-lang-v1_0', 'ef_dora', 'es-419', 'Apache 2.0'), 'kokoro-alex': ('kokoro-multi-lang-v1_0', 'em_alex', 'es-419', 'Apache 2.0'), 'kokoro-santa': ('kokoro-multi-lang-v1_0', 'em_santa', 'es-419', 'Apache 2.0'),
    'piper-mx-claude': ('vits-piper-es_MX-claude-high', 0, None, 'Apache 2.0'), 'piper-mx-ald': ('vits-piper-es_MX-ald-medium', 0, None, 'Unlicense (dominio público)'),
    'piper-ar-daniela': ('vits-piper-es_AR-daniela-high', 0, None, 'CC BY-SA 4.0: exige atribución y compartir igual')}
KOKORO = {'ef_dora': 28, 'em_alex': 29, 'em_santa': 53}
_m = {}
def motor(n):
    import sherpa_onnx as s
    c, loc, idioma, _ = VOCES[n]; d = f'{M}/{c}'
    if c not in _m:
        if c.startswith('kokoro'): mc = s.OfflineTtsModelConfig(kokoro=s.OfflineTtsKokoroModelConfig(model=f'{d}/model.onnx', voices=f'{d}/voices.bin', tokens=f'{d}/tokens.txt', data_dir=f'{d}/espeak-ng-data', lang=idioma), num_threads=3)
        else: mc = s.OfflineTtsModelConfig(vits=s.OfflineTtsVitsModelConfig(model=next(f'{d}/{f}' for f in os.listdir(d) if f.endswith('.onnx')), tokens=f'{d}/tokens.txt', data_dir=f'{d}/espeak-ng-data', noise_scale=.55, noise_scale_w=.75), num_threads=3)
        _m[c] = s.OfflineTts(s.OfflineTtsConfig(model=mc, max_num_sentences=1))
    return _m[c], KOKORO.get(loc, 0)

def recorta(x, sr):
    """Quita el silencio de los extremos y deja 30 ms."""
    e = np.sqrt(np.convolve(x ** 2, np.ones(int(.01 * sr)) / (.01 * sr), 'same')); q = np.flatnonzero(e > e.max() * .012); a, b = max(0, q[0] - int(.03 * sr)), min(len(x), q[-1] + int(.06 * sr)); x = x[a:b].copy(); n = int(.01 * sr); x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); return x

def dice(n, texto, ritmo=1.):
    t, loc = motor(n); a = t.generate(texto, sid=loc, speed=ritmo); return recorta(np.asarray(a.samples, np.float32), a.sample_rate), a.sample_rate

def silabas(t): return len(re.findall(r'[aeiouáéíóúü]+', t.lower()))
def tono(x, sr):
    """Frecuencia fundamental por autocorrelación en ventanas de 40 ms: mediana y vaivén en semitonos (una voz plana tiene poco vaivén)."""
    n, o = int(.04 * sr), []
    for i in range(0, len(x) - 2 * n, n // 2):
        w = x[i:i + n] * np.hanning(n)
        if np.sqrt((w ** 2).mean()) < .015: continue
        r = np.fft.irfft(np.abs(np.fft.rfft(w, 4 * n)) ** 2)[:n]; a, b = int(sr / 350), int(sr / 70); k = a + int(np.argmax(r[a:b]))
        if r[k] > .45 * r[0]: o.append(sr / k)
    o = np.array(o); return (float(np.median(o)), float(np.std(12 * np.log2(o / np.median(o)))), len(o)) if len(o) > 5 else (0, 0, 0)
def medir(x, sr, texto):
    e = np.sqrt(np.convolve(x ** 2, np.ones(int(.02 * sr)) / (.02 * sr), 'same')); mudo = e < e.max() * .03; b = np.flatnonzero(np.diff(np.r_[0, mudo.astype(int), 0])); p = [(b[i + 1] - b[i]) / sr for i in range(0, len(b), 2)]; p = [q for q in p if q > .09]
    f, v, _ = tono(x, sr); S = np.abs(np.fft.rfft(x)) ** 2; q = np.fft.rfftfreq(len(x), 1 / sr)
    return dict(dur=round(len(x) / sr, 2), sil_s=round(silabas(texto) / (len(x) / sr - sum(p)), 1), pausas=[round(i, 2) for i in p], f0=round(f), vaiven_st=round(v, 1), presencia=round(float(10 * np.log10(S[(q > 2000) & (q < 5000)].sum() / S[(q > 100) & (q < 1000)].sum())), 1), ruido_db=round(float(20 * np.log10(np.percentile(e, 3) / e.max() + 1e-9)), 1), sr=sr)
_asr = None
def transcribe(x, sr):
    """Claridad medible: qué entiende un reconocedor (Whisper small, local)."""
    global _asr
    import sherpa_onnx as s; d = os.path.join(os.path.dirname(M), 'asr')
    if not os.path.isdir(d) or not any(f.endswith('.onnx') for f in os.listdir(d)): return None
    if _asr is None: _asr = s.OfflineRecognizer.from_whisper(encoder=f'{d}/small-encoder.int8.onnx', decoder=f'{d}/small-decoder.int8.onnx', tokens=f'{d}/small-tokens.txt', language='es', num_threads=3)
    q = _asr.create_stream(); q.accept_waveform(sr, x); _asr.decode_stream(q); return q.result.text.strip()
def fallos(a, b):
    """Palabras distintas entre lo pedido y lo oído."""
    g = lambda t: re.sub(r'[^\wáéíóúüñ ]', '', t.lower()).split(); a, b = g(a), g(b or ''); D = np.arange(len(b) + 1)
    for i, x in enumerate(a):
        E = [i + 1]
        for j, y in enumerate(b): E.append(min(D[j] + (x != y), D[j + 1] + 1, E[j] + 1))
        D = E
    return int(D[-1]), len(a)

if __name__ == '__main__':
    if sys.argv[1] == 'muestras':
        texto = L['frases'][0]['texto']; r = {}
        for n in sys.argv[2:] or VOCES:
            t = time.time(); x, sr = dice(n, texto); q = transcribe(x, sr); sf.write(f'{A}/voces/_.wav', x * .9 / abs(x).max(), sr); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{A}/voces/_.wav', '-af', 'loudnorm=I=-16:TP=-1.5', '-ar', '44100', '-b:a', '128k', f'{A}/voces/muestra-{n}.mp3'], check=True); os.remove(f'{A}/voces/_.wav')
            r[n] = {**medir(x, sr, texto), 'licencia': VOCES[n][3], 'oido': q, 'fallos': fallos(texto, q) if q else None}; print(n, r[n], f'{time.time() - t:.1f} s', flush=True)
        f = f'{A}/voces/medidas.json'; v = json.load(open(f)) if os.path.exists(f) else {}; json.dump({**v, **r}, open(f, 'w'), ensure_ascii=False, indent=1)
    else:
        n = sys.argv[2]; ritmo = float(sys.argv[3]) if len(sys.argv) > 3 else 1.; d = f'{A}/voces/guia'; os.makedirs(d, exist_ok=True); mal = 0
        for f in L['frases']:
            x, sr = dice(n, f['texto'], ritmo); q = transcribe(x, sr); sf.write(f"{d}/{f['id']}.wav", x * .8 / abs(x).max(), sr, subtype='PCM_16'); e = fallos(f['texto'], q); mal += e[0]; m = medir(x, sr, f['texto']); fin = f['entra'] + m['dur']
            print(f['id'], f"{m['dur']} s, termina en {fin:.2f} de {f['hasta']}", 'SE PASA' if fin > f['hasta'] - .1 else '', m['pausas'], m['f0'], 'Hz', e, q, flush=True)
        json.dump({'voz': n, 'ritmo': ritmo, 'licencia': VOCES[n][3], 'fallos': mal}, open(f'{d}/voz.json', 'w'), ensure_ascii=False)
