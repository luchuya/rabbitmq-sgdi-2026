"""Topología de la demo 02: ingesta con Dead Letter Queue.

    productor --(tr.ingesta / pedido.nuevo)--> pedidos.raw --> validador
                                                    |  (nack sin requeue)
                                                    v
                                         tr.dlx / pedido.rechazado --> pedidos.dlq
    validador --(tr.ingesta / pedido.limpio)--> pedidos.clean
"""


def declarar(ch):
    ch.exchange_declare("tr.ingesta", "direct", durable=True)
    ch.exchange_declare("tr.dlx", "direct", durable=True)

    ch.queue_declare("pedidos.dlq", durable=True)
    ch.queue_bind("pedidos.dlq", "tr.dlx", "pedido.rechazado")

    ch.queue_declare(
        "pedidos.raw",
        durable=True,
        arguments={
            "x-dead-letter-exchange": "tr.dlx",
            "x-dead-letter-routing-key": "pedido.rechazado",
        },
    )
    ch.queue_bind("pedidos.raw", "tr.ingesta", "pedido.nuevo")

    ch.queue_declare("pedidos.clean", durable=True)
    ch.queue_bind("pedidos.clean", "tr.ingesta", "pedido.limpio")
