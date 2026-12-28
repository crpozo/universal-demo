# Fuentes de la sala

| Qué | De dónde | Licencia | Dónde se usa |
|---|---|---|---|
| `hdri/sky.exr` (512×256) | paquete npm `@pmndrs/assets` 1.7.0 | CC0-1.0 (según el paquete) | Solo como luz del cielo al hornear. No viaja a la web |
| Nubes de la claraboya (`cielo.webp`) | trazadas por `cielo.py` | propia | Lo que se ve por la claraboya |
| Concreto, yeso y grano (`concreto.webp`, `detalle.webp`) | generadas por `texturas.py` | propia | Piso, muro y techo |
| Mapas de luz (`luz-*.webp`) | horneados con Blender Cycles por `sala.py` | propia | Muro, piso y techo |
| three.js 0.170 | npm / jsDelivr | MIT | Visor |

## Cómo se rehace

```
PY=...            # Python con bpy, ver CONTRATO.md; todo pasa por shared/cola.py
$PY prueba.py ruta/sky.exr            # luz del cielo e imágenes de prueba
$PY sala.py hornear todo 64 .5        # unos 5 minutos en `pesado`
$PY componer.py                       # mapas de luz; el revelado se ajusta en ajuste.py sin volver a hornear
$PY cielo.py 1280 36 && $PY cielo_color.py
$PY texturas.py
$PY comparar.py captura.png salida.jpg   # junto a la referencia, con tonos medidos
```
