# Cómo presentar las pruebas

## Opción A: usar el video ya generado

`video_instructivo.mp4` dura 2:36, no tiene audio y usa las salidas reales de las pruebas. Puedes ponerle voz con **Clipchamp** (viene con Windows): importa el video, pulsa *Grabar → Audio* y lee el guion de abajo mientras se reproduce.

## Opción B: grabar la demo en vivo (recomendado para la defensa)

1. Abre Docker Desktop. En PowerShell, desde la carpeta del repositorio:
   ```powershell
   docker compose up -d
   python -m venv .venv ; .\.venv\Scripts\Activate.ps1 ; pip install -r requirements.txt
   ```
2. Abre en el navegador http://localhost:15672 (usuario `sgdi`, contraseña `sgdi123`).
3. Empieza a grabar: **Win+Alt+R** (Xbox Game Bar) u **OBS Studio** si quieres grabar varias ventanas.
4. Lanza el guion por pasos. Se para entre demo y demo para que puedas explicar cada una:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\presentacion_demo\ejecutar_demos.ps1
   ```

Consejo: pon la terminal con letra grande (Ctrl + rueda del ratón) y el fondo oscuro.

## Guion de narración (unos 5 minutos)

| Tiempo | Pantalla | Qué decir |
|---|---|---|
| 0:00 | Portada y diapositiva 2 | «Somos …. Presentamos RabbitMQ con un caso inventado: TicketRush, una web de entradas que recibe un pico de tráfico cuando salen a la venta.» |
| 0:20 | Pruebas unitarias | «Primero, las 11 pruebas unitarias de la lógica: validación, deduplicación, detección de fraude, sentimiento y el modelo RPC. Todas pasan.» |
| 0:40 | Demo 01 | «Los cuatro exchanges. Direct exige la clave exacta; fanout copia a todas las colas; topic admite patrones con asterisco y almohadilla; headers enruta por atributos. Los mensajes que no encuentran cola vuelven al productor gracias a `mandatory`.» |
| 1:20 | Demo 02 y panel web | «Simulamos 300 pedidos, el 15 % corruptos. El validador limpia, normaliza y descarta duplicados. Los inválidos van a la Dead Letter Queue con el motivo: las cuentas cuadran, 254 + 46 + 3 = 303.» |
| 2:00 | Demo 03 | «Tres tipos de cola. Classic y quorum borran el mensaje al consumirlo; stream es un log que se puede releer. Después volcamos los pedidos limpios a MongoDB con upsert: 254 mensajes, 254 documentos.» |
| 2:40 | Demo 05 | «RabbitMQ mueve los datos y Spark los calcula. Vaciamos la cola a ficheros JSONL, Spark agrega ventas por ciudad y concierto y guarda el resultado en Parquet.» |
| 3:10 | Demo 06 | «Minería en tiempo real. El detector encuentra el bot que hace 20 compras en un minuto desde la misma IP; el analizador clasifica las reseñas, y las alertas llegan por un exchange topic. Con el patrón RPC pedimos una predicción: 56 % de que se agote con demanda alta.» |
| 3:50 | Demo 04 | «La prueba de fuego: un clúster de 3 nodos con una quorum queue replicada con Raft. Mientras publicamos, apagamos el nodo líder. El publicador reconecta a otro nodo, rabbit3 pasa a ser el líder y el consumidor confirma 150 de 150 mensajes, sin huecos: no se pierde nada.» |
| 4:40 | Conclusiones | «RabbitMQ mueve datos, no los guarda. Con confirms, colas quorum y DLQ, la entrega es fiable. Todo el código está en GitHub.» |

## Archivos de esta carpeta

- `VALIDACION.md`: qué se comprobó, qué fallaba y qué se corrigió.
- `ejecutar_demos.ps1`: ejecuta las demos paso a paso para grabarlas.
- `video_instructivo.mp4`: video generado con las salidas reales.
- `generar_video.py`: regenera el video a partir de `../evidencias/` (necesita `pip install imageio imageio-ffmpeg pillow numpy` y las fuentes DejaVu).
