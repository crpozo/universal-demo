#!/usr/bin/env python3
"""Corta la locución por frases y la coloca en la línea de tiempo.   voz.py [toma]     toma: provisional (por defecto), voz, maria...

Lee voces/<toma>_1.wav a <toma>_6.wav y voces/bloques.json (texto exacto). Escribe voz.json, que es el único sitio con cortes y tiempos, y
voces/narracion.wav, ya con las pausas. Después: linea.py, sacar.cjs, comercial.py y montar.py. Los planos se mueven solos con las frases.
Las pausas de PAUSA son decisiones de montaje; están aquí para afinarlas de oído."""
import json, os, re, subprocess, sys, unicodedata
import numpy as np
A = os.path.dirname(os.path.abspath(__file__)); SR = 48000; TOMA = sys.argv[1] if len(sys.argv) > 1 else 'provisional'
# silencio ANTES de cada frase, en segundos. La guía: aire después de cada pregunta y 2 s cuando entran las cifras de McKinsey
PAUSA = dict(F1=.5, F2=.40, F3=2.15, F4=.45, F5=.8, F6=.35, F7=.4, F8=1.75, F9=.75, F10=.8, F11=.35, F12=1.15, F13=1.35, F14=1.1, F15=.8, F16=.5, F17=1.0, F18=.4, F19=.5, F20=.7); COLA = 2.3
# silencio AÑADIDO dentro de una frase, antes de esa palabra (la cifra del medio: qué aparición de la palabra)
DENTRO = {'F8': ('y', 0, .30), 'F13': ('vendiste', 0, .35), 'F19': ('queremos', 0, .75), 'F10': ('tu', 1, .15), 'F20': ('hablemos', 0, .1)}
llano = lambda s: re.sub(r'[^a-z0-9]', '', ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c)))
def abre(r): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', r, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
def silencios(x, minimo=.06, umbral=.022):
    n = int(.015 * SR); e = np.sqrt(np.maximum(np.convolve(x ** 2, np.ones(n) / n, 'same'), 0)); m = e < np.percentile(e, 98) * umbral; b = np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0])); return [(p / SR, q / SR) for p, q in zip(b[::2], b[1::2]) if (q - p) / SR >= minimo]
def largo(w):
    """Peso de una palabra: sílabas, más o menos; las siglas se dicen más largas."""
    q = llano(w); return len(re.findall('[aeiou]+', q)) + .18 * len(q) + (1.2 if q in ('ia', 'chatgpt') else 0)
def alinea(palabras, a, b, S):
    """Momento de cada palabra entre a y b: reparto por sílabas, corregido con los silencios que caen en la puntuación."""
    pes = np.array([largo(w) for w in palabras]); cor = [i + 1 for i, w in enumerate(palabras[:-1]) if re.search(r'[.,;:…?»]$', w)]; an = [(0, a, a)]; s_ = [q for q in S if q[0] > a + .1 and q[1] < b - .1]
    pos = lambda i: a + (b - a) * pes[:i].sum() / pes.sum()
    if cor and s_:                                                                 # a cada signo, un silencio o ninguno, en orden
        T = {-1: (0., [])}
        for i in cor:
            U = {}; fuerte = 1 if re.search(r'[.…?]$', palabras[i - 1]) else 0
            for j, (c, l) in T.items():
                if j not in U or U[j][0] < c: U[j] = (c, l)
                for k in range(j + 1, len(s_)):
                    d = abs((s_[k][0] + s_[k][1]) / 2 - pos(i)); v = c + 4 * (s_[k][1] - s_[k][0]) + .5 * fuerte - 1.1 * d
                    if d < 1.1 and (k not in U or U[k][0] < v): U[k] = (v, l + [(i, s_[k])])
            T = U
        an += [(i, q[0], q[1]) for i, q in max(T.values(), key=lambda z: z[0])[1]]
    an.append((len(palabras), b, b)); o = []
    for (i, _, e), (j, f, _) in zip(an[:-1], an[1:]):
        w = pes[i:j].sum(); c = 0.
        for k in range(i, j): o.append([llano(palabras[k]), e + (f - e) * c / w]); c += pes[k]
    return o
