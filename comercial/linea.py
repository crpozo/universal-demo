#!/usr/bin/env python3
"""Tiempos del comercial. linea.py escribe tiempos.json, que leen los gráficos (graficos.html) y la imagen (comercial.py).

Cada plano y cada cosa que aparece se enganchan a una palabra de la locución, no a un segundo fijo. Mientras no hay voz, el momento de cada
palabra se reparte por letras dentro de su frase. Con la voz elegida: poner en voz.json los tiempos medidos y volver a ejecutar.
voz.json: {"F1": {"entra": .6, "sale": 5.9, "palabras": [["hoy", .6], ...]}, ...}; "palabras" es opcional."""
import json, os, re, unicodedata
A = os.path.dirname(os.path.abspath(__file__)); FPS = 24
F = [('F1', .6, 5.9, 'Hoy en día, todos son expertos en inteligencia artificial… o al menos eso creen.'),
     ('F2', 6.4, 10.4, '¿Cuánto dinero ha ganado tu empresa gracias a la inteligencia artificial?'),
     ('F3', 12.4, 18.4, 'Una cosa es saber usar ChatGPT. Otra muy distinta es saber ganar dinero con inteligencia artificial.'),
     ('F4', 18.9, 25.2, 'En MindfulTech te ayudamos a gastar menos, vender más y encontrar nuevas fuentes de ingresos.'),
     ('F5', 26.3, 32.1, 'Imagina que tres personas de tu equipo dedican dos horas diarias cada una a revisar facturas.'),
     ('F6', 32.5, 40.6, 'Son ciento veinte horas al mes. A diez dólares la hora, esa sola tarea te cuesta catorce mil cuatrocientos dólares al año.'),
     ('F7', 41.1, 50.0, 'La IA puede comparar cada factura con su pedido. Si eso reduce el trabajo a la mitad, recuperas sesenta horas al mes.'),
     ('F8', 51.3, 60.2, '¿Cuánto dinero tienes invertido en productos que no se venden? ¿Y cuántas ventas has perdido por no tener los que sí se venden?'),
     ('F9', 60.9, 66.3, 'La IA puede analizar tus ventas y sugerirte qué comprar, cuánto y cuándo.'),
     ('F10', 67.3, 75.6, 'Anoche, a las diez, un cliente te pidió una cotización por WhatsApp. Tú le respondiste esta mañana. Tu competencia, en diez segundos.'),
     ('F11', 76.0, 77.8, '¿A quién crees que le compró?'),
     ('F12', 78.8, 86.6, 'Ahora imagina que tu negocio responde primero. Un asistente con IA revisa tu inventario, cotiza y envía un enlace de pago.'),
     ('F13', 87.2, 91.2, 'Cerraste a las seis. Vendiste a las diez.'),
     ('F14', 92.3, 96.7, '¿Y si pudieras seguir ganando dinero por un producto que ya vendiste?'),
     ('F15', 97.4, 106.0, 'Si vendes maquinaria, puedes ofrecer un servicio que detecte señales de falla y avise a tu cliente antes de que se detenga la producción.'),
     ('F16', 106.6, 112.0, 'La máquina la vendes una vez. Por el servicio puedes cobrar cada mes.'),
     ('F17', 113.4, 116.8, 'En MindfulTech, lo primero que hacemos es escucharte.'),
     ('F18', 117.3, 124.0, 'Tú conoces tu negocio mejor que nadie. Nosotros sabemos cómo aprovechar la tecnología para hacerlo más rentable.'),
     ('F19', 124.4, 133.6, 'Y la próxima vez que te pregunten «¿Cuánto dinero ha ganado tu empresa gracias a la inteligencia artificial?», queremos que tengas una cifra para responder.'),
     ('F20', 134.1, 136.6, 'MindfulTech. Hablemos de tu negocio.')]
# plano: frase y palabra a la que se engancha, y cuánto antes o después entra
P = [('1a', None, None, 0), ('1b', 'F2', 0, -.2), ('1c', 'F2', 'fin', .4), ('1d', 'F4', 0, -.3), ('1e', 'F4', 'gastar', -.25), ('2a', 'F5', 0, -.3), ('2b', 'F6', 0, -.1), ('2c', 'F7', 0, -.2), ('2d', 'F7', 'mitad', -.8),
     ('3a', 'F8', 0, -.3), ('3b', 'F8', 'y', -.15), ('3c', 'F9', 0, -.4), ('4a', 'F10', 0, -.3), ('4b', 'F10', 'tu', -.35), ('4c', 'F10', 'competencia', -.45), ('4d', 'F12', 0, -.4), ('4e', 'F13', 0, -.3), ('4f', 'F13', 'vendiste', -.12),
     ('5a', 'F14', 0, -.3), ('5b', 'F15', 'puedes', -.4), ('5c', 'F15', 'cliente', .05), ('5d', 'F16', 0, -.3), ('6a', 'F17', 0, -.4), ('6b', 'F18', 'nosotros', -.2), ('6c', 'F19', 0, -.2), ('6d', 'F20', 0, -.1)]
llano = lambda s: re.sub(r'[^a-z0-9]', '', ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if not unicodedata.combining(c)))
def reparte(a, b, x):
    """Momento de cada palabra: proporcional a sus letras, con pausa en la puntuación."""
    q = x.split(); peso = [len(llano(w)) + 1.6 + (5 if w[-1] in '.…?»' or w.endswith('»,') else 2.5 if w[-1] in ',;' else 0) for w in q]; peso[-1] = len(llano(q[-1])) + 1.6; s = sum(peso); t = a; o = []
    for w, p in zip(q, peso): o.append([llano(w), round(t, 3)]); t += (b - a) * p / s
    return o
def hace():
    v = json.load(open(f'{A}/voz.json')) if os.path.exists(f'{A}/voz.json') else {}; fr = {}
    for i, a, b, x in F: q = v.get(i, {}); a, b = q.get('entra', a), q.get('sale', b); fr[i] = dict(entra=a, sale=b, texto=x, palabras=q.get('palabras') or reparte(a, b, x))
    pl = []
    for n, f, w, d in P: t = 0 if f is None else fr[f]['entra'] if w == 0 else fr[f]['sale'] if w == 'fin' else next(x[1] for x in fr[f]['palabras'] if x[0] == w and (n != '4b' or x[1] > fr[f]['entra'] + 1)); pl.append([n, round(round((t + d) * FPS) / FPS, 4)])
    dur = v.get('duracion', 138); json.dump(dict(fps=FPS, duracion=dur, frases=fr, planos=pl), open(f'{A}/tiempos.json', 'w'), ensure_ascii=False, indent=1); return pl
if __name__ == '__main__': print(' '.join(f'{n}:{t:.2f}' for n, t in hace()))
