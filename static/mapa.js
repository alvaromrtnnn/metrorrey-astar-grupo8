// Dibuja el mapa con Leaflet.

// Mapa centrado en Monterrey, con dos fondos para elegir (gratis y sin clave)
const mapa = L.map("mapa", { zoomControl: false }).setView([25.68, -100.31], 12);
L.control.zoom({ position: "bottomright" }).addTo(mapa);   // el panel tapa los botones de arriba a la izquierda
const claro = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
  { maxZoom: 16, attribution: "Tiles © Esri" }).addTo(mapa);
const calles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  { maxZoom: 19, attribution: "© Colaboradores de OpenStreetMap" });
L.control.layers({ "Claro": claro, "Calles": calles }, null, { position: "bottomright" }).addTo(mapa);

// Dibuja un tramo: una linea de color y un circulo por estacion
function dibujarLinea(tramo) {
  L.polyline(tramo.coords, { color: tramo.color, weight: 8 }).bindTooltip("Línea " + tramo.linea).addTo(mapa);
  tramo.coords.forEach((punto, i) => {
    L.circleMarker(punto, { radius: 6, color: "#222", fillColor: "white", fillOpacity: 1 })
      .bindTooltip(tramo.nombres[i]).addTo(mapa);
  });
}

// Con busqueda se dibuja solo la ruta; sin ella, toda la red
const hayRuta = RUTA.length > 0;
const tramos = hayRuta ? RUTA : RED;
tramos.forEach(dibujarLinea);

// Zoom para encuadrar lo dibujado (dejamos hueco a la izquierda para el panel)
mapa.fitBounds(tramos.flatMap(t => t.coords), { paddingTopLeft: [400, 40], paddingBottomRight: [40, 40] });

// Si hay ruta, marcar origen y destino
if (hayRuta) {
  const primero = RUTA[0];
  const ultimo = RUTA[RUTA.length - 1];
  const fin = ultimo.coords.length - 1;
  L.circleMarker(primero.coords[0], { radius: 10, color: "green", fillColor: "white", fillOpacity: 1 })
    .bindTooltip("Origen: " + primero.nombres[0], { permanent: true }).addTo(mapa);
  L.circleMarker(ultimo.coords[fin], { radius: 10, color: "red", fillColor: "white", fillOpacity: 1 })
    .bindTooltip("Destino: " + ultimo.nombres[fin], { permanent: true }).addTo(mapa);
}
