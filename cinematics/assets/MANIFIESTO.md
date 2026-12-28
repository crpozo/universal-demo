# Recursos ajenos

| Archivo | Qué es | Fuente | Licencia |
|---|---|---|---|
| `personas/personas.blend` | 12 personas sentadas y 6 de pie, ya posadas y fijas, cada una en dos versiones (unos 26.000 y 5.000 triángulos; diego sentado, 46.000) | Generadas con `ara3d` 0.34.0 y sus datos `ara3d-data` 1.4.0 (npm) | Programa: MIT. Cuerpos, ropa, pelo y pieles: MakeHuman y su comunidad (culturalibre, Margaret Toigo, RehmanPolanski, Elvaerwyn y otros), CC0 1.0 |
| (dentro del mismo archivo) | Cuadro base de las poses: sentarse, hablar, mirar el teléfono | Animaciones incluidas en `ara3d`, de la CMU Graphics Lab Motion Capture Database | Uso libre, también comercial, según `ara3d` |
| `recursos.blend` | Tres plantas: `potted_plant_01`, `potted_plant_02`, `potted_plant_04` | Poly Haven, desde `assets/modelos/plant.*.glb` | CC0 |

Todo lo demás de la oficina (muebles, palmas, papeles, cajas, vidrios, texturas, pantallas) se genera por código en `shared/oficina.py` y `shared/materiales.py`.

## Cómo se regeneran

    ARA3D_TELEMETRY=0 npx ara3d@0.34.0 export --params personas/parametros/ana.json --animations sit_idle,idle,talk_gestures,talk,texting --out <glb>
    python ../shared/personas/posar.py <glb> [--ver]
    python convertir.py <carpeta con los GLB de assets/modelos sin meshopt>

`personas/parametros/*.json` son nuestros. La primera ejecución de `ara3d` descarga unos 80 MB de datos.
