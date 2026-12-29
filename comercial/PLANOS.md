# Comercial MindfulTech: tabla de planos

## Guion nuevo (2:35)

Estado: maqueta sin voz, 960x540, 3720 cuadros. Falta la voz para el render definitivo. La versión anterior, completa, está en `v1/`.
Entrada de cada plano con los tiempos del guion: 1a 0:00,0, 1b 0:05,8, 1c 0:10,9, 1d 0:19,3, 1e 0:21,8, 2a 0:26,0, 2b 0:32,1, 2c 0:39,8, 2n 0:46,5, 2d 0:49,5, 3a 0:55,0, 3b 0:59,8, 3c 1:03,9, 4a 1:14,0, 4b 1:18,6, 4c 1:21,2, 4d 1:26,1, 4e 1:37,8, 4f 1:39,9, 5a 1:42,0, 5b 1:48,5, 5c 1:55,0, 5d 1:59,4, 6a 2:05,0, 6b 2:14,7, 6c 2:19,5, 6d 2:30,0.

Cambian: 1c (textos de McKinsey), 1e, 2c (la revisión recorre las hojas), **2n (plano nuevo: el aviso en el teléfono)**, 2d, 3c (tres fuentes y la recomendación con fecha),
4d (el chat unido a inventario y precios), 5b y 5c (servicio de monitoreo), 6a (el cuaderno) y 6c (la raya de USD se llena antes de «tengas»). Todos los teléfonos llevan más luz.
Con la voz: voces/voz_1.wav a voz_6.wav y `hacer.sh voz`. Las pausas están en `linea.py`; los textos y cifras, en `datos.json`.

## Versión 1

Versión final con la voz de Marisol: 2:13,2, 24 cuadros por segundo, 3198 cuadros, 1920x1080.

Entrada real de cada plano: 1a 0:00,0, 1b 0:05,9, 1c 0:10,0, 1d 0:19,0, 1e 0:20,8, 2a 0:25,5, 2b 0:31,8, 2c 0:40,3, 2d 0:44,6, 3a 0:49,5, 3b 0:53,8, 3c 0:57,8, 4a 1:03,8, 4b 1:08,8, 4c 1:11,1, 4d 1:16,0, 4e 1:25,5, 4f 1:27,6, 5a 1:29,8, 5b 1:35,2, 5c 1:39,4, 5d 1:41,8, 6a 1:46,9, 6b 1:53,4, 6c 1:58,0, 6d 2:08,2.

Las dos tablas de abajo son el plan inicial, con los tiempos estimados del guion. Mandan `tiempos.json` (tiempos), `datos.json` (cifras y textos),
`graficos.html` (letreros) y `comercial.py` (imagen). Para rehacer todo con otra voz: `hacer.sh toma`, con voces/toma_1.wav a toma_6.wav.

Idea: el mismo encuadre abre y cierra. Al principio, la oficina gris donde todos llevan la etiqueta "Experto en IA"; al final, la misma
oficina en orden. Acento teal en todo el video. Los casos llevan "Ejemplo simulado".

## Frases

| | Entra | Sale | Texto |
|---|---|---|---|
| F1 | 0,6 | 5,9 | Hoy en día, todos son expertos… o al menos eso creen. |
| F2 | 6,4 | 10,4 | ¿Cuánto dinero ha ganado tu empresa gracias a la inteligencia artificial? |
| | 10,4 | 12,4 | pausa: entran las cifras de McKinsey |
| F3 | 12,4 | 18,4 | Una cosa es saber usar ChatGPT. Otra muy distinta… |
| F4 | 18,9 | 25,2 | En MindfulTech te ayudamos a gastar menos, vender más y encontrar nuevas fuentes de ingresos. |
| F5 | 26,3 | 32,1 | Imagina que tres personas de tu equipo… |
| F6 | 32,5 | 40,6 | Son ciento veinte horas al mes… catorce mil cuatrocientos dólares al año. |
| F7 | 41,1 | 50,0 | La IA puede comparar cada factura… recuperas sesenta horas al mes. |
| F8 | 51,3 | 60,2 | ¿Cuánto dinero tienes invertido…? ¿Y cuántas ventas has perdido…? |
| F9 | 60,9 | 66,3 | La IA puede analizar tus ventas y sugerirte qué comprar, cuánto y cuándo. |
| F10 | 67,3 | 75,6 | Anoche, a las diez… Tu competencia, en diez segundos. |
| F11 | 76,0 | 77,8 | ¿A quién crees que le compró? |
| F12 | 78,8 | 86,6 | Ahora imagina que tu negocio responde primero… |
| F13 | 87,2 | 91,2 | Cerraste a las seis. Vendiste a las diez. |
| F14 | 92,3 | 96,7 | ¿Y si pudieras seguir ganando dinero…? |
| F15 | 97,4 | 106,0 | Si vendes maquinaria… antes de que se detenga la producción. |
| F16 | 106,6 | 112,0 | La máquina la vendes una vez. Por el servicio puedes cobrar cada mes. |
| F17 | 113,4 | 116,8 | En MindfulTech, lo primero que hacemos es escucharte. |
| F18 | 117,3 | 124,0 | Tú conoces tu negocio mejor que nadie. Nosotros sabemos… |
| F19 | 124,4 | 133,6 | Y la próxima vez que te pregunten… (pausa) queremos que tengas una cifra para responder. |
| F20 | 134,1 | 136,6 | MindfulTech. Hablemos de tu negocio. |

## Planos

