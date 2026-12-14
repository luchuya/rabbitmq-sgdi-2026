# Validación del trabajo: RabbitMQ (SGDI 2026/27)

Fecha: 14/12/2026. Entorno: Docker con `rabbitmq:4-management` (RabbitMQ 4.4.1) y `mongo:7`, Python 3.12, Java 21, pika 1.3, pyspark 3.5.

Las salidas completas de cada ejecución están en `../evidencias/`.

## Resultado

| Demo | Qué se comprobó | Resultado |
|---|---|---|
| Pruebas | `python -m unittest discover -s pruebas -v` | ✅ 11/11 OK |
| 01 Exchanges | direct, fanout, topic y headers. Los mensajes sin ruta vuelven al productor | ✅ (tras la corrección 1) |
| 02 Ingesta y DLQ | 303 enviados = 254 limpios + 46 a la DLQ + 3 duplicados descartados | ✅ |
| 03 Persistencia | classic y quorum se vacían al consumir, stream se puede releer. 254 documentos en `ticketrush.pedidos` | ✅ |
| 04 Clúster y quorum | 3 nodos. Se tumba `rabbit2`: 150/150, 0 huecos. Se tumba el líder `rabbit1`: el publicador reconecta, `rabbit3` pasa a ser líder y llegan 150/150 con 0 huecos y 0 duplicados | ✅ (tras la corrección 2) |
| 05 Spark | 243 pedidos volcados a JSONL. Agregado por ciudad y concierto, con Parquet en modo `--batch` y también en modo streaming | ✅ |
| 06 Minería | Bot detectado (IP 203.0.113.77), 7 reseñas clasificadas, alertas por el exchange topic `tr.alertas`, RPC: 0,5622 con demanda alta y 0,0014 con demanda baja | ✅ (tras la corrección 1) |

## Errores encontrados y corregidos

1. **RabbitMQ 4.x rechaza colas transitorias que no son exclusivas.** La demo 01 fallaba al arrancar con `INTERNAL_ERROR - Feature transient_nonexcl_queues is deprecated`. Al servidor RPC de la demo 06 le pasaba lo mismo. Ahora las dos colas se declaran con `durable=True`:
   - `demostraciones/01_intercambios/demo_intercambios.py`
   - `demostraciones/06_mineria/servidor_rpc.py`
2. **La demo 04 no llegaba a ejecutarse.** Los scripts definen una función `conectar()` que tapa la `conectar` importada de `comun.py`. Por eso fallaban con `TypeError: conectar() takes 0 positional arguments but 2 were given`. La importación se renombra a `conectar_nodo`:
   - `demostraciones/04_cluster_quorum/publicador_cluster.py`
   - `demostraciones/04_cluster_quorum/consumidor_cluster.py`

   Es la demo de la diapositiva 13 («tumbamos un nodo»). Sin esta corrección habría fallado en la presentación.

## Avisos

- **Cookie de Erlang en el clúster:** en un arranque, `rabbit1` se cayó con `Error when reading /var/lib/rabbitmq/.erlang.cookie: eacces`. Con `docker start rabbit1` volvió a funcionar. El script `ejecutar_demos.ps1` lo detecta y lo relanza solo.
- La demo 03 (`consumidor_mongo.py`) y la demo 05 (`vaciar_a_jsonl.py`) leen de la misma cola, `pedidos.clean`. Antes de la demo 05 hay que volver a lanzar la demo 02 para tener datos.
- La validación se hizo contra lo que prometen el README y las diapositivas. **No tuve acceso al enunciado oficial del trabajo**, así que hay que cotejarlo con él (formato de entrega, duración, etc.).
