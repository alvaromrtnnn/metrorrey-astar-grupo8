from datetime import date

from flask import Flask, render_template, request

import clima
import motor as m

app = Flask(__name__)
app.jinja_env.filters["hhmm"] = m.hhmm


def red_para_el_mapa():
    """Las 3 lineas completas, para dibujarlas en el mapa al abrir la web."""
    red = []
    for numero, estaciones in m.POR_LINEA.items():
        red.append(dict(linea=numero, color=m.LINEAS[numero]["color"],
                        coords=[e.pos for e in estaciones],
                        nombres=[e.nombre for e in estaciones]))
    return red


def usar_lluvia(opcion, tiempo):
    """'si' / 'no' lo decide el usuario; 'auto' mira el tiempo real (si no se pudo consultar, sin lluvia)."""
    if opcion == "auto":
        return bool(tiempo.get("ok") and tiempo["llueve"])
    return opcion == "si"


@app.route("/")
def index():
    p, r, error, trazos = request.args, None, None, []
    tiempo = clima.obtener_clima()
    if p.get("origen") and p.get("destino"):
        if p["origen"] == p["destino"]:
            error = "Origen y destino son la misma estación."
        else:
            try:
                dia = m.tipo_dia(date.fromisoformat(p.get("fecha") or date.today().isoformat()))
                hh, mm = (p.get("hora") or "08:00").split(":")
                t0 = int(hh) * 60 + int(mm)
                kw = dict(penal_transbordo=8.0 if p.get("pocos") else 0.0,
                          accesible=bool(p.get("accesible")),
                          lluvia=usar_lluvia(p.get("lluvia", "auto"), tiempo))
                r = m.buscar(p["origen"], p["destino"], t0, dia, **kw) # El **kw reparte el dicc como argumentos con nombres
                if r is None and kw["accesible"] and m.buscar(p["origen"], p["destino"], t0, dia,
                                                              penal_transbordo=kw["penal_transbordo"]):
                    error = ("No hay ruta accesible con los datos actuales: todas necesitan un transbordo "
                             "en una estación sin ascensor registrado.")
                elif r is None:
                    error = "No hay servicio para ese trayecto a esa hora."
                else:
                    r["t0"] = t0
                    r["lluvia"] = kw["lluvia"]
                    # tramos de tren de la ruta, para dibujarlos en el mapa
                    trazos = [dict(linea=x["linea"], color=m.LINEAS[x["linea"]]["color"],
                                   coords=x["coords"], nombres=x["paradas"])
                              for x in r["pasos"] if x["tipo"] == "tren"]
            except ValueError:
                error = "Fecha u hora no válidas."
    return render_template("index.html", estaciones=m.NOMBRES, r=r, error=error, p=p,
                           hoy=date.today().isoformat(), lineas=m.LINEAS, trazos=trazos,
                           tiempo=tiempo, red=red_para_el_mapa())


if __name__ == "__main__":
    app.run(debug=True)
