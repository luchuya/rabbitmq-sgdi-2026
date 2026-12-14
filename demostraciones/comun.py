"""Utilidades comunes a todas las demos: parámetros de conexión a RabbitMQ.

Se configuran por variables de entorno (valores por defecto = docker-compose.yml):
    RABBIT_HOST (localhost), RABBIT_PORT (5672), RABBIT_USER (sgdi), RABBIT_PASS (sgdi123)
"""
import os

import pika

# Los tres nodos del clúster (docker-compose.cluster.yml), por puertos del host.
NODOS_CLUSTER = [("localhost", 5672), ("localhost", 5673), ("localhost", 5674)]


def parametros(host=None, port=None):
    credenciales = pika.PlainCredentials(
        os.getenv("RABBIT_USER", "sgdi"), os.getenv("RABBIT_PASS", "sgdi123")
    )
    return pika.ConnectionParameters(
        host=host or os.getenv("RABBIT_HOST", "localhost"),
        port=int(port or os.getenv("RABBIT_PORT", "5672")),
        credentials=credenciales,
        heartbeat=30,
        blocked_connection_timeout=30,
    )


def conectar(host=None, port=None):
    """Abre una conexión bloqueante (una por proceso, no una por mensaje)."""
    return pika.BlockingConnection(parametros(host, port))
