# Guion y escaleta (20 min)

> Generado por `herramientas/generar_presentacion.py`. Tiempos orientativos; ensayad con cronómetro.

| Diap. | Minuto | Duración | Quién | Título |
|---|---|---|---|---|
| 1 | 0:00 | 15 s | A | Portada |
| 2 | 0:15 | 45 s | A | Viernes, 10:00: salen las entradas del concierto |
| 3 | 1:00 | 20 s | A | Hoja de ruta: RabbitMQ y el temario del curso |
| 4 | 1:20 | 75 s | A | De guardar datos a moverlos |
| 5 | 2:35 | 45 s | A | ¿Para qué sirve un broker de mensajes? |
| 6 | 3:20 | 75 s | A | Anatomía de RabbitMQ en 5 piezas |
| 7 | 4:35 | 60 s | A | Los 4 tipos de exchange |
| 8 | 5:35 | 45 s | A | Entrega fiable: cuatro seguros |
| 9 | 6:20 | 120 s | B | Capturar datos de la web y limpiarlos en el camino |
| 10 | 8:20 | 75 s | B | Dónde viven los mensajes: classic, quorum y stream |
| 11 | 9:35 | 75 s | B | RabbitMQ + NoSQL: forman equipo |
| 12 | 10:50 | 120 s | C | Clúster y quorum queues: la mayoría decide |
| 13 | 12:50 | 90 s | C | Demo en directo: tumbamos un nodo |
| 14 | 14:20 | 75 s | C | RabbitMQ + Spark + Hadoop: quién hace qué |
| 15 | 15:35 | 90 s | B | Minería de datos en tiempo real |
| 16 | 17:05 | 60 s | C | RabbitMQ vs. Kafka: ¿cuál elijo? |
| 17 | 18:05 | 45 s | C | Errores típicos y cómo evitarlos |
| 18 | 18:50 | 30 s | C | ¿Cuándo sí y cuándo no? |
| 19 | 19:20 | 30 s | A | Conclusiones |

**Total: 19:50** (el máximo permitido es 20:00 + turno de preguntas).

Personas A, B y C = reparto sugerido entre los tres miembros del grupo.

---

## 1. Portada  ·  A  ·  15 s

Buenas. Somos [nombres] y hoy os hablamos de RabbitMQ. En 20 minutos veréis qué es, cómo encaja en los cinco temas del curso y, sobre todo, lo veremos funcionando con un caso real inventado: una web de venta de entradas.

## 2. Viernes, 10:00: salen las entradas del concierto  ·  A  ·  45 s

Imaginad TicketRush, una web de entradas. A las diez salen a la venta y entran diez mil personas a la vez. A la izquierda, el servidor recibe todo directamente: se satura, devuelve errores y se pierden pedidos. A la derecha ponemos RabbitMQ delante: los pedidos esperan en una cola y los procesadores los van cogiendo a su ritmo. Ese es el hilo de toda la charla.

## 3. Hoja de ruta: RabbitMQ y el temario del curso  ·  A  ·  20 s

Esto es el mapa. Primero fundamentos, para que todos sepamos qué es una cola o un exchange, y luego recorremos los cinco temas del curso con una demo por tema. Todo el código está en el repositorio.

## 4. De guardar datos a moverlos  ·  A  ·  75 s

Resumen de la evolución: del modelo relacional, a NoSQL y Big Data. En paralelo nace la mensajería: AMQP surge en 2003 en JPMorgan y RabbitMQ aparece en 2007. En 2019 llegan las quorum queues y en 2021 los streams. En 2024, la versión 4.0 elimina el mirroring clásico y hace AMQP 1.0 protocolo nativo. Lo importante: una BD guarda datos en reposo, un broker mueve datos en movimiento. No compiten, se complementan.

## 5. ¿Para qué sirve un broker de mensajes?  ·  A  ·  45 s

Tres ventajas. Desacopla: quien envía no necesita que quien recibe esté vivo en ese momento. Absorbe picos: la cola amortigua. Y reparte y enruta: varios consumidores en paralelo y reglas para decidir adónde va cada mensaje. Una advertencia: una cola no es una base de datos, los mensajes están de paso.

## 6. Anatomía de RabbitMQ en 5 piezas  ·  A  ·  75 s

