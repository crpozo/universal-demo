# Ronda 2 · Dirección de arte independiente

28 de diciembre de 2026, 18:44 a 18:52 UTC. Vara de calidad: `references/museo-concepto.webp`.

## Límites de la revisión

- **01, 02, 03, 05 y 06**: videos finales de `exports/` a 1920×1080, 192 cuadros. La 05 se volvió a exportar a las 18:46 y esa es la que juzgué. Vistos por cuadros seguidos y separados, y midiendo el cambio entre cuadros. No los vi en reproducción continua. No revisé las versiones `-m` para teléfono.
- **04, provisional**: solo `renders/scene-04/seq.jpg`, de las 17:55. No juzgué su movimiento ni su bucle.
- **Museo**: solo había dos capturas, `museo-03.png` y `museo-06.png`. No vi la sala con 01, 02, 04 o 05 al frente. En la captura de la 03, la 04 todavía es un dibujo de relleno.
- **Interfaz**: solo la vista de sala en escritorio. La ficha y los teléfonos conservan la nota anterior sin revisar.
- No descuento ni repito los defectos que ya se corrigen: puntos junto a dos postes (02), dos ventanas con grano (06) y bordes de papeles (01).

## Notas

| Pieza | Ronda 1 | Ronda 2 | En una línea |
|---|---|---|---|
| Obra 01 · Sin IA | 3,5 | **4** | Color y vida resueltos; unas manchas grises se comen el trazo de luz |
| Obra 02 · Conectada | 3,5 | **4** | Parece fotografía; es la más quieta y la persona de adelante no aguanta el tamaño grande |
| Obra 03 · Ve | 3 | **4** | Cambio enorme, ya combina con la sala; tiene un cuadrito negro en la maqueta |
| Obra 04 · Habla, provisional | 2,5 | **3,5** | Audífonos bien apoyados y esfera de vidrio real; falta contraste y la esfera ámbar es plana |
| Obra 05 · Propone | 3 | **4,5** | La mejor: la pieza de vidrio es bella y se entiende; las partículas aún parecen confeti |
| Obra 06 · Toda la empresa | 3 | **4** | Ya es una ciudad viva y conectada; un auto atraviesa a otro |
| Sala con videos | 4 | **4** | Los videos la elevan; siguen el aro gris, los focos apagados y el zócalo quebrado |
| Interfaz, escritorio (solo sala) | 4 | **4** | Igual de limpia; el título salta de altura en la 06 |
| Interfaz, teléfonos | 3,5 | sin revisar | |

**Bucles.** Los cinco cierran bien. El parpadeo del resplandor de la 01 ya no está. El cambio del último cuadro al primero está al nivel del resto de cada video.

## Qué frenaría a un cliente

1. **06: un auto negro pasa por dentro de un auto gris estacionado.** Cuadros 66 a 86, en (1523, 620), con una trama de puntos en el cruce. Recorte `r2_06_choque.jpg`.
2. **03: cuadrito negro en la esquina de la maqueta**, (1784, 397), en todos los cuadros que vi. Se nota también en la sala, `museo-03.png` (1198, 363). Recorte `r2_03_maqueta.jpg`.
3. **01: manchas grises que cortan el trazo ámbar.** Cuadros 73 a 78, en (750, 950) y (975, 1030). Son papeles muy desenfocados con el color del piso y parece que la luz se borra. Recortes `r2_01_mordida.jpg` y `r2_01_seq.jpg`.
4. **02: mano y cabeza de la persona principal.** La mano flota sobre el teclado con los dedos rígidos, (1170, 975), y la silueta del pelo muestra lados rectos, (1380, 650). En la sala pasa; al abrir la obra en grande, no. Recorte `r2_02_hombre.jpg`.
5. **04 sin terminar.** El relleno azul oscuro en la sala no se puede mostrar.

## Qué se arregla en composición en menos de diez minutos

La 01, la 02 y la 06 todavía esperan su segunda exportación: si estos cambios entran antes, no cuestan otra pasada. Los tiempos son estimaciones mías, sin contar la exportación.

