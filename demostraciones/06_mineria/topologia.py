"""Topología de la demo 06.

    productor_eventos --(tr.eventos / compra.<ciudad>)--> q.fraude   --> detector_fraude
                     --(tr.eventos / resena.<concierto>)--> q.resenas --> analizador_resenas
    los analizadores publican en tr.alertas con claves:
        alerta.fraude | resena.negativa | resena.positiva
    ver_alertas escucha tr.alertas con el patrón '#'
"""


def declarar(ch):
    ch.exchange_declare("tr.eventos", "topic", durable=True)
    ch.exchange_declare("tr.alertas", "topic", durable=True)
    ch.queue_declare("q.fraude", durable=True)
    ch.queue_bind("q.fraude", "tr.eventos", "compra.*")
    ch.queue_declare("q.resenas", durable=True)
    ch.queue_bind("q.resenas", "tr.eventos", "resena.*")
