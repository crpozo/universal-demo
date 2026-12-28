# Rendimiento de la tubería

**Parcial, 17:30 UTC.** Cada cifra dice si está medida; lo pendiente está marcado y se completa en cuanto corra en la cola.

Los segundos son **de máquina libre**: tiempo de CPU dividido entre los 4 núcleos, salvo donde diga reloj.

Cuánta máquina recibió `pesado`, medido cada 10 s:

| Trabajo | Regla de la cola | Parte de la máquina |
|---|---|---|
| banco | dos turnos rápidos, nice 15 | 33 % |
| o1-placa | un turno rápido, nice 4 | 60 % (11,8 min) |
| o1-sol-b, primeros 5,5 min | un turno rápido, nice 4 | 48 % |

Las dos últimas bajaron en parte por pruebas mías de varios segundos lanzadas fuera de la cola.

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
| Cámara con paralaje | 0,39 |
| Polvo, 600 motas | 0,01 |
| Destello y encuadre | 0,11 |
| **Total sin papeles** | **0,80** (límite: 1,2) |

Son segundos de un solo hilo: con cuatro procesos salen casi cuatro cuadros en ese tiempo. Bordes de la cámara: con 1,5 % de recorrido, unos 150 de 2,25 millones de píxeles cambian de golpe más de 12 niveles entre cuadros vecinos.

## Codificación

| Medida | Resultado | Estado |
|---|---|---|
| Previa 960×540, 192 cuadros, composición y H.264 | 61 s de reloj con la cola llena | medido |
| Final 1080p + 720p + póster | | pendiente, en `pesado` |

La previa sale en High, yuv420p, con etiquetas bt709 y 192 cuadros. Al decodificarla, el color se desvía menos de 1 nivel de 255 en promedio.

## EEVEE por software

Arranca, pero solo dentro de `xvfb-run`. Un cubo gris a 640×360 y 8 muestras tardó 25,7 s en su primer cuadro, que incluye compilar los sombreadores; no medí los cuadros siguientes ni una escena real. **Recomendación: no usarlo.** No resuelve nada que no cubran la placa de Cycles y la composición, y habría que igualar su aspecto al de Cycles.
