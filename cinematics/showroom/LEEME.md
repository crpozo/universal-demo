# Showroom: isla, luz, cielo y guía

Todo lo que ve el navegador en `src/museo/mundo/` sale de aquí. Hace falta Python 3.13 con `pip install bpy==5.3.1 numpy scipy pillow`, un compilador de C, Node y FFmpeg. No necesita GPU.

| Script | Qué hace | Salida en `src/museo/mundo/` |
| --- | --- | --- |
| `isla.py` | Geometría, plantas, choques, puntos del recorrido y horneado | `isla.glb`, `mundo.json`, `isla-mascara.webp` |
| `hornear.sh` | Los cuatro mapas de luz (día y noche; suelo y pabellón), unos 25 minutos en 4 núcleos | (archivos `.npy` intermedios) |
| `luz.py` | Limpia los mapas y los comprime | `luz-*.webp` |
| `nubes.c` | Mar de nubes volumétrico: panoramas y fondo de la portada | `cielo-*.webp` |
| `texturas.py` | Listones y roble | `listones*.webp`, `roble.webp` |
| `guia.py` y `guia.json` | La guía: ropa, poses sobre la patineta y la patineta | `guia.glb` |

## Si cambias la isla

`T` es una carpeta de trabajo fuera del repositorio.

```bash
cd cinematics/showroom
python3 isla.py ver dia "$T/vista.png"
./hornear.sh "$T"
python3 luz.py "$T" ../../src/museo/mundo
python3 isla.py exportar "$T/isla.glb" "$T/mundo.json"
npx @gltf-transform/cli optimize "$T/isla.glb" ../../src/museo/mundo/isla.glb --compress meshopt --join false --flatten false --palette false --simplify false --instance false --prune false --weld false
cp "$T/mundo.json" "$T/isla-mascara.webp" ../../src/museo/mundo/
```

La normal de cada superficie decide de qué lado se hornea la luz: si algo sale negro, está al revés.

## Cielo

```bash
cc -O3 -march=native -ffast-math -fopenmp nubes.c -lm -o "$T/nubes"
"$T/nubes" dia 6144 "$T/dia.ppm"
ffmpeg -y -i "$T/dia.ppm" -vf scale=4096:-1:flags=area -quality 82 ../../src/museo/mundo/cielo-dia.webp
```

Igual con `noche`. Para la portada: `nubes portada 3840`, reducido a 1920.

## Versión cartoon (equipos sin tarjeta gráfica)

`cartoon.json` tiene el pabellón en unas 1.400 caras y los personajes en 300 a 760 cada uno. Hacen falta además `pip install contourpy scikit-image`. Si cambian las medidas de la isla o los personajes:

```bash
python3 isla.py cartoon "$T/pabellon.json"
python3 cartoon.py "$T/personajes.json" "$T/guia-lista.glb" "$T"/{ana,kenji,sofia,nadia,tomas,luis}.glb
python3 -c "import json,sys; T=sys.argv[1]; a=json.load(open(T+'/pabellon.json')); a['personajes']=json.load(open(T+'/personajes.json')); json.dump(a,open('../../src/museo/mundo/cartoon.json','w'),separators=(',',':'))" "$T"
```

Los visitantes se exportan con `npx ara3d@0.34.0 export --params ../../herramientas/personas/ana.json --animations idle,talk_gestures --formats glb` y así cada uno. Árboles, flores, nubes y piezas se dibujan por código en `dibujo.js`.

## Recorrido en video

Se abre con `?cinta` o desde el menú de la versión cartoon. Hay que repetirlo si cambia algo visible del showroom. `T` es una carpeta de trabajo; cada toma tarda de dos a ocho minutos sin tarjeta gráfica y se pueden lanzar tres a la vez.

```bash
python3 construir.py
for t in portada entrada 2 3 4 5 6 final; do node cinematics/showroom/grabar.js docs "$T" $t; done
python3 cinematics/showroom/montar.py "$T"
python3 construir.py
```

`grabar.js` mueve el motor cuadro por cuadro a calidad completa y guarda, además, una máscara de lo que queda delante de cada pantalla. `montar.py` deja los videos (720p) en `cinematics/exports/recorrido/`.

## Guía

```bash
ARA3D_TELEMETRY=0 npx ara3d@0.34.0 export --params guia.json --animations idle --formats glb --out "$T"
python3 guia.py "$T/guia.glb" "$T/guia-lista.glb" --ver "$T/guia.png"
npx @gltf-transform/cli optimize "$T/guia-lista.glb" ../../src/museo/mundo/guia.glb --compress meshopt --texture-compress webp --texture-size 1024 --simplify false
```

Cuerpo, ropa y pelo: MakeHuman y su comunidad, CC0. Madera: Poly Haven, CC0. Lo demás se genera por código.
