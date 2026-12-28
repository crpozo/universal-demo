# Película de 60 s: planos y encargos

1440 cuadros a 24 por segundo. **Encargos para los agentes 2 y 3 al final.** Los cortes siguen a la voz (narracion_v2_marisol.mp3) y se ajustan unos cuadros; las placas no dependen de eso.

El hilo es el **núcleo**: la pieza de seis prismas de la obra 05, uno por departamento, en grande y sobre un pedestal al centro de la oficina. Color: gris (cada quien por su lado) → azul (el núcleo) → noche → amanecer → niebla clara. No hay ámbar en la oficina; queda solo en la voz del cliente (obra 04) y en el amanecer.

| # | Segundos | Imagen | Sale de | Alternativa |
|---|---|---|---|---|
| 1a | 0,0–3,0 | Muy cerca: un monitor con burbujas de chat brilla en una oficina gris; la primera hoja cruza la lente a los 0,2 s | placa 02 en gris, sin corrientes, + hojas (`papel.py`) + chat dibujado | |
| 1b | 3,0–5,5 | En el mismo movimiento se abre: otra pantalla, y otra | placa 02 en gris | |
| 1c | 5,5–8,25 | Toda la oficina: islas de luz que no se tocan. Texto: "Casi todos usan IA. Cada quien por su lado." | placa 01 en gris | |
| 1d | 8,25–10,7 | Medio plano: pantallas apagadas, gente que copia a mano, papeles que siguen cayendo | placa 01 en gris | |
| 2a | 10,7–13,2 | Una sola isla encendida: su luz llega al borde de la mesa y ahí muere | placa 01 en gris | |
| 2b | 13,2–17,95 | La luz de las pantallas corre al centro. Se arma el núcleo, se enciende (15,5) y su onda deja la oficina en orden; detrás entra el sol | placa 01 → `nucleo` | la luz converge y corta a la pieza de la 05 |
| 2c | 17,95–20,2 | El núcleo de cerca. Texto: "Un cerebro para toda la empresa" | `cerca` | obra 05, pieza encendida |
| 3a | 20,2–23,4 | Monitor del agente: facturas, banco y correo, al paso de la voz. Texto: "Trabaja en tus sistemas" | placa 02 + pantallas propias (`ui/`) | |
| 3b | 23,4–27,8 | La factura incompleta y el correo que se escribe solo | placa 02 + pantallas propias | |
| 3c | 27,8–30,0 | Se abre: la persona trabaja en otra cosa, corrientes en calma | placa 02 | |
| 4a | 30,0–32,6 | La voz: ámbar que llega, azul que contesta | obra 04 | |
| 4b | 32,6–35,2 | Seis llamadas a la vez y la cotización que se llena. Texto: "Ve, escucha y habla" | placa 02 + pantallas propias | |
| 4c | 35,2–37,6 | Una luz recorre las perchas y marca la caja que falta | `perchas` | estantes de la placa 01, de cerca |
| 4d | 37,6–40,4 | Alguien le habla al núcleo; contesta con aros de luz por el piso. Anochece | `cerca` | obra 04, respuesta azul |
| 5a | 40,4–46,9 | Noche, nadie. Seis enjambres se juntan y forman la pieza. Texto: "Encuentra lo que nadie había visto" | obra 05 | |
| 5b | 46,9–49,1 | Amanece detrás de la ventana; la pieza sigue ahí | obra 05, otros pesos de luz | |
| 6a | 49,1–51,7 | La oficina nueva entre niebla | `nucleo` con niebla por profundidad | placa 02 con niebla |
| 6b | 51,7–55,8 | "Seguro con robots": brazos que asientan el último prisma junto a las personas; siluetas detrás | `futuro` + capa `brazos` | sigue 6a, sin robots |
| 6c | 55,8–60,0 | La niebla cubre todo. "Hay empresas que ya empezaron. ¿Y la tuya?" y MindfulTech | niebla (composición) | |

Uniones: hoja que tapa la lente (5,5 y 10,7); destello del núcleo que es la onda que ordena (15,5); luz azul que crece y adentro ya está el plano siguiente (20,2 y 32,6); línea de luz que barre hasta las perchas (35,2); la oficina anochece dentro del mismo plano (40); la luz del amanecer se vuelve niebla (49,1); niebla en primer plano (51,7 y 56).

---

# Encargos

Tal como se pidieron. Lo que se entregó cambió en algunos puntos: `cerca` quedó a 29 mm y 4,2 m, y `perchas` trae su propio barrido en siete tramos.

**Para todas.** `placa.sacar(...)` a 2000×1125, menos de 8 GB, en `pesado`, siempre detrás del museo. En `cinematics/renders/promo/`: `NOMBRE.exr` y `NOMBRE_camara.json`; las pruebas a escala .2 llevan el sufijo `_p`, y con ellas monto hasta que llegue la final. Con profundidad, albedo y normal (ya los da `sacar`). **Sin niebla en Cycles**: la pongo por profundidad. Sin texto ni logos. La acción, en la franja central de alto 873. El contenido de los monitores lo dibujo yo: van con luz pareja y con sus esquinas (`placa.esquinas_pantallas(objs, 'NOMBRE_pantallas.npy')`).

