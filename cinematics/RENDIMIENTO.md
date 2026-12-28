# Rendimiento de la tubería

**Actualizado 19:14 UTC.** Cada cifra dice si está medida.

Los segundos son **de máquina libre**: tiempo de CPU dividido entre los 4 núcleos, salvo donde diga reloj.

Cuánta máquina recibió `pesado`, medido cada 10 s:

| Trabajo | Regla de la cola | Parte de la máquina |
|---|---|---|
| banco | dos turnos rápidos, nice 15 | 33 % |
| o1-placa | un turno rápido, nice 4 | 60 % (11,8 min) |
| o1-sol-b, primeros 5,5 min | un turno rápido, nice 4 | 48 % |
| o2-placa | un turno rápido, nice 4 | 59 % (13,1 min) |
| o1-export | un turno rápido, nice 4 | 46 % (6,0 min) |

Las dos de la 01 bajaron en parte por pruebas mías de varios segundos lanzadas fuera de la cola.

## Estado de los videos (19:14 UTC)

Las seis obras tienen video desde las 18:59, antes del límite de las 19:40. Los doce mp4 tienen el tamaño del contrato, 24 fps, 192 cuadros, 8,000 s, H.264 High yuv420p, bt709 y faststart, sin audio. Para repetir la revisión: `renders/banco/verifica.py 1 2 3 4 5 6`, por la cola.

| Obra | Exportada | 1080p | 720p | Cierre / mediana entre cuadros |
|---|---|---|---|---|
| 01 | 17:55 | 9,6 Mbps | 4,2 Mbps | 5,04 / 4,36 |
| 02 | 19:02 | 6,5 Mbps | 1,5 Mbps | 0,42 / 0,47 |
| 03 | 19:06 | 5,0 Mbps | 1,8 Mbps | 0,21 / 0,73 |
| 04 | 18:59 | 9,6 Mbps | 4,3 Mbps | 1,85 / 9,10 |
| 05 | 18:46 | 7,8 Mbps | 3,3 Mbps | 3,20 / 3,19 |
| 06 | 19:11 | 9,5 Mbps | 3,8 Mbps | 0,77 / 0,55 |

Pendiente en la cola, detrás de cinco placas de otros trabajos: `05-export2` (-p 9) y `o1-export2` (-p 9.1). La 01 actual usa la `camara_viva` anterior, con algunas motas entre hojas finas; la repetición las reduce.

Tiempo real en `pesado`, reloj:

| Trabajo | Minutos |
|---|---|
| Placas 01, 02 y 06 | 11,9 · 13,1 · 10,4 |
| Segundo sol de la 01 | 9,9 |
| 05: dos placas y un primer intento de exportación | 14,5 |
| 04: placa, campo y exportación | 12,7 |
| Exportaciones 01, 02, 03, 05 y 06 | 6,0 · 3,3 · 4,0 · 2,8 · 4,8 |

## Qué usar en las placas finales (fijado por dirección)

- **Una placa por obra, a 2000×1125, con 64 muestras: unos 6 a 7 minutos de máquina libre con 12 grupos.** Deja la mitad de los 14 minutos como margen.
- 96 muestras son unos 9 a 10 minutos: solo si la obra tiene una única placa y ninguna capa de Cycles. 128 muestras no dejan margen.
- **Los grupos de luz no encarecen el render**, solo la limpieza: unos 3 s por grupo. Usa los que necesites.
- Papeles y objetos en movimiento: dibújalos en la composición, como hace la 01. Sin capas de Cycles por cuadro.
- EEVEE: no lo usen (abajo).

## Placa (oficina en caos, detalle alto, 2000×1125, sin muestreo adaptativo)

| Medida | Resultado | Estado |
|---|---|---|
| Armar la oficina | 3,9 s | medido |
| 10 muestras, 6 grupos | 56,0 s | medido |
| 10 muestras, 12 grupos | 53,9 s | medido |
| 10 muestras, 0 grupos | 10,2 s | **no concluyente**: no concuerda con las otras dos, sin causa conocida; no usar |
| 1 grupo a tamaño real | | no medido |
| Costo por muestra | hasta 5,5 s | cota superior: los 54 a 56 s incluyen subir la escena y escribir el EXR |
| Limpiar albedo y normal | 6,2 s por placa | medido |
| Limpiar cada grupo, calidad alta | 2,85 s | medido |
| Calidades media y rápida de limpieza | | no medido; se usa la alta |

Que los grupos no cuestan render sale de dos pruebas: 6 contra 12 grupos en la oficina (56,0 y 53,9 s) y 0, 4 y 12 grupos en una escena pequeña (9,1, 7,9 y 8,8 s de CPU a 32 muestras).

Proyección con la cota de 5,5 s por muestra, 12 grupos y limpieza incluida (calculada, no medida):

| Muestras | Minutos de máquina libre | ¿Cabe en 14? |
|---|---|---|
| 48 | 5,1 | sí |
| 64 | 6,6 | sí |
| 96 | 9,5 | sí, sin nada más |
| 128 | 12,4 | sin margen |

El muestreo adaptativo de `estilo.preparar` puede bajar estas cifras. Escenas con mucho vidrio (03, 05) pueden costar más por muestra: midan 4 muestras a escala .25 y multipliquen por 16.

**Primera placa final real (01, 64 muestras, 15 grupos):** 715 s de reloj con 60 % de la máquina, o sea 7,1 minutos libres. De reloj, 581 s de render, 95 s de limpieza y 16 s de profundidad y guardado. Memoria máxima, 5,2 GB.

