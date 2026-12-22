import { useEffect } from 'react';
import { CircleMarker, MapContainer, Popup, TileLayer, Tooltip, useMap } from 'react-leaflet';
import { isOnline, statusInfo } from '../lib/format';

const DEFAULT_CENTER = [-6.2, 106.816]; // Jakarta

function FlyTo({ pos }) {
  const map = useMap();
  useEffect(() => {
    if (pos) map.flyTo(pos, Math.max(map.getZoom(), 15), { duration: 0.8 });
  }, [pos?.[0], pos?.[1]]); // eslint-disable-line react-hooks/exhaustive-deps
  return null;
}

export default function MapView({ fleet, selected, onSelect, onLive }) {
  const withPos = fleet.filter((v) => v.live && typeof v.live.lat === 'number' && typeof v.live.lng === 'number');
  const sel = withPos.find((v) => v.id === selected);
  const center = withPos[0] ? [withPos[0].live.lat, withPos[0].live.lng] : DEFAULT_CENTER;

  return (
    <div className="map-wrap">
      <MapContainer center={center} zoom={13} className="map">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {withPos.map((v) => {
          const online = isOnline(v.live);
          const st = statusInfo(v.live.driverStatus, online);
          return (
            <CircleMarker
              key={v.id}
              center={[v.live.lat, v.live.lng]}
              radius={selected === v.id ? 12 : 9}
              pathOptions={{ color: '#fff', weight: 2, fillColor: st.color, fillOpacity: 0.95 }}
              eventHandlers={{ click: () => onSelect(v.id) }}
            >
              <Tooltip direction="top" offset={[0, -10]}>{v.name || v.id}</Tooltip>
              <Popup>
                <strong>{v.name || v.id}</strong><br />
                Status: {st.label}<br />
                Kecepatan: {Math.round(v.live.speed || 0)} km/j<br />
                {online && <button className="btn small" onClick={() => onLive(v.id)}>Lihat kamera langsung</button>}
              </Popup>
            </CircleMarker>
          );
        })}
        {sel && <FlyTo pos={[sel.live.lat, sel.live.lng]} />}
      </MapContainer>
      {withPos.length === 0 && <div className="map-empty">Menunggu data lokasi GPS…</div>}
    </div>
  );
}
