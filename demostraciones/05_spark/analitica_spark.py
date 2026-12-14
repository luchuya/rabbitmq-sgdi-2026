"""Demo 05 (paso 2) - Spark analiza lo que dejó el consumidor.

Dos modos:
  streaming (por defecto): Structured Streaming sobre datos/aterrizaje/ ; con --continuo se queda
                           escuchando y procesa los ficheros nuevos según van llegando.
  --batch                : lectura por lotes y escritura en Parquet (formato columnar típico de Hadoop).

Requiere Java 17+ y 'pip install pyspark'.
En un clúster real basta cambiar la ruta por hdfs://namenode:9000/ticketrush/aterrizaje

Uso:  python demostraciones/05_spark/analitica_spark.py [--batch] [--continuo]
"""
import argparse
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType, StringType, StructField, StructType

RAIZ = Path(__file__).resolve().parents[2]
ATERRIZAJE = str(RAIZ / "datos" / "aterrizaje")
PARQUET = str(RAIZ / "datos" / "parquet" / "ventas_por_ciudad")

ESQUEMA = StructType([
    StructField("order_id", StringType()),
    StructField("cliente", StringType()),
    StructField("concierto", StringType()),
    StructField("ciudad", StringType()),
    StructField("entradas", IntegerType()),
    StructField("precio_unit", DoubleType()),
    StructField("total", DoubleType()),
    StructField("fecha", StringType()),
])


def agregar(df):
    return (df.groupBy("ciudad", "concierto")
              .agg(F.sum("entradas").alias("entradas_vendidas"),
                   F.round(F.sum("total"), 2).alias("ingresos"),
                   F.count("*").alias("pedidos"))
              .orderBy(F.desc("ingresos")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", action="store_true")
    ap.add_argument("--continuo", action="store_true", help="no terminar: seguir escuchando")
    args = ap.parse_args()

    spark = (SparkSession.builder.appName("ticketrush-analitica")
             .master("local[*]")
             .config("spark.sql.shuffle.partitions", "4")
             .getOrCreate())
    spark.sparkContext.setLogLevel("WARN")

    if args.batch:
        df = spark.read.schema(ESQUEMA).json(ATERRIZAJE)
        ventas = agregar(df)
        ventas.show(20, truncate=False)
        ventas.write.mode("overwrite").parquet(PARQUET)
        print(f"Parquet escrito en {PARQUET}")
    else:
        df = spark.readStream.schema(ESQUEMA).json(ATERRIZAJE)
        escritor = (agregar(df).writeStream.outputMode("complete").format("console")
                    .option("truncate", False))
        if not args.continuo:
            escritor = escritor.trigger(availableNow=True)  # procesa lo existente y termina
        escritor.start().awaitTermination()
    spark.stop()


if __name__ == "__main__":
    main()
