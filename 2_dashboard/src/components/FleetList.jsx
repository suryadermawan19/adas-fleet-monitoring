import { LANE_STATUS, fmtAgo, fmtPhone, isOnline, statusInfo } from '../lib/format';
import ContactDriver from './ContactDriver';

export default function FleetList({ fleet, selected, onSelect, onLive, onManage }) {
  return (
    <>
      <div className="panel-head">
        <h3>Armada <span className="muted count">{fleet.length}</span></h3>
        <button className="btn small" onClick={onManage}>Kelola armada</button>
      </div>
      {fleet.length === 0 && (
        <div className="pad">
          <p className="muted">Belum ada armada. Tambahkan armada, lalu isi ID-nya di Jetson.</p>
          <button className="btn primary" onClick={onManage}>Tambah armada</button>
        </div>
      )}
      <ul className="fleet-list">
        {fleet.map((v) => {
          const online = isOnline(v.live);
          const st = statusInfo(v.live?.driverStatus, online);
          return (
            <li
              key={v.id}
              className={`fleet-item ${selected === v.id ? 'active' : ''}`}
              onClick={() => onSelect(v.id)}
            >
              <div className="fleet-row">
                <span className="dot" style={{ background: st.color }} />
                <div className="fleet-name">
                  <strong>{v.name || v.id}</strong>
                  <span className="muted small">{v.plate || v.id}</span>
                </div>
                <span className="status-pill" style={{ '--c': st.color }}>{st.label}</span>
              </div>
              {!v.registered && (
                <div className="tag-warn small">Belum terdaftar. Daftarkan lewat Kelola armada.</div>
              )}
              <div className="fleet-meta muted small">
                <span>Pengemudi: {v.driverName || '-'}{v.driverPhone ? ` (${fmtPhone(v.driverPhone)})` : ''}</span>
                <span>{online ? `${Math.round(v.live?.speed || 0)} km/j` : `terakhir ${fmtAgo(v.live?.updatedAt)}`}</span>
              </div>
              {online && v.live?.fps && (
                <div className="fleet-meta muted small">
                  <span>FPS kantuk: {v.live.fps.driver ?? '-'}</span>
                  <span>FPS objek: {v.live.fps.front ?? '-'}</span>
                </div>
              )}
              {online && v.live?.lane && (
                <div className={`lane-line small ${v.live.lane.departing ? 'bad' : v.live.lane.status === 'OK' ? 'ok' : ''}`}>
                  Jalur: {v.live.lane.departing ? 'KELUAR JALUR' : (LANE_STATUS[v.live.lane.status] || v.live.lane.status)}
                </div>
              )}
              <ContactDriver vehicle={v} compact />
              <button
                className="btn small"
                disabled={!online}
                onClick={(e) => { e.stopPropagation(); onLive(v.id); }}
              >
                Lihat kamera langsung
              </button>
            </li>
          );
        })}
      </ul>
    </>
  );
}