La cadena completa: el productor nunca escribe directamente en una cola, publica en un exchange. El exchange mira la clave de enrutado y las reglas, llamadas bindings, y copia el mensaje a cero, una o varias colas. De la cola lo recoge el consumidor y, cuando termina, envía el ack. Detalle práctico: una conexión TCP por proceso y varios canales dentro.

## 7. Los 4 tipos de exchange  ·  A  ·  60 s

Cuatro formas de enrutar. Direct: la clave tiene que coincidir exacta. Fanout: copia a todas las colas, como un grupo de WhatsApp. Topic: patrones; el asterisco es una palabra y la almohadilla, varias. Headers: mira atributos en lugar de la clave. En la demo 01 publicamos pedidos de Madrid y Sevilla y vemos en qué cola cae cada uno.

## 8. Entrega fiable: cuatro seguros  ·  A  ·  45 s

Cuatro seguros para no perder mensajes. Publisher confirms: el broker avisa al productor de que ya se hizo cargo. Persistencia: cola durable y mensaje persistente. Ack del consumidor: no se borra hasta confirmar. Y límite de reentregas con Dead Letter para mensajes venenosos. La garantía resultante es al menos una vez: puede haber duplicados, así que los consumidores deben ser idempotentes.

## 9. Capturar datos de la web y limpiarlos en el camino  ·  B  ·  120 s

Tema 2: captura y preprocesamiento. La web de TicketRush publica pedidos en RabbitMQ y el validador, que es el preprocesamiento, parsea el JSON, comprueba campos, normaliza fechas y ciudades y descarta duplicados. Lo bueno va a la cola limpia. Lo malo no ensucia la base de datos: se rechaza sin reencolar y RabbitMQ lo manda a la Dead Letter Queue para revisarlo. [Lanzar demo 02 o poner el vídeo de respaldo y enseñar estado_colas.py --dlq 5.]

## 10. Dónde viven los mensajes: classic, quorum y stream  ·  B  ·  75 s

Tema 3: almacenamiento. Tres tipos de estructura. Classic: la original, en un solo nodo desde la 4.0. Quorum: cola replicada con Raft; el confirm solo se envía cuando la mayoría la ha guardado. Stream: un log de solo añadir; leer no borra, así que se puede releer desde el principio, como en los sistemas NoSQL orientados a log. En la demo 03 lo vemos: la segunda lectura de una cola sale vacía, la de un stream no.

## 11. RabbitMQ + NoSQL: forman equipo  ·  B  ·  75 s

El patrón típico: un consumidor lee de la cola y guarda en una base NoSQL, en nuestro caso MongoDB. Dos detalles importantes. Primero, el ack se envía después de escribir; si el proceso cae a mitad, el mensaje se reentrega. Segundo, usamos upsert con índice único por order_id, así que una reentrega no crea un documento duplicado: el consumidor es idempotente. Dependiendo del caso, el destino podría ser Cassandra para mucha escritura o Neo4j para relaciones entre clientes.

## 12. Clúster y quorum queues: la mayoría decide  ·  C  ·  120 s

Tema 4: sistemas distribuidos. Una quorum queue tiene un líder y seguidores. El productor habla con el líder, que replica el mensaje con Raft, y solo confirma cuando la mayoría, aquí dos de tres, lo tiene guardado. Si cae el líder, los seguidores eligen uno nuevo. Si se pierde la mayoría, la cola deja de aceptar operaciones: en términos de CAP, prioriza consistencia sobre disponibilidad. Para conectar sedes distintas existen Federation y Shovel. Y un dato de actualidad: desde la 4.3 todo lo replicado en RabbitMQ usa Raft.

## 13. Demo en directo: tumbamos un nodo  ·  C  ·  90 s

Momento de la demo. Levantamos el clúster de tres nodos, lanzamos el publicador que manda trescientos mensajes numerados y, mientras corre, paramos un contenedor con docker stop. Veréis que el publicador detecta el fallo, reconecta a otro nodo y sigue. Al final el consumidor audita la secuencia: lo esperado es cero huecos y quizá algún duplicado, que es lo normal con entrega al menos una vez. Para más efecto, parad el nodo que es líder: se ve con rabbitmq-queues quorum_status. [Tener grabado el vídeo de respaldo.]

