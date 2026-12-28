# Ronda 1 · Dirección de arte independiente

28 de diciembre de 2026, 17:29 a 17:35 UTC. Vara de calidad: `references/museo-concepto.webp`.

## Límites de la revisión

- **Obra 01**: movimiento juzgado en `scene-01/previa.mp4` (960×540, 192 cuadros, escrita a las 17:27), con cuadros seguidos y separados, no en reproducción en tiempo real. El detalle fino se juzgó en `cuadro_70.jpg` (1920×1080, 17:29), posterior a la previa: algo de lo que señalo en la previa puede estar ya corregido, y lo indico.
- **Obras 02 a 06**: solo cuadros sueltos de baja resolución. **No pude juzgar su movimiento, sus bucles ni su cámara.** No penalizo grano ni falta de definición. Los bordes dentados los anoto para que no lleguen al final.
- **Sala**: `museo/v5.png` y `v5_mitad.png`, quietas. No vi el giro entre obras ni los reflejos en movimiento.
- **Interfaz**: seis capturas de las 17:30. No vi estados de foco, transiciones ni desplazamiento. Los videos de dentro son provisionales y no cuentan.
- Las notas de 02 a 06 son del estado de la prueba, no un pronóstico.

## Notas

| Pieza | Nota | En una línea |
|---|---|---|
| Obra 01 · Sin IA | **3,5** | La idea se entiende al instante y la cámara tiene paralaje real; la delatan un parpadeo al cerrar el bucle, los papeles escalonados y el tono sepia |
| Sala | **4** | Muy cerca de la referencia en luz, color y proporción; la planta se lee algo hexagonal y el aro del tragaluz pesa |
| Interfaz, escritorio | **4** | Limpia y fiel a la referencia; falla un botón pegado al marco y un texto que contradice la etapa |
| Interfaz, teléfono vertical | **3,5** | Sala bien resuelta; en la ficha, el botón principal sale cortado |
| Interfaz, teléfono horizontal | **3,5** | Funciona, con el indicador montado sobre un cuadro y el texto cortado a media línea |
| Obra 02 · Conectada | **3,5** | La prueba más cercana a una fotografía; las corrientes están quemadas y no hay plano nítido |
| Obra 03 · Ve | **3** | Se entiende el antes y el después; luz gris y plana, y la capa azul parece un filtro pegado |
| Obra 04 · Habla | **2,5** | El campo de varillas es bueno; los audífonos flotan y la mitad izquierda parece un objeto de catálogo 3D |
| Obra 05 · Propone | **3** | El remolino es lo más espectacular del conjunto; el resultado parece un florero con neón |
| Obra 06 · Toda la empresa | **3** | Luz y maqueta bonitas; la torre es un holograma y la red une dos edificios, no la ciudad |

## Obra 01 · Sin IA

**Lo que ya funciona.** Papeles, islas separadas y trazos que se enredan cuentan el problema sin leer nada. Hay paralaje real: el fondo y el primer plano se mueven en sentidos opuestos, con un recorrido de unos 17 px de 960 (1,8 %). Papeles y cámara cierran el bucle sin salto (la luz no: defecto 1). Se siente más como escena que como foto con efectos.

