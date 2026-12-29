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

## Guía

```bash
ARA3D_TELEMETRY=0 npx ara3d@0.34.0 export --params guia.json --animations idle --formats glb --out "$T"
python3 guia.py "$T/guia.glb" "$T/guia-lista.glb" --ver "$T/guia.png"
npx @gltf-transform/cli optimize "$T/guia-lista.glb" ../../src/museo/mundo/guia.glb --compress meshopt --texture-compress webp --texture-size 1024 --simplify false
```

Cuerpo, ropa y pelo: MakeHuman y su comunidad, CC0. Madera: Poly Haven, CC0. Lo demás se genera por código.
