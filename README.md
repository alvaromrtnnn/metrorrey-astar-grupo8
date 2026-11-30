# Metrorrey · planificador de rutas con A*

Práctica de Inteligencia Artificial (GCDIA, UPM) 2026-27, grupo 8. App web (Flask + Leaflet) que calcula la ruta óptima entre estaciones de las líneas 1, 2 y 3 del Metro de Monterrey.

## Ejecutar
```
git clone https://github.com/alvaromrtnnn/metrorrey-astar-grupo8.git
cd metrorrey-astar-grupo8
python -m venv .venv          # En Windows, si python no se reconoce, usa py
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app.py                 # http://127.0.0.1:5000 # En Windows, si python no se reconoce, usa py
```

## Idea del modelo
Cada nodo es un estado `(estación, línea, modo)`: esperando en el andén, subiendo o bajando en un tren. Desde el andén se coge el siguiente tren; en el tren se avanza una estación o se baja solo para transbordar. El coste `g` es el tiempo acumulado (espera + trayecto + transbordo) más las penalizaciones elegidas, y la heurística `h` es la distancia en línea recta al destino dividida entre la velocidad máxima de la red, calculada con los propios datos.

## Qué tiene en cuenta
- **Hora y día de salida**: el tiempo de espera depende del primer tren, de la frecuencia y del último tren, y la frecuencia cambia entre laborable, sábado y domingo. Si no queda ningún tren, no hay ruta.
- **Espera en el andén**: se calcula con la hora real a la que pasa el siguiente tren por cada estación, según el sentido de la marcha.
- **Tiempo de trayecto**: minutos entre estaciones consecutivas, repartidos según la distancia sobre la duración total de cada línea.
- **Transbordos**: tiempo fijo por estación, y solo se baja del tren para transbordar.
- **Evitar transbordos**: penalización opcional por cada transbordo.
- **Ruta accesible**: opcional; no permite transbordar en estaciones sin ascensor.
- **Lluvia**: opcional; penaliza esperar y transbordar en estaciones al aire libre (las subterráneas no se ven afectadas). El panel muestra además el tiempo actual de Monterrey.
- **Hora de llegada y duración**: se muestran con la hora del reloj, sin las penalizaciones.

## Archivos
- `motor.py` – datos, grafo, g, h y A* (se lee de arriba abajo)
- `app.py` – servidor Flask
- `clima.py` – tiempo actual de Monterrey (Open-Meteo); si falla la red, la app sigue funcionando
- `templates/index.html`, `static/estilo.css`, `static/mapa.js` – interfaz: mapa a pantalla completa y panel a la izquierda
- `datos/` – CSV de estaciones, líneas y transbordos

## De dónde salen los datos
- Coordenadas y orden de estaciones: Wikipedia y OpenStreetMap.
- Duración de cada línea (30, 23 y 14 min) y primer tren (5:00): México Desconocido.
- Ascensores: informe de la CEDHNL (febrero 2025).