1. **Parpadeo al cerrar el bucle.** Previa, del cuadro 192 al 1; recorte `s01_cierre_piso.png`. El resplandor ámbar del piso, zona (600 a 760, 440 a 530), y el trazo que baja de la planta se apagan de golpe y se recuperan en 3 o 4 cuadros. Son 11 niveles de 255 en un cuadro; en esa misma zona, el mayor cambio del resto del video es de 5. Se verá como un guiño en cada vuelta. Bien: que el pulso llegue al final con el mismo brillo con que empieza.
2. **Papeles escalonados.** `cuadro_70.jpg`, papeles en (1500, 640), (1080, 810), (1220, 830) y (690, 80); recorte `renders/qa/s01_70_isla.png`. El desenfoque de movimiento se ve como 6 a 8 copias superpuestas, con canto de sierra. Bien: una estela continua.
3. **Un papel borra la base del vidrio.** Previa, cuadros 182 a 192, zona (700 a 860, 430 a 460); recorte `s01_mon2.png`, mitad inferior. Un papel de primer plano muy desenfocado, del mismo color que el piso, recorre el riel negro y parece que el riel se disuelve. Bien: que ese papel no cruce ahí, o que vaya claramente más claro que el piso.
4. **Monitores congelados.** Previa, isla central, ocho cuadros a un segundo de distancia (`s01_mon2.png`, mitad superior): mismo contenido y mismo brillo. En `cuadro_70.jpg` el contenido ya es otro y es mejor; hay que confirmar que cambia en el video.
5. **Sombras de sol clavadas al piso.** Previa, cuadros 1, 49, 97 y 145 (`s01_piso.png`): el borde de las sombras no se mueve de forma perceptible y el brillo medio solo varía un 4 %. La "nube" no se nota. Bien: una variación del 10 al 15 % en el sol y sombras que avancen un poco.
6. **Tono sepia.** Media de `cuadro_70.jpg`: 127/101/76. La obra 01 de la referencia: 141/121/102. Piso, muros, mesas y papeles comparten el mismo naranja. En la referencia el papel y las mesas son blancos y el ámbar destaca por contraste. Bien: blancos casi neutros en papel, mesas y camisas; el naranja solo en el sol y los trazos.
7. **Papeles grises.** Los que están en sombra (`cuadro_70.jpg`, (400, 540), (1050, 610), (310, 470)) tienen el valor del piso y se leen como manchas o vidrio sucio. Deben ser lo segundo más claro del cuadro.
8. **Trazos que salen de los cuerpos.** (1755, 780): el trazo nace de la espalda de la persona sentada. (1480, 370): termina en la cabeza de la mujer de pie. (340, 510): sale del respaldo. Bien: que nazcan en un monitor o en una pila de papeles.
9. **Postes de vidrio partidos.** `s01_70_vidrio.png`: los dos postes junto a la planta y el que está delante de la isla del fondo tienen un escalón lateral a media altura. Es un defecto de recomposición, visible en líneas rectas.
10. **Halo blanco dentado** en la cabeza y la mano derecha del hombre central de espaldas, `cuadro_70.jpg` (870, 830), presente en toda la previa.
11. **Hoja inmóvil** en el aire sobre un poste, (1490, 765), con borde de sierra, quieta los 8 segundos.
12. **Personas.** Posturas correctas y creíbles a distancia de sala. De cerca, pelo como casco y piel de cera; la mancha naranja en la cara del hombre de la izquierda (660, 800) sí se nota.
13. **Foco repartido.** Las seis islas pesan igual y hay papel por todas partes. En la referencia hay menos papeles y forman corrientes claras de una isla a otra.

## Sala

**Lo que ya funciona.** El muro es prácticamente el color de la referencia (200/190/186 contra 199/189/187). Luz indirecta, marco, sombra bajo el marco y reflejos verticales del piso son convincentes.

1. **Planta hexagonal.** `v5_mitad.png`: el zócalo y la cornisa hacen pico en el centro (x = 836), como un rincón redondeado; en `v5.png` el zócalo es recto en el centro y dobla a los lados. En la referencia es una curva continua.
2. **Aro del tragaluz grueso y oscuro.** `v5.png`, y = 45 (`sala_techo.png`). En la referencia hay un filo blanco finísimo entre cielo y techo. Es lo que más baja la elegancia del techo.
3. **Cuadros laterales demasiado encima.** Su borde interior mide unos 405 px de alto; en la referencia, unos 350, y se ve la obra casi completa. Aquí la sala se siente más chica.
4. **Techo con más cosas que la referencia.** La junta fina y los seis focos apagados rompen la limpieza. Quitar los focos o encenderlos muy suave.
5. **Piso algo lechoso.** `sala_piso.png`: textura de nube a gran escala y reflejo difuso. La referencia es más nítida junto al muro y pierde definición hacia la cámara.
6. **Cielo.** Nubes blandas y grises en los paños laterales; azul más pálido que la referencia.

## Interfaz

**Lo que ya funciona.** Jerarquía, peso del título, botón y flechas son los de la referencia. La ficha se lee bien. En el teléfono vertical la obra se ve completa.