## 14. RabbitMQ + Spark + Hadoop: quién hace qué  ·  C  ·  75 s

Cómo encaja RabbitMQ con Spark y Hadoop. RabbitMQ mueve y enruta; Spark y Hadoop calculan sobre volumen. Spark no trae una fuente nativa de RabbitMQ, así que usamos un patrón muy común: un consumidor vacía la cola en lotes y deja ficheros JSON en una zona de aterrizaje; en un clúster sería HDFS. Spark Structured Streaming vigila esa carpeta, agrega ventas por ciudad y concierto y escribe Parquet. El ack se hace tras cerrar el fichero y los ficheros se renombran al terminar, así Spark nunca lee a medias.

## 15. Minería de datos en tiempo real  ·  B  ·  90 s

Tema 5: extracción de información y minería. Un topic exchange recibe compras y reseñas. Un consumidor detecta ráfagas con una ventana deslizante por IP: veinte compras en un minuto dispara una alerta de fraude. Otro hace análisis de sentimiento con un léxico sencillo y publica reseñas negativas o positivas. Y el patrón RPC permite pedir una predicción a un modelo por RabbitMQ. Honestidad: son técnicas sencillas para ilustrar el patrón; en producción usaríamos modelos entrenados, por ejemplo de HuggingFace.

## 16. RabbitMQ vs. Kafka: ¿cuál elijo?  ·  C  ·  60 s

La pregunta del millón. RabbitMQ es un broker de colas con enrutado flexible; Kafka es un log distribuido y particionado. En RabbitMQ una cola borra tras el ack; en Kafka se retiene según política. Pero ojo: desde la 3.9 RabbitMQ también tiene streams, que son un log, así que la frontera se difumina. Regla práctica: tareas, RPC y enrutado complejo, RabbitMQ; analítica masiva y reproducción de eventos, Kafka. Y una cautela: parte de esta comparativa viene de la documentación del propio RabbitMQ, así que conviene contrastarla.

## 17. Errores típicos y cómo evitarlos  ·  C  ·  45 s

Seis errores que todo el mundo comete. Colas que crecen sin límite: poned límites y TTL y vigilad la profundidad. Olvidar el ack. Abrir una conexión por mensaje. No usar prefetch. Mensajes venenosos que se reintentan siempre: delivery-limit y dead letter. Y tratar la cola como una base de datos. Con el panel de gestión se ve casi todo esto.

## 18. ¿Cuándo sí y cuándo no?  ·  C  ·  30 s

Para cerrar el bloque técnico: RabbitMQ brilla en tareas en segundo plano, desacoplar microservicios, enrutado por reglas y picos de tráfico. No es lo mejor para un histórico reproducible a gran escala, ni como almacén de datos, ni para colas efímeras de latencia mínima con quorum.

## 19. Conclusiones  ·  A  ·  30 s

Tres ideas para llevaros. Uno: RabbitMQ mueve datos, no los guarda. Dos: es fiable si lo configuras bien: confirms, ack, quorum y consumidores idempotentes. Tres: encaja en todo el curso, de la ingesta a la minería. Todo está en el repositorio: clonad, docker compose up y en dos minutos funciona. ¿Preguntas?

---

## Preguntas probables y respuesta corta

- **¿Por qué no Kafka?** Depende del caso: para tareas, RPC y enrutado flexible encaja mejor RabbitMQ; para streaming masivo con reproducción, Kafka. Además RabbitMQ tiene streams desde la 3.9.
- **¿Qué pasa si se cae el consumidor?** El mensaje no se ha confirmado (ack), así que RabbitMQ lo reentrega a otro consumidor.
- **¿Garantiza *exactly-once*?** No: garantiza *al menos una vez*. Por eso los consumidores deben ser idempotentes (upsert por order_id en la demo 03).
- **¿Y si se pierde la mayoría de nodos?** Las quorum queues dejan de aceptar operaciones: priorizan consistencia sobre disponibilidad.
- **¿RabbitMQ sustituye a una base de datos?** No: transporta datos; el almacenamiento duradero es de la BD.
- **¿Por qué el sentimiento es tan simple?** Es una ilustración del patrón; en producción se usarían modelos entrenados (HuggingFace).
