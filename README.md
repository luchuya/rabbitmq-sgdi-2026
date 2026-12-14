# RabbitMQ: trabajo final de Sistemas de Gestión de Datos y de la Información

Máster en Ingeniería Informática, UCM, curso 2026/27.

Autores: Luis Fernando Uchuya Contreras, Maryam Delfani Hidalgo y Gustavo Patricio Pérez Chávez.

Este repositorio reúne el material complementario de la presentación sobre RabbitMQ: las demostraciones y las fuentes consultadas. Todas las demos usan el mismo caso inventado, **TicketRush**, una web de venta de entradas que recibe un pico de tráfico.

## Contenido

- `presentacion/`: diapositivas en PDF y PPTX.
- `demostraciones/`: seis demos en Python, una por cada bloque de la presentación.
- `documentos/fuentes.md`: documentación y bibliografía consultadas.
- `docker-compose.yml`: RabbitMQ de un nodo y MongoDB.
- `docker-compose.cluster.yml`: clúster de tres nodos para la demo 04.
- `pruebas/`: pruebas unitarias de la lógica que no necesita RabbitMQ.
- `presentacion_demo/`: video instructivo, guion de narración y script para grabar las demos.

## Preparación

Hace falta Docker con Compose, Python 3.10 o superior y, para la demo 05, Java 17 o superior.

```powershell
docker compose up -d
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

El panel de gestión queda en http://localhost:15672 (usuario `sgdi`, contraseña `sgdi123`).

## Demostraciones

| Demo | Qué muestra | Cómo se lanza |
|---|---|---|
| 01 | Los cuatro tipos de exchange | `python demostraciones/01_intercambios/demo_intercambios.py` |
| 02 | Ingesta, validación y Dead Letter Queue | `productor_web.py`, luego `validador.py` y `estado_colas.py --dlq 5`, en `demostraciones/02_ingesta_validacion/` |
| 03 | Tipos de cola y volcado a MongoDB | `tipos_de_cola.py` y `consumidor_mongo.py`, en `demostraciones/03_persistencia/` |
| 04 | Clúster y quorum queues | Ver más abajo |
| 05 | RabbitMQ con Spark | `vaciar_a_jsonl.py` y después `analitica_spark.py` (o con `--batch`), en `demostraciones/05_spark/` |
| 06 | Fraude, sentimiento y RPC | En `demostraciones/06_mineria/`: `ver_alertas.py` en una terminal y `productor_eventos.py`, `detector_fraude.py` y `analizador_resenas.py` en otras. RPC con `servidor_rpc.py` y `cliente_rpc.py` |

### Demo 04: clúster de tres nodos

```powershell
docker compose down
docker compose -f docker-compose.cluster.yml up -d
docker exec rabbit1 rabbitmq-diagnostics cluster_status

python demostraciones/04_cluster_quorum/publicador_cluster.py
python demostraciones/04_cluster_quorum/consumidor_cluster.py

docker exec rabbit1 rabbitmq-queues quorum_status pedidos.quorum
docker stop rabbit2
```

El publicador y el consumidor se ejecutan en dos terminales distintas. El último comando se lanza mientras el publicador sigue enviando mensajes.

## Pruebas

```powershell
python -m unittest discover -s pruebas -v
```
