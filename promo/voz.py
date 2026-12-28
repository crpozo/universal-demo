"""Narración: corta la toma por frases, la revisa y la deja lista para la mezcla. La imagen no depende de la voz.

  voz.py cortar ARCHIVO    busca los silencios de una toma nueva, propone los cortes de las 9 frases y los escribe en linea.json
  voz.py revisar           cada frase con un reconocedor local (Whisper small, sherpa-onnx): qué oye y cuántas palabras difieren;
                           también anota en promo/voces/palabras.json los silencios de cada frase, que afinan los subtítulos

Para cambiar de voz: poner el archivo en promo/voces/, correr `cortar`, escuchar, y luego mezcla.py y exportar.py --solo-audio."""
import json, os, re, subprocess, sys
import numpy as np
A = os.path.dirname(os.path.abspath(__file__)); J = f'{A}/linea.json'; ASR = os.environ.get('ASR', '/tmp/claude-0/s/268014442079/scratchpad/voz/asr'); SR = 48000
_c = {}
def abrir(r, sr=SR):
    r = r if os.path.isabs(r) else f'{A}/{r}'
    if (r, sr) not in _c: _c[r, sr] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', r, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
    return _c[r, sr]
def frase(L, f, sr=SR, aire=.05):
    """La frase con un poco de aire y bordes suaves. Devuelve (señal, segundos de aire que lleva delante)."""
    x = abrir(f.get('archivo', L['voz']['archivo']), sr); a, b = f.get('corte') or (0, len(x) / sr); i, j = max(0, int((a - aire) * sr)), min(len(x), int((b + aire * 2.4) * sr)); y = x[i:j].copy(); n = int(.02 * sr); y[:n] *= np.linspace(0, 1, n); y[-n * 2:] *= np.linspace(1, 0, n * 2); return y, a - i / sr
def silencios(x, sr, umbral=.028, minimo=.09):
    e = np.sqrt(np.convolve(x ** 2, np.ones(int(.02 * sr)) / (.02 * sr), 'same')); m = e < e.max() * umbral; b = np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0])); return [(b[i] / sr, b[i + 1] / sr) for i in range(0, len(b), 2) if (b[i + 1] - b[i]) / sr >= minimo]
def cortar(r):
    L = json.load(open(J)); x = abrir(r); s = silencios(x, SR); n = len(L['frases']); dur = len(x) / SR; largos = np.array([len(re.findall('[aeiouáéíóú]+', f['texto'].lower())) for f in L['frases']], float); ideal = np.cumsum(largos)[:-1] / largos.sum() * dur
    cand = [q for q in s if q[0] > .3 and q[1] < dur - .2]; mejor = {-1: (0., [])}; mejor = {(-1, -1): (0., [])}                     # asigna un silencio a cada paso de frase: largo y cerca de donde toca
    for k in range(n - 1):
        nuevo = {}
        for (kk, i), (c, l) in mejor.items():
            for j in range(i + 1, len(cand)):
                v = c + 3 * (cand[j][1] - cand[j][0]) - abs((cand[j][0] + cand[j][1]) / 2 - ideal[k]) * .25
                if (k, j) not in nuevo or nuevo[k, j][0] < v: nuevo[k, j] = (v, l + [j])
        mejor = nuevo
    l = [cand[j] for j in max(mejor.values(), key=lambda q: q[0])[1]]; a0 = s[0][1] if s and s[0][0] < .05 else 0.; b1 = s[-1][0] if s and s[-1][1] > dur - .05 else dur
    for f, a, b in zip(L['frases'], [a0] + [q[1] for q in l], [q[0] for q in l] + [b1]): f['corte'] = [round(a, 2), round(b, 2)]; f.pop('archivo', None)
    L['voz']['archivo'] = os.path.relpath(os.path.abspath(r), A); return L
def escribir(L):
    """Conserva el formato legible: una frase por bloque."""
    t = json.dumps({**L, 'frases': '@@', 'tomas': '@T', 'sonidos': '@S'} if 'tomas' in L else {**L, 'frases': '@@'}, ensure_ascii=False, indent=2); g = lambda q: '[\n' + ',\n'.join('    ' + json.dumps(f, ensure_ascii=False) for f in q) + '\n  ]'; t = t.replace('"@@"', g(L['frases']))
    if 'tomas' in L: t = t.replace('"@T"', g(L['tomas'])).replace('"@S"', g(L['sonidos']))
    open(J, 'w').write(t + '\n')
def fallos(a, b):
    g = lambda t: re.sub(r'[^\wáéíóúüñ ]', '', t.lower()).split(); a, b = g(a), g(b); D = list(range(len(b) + 1))
    for i, x in enumerate(a):
        E = [i + 1]
        for j, y in enumerate(b): E.append(min(D[j] + (x != y), D[j + 1] + 1, E[j] + 1))
        D = E
    return D[-1], len(a)
if __name__ == '__main__':
    if sys.argv[1] == 'cortar': L = cortar(sys.argv[2]); escribir(L); [print(f['id'], f['corte'], 'entra', f['entra'], 'termina', round(f['entra'] + f['corte'][1] - f['corte'][0], 2), 'de', f['hasta']) for f in L['frases']]
    else:
        import sherpa_onnx as s; L = json.load(open(J)); m = s.OfflineRecognizer.from_whisper(encoder=f'{ASR}/small-encoder.int8.onnx', decoder=f'{ASR}/small-decoder.int8.onnx', tokens=f'{ASR}/small-tokens.txt', language='es', num_threads=3); P = {}
        for f in L['frases']:
            x, d = frase(L, f, 16000, .12); q = m.create_stream(); q.accept_waveform(16000, np.r_[np.zeros(4000, np.float32), x, np.zeros(8000, np.float32)]); m.decode_stream(q); t = q.result.text.strip(); P[f['id']] = {'oido': t, 'silencios': [[round(a - d, 2), round(b - d, 2)] for a, b in silencios(x, 16000)]}; print(f['id'], fallos(f['texto'], t), t, P[f['id']]['silencios'], flush=True)
        json.dump(P, open(f'{A}/voces/palabras.json', 'w'), ensure_ascii=False, indent=1)