1. **Botón cortado en vertical.** `ver-vista.png`: "Ver esta etapa en la oficina" se corta con un filo recto a y = 825 y quedan 19 px vacíos debajo. Parece un error. Dejar el botón fijo abajo, o difuminar el corte.
2. **Texto cortado en horizontal.** `hor-vista.png`: "El resultado" aparece a media letra y no hay botón principal a la vista. Mismo arreglo.
3. **"Pausar video" pegado al marco** en escritorio (`esc-vista.png`, y = 790: 3 px bajo el marco y sobre su sombra). Dar 16 a 20 px, como ya está en los teléfonos.
4. **Indicador circular sobre el cuadro lateral** en `hor-sala.png` (792, 60): el punto inferior cae en el marco negro y se pierde. Reducirlo o subirlo.
5. **Texto que contradice la etapa.** En "Sin IA", el ejemplo dice "Ana copia datos de un Excel a un chat de IA". Un cliente lo va a señalar. Que lo pegue en un correo o en otra hoja.
6. **Vacío en la ficha de escritorio**: unos 150 px libres abajo y casi 100 arriba. La obra podría crecer un poco.

## Obra 02 · Conectada

`cuadro_40.jpg`; recortes `s02_persona.png` y `s0204_det.png`. Composición de primera: persona de espaldas, profundidad, vidrio, orden. Contrasta muy bien con la 01.

1. **Corrientes quemadas.** Casi blancas sobre mesa blanca, (100, 510) a (650, 450). Se pierde el azul, que es la historia. Más saturadas, más finas y con la mesa más oscura debajo.
2. **Codos.** A la derecha, (945, 440), la corriente quiebra en ángulo, y en (275, 380) forma un pico. En la referencia son curvas largas y continuas.
3. **La corriente cruza por encima de la maceta** y no pasa por detrás, (400, 455). Decidir si va sobre la mesa y respetarlo.
4. **Nada está nítido** salvo las pantallas, que por eso parecen pegadas. El foco debe estar en la persona y su monitor.
5. **Velo lechoso.** Falta negro y falta sol de mañana. Un haz lateral cálido daría volumen.
6. **Mano** sobre el objeto negro, (585, 490): dedos abiertos y rígidos. Taparla con la taza o girarla.
7. **Bordes de sierra** en lámparas, postes y hombro. Corregir antes del final.

## Obra 03 · Ve

`mira.jpg` (dos cuadros); recorte `s03_lente.png`. La lámina de luz que deja contornos y puntos ordenados comunica "ahora lo entiende".

1. **Luz de estudio gris.** Ni cálida ni contrastada: papeles, frasco, maqueta y fondo son el mismo gris. Es la obra que peor convive con la sala cálida. Necesita una luz principal cálida lateral y sombras definidas.
2. **La capa azul parece un filtro.** Puntos del mismo tamaño e intensidad en papel, mesa, frasco y maqueta. Bajar mucho los de la mesa, dejar contorno y puntos solo en los objetos y que se apaguen poco a poco tras la lámina.
3. **La lente estorba.** Ocupa el centro y solo muestra papel ampliado y borroso, más un reflejo rectangular duro (410, 160). Debería enseñar algo nítido y ya entendido.
4. **Maqueta ilegible.** (810, 200): se lee como caja con bloques. Mesas y sillas reconocibles, o quitarla.
5. **Bordes blancos rotos** en el aro de la lente y en la maqueta.
6. **La lámina parece una línea**: falta que se vea como plano y que ilumine lo que toca.

## Obra 04 · Habla

`mira.jpg` (cuatro cuadros); recorte `s0204_det.png`. La onda ámbar que va y la azul que vuelve se entiende bien como pregunta y respuesta. Las varillas son originales y elegantes.

1. **Audífonos flotando.** El poste termina en el aire, sin tocar la diadema, y la almohadilla es una tira gris suelta. Es el fallo más evidente de todas las pruebas. El poste debe llegar arriba y sostener la diadema.
2. **Demasiado literal y de otro mundo.** Plástico blanco sin textura al lado de una escultura cinética. Más pequeños, en metal y cuero oscuro, y a contraluz; o fuera, dejando dos focos de luz.
3. **Esfera plana.** El resplandor es un disco borroso sin volumen, sin refracción ni reflejo de las varillas.
4. **Horizonte duro y tercio superior vacío.** El campo termina en una franja negra. Fundirlo con niebla o bajar la cámara.
5. **Plástico mate gris.** Las puntas parecen cabezas de alfiler. Con metal satinado o porcelana y una luz rasante cálida ganarían mucho.

