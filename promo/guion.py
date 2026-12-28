"""Escribe GUION.md a partir de linea.json: texto de la voz, tiempos de narración y letreros. Así el documento no se desfasa."""
import json, os, re
A = os.path.dirname(os.path.abspath(__file__)); L = json.load(open(f'{A}/linea.json')); P = open(f'{A}/PLANOS.md').read()
m = lambda t: f'{int(t // 60)}:{t % 60:05.2f}'.replace('.', ',')
o = [f'# Guion y línea de tiempo\n\n{L["duracion"]} segundos, {L["fps"]} cuadros por segundo, 1920×1080. Este archivo lo escribe `guion.py` a partir de `linea.json`: los cambios se hacen allá.\n\n## Voz\n\nArchivo: `{L["voz"]["archivo"]}`, una sola toma cortada en partes.\n\n| Entra | Termina | Sección | Texto |\n|---|---|---|---|']
for f in L['frases']: o.append(f'| {m(f["entra"])} | {m(f["entra"] + f["corte"][1] - f["corte"][0])} | {f["seccion"]} | {f["texto"]} |')
o.append('\n## Frase por frase\n\nEstos son también los subtítulos.\n\n| Desde | Hasta | Texto |\n|---|---|---|'); o += [f'| {m(a)} | {m(b)} | {t} |' for f in L['frases'] for a, b, t in f['subtitulos']]
o.append('\n## Texto en pantalla\n\n| Desde | Hasta | Texto |\n|---|---|---|'); o += [f'| {m(q["desde"])} | {m(q["hasta"])} | {q["texto"]} |' for q in L['letreros']]; F = L['final']; o += [f'| {m(F[k][0])} | {m(L["duracion"])} | {F[k][1]} |' for k in ('frase', 'pregunta', 'marca')]
o.append('\n## Planos\n\n' + re.search(r'\| # \|.*?\n\n', P, re.S).group(0).strip())
o.append('''
## Cómo se rehace

1. `node ui/sacar.cjs`: dibuja las pantallas de los monitores (sin marcas, con datos ficticios).
2. `python pelicula.py 0 1440`: compone los cuadros. Necesita las placas de las obras 01, 02, 04 y 05 y las cuatro propias (sus escenas están en `placas/`). Si existe `renders/promo/obras/`, usa esa copia de los scripts de las obras. Va en la cola, turno `pesado`.
3. `python musica.py`, `python efectos.py` y `python mezcla.py`: música, efectos y mezcla.
4. `python montaje.py`: letreros, subtítulos y las entregas.

Para cambiar solo la voz: poner el archivo en `voces/`, correr `voz.py cortar`, revisar los tiempos en `linea.json`, y luego `mezcla.py` y `montaje.py --solo-audio`. La imagen no se vuelve a hacer.

Los cuadros, el audio sin comprimir y las placas quedan en `cinematics/renders/promo/`, que no va a git.

## Créditos y licencias

Música y efectos: originales, sintetizados por `musica.py` y `efectos.py`. Parte de los timbres sale del banco GeneralUser GS. Letra: Outfit, licencia OFL (`tipografia/`). Voz: ElevenLabs, "Marisol", generada con la cuenta del cliente.''')
open(f'{A}/GUION.md', 'w').write('\n'.join(o) + '\n')
