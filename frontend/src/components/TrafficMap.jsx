import { useEffect, useMemo, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';

const congestionColor = {
  low: '#b6ff3a',
  medium: '#ff9f1c',
  high: '#ff4d6d'
};

export default function TrafficMap({
  intersections = [],
  emergencyRoute = [],
  emergencyActive = false,
  selectedIntersection = ''
}) {
  if (!intersections.length) {
    return (
      <div className="glass rounded-2xl p-6 text-white/70">
        Loading intersection map...
      </div>
    );
  }

  const selectedNode = intersections.find(
    (intersection) => intersection.id === selectedIntersection
  );
  const center = selectedNode ? selectedNode.position : intersections[0].position;
  const [animatedRoute, setAnimatedRoute] = useState([]);

  const routeKey = useMemo(() => emergencyRoute.join('|'), [emergencyRoute]);

  useEffect(() => {
    if (!emergencyActive || emergencyRoute.length === 0) {
      setAnimatedRoute([]);
      return undefined;
    }

    let index = 1;
    setAnimatedRoute(emergencyRoute.slice(0, 1));

    const interval = setInterval(() => {
      index += 1;
      setAnimatedRoute(emergencyRoute.slice(0, index));
      if (index >= emergencyRoute.length) {
        clearInterval(interval);
      }
    }, 600);

    return () => clearInterval(interval);
  }, [emergencyActive, routeKey, emergencyRoute]);

  const visibleRoute = emergencyActive && emergencyRoute.length ? animatedRoute : [];

  return (
    <div className="glass relative rounded-2xl p-4">
      <div className="flex items-center justify-between pb-4">
        <div>
          <p className="card-title">Live City Map</p>
          <h3 className="text-lg font-semibold text-white">Intersection Congestion</h3>
        </div>
        {emergencyActive && (
          <span className="badge badge-danger">Green Corridor Active</span>
        )}
      </div>
      <div className="map-shell">
        <MapContainer center={center} zoom={14} scrollWheelZoom={false}>
          <TileLayer
            attribution="&copy; OpenStreetMap contributors"
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {intersections.map((intersection) => {
            const congestion = intersection.congestion || 'medium';
            const isOnRoute = visibleRoute?.includes(intersection.id);
            const isSelected = intersection.id === selectedIntersection;
            const vc = intersection.vehicleCounts;
            const densityPct = intersection.densityPercent;
            return (
              <CircleMarker
                key={intersection.id}
                center={intersection.position}
                radius={isSelected ? 18 : isOnRoute ? 16 : 12}
                pathOptions={{
                  color: isSelected ? '#ff3cac' : isOnRoute ? '#2de2e6' : congestionColor[congestion],
                  weight: isSelected ? 4 : isOnRoute ? 3 : 2,
                  fillColor: isSelected ? '#ff3cac' : congestionColor[congestion],
                  fillOpacity: isSelected ? 0.95 : 0.85
                }}
              >
                <Popup>
                  <div className="text-xs text-midnight" style={{ minWidth: '120px' }}>
                    <p className="font-semibold" style={{ fontSize: '14px', marginBottom: '4px' }}>
                      Node {intersection.name}
                    </p>
                    <p>
                      Congestion:{' '}
                      <span style={{
                        fontWeight: 'bold',
                        color: congestion === 'high' ? '#ff4d6d' : congestion === 'medium' ? '#ff9f1c' : '#4ade80'
                      }}>
                        {congestion.toUpperCase()}
                      </span>
                    </p>
                    {densityPct !== undefined && (
                      <p>Density: {Math.round(densityPct)}%</p>
                    )}
                    {vc && (
                      <div style={{ marginTop: '4px', borderTop: '1px solid #ddd', paddingTop: '4px' }}>
                        <p>🚗 Cars: {vc.cars}</p>
                        <p>🚌 Buses: {vc.buses}</p>
                        <p>🚛 Trucks: {vc.trucks}</p>
                        <p>🏍️ Motorcycles: {vc.motorcycles}</p>
                        <p style={{ fontWeight: 'bold', marginTop: '2px' }}>
                          Total: {vc.total_vehicles}
                        </p>
                      </div>
                    )}
                    {isSelected && <p style={{ marginTop: '4px', color: '#ff3cac' }}>📹 Assigned Feed</p>}
                    {isOnRoute && <p style={{ marginTop: '4px', color: '#2de2e6' }}>🚑 Green Corridor</p>}
                  </div>
                </Popup>
              </CircleMarker>
            );
          })}
        </MapContainer>
      </div>
    </div>
  );
}
