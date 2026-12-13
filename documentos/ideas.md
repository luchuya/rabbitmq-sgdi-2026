# Ideas de contenido: RabbitMQ en versión cercana

Cada idea sirve para difundir el trabajo (reel o carrusel) y está ligada a una diapositiva y a un tema del curso.
Tono juvenil, máximo 150 palabras por idea.

---

## 1. ¿Por qué tu entrada no se perdió?
**Tipo:** Reel (30 s) · **Diapositiva 2**

Viernes, 10:00. Salen las entradas del concierto y 10.000 personas pulsan «Comprar» a la vez. Primero te enseñamos qué pasa sin cola: el servidor revienta y salen errores por todas partes. Luego lo repetimos con RabbitMQ delante: los pedidos hacen fila tranquilos y nadie se queda sin entrada. Cierra con la pregunta *«¿qué ha pasado aquí?»* y un *«te lo contamos en el próximo»*. Es el gancho de todo el proyecto.

---

## 2. De guardar datos a moverlos
**Tipo:** Carrusel (4 láminas) · **Tema 1 · Diapositiva 4**

¿Sabías que los datos tienen dos vidas? En reposo, dormidos en una base de datos. En movimiento, viajando de un sistema a otro. Recorremos la historia en una línea del tiempo: tablas relacionales, el boom de NoSQL y, en paralelo, los brokers de mensajes (AMQP en 2003, RabbitMQ en 2007). Mensaje final: RabbitMQ no es una base de datos, es el repartidor que lleva los datos hasta ella.

---

## 3. RabbitMQ en 5 piezas (con analogía de Correos)
**Tipo:** Carrusel (6 láminas) · **Fundamentos · Diapositiva 6**

Tú echas una carta al buzón (productor), la oficina de clasificación decide a dónde va (exchange), se guarda en un buzón de destino (cola) y el cartero la reparte (consumidor), que firma la entrega (ack). Una lámina por pieza y un esquema final con todo junto. Bonus: una conexión por proceso y varios canales dentro, nunca una conexión por mensaje.

---

## 4. Los 4 exchanges en 60 segundos
**Tipo:** Reel (60 s) · **Fundamentos · Diapositiva 7**

Flechas de colores y ritmo rápido. **Direct**: cada mensaje va a una cola concreta. **Fanout**: se copia a todas, como un grupo de WhatsApp. **Topic**: se enruta por patrones, tipo `pedido.*.madrid`. **Headers**: se enruta por atributos. En cada uno, el mismo ejemplo: ¿adónde va un pedido de Madrid y uno de Sevilla? Corto, visual y fácil de recordar.

---

## 5. Cómo captar datos de la web sin morir en el intento
**Tipo:** Carrusel (5 láminas) + clip de la demo · **Tema 2 · Diapositiva 9**

Tu web recibe clics, formularios y pagos sin parar. RabbitMQ hace de colchón: absorbe los picos y deja que los consumidores procesen a su ritmo. Ahí limpiamos: validamos, normalizamos fechas, quitamos duplicados. ¿Datos rotos? A la Dead Letter Queue, que es como el cajón de «ya lo miraremos» y evita ensuciar la base de datos. El clip enseña un JSON roto aterrizando en la DLQ.

---

## 6. ¿Dónde viven tus mensajes?
**Tipo:** Carrusel (5 láminas) · **Tema 3 · Diapositivas 10 y 11**

Tres tipos de cola, tres personalidades. **Classic**: la de siempre, un solo nodo. **Quorum**: replicada, segura, la de «no pierdo nada». **Stream**: un diario de solo añadir al que puedes volver a leer cuantas veces quieras. Después, el plan completo: un consumidor guarda los pedidos en MongoDB con upsert, para que un mensaje repetido no cree dos documentos. RabbitMQ y NoSQL, buen equipo.

---

## 7. Tumbamos un nodo en directo
**Tipo:** Reel (45 s) · **Tema 4 · Diapositivas 12 y 13**

Tres servidores RabbitMQ en Docker, una cola replicada y 300 mensajes numerados en marcha. Y de pronto: `docker stop rabbit2`. ¿Se cae todo? Spoiler: no. El publicador reconecta y el auditor comprueba la secuencia. Lo aprovechamos para explicar quórum, líder, seguidores y Raft con dibujos simples.

---

## 8. RabbitMQ + Spark + Hadoop: quién hace qué
**Tipo:** Carrusel (4 láminas) · **Tema 4 · Diapositiva 14**

Big Data tiene reparto de papeles. RabbitMQ recibe y enruta, un consumidor deja los pedidos en ficheros, Spark los analiza en streaming y el resultado acaba en Parquet. Detalle que casi nadie cuenta: Spark no trae fuente nativa de RabbitMQ, así que este patrón de «zona de aterrizaje» es el truco. En un clúster, esa carpeta sería HDFS.

---

## 9. Cazando bots de reventa en tiempo real
**Tipo:** Reel (40 s) · **Tema 5 · Diapositiva 15**

Una misma IP compra 40 entradas en 12 segundos. Sospechoso, ¿no? Mostramos la pantalla con un consumidor que usa una ventana deslizante y lanza una alerta de fraude por un topic exchange. Y como regalo, un analizador de reseñas que separa las positivas de las negativas. Aviso honesto: son técnicas sencillas, en producción irían modelos entrenados.

---

## 10. RabbitMQ vs Kafka: ¿con cuál me quedo?
**Tipo:** Carrusel (5 láminas) · **Diapositiva 16**

La eterna pregunta. RabbitMQ es un cartero listo con rutas flexibles; Kafka es un diario enorme que guarda todo y se puede releer. Comparamos modelo, qué pasa tras leer, enrutado, orden y casos de uso. Giro final: desde la 3.9 RabbitMQ también tiene streams, así que la frontera ya no es tan clara. Y ojo, no hay ganador universal.

---

## 11. 6 errores que cometes con RabbitMQ (y cómo evitarlos)
**Tipo:** Carrusel (7 láminas) · **Diapositiva 17**

Cola que crece sin control, olvidar el ack, abrir una conexión por mensaje, no usar prefetch, mensajes venenosos que se reintentan eternamente y tratar la cola como una base de datos. Una lámina por error, con su solución en una línea. Cierra con el panel de gestión, donde casi todo esto se ve de un vistazo.

---

## 12. Ahora te toca a ti
**Tipo:** Reel (20 s) · **Diapositiva 19**

Tres ideas en veinte segundos: mueve datos sin guardarlos, es fiable si lo configuras bien y encaja en todo el curso. Y el remate: *«clona el repo, ejecuta `docker compose up -d` y en dos minutos tienes RabbitMQ funcionando»*, con el QR del repositorio en grande.
