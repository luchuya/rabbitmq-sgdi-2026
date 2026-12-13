# RabbitMQ · Trabajo final de Sistemas de Gestión de Datos y de la Información

Máster en Ingeniería Informática 2026–2027. Material del trabajo sobre **RabbitMQ** (tema de Big Data).
Todo gira alrededor de un caso inventado, **TicketRush**: una web de venta de entradas que sufre un pico de tráfico.

- **Slides:** `presentacion/RabbitMQ_SGDI.pdf` (y `.pptx` editable). Las notas del orador están dentro del PPTX.
- **Guion y escaleta de 20 min:** `documentos/guion.md`
- **Ideas para reels y carruseles:** `documentos/ideas.md`
- **Fuentes:** `documentos/fuentes.md`

## Requisitos del enunciado y dónde se cubren

| Requisito | Dónde |
|---|---|
| 1. Fuentes de calidad indicadas en las transparencias | Pie de cada slide + slide 20 + `documentos/fuentes.md` |
| 2. Puntos más importantes y resumen | Slides 4 a 18, una o dos por tema del curso |
| 3. Ejemplos o casos de estudio | Caso TicketRush y 6 demos en `demostraciones/` |
| 4. Un único PDF con enlace a repositorio público | `presentacion/RabbitMQ_SGDI.pdf`; el enlace está en las slides 1 y 19 |
| 5. Presentación de 20 min máximo + preguntas | `documentos/guion.md` (19:50 cronometrados) |

## Demos

Requisitos: Docker (con Compose), Python 3.10+ y `pip install -r requirements.txt` (la demo 05 también necesita Java 17+).

```powershell
docker compose up -d                      # RabbitMQ + MongoDB   ->  http://localhost:15672  (sgdi / sgdi123)
python -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

| Demo | Tema del curso | Comandos |
|---|---|---|
| 01 · Los 4 exchanges | Fundamentos | `python demostraciones/01_intercambios/demo_intercambios.py` |
| 02 · Ingesta y Dead Letter Queue | 2 | `python demostraciones/02_ingesta_validacion/productor_web.py` → `validador.py` → `estado_colas.py --dlq 5` |
| 03 · Tipos de cola y NoSQL | 3 | `python demostraciones/03_persistencia/tipos_de_cola.py` · `consumidor_mongo.py` (tras la demo 02) |
| 04 · Clúster y quorum queues | 4 | Ver más abajo (usa su propio `docker-compose.cluster.yml`) |
| 05 · Spark | 4 | `python demostraciones/05_spark/vaciar_a_jsonl.py` → `analitica_spark.py` (o `--batch`) |
| 06 · Minería en tiempo real | 5 | `ver_alertas.py` en una terminal; en otra `productor_eventos.py` → `detector_fraude.py` → `analizador_resenas.py`; RPC: `servidor_rpc.py` + `cliente_rpc.py` |

### Demo 04 (clúster de 3 nodos)

```powershell
docker compose down                       # libera el puerto 5672
docker compose -f docker-compose.cluster.yml up -d
docker exec rabbit1 rabbitmq-diagnostics cluster_status     # deben verse los 3 nodos

python demostraciones/04_cluster_quorum/publicador_cluster.py        # terminal 1
python demostraciones/04_cluster_quorum/consumidor_cluster.py        # terminal 2 (al final informa de huecos y duplicados)

docker exec rabbit1 rabbitmq-queues quorum_status pedidos.quorum   # ver el líder
docker stop rabbit2                                          # tumbar un nodo mientras corre el publicador
```

### Tests de la lógica pura (no necesitan RabbitMQ)

```powershell
python -m unittest discover -s pruebas -v
```

## Estado de verificación

- **Ejecutados y pasando:** los 11 tests unitarios (validación de pedidos, deduplicación, detector de ráfagas, sentimiento, modelo de juguete).
- **Revisados solo con comprobación de sintaxis:** los scripts que hablan con RabbitMQ, MongoDB y Spark. No se han podido ejecutar contra un broker real al preparar el material. **Probad cada demo una vez y grabad un vídeo de respaldo en `videos/`.**
- Los cuadros que muestran resultados esperados (por ejemplo «0 huecos» en la demo 04) son lo que *debería* verse. Sustituidlos por vuestras capturas reales si queréis.

## Regenerar la presentación

```powershell
python herramientas/generar_presentacion.py --repo-url https://github.com/luchuya/rabbitmq-sgdi-2026 --autores "Nombre 1, Nombre 2, Nombre 3"
```

Después exportad a PDF (PowerPoint: *Archivo → Exportar*). Si instaláis `segno` (`pip install segno`) las slides 1 y 19 incluyen un QR del repositorio.

## Estructura

```
├── docker-compose.yml            # 1 nodo RabbitMQ + MongoDB
├── docker-compose.cluster.yml    # 3 nodos para la demo 04
├── requirements.txt
├── demostraciones/            # 01_intercambios ... 06_mineria (+ common.py)
├── pruebas/           # tests unitarios de la lógica pura
├── presentacion/          # PDF y PPTX
├── herramientas/generar_presentacion.py
├── documentos/            # guion.md, ideas.md, fuentes.md
├── datos/aterrizaje/     # zona de aterrizaje de la demo 05
└── videos/           # vuestras grabaciones de respaldo
```