def frases(x, fr, S):
    """Límites de cada frase en su toma: elige los silencios largos que caen cerca de donde les toca."""
    ini = S[0][1] if S and S[0][0] < .05 else 0.; fi = S[-1][0] if S and S[-1][1] > len(x) / SR - .05 else len(x) / SR; C = [q for q in S if q[0] > ini + .3 and q[1] < fi - .3 and q[1] - q[0] > .12]
    w = np.array([sum(largo(p) for p in f.split()) + 1.2 * len(re.findall(r'[.…?;](?=\s)', f)) for f in fr]); ide = ini + (fi - ini) * np.cumsum(w)[:-1] / w.sum(); T = {-1: (0., [])}
    for p in ide:
        U = {}
        for j, (c, l) in T.items():
            for k in range(j + 1, len(C)):
                v = c + 5 * (C[k][1] - C[k][0]) - abs((C[k][0] + C[k][1]) / 2 - p)
                if k not in U or U[k][0] < v: U[k] = (v, l + [k])
        T = U
    cs = [C[k] for k in max(T.values(), key=lambda z: z[0])[1]]; return list(zip([ini] + [q[1] for q in cs], [q[0] for q in cs] + [fi]))
if __name__ == '__main__':
    B = json.load(open(f'{A}/voces/bloques.json')); FR = {}; pista = []; t = 0.; n = 0
    for b, fr in enumerate(B, 1):
        x = abre(f'{A}/voces/{TOMA}_{b}.wav'); S = silencios(x)
        for f, (a, z) in zip(fr, frases(x, fr, S)):
            n += 1; i = f'F{n}'; W = alinea(f.split(), a, z, S); ent = t + PAUSA[i]; tr = [(a, z)]; mas = 0.; corte = None
            if i in DENTRO:
                q, k, mas = DENTRO[i]; m = [j for j, p in enumerate(W) if p[0] == q][k]; h = W[m][1]; s = min((c for c in S if a < c[0] and c[1] < z), key=lambda c: abs(c[1] - h), default=(h, h)); s = s if abs(s[1] - h) < .5 else (h, h); W[m][1] = s[1]; corte = (s[0] + s[1]) / 2; tr = [(a, corte), (corte, z)]
            d = ent - a
            for r, (p, q) in enumerate(tr):
                u, v = max(0, int((p - (0 if r else .03)) * SR)), min(len(x), int((q + (.10 if r == len(tr) - 1 else 0)) * SR)); y = x[u:v].copy(); g = min(int(.012 * SR), len(y) // 4); y[:g] *= np.linspace(0, 1, g); y[-g:] *= np.linspace(1, 0, g); pista.append((u / SR + d + (mas if r else 0), y))
            t = z + d + mas; FR[i] = dict(bloque=b, corte=[round(a, 3), round(z, 3)], entra=round(ent, 3), sale=round(t, 3), texto=f, palabras=[[p, round(h + d + (mas if corte is not None and h >= corte else 0), 3)] for p, h in W])
    dur = np.ceil((t + COLA) * 24) / 24; o = np.zeros(int(dur * SR) + 1, np.float32)
    for q, y in pista: k = max(0, int(q * SR)); o[k:k + len(y)] += y[:len(o) - k]
    json.dump(dict(toma=TOMA, duracion=float(dur), **FR), open(f'{A}/voz.json', 'w'), ensure_ascii=False, indent=1); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', f'{A}/voces/narracion.wav'], input=o.tobytes(), check=True)
    for i, f in FR.items(): print(i, f['bloque'], f['corte'], f"{f['entra']:.2f} a {f['sale']:.2f}", f['texto'][:60])
    print(f'duración {dur:.2f} s = {int(dur // 60)}:{dur % 60:04.1f}, {round(dur * 24)} cuadros')