| Orden | Obra | Arreglo | Tiempo |
|---|---|---|---|
| 1 | 06 | Quitar el auto negro de ese carril, o cambiarlo de carril | 3 min |
| 2 | 03 | Tapar el cuadrito negro con el color de al lado, en la placa | 3 min |
| 3 | 01 | Papeles de primer plano claros como los demás, o que no crucen los trazos | 5 min |
| 4 | 06 | Bajar unos 50 px los arcos altos: el marco 2,2:1 les corta la cresta (`museo-06.png`) | 3 min |
| 5 | 02 | Pulsos más cortos y con más contraste, para que la luz corra y no solo respire | 5 min |
| 6 | 02 | Suavizar 2 px el contorno del pelo | 3 min |
| 7 | 05 | Estelas más finas y transparentes, con puntas que se desvanecen | 5 min |
| 8 | 05 | Bajar a la mitad el triángulo blanco, (1075, 595) | 2 min |
| 9 | 04 | Esfera ámbar con centro claro y borde oscuro, y curva de contraste general | 5 min |
| 10 | Interfaz | Reservar el espacio de "¿Y tu empresa?" para que el título no suba 43 px en la 06 | 3 min |

## Detalle por obra

### 01 · Sin IA
- **Mejoró**: blancos limpios en papel y mesas, ámbar que destaca, estelas suaves, monitores legibles, luz que varía.
- **Queda**: las manchas sobre el trazo; un trazo que nace de la espalda de una persona, (1755, 785); mucho papel con el mismo peso en todo el cuadro. Quitar cerca de un quinto de los papeles del centro daría foco.

### 02 · Conectada
- **Mejoró**: foco en primer plano, sol de mañana, negros firmes, corrientes azules que pasan por detrás de tazas y maceta.
- **Queda**: es la obra con menos movimiento de las cinco; los pulsos avanzan como un brillo ancho y lento (`r2_02_pulso.jpg`). Bajo el trazo de la mesa hay una franja azul borrosa y separada que parece otra corriente: acercarla y bajarla. También hay puntos sueltos junto al brazo de la lámpara, (550, 760), que quizá no entren en el arreglo de los postes.
- **La mano** no se arregla en composición. Si hay otra placa, que la tape la taza o que apoye los dedos.

### 03 · Ve
- **Mejoró**: madera clara, sol con sombras de hojas, maqueta reconocible, puntos solo en los objetos. La lámina que pasa y deja todo entendido se lee sin explicación.
- **Queda**: el interior de la lente ya está en azul antes de que pase la luz, así que cuenta el final desde el inicio (`r2_03_hoja.jpg`, primer cuadro). Si es sencillo, que se active con la lámina. La lámina sigue siendo una línea fina; con un velo azul suave detrás se vería como plano de luz.

### 04 · Habla, provisional
- **Mejoró**: el poste sostiene la diadema, los materiales son oscuros y metálicos, y la esfera refracta. Pregunta ámbar y respuesta azul se entienden.
- **Queda**: gris pardo en fondo y varillas, poco contraste. La esfera en ámbar es una bola lisa color durazno. Necesita una luz lateral cálida y negros más profundos.

### 05 · Propone
- **Mejoró**: cristal facetado con luz dentro, lámpara cálida, noche con detalle, sin discos planos. El paso de puntos a cristal, de abajo hacia arriba, es el mejor momento de la serie (`r2_05_forma.jpg`).
- **Queda**: en la dispersión, cuadros 162 a 178, las estelas son cápsulas de borde duro, todas iguales (`r2_05_disp.jpg`). El triángulo blanco aparece hacia el cuadro 62, antes que el cristal que lo rodea.

### 06 · Toda la empresa
- **Mejoró**: ciudad variada, coronación de porcelana con gente, red que une nueve puntos, autos, plaza con personas. Cumple la idea de "toda la organización".
- **Queda**: el auto; los arcos cortados por el marco; la coronación ya está construida todo el tiempo, así que se ve el resultado y no el acto de crear. Encender sus pisos uno por uno, de abajo hacia arriba, lo contaría solo con luz.

### Sala
- **Mejoró**: con las obras luminosas la sala por fin se parece a la referencia, y el reflejo del piso recoge su color.
- **Queda**, igual que en la ronda 1: aro del tragaluz gris y grueso donde la referencia tiene un filo blanco; seis focos apagados; zócalo recto al centro que dobla a los lados; obras laterales muy cerca, de las que solo se ve un fragmento. Lo rápido es aclarar el aro y quitar los focos.

## Conclusión

Con los tres primeros arreglos y la 04 terminada, el conjunto se puede presentar. La 05 marca el nivel. La 02 es la que más ganaría con una segunda placa, por la mano y el pelo.