**Orden de importancia, y de la cola:** CENTRO, FUTURO, CERCA, PERCHAS. Lo que no haya empezado a las 19:50 se queda fuera y uso la alternativa.

## Agente 3 · CENTRO (planos 2b y 6a): tu placa `nucleo`

Tu propuesta sirve tal como está: `nucleo.exr`, 13 grupos, rutas en `nucleo.json`, tramos `flujo_0` a `flujo_5` comunes a las seis islas. No hace falta separar por isla: lo hago con mapas de peso por posición. Lo que no puede cambiar:

- **Cámara idéntica a la 01 al pixel:** `camara((6, -15.8, 11.2), (.1, .7, .3), 40)`, sin desenfoque. Se funde con la placa 01 por posición en el mundo.
- El núcleo en el claro del centro, cerca de (0, -.35), sin tapar a nadie.
- Con `sol`, `cielo` y `artificial` en cero tiene que quedar una noche creíble, solo con pantallas y núcleo.
- Si 48 muestras no caben, 32 están bien.

## Agente 3 · CERCA (planos 2c y 4d): `cerca.exr`, 32 muestras

- La misma escena, desde abajo y cerca. **Cámara** a 1,35 m de alto y unos 3,6 m del núcleo, 45 a 50 mm, f/2, foco en el núcleo. Núcleo en el tercio derecho, completo, con aire arriba. Detrás, desenfocados, una isla ocupada y el ventanal.
- **Una persona de pie** a la izquierda, a unos 2 m del núcleo, de espaldas o tres cuartos hacia él, en postura natural de conversación. Desenfoque leve. Sin caras hacia la cámara.
- **Onda de luz:** cuatro aros emisores finos en el piso, alrededor del pedestal, con radios de .95, 1,45, 2,1 y 2,9 m, cada uno en su grupo.
- **Grupos (12):** `sol`, `cielo`, `artificial`, `pantallas`, `nucleo_int`, `nucleo_halo`, `flujo_a`, `flujo_b`, `onda_0` a `onda_3`.
- **Máscaras:** `nucleo`, `personas`.

## Agente 2 · FUTURO (plano 6b): `futuro.exr`, 32 muestras

- **Lugar:** la oficina nueva, clara, con techo alto y ventanal grande al fondo, a contraluz: las siluetas tienen que recortarse. Una mesa de trabajo de porcelana al centro con la pieza de la 05 (`scene-05/forma.py`) a escala 1,6 (55 cm).
- **Personas:** dos junto a la mesa, de perfil o de espaldas, manos hacia la pieza, tranquilas. Trabajan con los brazos, no los miran con susto.
- **Al fondo:** cuatro a seis siluetas de otros brazos y uno o dos carros autónomos, entre 8 y 18 m, repartidas en profundidad. Se verán casi solo como sombras en la niebla: geometría simple.
- **Cámara:** a 1,45 m de alto, 35 mm, mesa a 4,2 m, f/4, foco en la mesa. La pieza un poco a la derecha del centro.
- **Brazos del primer plano:** dos, industriales de seis ejes, blancos con articulaciones de grafito, de 1,8 m extendidos. **Nada humanoide.** No van en la placa sino en una **capa animada**: `brazos/0000.exr` a `0035.exr`, RGBA con fondo transparente y la escena como máscara (holdout), a 1000×562 y 16 a 24 muestras. Son 36 cuadros, uno cada dos de película (3 s). Salen desde abajo y los lados, suben con aceleración suave y llegan juntos a la pieza en el cuadro 27; uno sostiene y el otro asienta el último prisma, y terminan quietos.
- **Grupos (6):** `contraluz` (ventanal), `cielo`, `artificial`, `pieza` (luz azul de la pieza sobre mesa y manos), `pantallas` si hay, `resto`.
- **Máscaras:** `personas`, `pieza`.

## Agente 2 · PERCHAS (plano 4c): `perchas.exr`, 32 muestras

- **Escena:** perchas de bodega o tienda, metal claro, cuatro niveles, llenas y ordenadas: cajas de cartón, frascos y paquetes sin marca, en porcelana, kraft y dos o tres tonos apagados. **Un hueco evidente** del ancho de una caja, a la altura de los ojos.
- **Cámara:** 1,5 m de alto, 35 mm, f/2,8, a unos 2,2 m, en diagonal: la percha entra grande por la izquierda y se aleja hacia la derecha. El hueco, en el tercio derecho y en foco.
- **Grupos (4):** `clave` (luz lateral suave), `ambiente`, `falta` (luz azul tenue dentro del hueco, que lo dibuja por dentro), `resto`. El barrido lo dibujo yo con la profundidad.
- **Máscara:** `falta` (el fondo y las paredes del hueco).

## Costo estimado

Sacado de la placa 01 (581 s de render a 64 muestras y unos 110 s de limpieza y guardado, con la cola llena): a 48 muestras, 9 a 10 minutos de reloj; a 32, entre 6 y 7. Las dos del agente 2 deberían costar menos por ser escenas chicas. Capa de brazos: 36 cuadros a unos 3 o 4 s, unos 2 minutos. **Total: de 28 a 32 minutos de `pesado`.** Es un cálculo, no una medida.
