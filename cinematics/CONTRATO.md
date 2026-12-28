# Contrato de producción

Meta: demo comercial completa en 4 horas. Primero todo funcionando, luego más bonito. **Una obra terminada y correcta vale más que una perfecta a medias.**

## Entorno

- Sin GPU: 4 núcleos, 15 GB de RAM, compartidos por todos. Cycles rinde aquí unos 0,6 M de muestras por segundo (1080p: 3,5 s por muestra).
- Python con Blender 5.2, numpy, scipy, cv2, numba, OpenEXR, PyOpenColorIO: `PY=/tmp/claude-0/s/268014442079/scratchpad/bl/bin/python`
- Node 22, Playwright con Chromium, ffmpeg (libx264, libwebp). npm y PyPI abiertos; casi todo lo demás está bloqueado. three.js 0.170.0 está en `/tmp/claude-0/s/268014442079/scratchpad/dep/node_modules`.
- **Todo lo que use el procesador más de 5 s pasa por la cola** `python3 cinematics/shared/cola.py` (ver su ayuda). Pruebas en `rapido` (máx. 90 s, a escala .25 a .5). Lo largo en `pesado`, lanzado en segundo plano. Nunca lances Blender por fuera.
- Presupuesto en `pesado`: 14 minutos por obra y 15 para la sala, sumando placas y capas. Si no cabe, simplifica.
- Temporales: `cinematics/renders/<tu carpeta>/` (no va a git). No escribas en `/tmp` suelto.

## Quién toca qué (exclusivo)

| Agente | Archivos |
|---|---|
| 1 Arquitectura | `cinematics/museo/**` (Blender), `src/museo/sala/**` (módulo three.js y texturas de la sala) y `scene-06/**` desde las 17:40 |
| 2 Oficina | `cinematics/shared/oficina.py`, `cinematics/shared/materiales.py`, `cinematics/shared/personas/**`, `cinematics/assets/**` |
| 3 Cine 01, 02, 06 | `cinematics/scene-01/**`, `scene-02/**` |
| 4 Gráficos 03, 04, 05 | `cinematics/scene-03/**`, `scene-04/**`, `scene-05/**` |
| 5 Render | `cinematics/shared/comp.py`, `cinematics/shared/exportar.py`, `cinematics/exports/**`, `cinematics/RENDIMIENTO.md` |
| 6 Web | `src/museo/**` salvo `sala/`, `construir.py`, `src/index.html`, `docs/**`, `README.md` |
| 7 QA | `cinematics/qa/**` (solo informes) |
| 8 Promo | `promo/**` (película promocional; en `pesado` siempre con `-p 8`), salvo `promo/placas/nucleo/` (agente 3) y `promo/placas/robots/` y `perchas/` (agente 2), que van con `-p 7` |
| Dirección | este contrato, `estilo.py`, `cola.py`, `LISTA.md`, git |

Nadie hace commits ni cambia de rama: git lo maneja dirección. Si necesitas un cambio en un archivo ajeno, pídeselo a su dueño con SendMessage (los identificadores están en `cinematics/renders/agentes.txt`) o dilo en tu informe. Comentarios de código, textos y documentos en español claro.

## Dirección de arte

Referencias: `cinematics/references/museo-concepto.webp` (sala y nivel de las obras, **mírala antes de empezar**) y `oficina-benchmark.png` (el punto de partida aprobado; hay que superarlo).

- Aspecto: fotografía de arquitectura y de producto. Nada de neón, hologramas, robots, cerebros ni tableros. **Sin texto, letras, números ni logos dentro de las imágenes.** Las pantallas muestran formas abstractas.
- Paleta en `estilo.py`: porcelana, grafito, azul `#2962FF` (inteligencia, conexión), cian (núcleo de la luz azul), ámbar (fricción, trabajo sin resolver). El azul y el ámbar son luz, y se reservan para contar la historia.
- Exposición: menos del 1 % de píxeles por encima de 250 y negros con detalle. Superficies con variación de rugosidad y cantos biselados.
- Cada obra tiene un foco claro, se entiende sin leer nada y **no se parece a las otras cinco**. La acción vive en la franja central de 1920×873 (la sala recorta a 2,2:1).

