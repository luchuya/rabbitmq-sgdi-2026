# Guion ejecutable para grabar la demo en Windows (PowerShell).
# Lanza cada demo y se detiene entre una y otra para que puedas explicarla.
#
# Uso, desde la raíz del repositorio:
#   docker compose up -d
#   python -m venv .venv ; .\.venv\Scripts\Activate.ps1 ; pip install -r requirements.txt
#   powershell -ExecutionPolicy Bypass -File .\presentacion_demo\ejecutar_demos.ps1
#
# Grabar la pantalla: Win+Alt+R (Xbox Game Bar), OBS Studio o Clipchamp.

$ErrorActionPreference = "Continue"
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
$env:PYTHONUNBUFFERED = "1"

function Paso($titulo) {
    Write-Host ""
    Write-Host ("=" * 70) -ForegroundColor DarkYellow
    Write-Host "  $titulo" -ForegroundColor Yellow
    Write-Host ("=" * 70) -ForegroundColor DarkYellow
}
function Pausa { Read-Host "`n[Enter] para continuar" | Out-Null }
function EsperarClusterListo {
    for ($i = 0; $i -lt 40; $i++) {
        # rabbit1 a veces cae al arrancar (permiso de .erlang.cookie): se relanza solo.
        if ((docker inspect -f "{{.State.Running}}" rabbit1) -ne "true") { docker start rabbit1 | Out-Null }
        $estado = docker exec rabbit1 rabbitmq-diagnostics -q cluster_status 2>$null | Out-String
        if (([regex]::Matches($estado, "rabbit@rabbit\d")).Count -ge 6) { return }
        Start-Sleep 3
    }
    Write-Host "El clúster no terminó de formarse; revisa 'docker ps -a'." -ForegroundColor Red
}

Paso "0. Pruebas unitarias"
python -m unittest discover -s pruebas -v
Pausa

Paso "1. Los 4 tipos de exchange"
python demostraciones/01_intercambios/demo_intercambios.py
Pausa

Paso "2. Ingesta, validación y Dead Letter Queue"
python demostraciones/02_ingesta_validacion/productor_web.py
python demostraciones/02_ingesta_validacion/estado_colas.py
Pausa
python demostraciones/02_ingesta_validacion/validador.py
python demostraciones/02_ingesta_validacion/estado_colas.py --dlq 5
Write-Host "Abre http://localhost:15672 (sgdi / sgdi123) para enseñar las colas." -ForegroundColor Cyan
Pausa

Paso "3. Tipos de cola (classic, quorum, stream) y volcado a MongoDB"
python demostraciones/03_persistencia/tipos_de_cola.py
python demostraciones/03_persistencia/consumidor_mongo.py
docker exec mongo mongosh --quiet ticketrush --eval "db.pedidos.countDocuments()"
Pausa

Paso "5. RabbitMQ + Spark (se recargan pedidos limpios primero)"
python demostraciones/02_ingesta_validacion/productor_web.py --seed 7 | Out-Null
python demostraciones/02_ingesta_validacion/validador.py | Out-Null
python demostraciones/05_spark/vaciar_a_jsonl.py
python demostraciones/05_spark/analitica_spark.py --batch
Pausa

Paso "6. Minería en tiempo real: fraude, sentimiento y RPC"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "python demostraciones/06_mineria/ver_alertas.py"
Start-Sleep 3
python demostraciones/06_mineria/productor_eventos.py
python demostraciones/06_mineria/detector_fraude.py
python demostraciones/06_mineria/analizador_resenas.py
Pausa
Start-Process powershell -ArgumentList "-NoExit", "-Command", "python demostraciones/06_mineria/servidor_rpc.py"
Start-Sleep 3
python demostraciones/06_mineria/cliente_rpc.py
python demostraciones/06_mineria/cliente_rpc.py --demanda 100 --restantes 500 --precio 40
Write-Host "Cierra las dos ventanas abiertas (Ctrl+C)." -ForegroundColor Cyan
Pausa

Paso "4. Clúster de 3 nodos: tumbamos el líder"
docker compose down
docker compose -f docker-compose.cluster.yml up -d
EsperarClusterListo
docker exec rabbit1 rabbitmq-diagnostics cluster_status
Pausa
Start-Process powershell -ArgumentList "-NoExit", "-Command", "python demostraciones/04_cluster_quorum/publicador_cluster.py --n 150 --ritmo 0.1"
Start-Sleep 5
docker exec rabbit1 rabbitmq-queues quorum_status pedidos.quorum
Write-Host ">>> docker stop rabbit1 (nodo líder)" -ForegroundColor Red
docker stop rabbit1
Start-Sleep 3
docker exec rabbit3 rabbitmq-queues quorum_status pedidos.quorum
Write-Host "Espera a que el publicador diga 'Terminado' en la otra ventana." -ForegroundColor Cyan
Pausa
python demostraciones/04_cluster_quorum/consumidor_cluster.py --esperados 150 --idle 8
Pausa

Paso "Fin: vuelvo al entorno de un nodo"
docker compose -f docker-compose.cluster.yml down
docker compose up -d
