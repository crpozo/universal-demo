# Comercial MindfulTech

**Estado:** la versión 2 (`GUION.txt`) está terminada con la voz de Malvina: 2 min 21 s. Dura menos que los 2:35 del guion porque la voz es rápida. Las tomas de `voces/` y el video de `entrega/` son de esta versión; la versión 1 (2 min 13 s, `GUION_v1.txt`, voz de Marisol) está en el historial de git.

Archivos de trabajo. El video se arma dentro de `cinematics/renders/comercial/` (fuera de git), y los programas esperan esa ruta.

**Para retomarlo**
1. Copiar esta carpeta a `cinematics/renders/comercial/`. Los `*_camara.json` y `*_datos.json` de `placas/` van en la raíz de esa carpeta.
2. Convertir `voces/voz_1.mp3` a `voz_6.mp3` en WAV de 48 kHz mono, con el mismo nombre.
3. Volver a generar las placas con los programas de `placas/` (unos 28 minutos en total). No están aquí porque pesan unos 40 MB cada una.
4. Ejecutar `hacer.sh`: corta la voz, calcula los tiempos, mezcla el sonido, genera los cuadros y une los archivos.

**Para cambiar textos o cifras** (por ejemplo, las de McKinsey): `datos.json` y `graficos.html`. No hace falta repetir la imagen, solo los gráficos y el montaje.

Usa además las placas de las obras 01 y 02 y las de `promo/placas/`. Voz: Malvina (`aai-malvina`), AssemblyAI; `voces/malvina.py` anota qué toma se usó en cada bloque y dónde se corta. Guion y guía de edición: `GUION.txt`. Tabla de planos: `PLANOS.md`.

**Herramientas que hay que instalar antes.** `hacer.sh` y `maqueta.sh` apuntan a una carpeta temporal (`S=/tmp/...`) que no existe en otra máquina: hay que cambiar `PY` y `PV` por estos dos entornos de Python.
- `PY`, imagen: Blender 5.2 como módulo (`bpy`), numpy, scipy, opencv, numba, OpenEXR y PyOpenColorIO.
- `PV`, sonido: numpy, scipy, soundfile, pedalboard, tinysoundfont y sherpa-onnx, con el modelo Whisper small (variable `ASR`) y el banco GeneralUser GS (variable `SF2`).
- Además: ffmpeg con rubberband, y Node con Playwright para dibujar los gráficos.
