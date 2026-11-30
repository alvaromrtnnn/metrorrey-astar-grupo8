import csv
import heapq
import math
import os
from collections import namedtuple
from dataclasses import dataclass
from datetime import date

CARPETA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
INFINITO = float("inf")

# modos de un estado
ANDEN, ASC, DESC = "anden", "asc", "desc"

# Un estado del grafo.
Estado = namedtuple("Estado", "estacion linea modo")

# 1. Utilidades pequenas
def a_minutos(hhmm):
    """'08:30' -> 510 (minutos desde medianoche)."""
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def hhmm(minutos):
    """510 -> '08:30'."""
    minutos = int(round(minutos))
    return f"{(minutos // 60) % 24:02d}:{minutos % 60:02d}"


def tipo_dia(fecha: date):
    """Los horarios dependen del dia: 'lab' (lun-vie), 'sab' o 'dom'."""
    if fecha.weekday() < 5:
        return "lab"
    return "sab" if fecha.weekday() == 5 else "dom"


def haversine(a, b):
    """Distancia en km entre dos puntos (lat, lng) sobre la esfera terrestre."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    x = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * math.atan2(math.sqrt(x), math.sqrt(1 - x))


# 2. Datos: leer los CSV y dejarlos en estructuras faciles de usar
@dataclass
class Estacion:
    nombre: str
    linea: int
    orden: int          # posicion dentro de su linea (1, 2, 3...)
    pos: tuple          # (lat, lng)
    t_sig: float        # minutos hasta la estacion con orden+1
    t_ant: float        # minutos hasta la estacion con orden-1
    ascensor: bool
    subterranea: bool   # False = al aire libre (elevada o a nivel): le afecta la lluvia


def _leer_csv(nombre_fichero):
    with open(os.path.join(CARPETA_DATOS, nombre_fichero), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _cargar_estaciones():
    """Devuelve (EST, POR_LINEA): EST[(nombre, linea)] y POR_LINEA[linea] = lista ordenada."""
    est, por_linea = {}, {}
    for r in _leer_csv("estaciones.csv"):
        e = Estacion(nombre=r["nombre"], linea=int(r["linea"]), orden=int(r["orden"]),
                     pos=(float(r["lat"]), float(r["lng"])),
                     t_sig=float(r["t_sig"] or 0), t_ant=float(r["t_ant"] or 0),
                     ascensor=r["ascensor"] == "1", subterranea=r["subterranea"] == "1")
        est[(e.nombre, e.linea)] = e
        por_linea.setdefault(e.linea, []).append(e)
    for lista in por_linea.values():
        lista.sort(key=lambda e: e.orden)
    return est, por_linea


def _cargar_lineas():
    """Horarios de cada linea: primer/ultimo tren (min) y frecuencia segun el tipo de dia."""
    return {int(r["linea"]): dict(color=r["color"],
                                  primer=a_minutos(r["primer_tren"]),
                                  ultimo=a_minutos(r["ultimo_tren"]),
                                  frec={"lab": float(r["frec_lab"]), "sab": float(r["frec_sab"]),
                                        "dom": float(r["frec_dom"])})
            for r in _leer_csv("lineas.csv")}


EST, POR_LINEA = _cargar_estaciones()
LINEAS = _cargar_lineas()
TRANSBORDO = {r["estacion"]: float(r["minutos"]) for r in _leer_csv("transbordos.csv")}
NOMBRES = sorted({nombre for nombre, _ in EST})

# En que lineas esta cada estacion (las de transbordo tienen 2)
LINEAS_DE = {}
for (nombre, linea) in EST:
    LINEAS_DE.setdefault(nombre, []).append(linea)

# Penalizaciones por LLUVIA:
#  - esperar el tren en un anden al aire libre cuenta el doble (1 min extra por cada minuto de espera)
#  - hacer transbordo en una estacion al aire libre molesta 3 min extra
PENAL_LLUVIA_ESPERA = 1.0
PENAL_LLUVIA_TRANSBORDO = 3.0

# Estaciones con ascensor.
TIENE_ASCENSOR = {nombre: any(EST[(nombre, l)].ascensor for l in lineas)
                  for nombre, lineas in LINEAS_DE.items()}

# Hacia donde va un tren segun su modo: nombre de la terminal (para mostrarlo en pantalla)
DESTINO_TREN = {}
for linea, lista in POR_LINEA.items():
    DESTINO_TREN[(linea, ASC)] = lista[-1].nombre
    DESTINO_TREN[(linea, DESC)] = lista[0].nombre


# 3. Horarios: cuando pasa el siguiente tren
def _minutos_desde_cabecera():
    """
    Un tren sale de una terminal y tarda X minutos en llegar a cada estacion.
    Guardamos esos X para saber a que hora pasa por cada una:
    """
    offset = {ASC: {}, DESC: {}}
    for linea, lista in POR_LINEA.items():
        acumulado = 0.0
        for e in lista:
            offset[ASC][(e.nombre, linea)] = acumulado
            acumulado += e.t_sig
        acumulado = 0.0
        for e in reversed(lista):
            offset[DESC][(e.nombre, linea)] = acumulado
            acumulado += e.t_ant
    return offset


OFFSET = _minutos_desde_cabecera()


def proximo_tren(est, sentido, t, dia):
    """
    Hora (minutos desde medianoche) a la que pasa el siguiente tren por 'est'
    si llego al anden en el minuto 't'. Devuelve None si ya no hay mas trenes.
    """
    linea = LINEAS[est.linea]
    frec = linea["frec"][dia]
    retraso = OFFSET[sentido][(est.nombre, est.linea)]   # lo que tarda en llegar aqui
    primero = linea["primer"] + retraso                  # primer tren que pasa por esta estacion

    # cuantos trenes han pasado ya (0 si llegue antes del primero)
    k = max(0, math.ceil((t - primero) / frec))

    if linea["primer"] + k * frec > linea["ultimo"]:     # ese tren saldria despues del ultimo
        return None
    return primero + k * frec


def vecino(est, sentido):
    """Estacion contigua en ese sentido (o None si 'est' es la terminal)."""
    lista = POR_LINEA[est.linea]
    i = est.orden - 1 + (1 if sentido == ASC else -1)
    return lista[i] if 0 <= i < len(lista) else None


# 4. g(n) y h(n)
# Velocidad maxima de la red en km/min, sacada de los propios datos: el tramo mas rapido.
# Como ningun tramo se recorre mas rapido, h nunca sobreestima -> h es admisible.
V_MAX = max(haversine(a.pos, b.pos) / a.t_sig
            for lista in POR_LINEA.values() for a, b in zip(lista, lista[1:]))


def heuristica(est, destino_pos):
    """h(n): minutos que tardaria como minimo en llegar al destino (en linea recta a V_MAX)."""
    return haversine(est.pos, destino_pos) / V_MAX


def hijos(estado, t, dia, penal_transbordo, accesible, lluvia):
    """
    En modo 'accesible' no se permite hacer transbordo en estaciones sin ascensor.
    Con 'lluvia' penaliza esperar y transbordar en estaciones que no son subterraneas.
    """
    nombre, linea, modo = estado
    est = EST[(nombre, linea)]
    resultado = []

    if modo == ANDEN:
        # a) subir a un tren en cada sentido (hay que esperar al proximo).
        #    El ANDEN solo existe al salir del origen o justo despues de un transbordo.
        for sentido in (ASC, DESC):
            if vecino(est, sentido) is None:
                continue                                  # terminal: no hay tren por ese lado
            hora_tren = proximo_tren(est, sentido, t, dia)
            if hora_tren is not None:
                espera = hora_tren - t
                mojado = lluvia and not est.subterranea
                molestia = espera * PENAL_LLUVIA_ESPERA if mojado else 0.0
                resultado.append((Estado(nombre, linea, sentido), hora_tren, espera + molestia))
    else:
        # c) seguir en el tren hasta la siguiente estacion
        siguiente = vecino(est, modo)
        if siguiente is not None:
            viaje = est.t_sig if modo == ASC else est.t_ant
            resultado.append((Estado(siguiente.nombre, linea, modo), t + viaje, viaje))
        # b) bajarse SOLO para hacer transbordo (en las 3 estaciones de transbordo).
        #    Asi no se puede "bajar y esperar en otra estacion" para esquivar penalizaciones.
        for otra in LINEAS_DE[nombre]:
            if otra == linea:
                continue
            if accesible and not TIENE_ASCENSOR[nombre]:
                continue                                  # modo accesible: transbordo prohibido aqui
            minutos = TRANSBORDO[nombre]
            mojado = lluvia and not est.subterranea
            molestia = penal_transbordo + (PENAL_LLUVIA_TRANSBORDO if mojado else 0.0)
            resultado.append((Estado(nombre, otra, ANDEN), t + minutos, minutos + molestia))
    return resultado


# 5. A*
def buscar(origen, destino, t0, dia, penal_transbordo=0.0, accesible=False, lluvia=False):
    destino_pos = EST[(destino, LINEAS_DE[destino][0])].pos

    # cola con (f, g, hora, estado, camino); f = g + h
    abiertos = []
    for linea in LINEAS_DE[origen]:
        inicio = Estado(origen, linea, ANDEN)
        h = heuristica(EST[(origen, linea)], destino_pos)
        heapq.heappush(abiertos, (h, 0.0, t0, inicio, [(inicio, t0)]))

    visitados = set()   # estados ya expandidos
    while abiertos:
        _, g, t, estado, camino = heapq.heappop(abiertos)

        if estado.estacion == destino:
            resultado = _construir_resultado(camino, t0, len(visitados))
            resultado["extremos_sin_ascensor"] = [n for n in (origen, destino) if not TIENE_ASCENSOR[n]]
            return resultado

        if estado in visitados:
            continue
        visitados.add(estado)

        for hijo, t_hijo, coste in hijos(estado, t, dia, penal_transbordo, accesible, lluvia):
            g_hijo = g + coste
            h = heuristica(EST[(hijo.estacion, hijo.linea)], destino_pos)
            heapq.heappush(abiertos, (g_hijo + h, g_hijo, t_hijo, hijo, camino + [(hijo, t_hijo)]))
    return None


# 6. Convertir el camino de estados en algo legible para la interfaz
def _camino(final, padre):
    """Sigue los 'padre' hacia atras y devuelve [(estado, hora), ...] desde la salida."""
    camino, estado = [], final
    while estado is not None:
        anterior, hora = padre[estado]
        camino.append((estado, hora))
        estado = anterior
    camino.reverse()
    return camino


def _agrupar_pasos(camino):
    """Junta estados seguidos en pasos: 'tren' (varias paradas seguidas) y 'transbordo'."""
    pasos, i = [], 0
    while i < len(camino):
        (nombre, linea, modo), hora = camino[i]

        if modo in (ASC, DESC):   # tramo en tren: coger todas las paradas seguidas
            j = i
            while j + 1 < len(camino) and camino[j + 1][0].linea == linea and camino[j + 1][0].modo == modo:
                j += 1
            paradas = [camino[k][0].estacion for k in range(i, j + 1)]
            pasos.append(dict(tipo="tren", linea=linea, sentido=DESTINO_TREN[(linea, modo)],
                              paradas=paradas, ascensor=[TIENE_ASCENSOR[p] for p in paradas],
                              subterranea=[EST[(p, linea)].subterranea for p in paradas], sale=camino[i][1], llega=camino[j][1],
                              coords=[EST[(p, linea)].pos for p in paradas]))
            i = j + 1
            continue

        # modo ANDEN: es transbordo si el estado anterior era la misma estacion en otra linea
        if i > 0:
            previo, hora_previa = camino[i - 1]
            if previo.estacion == nombre and previo.linea != linea:
                pasos.append(dict(tipo="transbordo", estacion=nombre, de=previo.linea, a=linea,
                                  minutos=hora - hora_previa))
        i += 1
    return pasos


def _construir_resultado(camino, t0, expandidos):
    pasos = _agrupar_pasos(camino)
    primer_tren = next((p for p in pasos if p["tipo"] == "tren"), None)
    llegada = camino[-1][1]
    return dict(pasos=pasos, llegada=llegada, duracion=llegada - t0,
                espera_inicial=(primer_tren["sale"] - t0) if primer_tren else 0,
                transbordos=sum(1 for p in pasos if p["tipo"] == "transbordo"),
                expandidos=expandidos)
