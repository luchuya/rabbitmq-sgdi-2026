# Fuentes

Las URLs de RabbitMQ, Spark y Kafka se comprobaron durante la preparación del trabajo (diciembre de 2026).
Antes de entregar, abrid cada enlace y revisad que sigue vigente.

## Documentación oficial de RabbitMQ
- Quorum queues: https://www.rabbitmq.com/docs/quorum-queues
- Streams y superstreams: https://www.rabbitmq.com/docs/streams
- Consumer acknowledgements y publisher confirms (incluye prefetch): https://www.rabbitmq.com/docs/confirms
- Reliability guide: https://www.rabbitmq.com/docs/reliability
- Dead letter exchanges: https://www.rabbitmq.com/docs/dlx
- Clustering guide: https://www.rabbitmq.com/docs/clustering
- Clustering y particiones (Raft en 4.3): https://www.rabbitmq.com/docs/partitions
- Persistence configuration: https://www.rabbitmq.com/docs/persistence-conf
- Shovel: https://www.rabbitmq.com/docs/shovel
- Distributed RabbitMQ (clustering, federation, shovel): https://www.rabbitmq.com/docs/next/distributed
- RabbitMQ vs. Apache Kafka (fuente del propio fabricante, contrastar): https://www.rabbitmq.com/docs/compare/kafka
- Modelo AMQP 0-9-1 explicado: https://www.rabbitmq.com/tutorials/amqp-concepts
- Tutorial 6, RPC con Python: https://www.rabbitmq.com/tutorials/tutorial-six-python
- Especificación AMQP 0-9-1: https://www.rabbitmq.com/resources/specs/amqp0-9-1.pdf
- Notas de versión: https://github.com/rabbitmq/rabbitmq-server/releases

## Otras documentaciones
- Apache Spark, Structured Streaming Programming Guide: https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html
- Apache Kafka, Introduction y Design: https://kafka.apache.org/documentation/

- Blog de RabbitMQ, Native AMQP 1.0 (origen de AMQP): https://www.rabbitmq.com/blog/2024/08/05/native-amqp

## Libros y artículos
- Videla, A. y Williams, J. (2012). *RabbitMQ in Action*. Manning.
- Roy, G. M. (2017). *RabbitMQ in Depth*. Manning.
- Kleppmann, M. (2017). *Designing Data-Intensive Applications*. O'Reilly. Capítulo 11, «Stream Processing».
- Ongaro, D. y Ousterhout, J. (2014). *In Search of an Understandable Consensus Algorithm (Raft)*. USENIX Annual Technical Conference.

## Qué dato sale de qué fuente
| Dato de las slides | Fuente |
|---|---|
| Classic queues no replicadas en 4.x; mirroring clásico eliminado en 4.0; AMQP 1.0 nativo | Notas de versión 4.0 (GitHub) |
| Quorum queues = Raft; confirm tras replicar en mayoría; mayoría = ⌊N/2⌋+1; sin quórum no se opera | docs/quorum-queues, docs/clustering |
| En 4.3 metadatos (Khepri), quorum queues y coordinadores de streams son Raft | docs/partitions |
| Streams = log de solo añadir, lectura no destructiva, desde 3.9; consumo exige prefetch y ack | docs/streams, docs/compare/kafka |
| Dead-lettering por nack sin requeue, TTL, límite de longitud o delivery-limit; en clúster no es seguro por defecto | docs/dlx, docs/quorum-queues |
| Entrega «al menos una vez» con acks y confirms | docs/reliability |
| Cuatro tipos de exchange | docs/amqp-concepts |
| Spark: fuente de ficheros (JSON, Parquet…) y `availableNow` | Structured Streaming Programming Guide |
| AMQP nace en JPMorgan en 2003 (John O'Hara) | https://www.rabbitmq.com/blog/2024/08/05/native-amqp |
| Primera versión de RabbitMQ en 2007 (Rabbit Technologies, Erlang) | Fuentes secundarias; **confirmadlo en Videla y Williams (2012)** |
| Quorum queues desde 3.8 (2019); streams desde 3.9 (2021) | docs/quorum-queues y docs/compare/kafka |
