#!/usr/bin/env python3
"""Tiempos del comercial. linea.py escribe tiempos.json, que leen los gráficos (graficos.html), la imagen (comercial.py) y el sonido.

Cada plano y cada cosa que aparece se enganchan a una palabra de la locución, no a un segundo fijo. El texto sale de voces/bloques.json.
Sin voz (no hay voz.json), cada bloque ocupa el tiempo que le da el guion y las palabras se reparten por sílabas, con las pausas de PAUSA y DENTRO.
Con voz, voz.py mide la toma y escribe voz.json con las mismas pausas; se vuelve a ejecutar linea.py y todo se mueve solo."""
import json, os, re, unicodedata
A = os.path.dirname(os.path.abspath(__file__)); FPS = 24
BLOQUES = [0, 26, 55, 74, 102, 125, 155]                                            # del guion: 0:00, 0:26, 0:55, 1:14, 1:42, 2:05 y final, 2:35
# silencio ANTES de cada frase, en segundos. La guía: aire después de cada pregunta y 2 s cuando entran las cifras de McKinsey
PAUSA = dict(F1=.5, F2=.5, F3=2.6, F4=.6, F5=1.3, F6=.45, F7=.7, F8=1.9, F9=1.7, F10=1.3, F11=2.0, F12=.45, F13=1.7, F14=1.4, F15=1.6, F16=1.2, F17=1.25, F18=1.5, F19=.8, F20=.8, F21=1.0); COLA = 2.6; REMATE = {3: 1.45, 4: .85, 5: .8}          # REMATE: aire al final de un bloque cuando no hay voz (con voz lo da la pausa de la frase siguiente)
# silencio AÑADIDO dentro de una frase, antes de esa palabra (la cifra del medio: qué aparición de la palabra)
DENTRO = {'F7': ('te', 1, .75), 'F9': ('y', 0, .35), 'F14': ('vendiste', 0, .35), 'F20': ('tengas', 0, .75), 'F11': ('tu', 1, .45), 'F16': ('le', 0, .45), 'F21': ('hablemos', 0, .1)}
# plano: frase y palabra a la que se engancha, y cuánto antes o después entra
P = [('1a', None, None, 0), ('1b', 'F2', 0, -.2), ('1c', 'F2', 'fin', .4), ('1d', 'F4', 0, -.3), ('1e', 'F4', 'gastes', -.25), ('2a', 'F5', 0, -.3), ('2b', 'F6', 0, -.1), ('2c', 'F7', 0, -.2), ('2n', 'F7', 'avisamos', .1), ('2d', 'F8', 0, -.35),
     ('3a', 'F9', 0, -.3), ('3b', 'F9', 'y', -.15), ('3c', 'F10', 0, -.4), ('4a', 'F11', 0, -.3), ('4b', 'F11', 'tu', -.35), ('4c', 'F11', 'competencia', -.45), ('4d', 'F13', 0, -.4), ('4e', 'F14', 0, -.3), ('4f', 'F14', 'vendiste', -.12),
     ('5a', 'F15', 0, -.3), ('5b', 'F16', 'ayudamos', -.5), ('5c', 'F16', 'avisamos', -.3), ('5d', 'F17', 0, -.3), ('6a', 'F18', 0, -.4), ('6b', 'F19', 'nosotros', -.2), ('6c', 'F20', 0, -.2), ('6d', 'F21', 0, -.1)]
llano = lambda s: re.sub(r'[^a-z0-9]', '', ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c)))
def largo(w):
    """Peso de una palabra: sílabas, más o menos; las siglas se dicen más largas."""
    q = llano(w); return len(re.findall('[aeiou]+', q)) + .18 * len(q) + (1.2 if q in ('ia', 'chatgpt') else 0)
silencio = lambda w: .42 if w[-1] in '.…?' or w.endswith('?»,') else .14 if w[-1] in ',;' else 0.
def reparto():
    """Frases con tiempos por sílabas: dentro de cada bloque, lo que queda después de las pausas se reparte entre las palabras."""
    B = json.load(open(f'{A}/voces/bloques.json')); fr = {}; n = 0
    for b, f in enumerate(B):
        ids = [f'F{n + i + 1}' for i in range(len(f))]; n += len(f); a, z = BLOQUES[b], BLOQUES[b + 1]; ultimo = b == len(B) - 1; W = [q.split() for q in f]; antes = [PAUSA[i] for i in ids]; antes[0] = .5 if b == 0 else .35
        fijo = sum(antes) + (COLA if ultimo else REMATE.get(b + 1, .45)) + sum(silencio(w) for q in W for w in q[:-1]) + sum(DENTRO[i][2] for i in ids if i in DENTRO); r = (z - a - fijo) / sum(largo(w) for q in W for w in q); t = float(a)
        for i, q, p, x in zip(ids, W, antes, f):
            t += p; ent = t; o = []; vez = {}
            for k, w in enumerate(q):
                l = llano(w); vez[l] = vez.get(l, -1) + 1
                if i in DENTRO and DENTRO[i][:2] == (l, vez[l]): t += DENTRO[i][2]
                o.append([l, round(t, 3)]); t += largo(w) * r + (silencio(w) if k < len(q) - 1 else 0)
            fr[i] = dict(entra=round(ent, 3), sale=round(t, 3), texto=x, palabras=o, bloque=b + 1)
    return fr, float(BLOQUES[-1])
def hace():
    v = json.load(open(f'{A}/voz.json')) if os.path.exists(f'{A}/voz.json') else None
    if v: dur = v['duracion']; fr = {i: {k: q[k] for k in ('entra', 'sale', 'texto', 'palabras', 'bloque')} for i, q in v.items() if i[0] == 'F'}
    else: fr, dur = reparto()
    pl = []
    for n, f, w, d in P: t = 0 if f is None else fr[f]['entra'] if w == 0 else fr[f]['sale'] if w == 'fin' else next(x[1] for x in fr[f]['palabras'] if x[0] == w); pl.append([n, round(round((t + d) * FPS) / FPS, 4)])
    json.dump(dict(fps=FPS, duracion=dur, voz=bool(v), frases=fr, planos=pl), open(f'{A}/tiempos.json', 'w'), ensure_ascii=False, indent=1); return pl
if __name__ == '__main__': print(' '.join(f'{n}:{t:.2f}' for n, t in hace()))
