import json
import time
import urllib.request

URL = ("https://api.open-meteo.com/v1/forecast?latitude=25.6866&longitude=-100.3161"
       "&current=temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m"
       "&timezone=America%2FMonterrey")

# codigo WMO -> (descripcion, icono)
CODIGOS = {0: ("Despejado", "☀️"), 1: ("Casi despejado", "🌤️"), 2: ("Parcialmente nublado", "⛅"),
           3: ("Nublado", "☁️"), 45: ("Niebla", "🌫️"), 48: ("Niebla", "🌫️"),
           51: ("Llovizna", "🌦️"), 53: ("Llovizna", "🌦️"), 55: ("Llovizna", "🌦️"),
           61: ("Lluvia ligera", "🌧️"), 63: ("Lluvia", "🌧️"), 65: ("Lluvia fuerte", "🌧️"),
           80: ("Chubascos", "🌦️"), 81: ("Chubascos", "🌧️"), 82: ("Chubascos fuertes", "⛈️"),
           95: ("Tormenta", "⛈️"), 96: ("Tormenta con granizo", "⛈️"), 99: ("Tormenta con granizo", "⛈️")}
CODIGOS_LLUVIA = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}

_cache = {"t": 0, "datos": None}   # para no llamar a la API en cada busqueda (10 min)


def _interpretar(js):
    """Convierte la respuesta JSON de Open-Meteo en un dict."""
    c = js["current"]
    codigo = int(c["weather_code"])
    desc, icono = CODIGOS.get(codigo, ("Tiempo variable", "🌡️"))
    return dict(ok=True, temperatura=round(c["temperature_2m"]), humedad=round(c["relative_humidity_2m"]),
                viento=round(c["wind_speed_10m"]), precipitacion=c["precipitation"],
                descripcion=desc, icono=icono,
                llueve=codigo in CODIGOS_LLUVIA or c["precipitation"] > 0)


def obtener_clima():
    """Tiempo actual (dict con ok=True) o {'ok': False} si no se puede consultar."""
    if _cache["datos"] and time.time() - _cache["t"] < 600:
        return _cache["datos"]
    try:
        with urllib.request.urlopen(URL, timeout=4) as r:
            datos = _interpretar(json.load(r))
    except Exception:
        datos = {"ok": False}
    _cache.update(t=time.time(), datos=datos)
    return datos