**Placa de la 02 (22 grupos):** 784 s de reloj con 59 % de la máquina, 7,7 minutos libres. Memoria máxima, 10,4 GB de 15: mientras corra una placa así no conviene otro trabajo grande.

Dos soles en la misma placa (02 y 06) no necesitan un segundo render: son dos grupos más.

## Capa de papeles con holdout, por cuadro

No medido: dirección descartó la prueba para no gastar máquina. En las seis obras los papeles y las partículas se dibujan en la composición.

Interpolar capas renderizadas cada dos cuadros (`Capas(..., cada=2)`), medido con hojas planas sintéticas a 1000×562, error contra el cuadro verdadero:

| Movimiento | Interpolado | Mezcla simple |
|---|---|---|
| 2 px por cuadro | 2,5 % | 14 % |
| 5 px por cuadro | 4,9 % | 38 % |
| 10 px por cuadro | 18 % | 73 % |

Sirve hasta unos 5 px por cuadro a esa resolución. Donde dos hojas se cruzan quedan restos visibles incluso a 5 px.

## Composición por cuadro, 1080p completo

| Paso | Segundos |
|---|---|
| Mezcla de 4 grupos | 0,018 |
| 20.000 partículas | 0,023 |
| Un trazo de 200 puntos con halo | 0,022 |
| Iluminar con 20 luces | 0,043 |
| Destello | 0,031 |
| Encuadre | 0,010 |
| Revelado AgX | 0,028 |
| **Total** | **0,18** (objetivo: menos de 0,6) |

Medido con 4 hilos, en segundos de reloj, sobre mi escena de prueba. La obra 01, con 15 grupos y papeles dibujados, tarda entre 0,23 y 0,35 s por cuadro según el registro del agente 3. Con más grupos la mezcla sube en proporción. Los 192 cuadros serían unos 35 s más lo que agregue cada obra.

Revelado contra un PNG de 16 bits de Blender (LUT de 129 nodos): error medio 0,22 y percentil 99 de 0,60 sobre 255, que es casi solo el redondeo a 8 bits. El máximo, 4,0, aparece en colores muy saturados.

### Escena viva, sobre la placa final de la 01

| Paso | s de CPU por cuadro |
|---|---|
| Mezcla de 14 grupos | 0,13 |
| Contenido de los monitores | 0,13 |
| Vaivén de plantas | 0,03 |
| Cámara con paralaje | 0,67 |
| Polvo, 600 motas | 0,01 |
| Destello y encuadre | 0,11 |
| **Total sin papeles** | **1,08** (límite: 1,2) |

Son segundos de un solo hilo: con cuatro procesos salen casi cuatro cuadros en ese tiempo.

`camara_viva` tiene dos modos, medidos en píxeles que saltan más de 30 niveles entre cuadros vecinos (de 2,25 millones):

| Modo | 01 a 1,5 % | 02 a 1 % | Costo visible |
|---|---|---|---|
| `corte` | 86 | 5 | Motas en huecos finos y en bordes con desenfoque de lente |
| `suave`, primera versión (por defecto desde las 18:00) | 3 | 0 | Rectas del fondo curvadas hasta 6 px en la 02 |
| `suave`, versión actual (18:06) | 7 | 0 | Rectas curvadas de 4 a 5 px en la 02 |

En la 06 (agente 1, placa a .4, recorrido 1 %) el error de posición fue de 4,2 px con `suave` y 1,4 px con `corte` en el percentil 95. Regla: `suave` si la placa tiene desenfoque de lente; `corte` con 0,8 % si es nítida y manda la línea recta.

## Codificación

| Medida | Obra 01 | Obra 02 (primera) |
|---|---|---|
| Composición de 192 cuadros, reloj | 263 s (64 submuestras de papeles) | 111 s |
| 1920×1080 | 9,6 Mbps; 55 s de reloj, 76 s de CPU | 3,9 Mbps; 22 s de reloj, 51 s de CPU |
| 1280×720 | 4,2 Mbps; 31 s de reloj, 47 s de CPU | 1,4 Mbps; 16 s de reloj, 29 s de CPU |
| Total con póster y verificación | 359 s | 155 s |
| Color contra `revelar()` | PSNR de 37 a 41 dB | PSNR de 42 a 45 dB |
| Cierre sin comprimir / mediana entre cuadros | 5,04 / 4,36 | 0,41 / 0,33 |
| Golpe del códec: cierre / otros cuadros clave | 1,50 / 1,43 | 0,93 / 0,91 |

El sesgo de color no pasa de 0,28 niveles de 255 en ninguna. La 02 quedó por debajo de los 5 Mbps del contrato; `exportar.py` ahora repite la codificación con más calidad en ese caso (probado con su maestro: 6,6 Mbps).

`exportar.py` guarda un maestro sin pérdida (`renders/scene-0N/maestro.mkv`, de 190 a 390 MB) y codifica desde él con un segundo de bucle repetido a cada lado, para que x264 no gaste menos al final. Cambiar el bitrate no obliga a recomponer.

## EEVEE por software

Arranca, pero solo dentro de `xvfb-run`. Un cubo gris a 640×360 y 8 muestras tardó 25,7 s en su primer cuadro, que incluye compilar los sombreadores; no medí los cuadros siguientes ni una escena real. **Recomendación: no usarlo.** No resuelve nada que no cubran la placa de Cycles y la composición, y habría que igualar su aspecto al de Cycles.