| Plano | Tiempo | Placa | Qué se ve | Qué se dibuja encima |
|---|---|---|---|---|
| 1a | 0,0–6,2 | obra 01, gris | La oficina desde arriba, con papeles y chats abiertos. ENCUADRE DE APERTURA | Sobre cada persona salta la etiqueta EXPERTO EN IA, una tras otra. En "o al menos eso creen" se apagan y les sale un signo de pregunta |
| 1b | 6,2–10,4 | obra 01, mismo encuadre | La oficina se oscurece un poco | La pregunta completa y, debajo, "USD" con una raya vacía y un cursor que late |
| 1c | 10,4–18,6 | obra 02, desenfocada | Una persona ante su chat | Cien puntos. 80 % encendidos, luego 37 % en teal. Las dos cifras quedan a la vista; la fuente de McKinsey, todo el tiempo |
| 1d | 18,6–21,4 | obra 01 a núcleo | El núcleo se enciende y su onda ordena la oficina | nada |
| 1e | 21,4–26,0 | papeles, teléfono, máquina | Tres golpes de 1,3 s | Gastar menos. / Vender más. / Nuevos ingresos. |
| 2a | 26,0–32,4 | obra 01, isla de adelante | Tres personas revisan papeles | Tres etiquetas "2 h al día" pegadas a cada una. EJEMPLO SIMULADO |
| 2b | 32,4–40,9 | papeles, abierto | El escritorio lleno de facturas | 3 personas × 2 horas × 20 días = 120 horas al mes. Luego 120 h × USD 10 × 12 meses = USD 14.400 al año |
| 2c | 40,9–46,4 | papeles, cerca | Pedido y factura lado a lado | Pedido 50 cajas, factura 60. Un trazo teal une las dos cantidades: 10 cajas de más. "Pago en pausa", antes de autorizar |
| 2d | 46,4–51,0 | núcleo, isla de adelante | Las mismas tres personas, oficina en orden | "2 h" pasa a "1 h". 60 horas al mes recuperadas. Nota: el ahorro depende del tiempo liberado y del costo del servicio |
| 3a | 51,0–55,7 | bodega, izquierda | El producto quieto, con polvo | 8 MESES EN BODEGA y un calendario que corre |
| 3b | 55,7–60,5 | perchas | El hueco del que se agotó | Contorno del que falta. SE AGOTÓ AYER |
| 3c | 60,5–67,0 | bodega, abierto | Los dos productos en el mismo cuadro | El historial de ventas de cada uno; el siguiente pedido cambia: 40 a 0 y 20 a 80. Pedir el jueves |
| 4a | 67,0–71,0 | teléfono, noche | 22:00. El cliente escribe | Reloj 22:00. "Hola. ¿Me cotizas 12 sillas?" |
| 4b | 71,0–73,4 | teléfono, amanece | La misma toma pasa a la mañana | 08:40, llega tu cotización |
| 4c | 73,4–78,4 | teléfono, noche y mañana | Vuelve a las 22:00: otro proveedor contestó en 10 s | "Aquí tienes tu cotización" 22:00. En F11, de mañana, el cliente te responde "Gracias, ya compré." |
| 4d | 78,4–86,9 | teléfono, noche | 22:00 otra vez. Tu asistente contesta primero | A la izquierda, tres pasos: inventario, cotización, enlace de pago. En el chat, los mismos mensajes |
| 4e | 86,9–89,1 | núcleo, luces que se apagan | La oficina cierra | 18:00, Cerraste a las seis. |
| 4f | 89,1–92,0 | teléfono, noche | Pago confirmado | 22:00, Vendiste a las diez. |
| 5a | 92,0–97,0 | máquina, abierto | La máquina en marcha donde el cliente | VENDIDA. PAGO ÚNICO |
| 5b | 97,0–101,8 | máquina, cerca del sensor | El sensor late en teal | La onda de vibración; una punta fuera de lo normal; luz de alerta |
| 5c | 101,8–106,3 | teléfono, mañana | El cliente recibe la alerta | "Vibración inusual". Agenda la revisión: jueves, 9:00 |
| 5d | 106,3–113,0 | máquina, abierto y desenfocada | La máquina sigue en marcha | Línea de meses: un pago por la máquina; después, una cuota de servicio cada mes, que se acumulan |
| 6a | 113,0–119,2 | conversa | Dos personas hablan junto a la ventana | nada |
| 6b | 119,2–124,2 | cerca | Una persona frente al núcleo | nada |
| 6c | 124,2–134,0 | núcleo, ENCUADRE DE APERTURA | La oficina en orden, de mañana | La misma pregunta, en el mismo sitio. En la pausa, la raya vacía de "USD" se llena de teal |
| 6d | 134,0–138,0 | núcleo, mismo encuadre | La imagen se aclara hasta el fondo de marca | Logo oficial (3,9 s), "Hablemos de tu negocio." y mindfultech.ec |

## Placas nuevas, por prioridad

| | Placa | Segundos de película | Si no llega |
|---|---|---|---|
| 1 | `telefono` | 26 | el chat, en el monitor de la obra 02 con luz de noche |
| 2 | `maquina` | 18 | brazos de la placa `futuro` |
| 3 | `bodega` | 11 | `perchas` con dos encuadres |
| 4 | `papeles` | 15 | pedido y factura en los dos monitores de la obra 02 |
| 5 | `conversa` | 6 | las dos personas de pie de `cerca`, en acercamiento |

## Criterio

- Datos: solo los del guion. Los precios de la cotización son de ejemplo y van con el rótulo. La máquina y la cuota no llevan monto, porque el guion no lo da.
- Marca: tinta #0e0d12, navy #24344E, teal #69c7b9 y #50978d, fondos #edf2fa a #e1e8f4. Outfit 500; etiquetas en IBM Plex Mono, mayúsculas. Radios de 6 y 12.
- Sin marcas ajenas en pantalla. El chat es genérico. McKinsey se nombra solo como fuente, porque lo pide la guía.
- Un trazo o una cifra a la vez. Nada entra si no lo está diciendo la voz.