| Obra | Idea de negocio | Imagen |
|---|---|---|
| 01 Sin IA | Cada quien mueve datos a mano; nadie ve el conjunto | Oficina al atardecer, luz ámbar. Papeles volando entre islas, trazos ámbar que se enredan y no llegan |
| 02 Conectada | Los sistemas se hablan; días se vuelven segundos | La misma oficina de mañana, cámara baja detrás de una persona. Corrientes azules limpias unen los puestos; todo está en orden |
| 03 Ve | La empresa empieza a ver documentos, productos y espacios | Macro de producto: una lámina de luz azul recorre papeles y objetos reales tras una lente de vidrio óptico; lo que ya pasó queda entendido (puntos ordenados, contornos) |
| 04 Habla | Atiende a cualquier hora e idioma | Escultura cinética: campo de varillas o cintas finas que ondula con una voz ámbar que llega y una respuesta azul que vuelve |
| 05 Propone | De noche junta todo y propone algo que nadie pidió | Noche. Miles de partículas dispersas se atraen y forman una pieza de vidrio nueva sobre una mesa; se sostiene y se suelta |
| 06 Toda la empresa | Toda la organización trabaja unida y crea algo nuevo | Amanecer, vista amplia tipo maqueta: edificio en corte con varios pisos de la oficina, ciudad de porcelana alrededor y una red azul que lo une todo |

## Técnica híbrida

1. **Placas**: una imagen fija de Cycles por obra (2000×1125, EXR multicapa, lineal), con profundidad, y con **grupos de luz**: cada fuente que cambia (sol, pantallas, cada tramo de una corriente azul) es un grupo aparte. La composición anima sus pesos y se obtiene iluminación global, reflejos y refracciones correctos sin volver a renderizar.
2. **Capas animadas**: papeles u objetos que se mueven, en Cycles con fondo transparente y la escena como máscara (holdout), a pocas muestras, o dibujados en la composición con la profundidad de la placa.
3. **Composición** en numpy/numba: luces, capas, partículas, trazos, destello leve, encuadre con deriva mínima, revelado AgX, tramado.

El bucle dura 8 s a 24 cuadros (192). Todo depende de `fase(i)` y ciclos enteros.

### Interfaz de `shared/comp.py` (la implementa el agente 5; los demás programan contra esto)

```python
p = Placa('renders/scene-01/placa.exr', camara='renders/scene-01/camara.json')
p.luces        # {'sol': HxWx3 lineal, 'pantallas': ..., 'flujo_01': ...} ya sin ruido
p.z            # profundidad en metros; p.mascara(nombre) si hay pases de máscara
lin = p.mezcla({'sol': 1, 'flujo_01': .3})        # suma ponderada; lo no nombrado vale 1
xy, z = p.proyectar(puntos_Nx3)                   # mundo a píxeles de la placa
puntos(lin, p, xyz, color, radio, fuerza, foco=None)          # partículas con oclusión por profundidad
trazo(lin, p, xyz, color, radio, fuerza)                      # línea luminosa; fuerza puede variar por punto
poner(lin, rgba, z=None, p=None)                              # capa premultiplicada encima, con oclusión opcional
destello(lin, umbral=1.0, cantidad=.08)
encuadre(lin, dx=0, dy=0, zoom=1)                             # recorta 1920x1080 de la placa, subpíxel
revelar(lin, exposicion=0)                                    # AgX idéntico al de Blender, uint8 con tramado
```

Cada obra tiene `scene-0N/escena.py` (Blender: arma, prueba y saca placas y capas) y `scene-0N/componer.py` con `def cuadro(i) -> imagen lineal 1080x1920x3` y `EXPOSICION`. `python shared/exportar.py N` pide los 192 cuadros y produce:

- `exports/obra-0N.mp4` 1920×1080, 24 fps, H.264, sin audio, 5 a 10 Mbps
- `exports/obra-0N-m.mp4` 1280×720 para móviles
- `exports/obra-0N.webp` póster 1920×1080

