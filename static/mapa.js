// Dibuja el mapa con Leaflet.

// 1. Crear el mapa centrado en Monterrey
const mapa = L.map("mapa", { zoomControl: false }).setView([25.68, -100.31], 12);
L.control.zoom({ position: "bottomright" }).addTo(mapa);   // botones +/- abajo a la derecha

// Dos mapas de fondo (gratis y sin clave). El usuario elige con el selector de arriba a la izquierda del mapa:
//  - "Claro": gris muy suave, para que las lineas de metro destaquen (Esri, con nombres de calles)
//  - "Calles": OpenStreetMap normal, mas detallado
const mapaClaro = L.layerGroup([
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", {
    maxZoom: 16, attribution: "Tiles © Esri",
  }),
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}", {
    maxZoom: 16,
  }),
]);
const mapaCalles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19, attribution: "© Colaboradores de OpenStreetMap",
});

mapaClaro.addTo(mapa);   // el que se ve al abrir
L.control.layers({ "Claro": mapaClaro, "Calles": mapaCalles }, null, { position: "bottomleft" }).addTo(mapa);


// 2. Funcion que dibuja una linea (o un tramo): la raya de color y un circulo por estacion
function dibujarLinea(tramo) {
  // Primero una raya blanca mas ancha (hace de "borde") y encima la de color: asi destaca sobre el mapa
  L.polyline(tramo.coords, { color: "white", weight: 13, opacity: 0.95 }).addTo(mapa);
  L.polyline(tramo.coords, { color: tramo.color, weight: 8 })
    .bindTooltip("Línea " + tramo.linea, { sticky: true })
    .addTo(mapa);

  for (let i = 0; i < tramo.coords.length; i++) {
    L.circleMarker(tramo.coords[i], {
      radius: 7, color: "#222", weight: 3, fillColor: "white", fillOpacity: 1,
    })
      .bindTooltip(tramo.nombres[i])
      .addTo(mapa);
  }
}


// 3. Dibujar segun haya busqueda o no
const hayRuta = RUTA.length > 0;
const quePintar = hayRuta ? RUTA : RED;     // con ruta, las demas lineas desaparecen

let todosLosPuntos = [];
for (const tramo of quePintar) {
  dibujarLinea(tramo);
  todosLosPuntos = todosLosPuntos.concat(tramo.coords);
}

// 4. Zoom: encuadrar todo lo que hemos dibujado (el panel izquierdo tapa ~380px, dejamos hueco)
mapa.fitBounds(todosLosPuntos, { paddingTopLeft: [400, 40], paddingBottomRight: [40, 40] });


// 5. Si hay ruta, marcar origen y destino con un circulo grande y su nombre
if (hayRuta) {
  const primero = RUTA[0];
  const ultimo = RUTA[RUTA.length - 1];

  L.circleMarker(primero.coords[0], { radius: 11, color: "#1b8a3a", weight: 4, fillColor: "white", fillOpacity: 1 })
    .bindTooltip("Origen: " + primero.nombres[0], { permanent: true, direction: "top" })
    .addTo(mapa);

  const fin = ultimo.coords.length - 1;
  L.circleMarker(ultimo.coords[fin], { radius: 11, color: "#c0182b", weight: 4, fillColor: "white", fillOpacity: 1 })
    .bindTooltip("Destino: " + ultimo.nombres[fin], { permanent: true, direction: "top" })
    .addTo(mapa);
}