## Obra 05 · Propone

`mira.jpg` (cuatro cuadros); recorte `s05_pieza.png`. La reunión de partículas, el cambio de ámbar a azul y el reflejo en la madera son excelentes.

1. **Discos planos rosados y blancos** en los cuatro cuadros, por ejemplo (1040, 738), (1215, 766), (1725, 735) y (1912, 746). Borde duro, sin brillo, y algunos mordidos por el respaldo de la silla, (1735, 750) y (1822, 750). Parecen un error. Quitarlos.
2. **La pieza final decepciona.** Se lee como florero con un garabato de neón, y la dirección de arte pide evitar el neón. Una forma reconocible como propuesta (maqueta, piedra tallada, prototipo) y la luz dentro del vidrio, no en líneas.
3. **Demasiado oscura.** Mediana de 45 sobre 255: en la sala blanca será un hueco negro. Subir la mesa y el cielo nocturno, y añadir una lámpara cálida.
4. **Partículas como confeti.** En el primer cuadro las estelas largas de borde recto tapan todo. Más finas, y suaves en las puntas.
5. **La libreta** no aporta; más cerca y con luz ayudaría a decir "alguien lo encontrará en la mañana".

## Obra 06 · Toda la empresa

`cuadro_118.jpg`; recorte `s06_edificio.png`. Buena luz de amanecer, edificio en corte legible, contraste de escala agradable.

1. **Torre de anillos azules.** Es un holograma, justo lo que la dirección de arte excluye, y no dice qué se crea. Mejor pisos nuevos de porcelana que se levantan con canto azul.
2. **La red no une la ciudad.** Solo un arco sale hacia un vecino, (290, 150). En la referencia la red salta entre nodos por todo el cuadro. Faltan de cinco a ocho conexiones.
3. **Trazos sueltos dentro del edificio.** Cada piso tiene ganchos azules que no llegan a las mesas ni se unen entre pisos. Continuar las verticales por detrás de las losas.
4. **Ciudad clonada.** Misma ventana y mismo hueco en todos los edificios. Variar alturas, ritmo de fachada y ventanas encendidas. La referencia mezcla torres, estadio, río y puentes.
5. **Nadie a la vista.** A este tamaño no se distinguen personas y la obra se llama "Toda la empresa". Acercar la cámara un 20 % o agrandar los pisos.
6. **Árboles de plastilina** grandes en primer plano. Más pequeños y más variados.

## Conjunto

- **Tres obras seguidas (03, 04 y 05) son oscuras y frías.** La sala es blanca y cálida y las obras de la referencia son luminosas. Se propone 03 de día con luz cálida, 04 con contraluz cálido y 05 como única noche.
- **Hay bordes de sierra en todas las obras** al recomponer la cámara. A tamaño de sala se notarán como parpadeo.

## Las diez correcciones más rentables, en orden

1. **01**: quitar el parpadeo del resplandor al cerrar el bucle y hacer continuo el desenfoque de los papeles. Es lo que decide si parece filmado y se hereda a todas.
2. **Todas**: suavizar los bordes de sierra y los halos al recomponer (cabezas, postes, lente, lámparas).
3. **01**: blancos neutros en papel, mesas y camisas, y papeles en sombra más claros. Es corrección de color, sin repetir la placa.
4. **05**: quitar los discos planos rosados y blancos.
5. **04**: unir poste y diadema, o sacar los audífonos.
6. **01**: monitores que cambian, sol que varía del 10 al 15 % y quitar los papeles que borran el riel y el que está quieto en el aire.
7. **02**: corrientes más azules y finas, sin codos, y foco en la persona.
8. **06**: cambiar los anillos por pisos con canto azul y añadir de cinco a ocho conexiones con la ciudad.
9. **03**: luz principal cálida y puntos solo en los objetos.
10. **Interfaz y sala**: botones cortados en la ficha de los teléfonos, "Pausar video" separado del marco, corregir "chat de IA" en la etapa Sin IA y afinar el aro del tragaluz.
