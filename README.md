# La empresa que aprende

Demo de MindfulTech: una oficina en 3D que muestra seis etapas de la IA en una empresa. Abre sola, dura unos 2 minutos y medio y tiene narradora, música y efectos.

**Ver la demo:** https://crpozo.github.io/demo-empresa-que-aprende/

## Empezar

Solo necesitas Python 3. No hay que instalar nada.

```bash
python3 construir.py
python3 -m http.server 8000 --directory docs
```

Abre http://localhost:8000. Edita los archivos de `src/` y vuelve a ejecutar `construir.py`. No edites `docs/` a mano, porque se genera de nuevo. Al subir los cambios a `main`, GitHub Pages actualiza el sitio.

## Carpetas

| Carpeta | Qué contiene |
| --- | --- |
| `src/index.html` | Textos, estilos, pantallas del agente, línea de tiempo y sonido |
| `src/office.js` | La oficina 3D: muebles, personas, agente, luces y cámara |
| `src/respaldo.js` | Imágenes que se muestran si el navegador no tiene 3D |
| `assets/` | Modelos, luz precalculada y audio |
| `docs/` | Sitio terminado, lo que publica GitHub Pages |
| `herramientas/` | Scripts de voz, música, efectos, personas y luz |

`src/index.html` no funciona solo. `construir.py` lo une con `office.js`, reemplaza una parte antigua del código 3D y agrega los modelos y el audio. Si cambias una línea que `construir.py` busca, el script se detiene y muestra cuál es.

## Cómo está hecho

- Todo depende de una variable, `T`, el segundo actual del recorrido. Las etapas empiezan en los segundos de la constante `S`.
- Los textos de cada etapa están en `CAP`, `INTRO`, `STEPS` y `NARR`. En las pantallas, `data-at` y `data-off` indican en qué segundo aparece y desaparece cada elemento.
- En `office.js`, `use("nombre", desde, hasta)` define en qué etapas existe cada decorado (de 0 a 5). `STN` define la cámara y la posición del agente en cada paso.
- La voz, la música y la llamada van en una sola pista, `banda.mp3`. Si mueves los tiempos, hay que rehacerla.
- La calidad baja sola si el equipo va lento. Para forzarla, agrega `?q=0`, `?q=1` o `?q=2` a la dirección.
- En la consola, `__seek(60)` salta al segundo 60 y `__st()` muestra el estado.

## Cambiar la voz por una de AssemblyAI

La voz actual es provisional.

```bash
export ASSEMBLYAI_API_KEY="tu clave"
python3 herramientas/voz_assemblyai.py
pip install numpy scipy soundfile pedalboard
python3 herramientas/mezclar_voz.py voz_narradora.zip
python3 construir.py
```

También necesitas `ffmpeg`. No subas la clave al repositorio. `voz_assemblyai.py` todavía no se probó contra el servicio.

## Pendientes

- Poner la voz de AssemblyAI.
- Reemplazar el nombre escrito por el logo de MindfulTech.
- Probar la carga 3D en varias computadoras. Una versión anterior sobrecargó la tarjeta gráfica en Chrome. La actual carga por partes y usa `respaldo.js` si falla.
- Mejorar a las personas de pie: sus poses se repiten y sus sombras son simuladas.
- Si cambian mucho los muebles, recalcular `assets/luz/` con `herramientas/luz/trazador.c` y volver a capturar `src/respaldo.js`. Los scripts que exportan la escena y toman las capturas no están incluidos.

## Origen de los recursos

- three.js 0.170 (MIT), desde jsDelivr.
- Muebles y texturas de Poly Haven (CC0).
- Personas generadas con `ara3d` (MIT), con datos de MakeHuman (CC0) y animaciones de CMU. Sus parámetros están en `herramientas/personas/`.
- Música original, tocada con el banco de sonidos GeneralUser GS.
- Voces de la llamada y narradora generadas por IA.

Los datos de las pantallas son de ejemplo. Contífico, Gmail, Excel y WhatsApp son marcas de sus dueños y aquí solo se recrean con fines de demostración.
