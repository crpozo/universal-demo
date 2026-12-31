# La empresa que aprende

Demo de MindfulTech: una oficina que muestra seis etapas de la IA en una empresa. Abre sola, dura unos 2 minutos y medio y tiene narradora, música y efectos.

La vista ligera abre con imágenes prerenderizadas, las seis etapas, la narración y la pantalla animada. «Activar 3D» abre la oficina interactiva en la etapa actual (`?3d`). «Vista ligera» permite volver sin cargar WebGL.

**Ver la demo** en https://crpozo.github.io/universal-demo/ · [Showroom](https://crpozo.github.io/universal-demo/showroom/) · [Museo 3D](https://crpozo.github.io/universal-demo/museo/)

## Empezar

Solo necesitas Python 3. No hay que instalar nada.

```bash
python3 construir.py
python3 -m http.server 8000 --directory docs
```

Abre http://localhost:8000. Edita los archivos de `src/` y vuelve a ejecutar `construir.py`. No edites `docs/` a mano, porque se genera de nuevo. Al subir los cambios a `main`, GitHub Pages actualiza el sitio.

## El showroom

[Dentro del cerebro](https://crpozo.github.io/universal-demo/showroom/) es el recorrido principal. El desplazamiento vertical controla la cámara y el índice permite saltar a una escena. El sonido es opcional y la aprobación es una simulación. La [vista ligera](https://crpozo.github.io/universal-demo/showroom/?ligero) omite WebGL.

La portada vive en `src/showroom/index.html`. En `src/showroom/cerebro/`, `viaje.js` controla la navegación, `volumen.js` dibuja los objetos 3D con Three.js y `escena.js` genera los fondos y la alternativa sin WebGL. La experiencia anterior sigue en [Ejemplo de ventas](https://crpozo.github.io/universal-demo/showroom/ventas.html), generada a partir de `src/showroom/ventas.html` y `src/showroom/world.js`.

## La experiencia

[Experiencia](https://crpozo.github.io/universal-demo/showroom/experiencia/) cuenta una historia continua con el robot de MindfulTech: portada, galería, carrera sobre un planeta apagado, golpe con rocas, planeta automatizado y portal final.

- **Clic en el robot** (portada y final): reacciona con un gag distinto cada vez. Los gags están en `GAGS`, en `robot.js`.
- **Mover el puntero**: agua y humo con una simulación de fluido (`fluido.js`), la mirada del robot y el sonido del roce.
- **Mantener pulsado** (carrera, golpe y planeta): el robot acelera, las rocas se agitan o el planeta late, y la música se sumerge.
- `?ligero` abre la versión sin 3D. Con «reducir movimiento» cada capítulo es una imagen fija.

Los archivos viven en `src/showroom/experiencia/`: `entrada.js` (interfaz y desplazamiento), `escena.js` (cámara, luces y línea de tiempo; las tomas están en `TOMAS`), `robot.js`, `planeta.js`, `portal.js`, `fluido.js` y `sonido.js`. Para armar solo esta ruta:

```bash
python3 construir.py experiencia
```

El robot, las texturas y el sonido se generan con scripts, sin recursos de terceros:

| Qué | Cómo |
| --- | --- |
| Robot (`robot/`) | `herramientas/robot/modelar.py CARPETA` lo modela y hornea con Blender (unos 10 minutos); `herramientas/robot/empaquetar.py CARPETA` lo comprime |
| Roca y humo (`texturas/`) | `herramientas/texturas_experiencia.py` |
| Tambor, efectos y capas de música (`audio/`) | `herramientas/sonido_experiencia.py`. Las capas duran 36 s, igual que `ambiente.mp3` |

## El museo 3D

Vive en `docs/museo/`. Es un mundo 3D que se recorre: una isla entre nubes con un pabellón curvo y seis estaciones. La guía va sobre una patineta flotante y la acompaña el agente de MindfulTech, que gana una capacidad en cada estación.

- **Portada**: título, personaje y un portal que se asoma al pasar por el botón y se abre al entrar.
- **Moverse**: `W A S D` o flechas, `Shift` para el turbo y arrastrar para girar la vista. En teléfonos hay una palanca y un botón de turbo.
- **Ir directo**: teclas `1` a `6`, los marcadores, el minimapa o el menú de estaciones (`M`). La guía busca el camino sola.
- **Cada estación** tiene su video, una pieza en 3D y su ficha: «Explorar» (`E`) abre el relato, la pantalla del agente trabajando y el enlace a esa etapa de la demo (`../#etapa=1` a `#etapa=6`).
- **Día y noche** (`N`), pausa (`P`), mapa y sonido están arriba a la derecha.
- `museo/?obra=3` entra directamente en esa estación y `?obra=3&ver` abre su ficha. `?noche` empieza de noche.
- Con «reducir movimiento» activado en el sistema no hay vuelos de cámara: la guía aparece directamente en cada estación y todo empieza en pausa.
- **Se abre en cualquier computadora, sin configurar nada.** Con una tarjeta gráfica que aguante sale el 3D completo: empieza con calidad baja y sube solo mientras el equipo mantenga el ritmo.
- Si no hay tarjeta gráfica, el navegador no da 3D, la gráfica se cae o va demasiado lenta, sale la **versión cartoon**: el mismo showroom en low poly, con los mismos controles, estaciones, fichas, noche y minimapa. Se dibuja solo con el procesador (Canvas 2D, `src/museo/mundo/tinta.js` y `dibujo.js`) y también ajusta su nitidez al equipo.
- Para probar cada versión: `?calidad=alta`, `?calidad=ligera`, `?cartoon`, `?cinta` (el recorrido en video) y `?plano` (texto y videos).

### Cambiar el mundo

La isla, el pabellón, las plantas, los puntos del recorrido y la luz salen de los scripts de `cinematics/showroom/`; el navegador no tiene medidas propias. Los pasos están en `cinematics/showroom/LEEME.md`. Los textos (relato y lo que dice el agente) están en `src/museo/app/relato.js` y usan datos de ejemplo.

### Reemplazar un video

1. Guarda los tres archivos de la obra en `cinematics/exports/` con estos nombres (`N` de 1 a 6):

   | Archivo | Qué es |
   | --- | --- |
   | `obra-0N.mp4` | 1920×1080, H.264, sin audio, en bucle |
   | `obra-0N-m.mp4` | 1280×720, para tabletas, pantallas medianas y conexiones lentas |
   | `obra-0N.webp` | póster 1920×1080, se ve mientras carga el video |

2. Regenera la copia de 960×540 para teléfonos y ahorro de datos con `python3 cinematics/ligeros.py N` (requiere FFmpeg con libx264). Omite el número para convertir las seis. Si prefieres prescindir de esta copia, retira el archivo `obra-0N-s.mp4` de esa obra.
3. Ejecuta `python3 construir.py`. Cada archivo se copia con la huella de su contenido en el nombre, así nadie ve una versión vieja guardada en el navegador.

Si falta un archivo, la página usa el póster o un fondo abstracto. Las pantallas del pabellón y la ficha muestran el 16:9 entero.

Los videos se generan con los scripts de `cinematics/` (ver `cinematics/CONTRATO.md`).

Para probar con otros videos sin tocar `docs/`: `SALIDA=/tmp/sitio MUSEO_MEDIOS=carpeta python3 construir.py` (`SALIDA` debe ser una carpeta nueva).

## Carpetas

| Carpeta | Qué contiene |
| --- | --- |
| `src/index.html` | Textos, estilos, pantallas del agente, línea de tiempo y sonido |
| `src/office.js` | La oficina 3D: muebles, personas, agente, luces y cámara |
| `src/respaldo.js` | Imágenes de la vista ligera y del modo de respaldo |
| `src/museo/` | El showroom: `app/` (interfaz, videos, textos) y `mundo/` (el 3D: isla, guía, piezas, portada) |
| `cinematics/` | Scripts de Blender y composición: los videos de las estaciones y, en `showroom/`, la isla y su luz |
| `archivo/` | Versiones anteriores del museo, que ya no se usan |
| `assets/` | Modelos, luz precalculada y audio |
| `docs/` | Sitio terminado, lo que publica GitHub Pages |
| `herramientas/` | Scripts de voz, música, efectos, personas y luz |

La pantalla del agente que se ve en el showroom está en `src/museo/app/`: `pantallas.html` (el contenido de cada obra), `pantallas.css` y `agente.js` (pasos, tiempos y cursor). Parte de las pantallas de la demo, con dos escenas más: el agente en Excel y la respuesta del cliente en Gmail.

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