y con `--hoja`, `renders/scene-0N/hoja.jpg`, un cuadro por segundo. `--previa` hace lo mismo a 960×540.

### Escena viva (requisito del cliente)

Cada video debe sentirse como una escena filmada, nunca como una foto con efectos encima. Mínimo por obra, todo en bucle de 8 s y con ciclos enteros:

1. **Cámara**: recorrido muy suave con paralaje real por profundidad (0,7 a 1,5 % del cuadro; menos si se doblan líneas rectas). Nada de zoom plano.
2. **Luz que respira**: sol y cielo varían como si pasara una nube, y las sombras se mueven un poco. Para eso la placa lleva dos soles con ángulos cercanos en grupos distintos (`sol_a`, `sol_b`) que se funden.
3. **Vida secundaria**: hojas de plantas, polvo en los haces de sol, papeles sobre las mesas, reflejos que cambian con las luces.
4. **Monitores**: contenido abstracto que cambia; su luz sobre la mesa cambia con él (pantallas en dos o tres grupos).
5. **Desenfoque de movimiento** proporcional a la velocidad, obturador de 180 grados, en papeles, partículas y pulsos.
6. **Oclusión**: todo lo que se mueve pasa por detrás de lo que tiene delante, incluido el vidrio.

Las personas no se deforman ni se mueven. La obra 01 se valida completa antes de replicar la técnica.

## Oficina compartida (agente 2)

Metros, Z hacia arriba, origen en el centro. Planta de 26 × 20 m, muros de 4,2 m. Seis islas (departamentos) con centro en (-7,5) (-6.5,-.5) (0,3.2) (5.5,6) (6.5,.2) (.5,-3.6); mesa a .75 m. `shared/referencia_bench.py` tiene la versión de relleno con esta misma planta.

```python
import oficina
o = oficina.construir(estado='caos'|'orden', detalle='alto'|'medio'|'bajo', luz='atardecer'|'manana'|None)
o['islas']      # [{'centro':(x,y,0), 'giro':rad, 'puestos':[{'pos','giro','ocupado'}]}]
o['objetos']    # {'muros','vidrios','muebles','personas','plantas','pantallas','piso'}: colecciones
oficina.camara('general')     # el encuadre del benchmark
```

`detalle='medio'` debe poder instanciarse por pisos en la obra 06. Entregar una primera versión usable a los 25 minutos y mejorarla sin cambiar la interfaz.

## Sala (agentes 1 y 6)

Medido en la referencia (1672×941): el cuadro activo ocupa 52 % del ancho y 42 % del alto, de 24 % a 66 % de la altura; la línea de piso queda al 70 %; el techo termina al 21 %; el hueco con los vecinos es 10 % del ancho del cuadro; el marco negro, 1 %. Una solución que cumple: seis paneles en hexágono a 6,1 m del centro, de 6,4 × 2,95 m con marco, borde inferior a .31 m; ojo a 1,46 m, en el centro; campo horizontal de 91°. En la referencia el cuadro activo se ve más grande que sus vecinos: se adelanta o crece hacia el visitante.

`src/museo/sala/sala.js`, módulo ES sin dependencias salvo `three`:

```js
const sala = new Sala(renderer);  await sala.cargar(progreso => {});
sala.escena; sala.camara                       // THREE.Scene, PerspectiveCamera
sala.poner({ giro, activo, acercar })          // giro continuo en obras (0..6), acercar 0..1 hacia el panel activo
sala.pantalla(k, texturaOVideo)                // cuelga una textura; la sala la recorta a 2,2:1
sala.tocada(xNdc, yNdc)                        // índice de panel o -1
sala.dibujar(); sala.tamano(w, h, dpr)
```

## Web (agente 6)

`construir.py` copia `cinematics/exports/*` a `docs/museo/` con huella en el nombre y sigue generando la demo original sin cambios visibles más allá del enlace. Textos de la interfaz en HTML, no en 3D. Etapas y textos base: constantes `CAP`, `INTRO`, `NARR` de `src/index.html`.
