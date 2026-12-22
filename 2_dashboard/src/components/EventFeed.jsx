import { useState } from 'react';
import { doc, updateDoc } from 'firebase/firestore';
import { fs } from '../firebase';
import { downloadCsv, eventDetailText, eventInfo, fmtTime } from '../lib/format';
import EventDetail from './EventDetail';
import ContactDriver from './ContactDriver';
import TypeBadge from './TypeBadge';

export default function EventFeed({ events, newIds, vehicles, selected, user }) {
  const [onlySelected, setOnlySelected] = useState(false);
  const [onlyPending, setOnlyPending] = useState(false);
  const [openId, setOpenId] = useState(null);

  const list = events.filter(
    (e) => (!onlySelected || !selected || e.vehicleId === selected) && (!onlyPending || !e.acknowledged)
  );
  const open = events.find((e) => e.id === openId);

  const ack = async (id) => {
    await updateDoc(doc(fs, 'events', id), { acknowledged: true, ackBy: user.email, ackAt: Date.now() });
  };

  const exportCsv = () => {
    const rows = [[
      'event_id', 'vehicle_id', 'tipe', 'waktu_kejadian', 'waktu_diterima_dashboard', 'latensi_ms',
      'lat', 'lng', 'ditindaklanjuti', 'oleh', 'waktu_tindak_lanjut',
    ]];
    events.forEach((e) => rows.push([
      e.id, e.vehicleId, e.type,
      e.ts ? new Date(e.ts).toISOString() : '',
      e.receivedAt ? new Date(e.receivedAt).toISOString() : '',
      e.receivedAt && e.ts ? e.receivedAt - e.ts : '',
      e.lat ?? '', e.lng ?? '',
      e.acknowledged ? 'ya' : 'tidak', e.ackBy || '',
      e.ackAt ? new Date(e.ackAt).toISOString() : '',
    ]));
    downloadCsv(`peringatan_sesi_${new Date().toISOString().slice(0, 10)}.csv`, rows);
  };

  return (
    <>
      <div className="panel-head">
        <h3>Peringatan masuk</h3>
        <button className="btn small ghost" onClick={exportCsv} title="Data latensi sesi ini (Bab 4)">Ekspor CSV</button>
      </div>
      <div className="filters">
        <label className="check">
          <input type="checkbox" checked={onlySelected} onChange={(e) => setOnlySelected(e.target.checked)} />
          Armada terpilih saja
        </label>
        <label className="check">
          <input type="checkbox" checked={onlyPending} onChange={(e) => setOnlyPending(e.target.checked)} />
          Belum ditindaklanjuti
        </label>
      </div>

      {list.length === 0 && <p className="muted pad">Belum ada peringatan. Peringatan baru muncul di sini beserta bunyi.</p>}

      <ul className="event-list">
        {list.map((e) => {
          const info = eventInfo(e.type);
          const latency = e.receivedAt && e.ts ? ((e.receivedAt - e.ts) / 1000).toFixed(2) : null;
          const detail = eventDetailText(e);
          return (
            <li
              key={e.id}
              className={`event ${newIds.has(e.id) ? 'flash' : ''} ${e.acknowledged ? 'acked' : ''}`}
              style={{ '--type-color': info.color }}
            >
              <button className="event-main" onClick={() => setOpenId(e.id)} aria-label={`Detail ${info.label}`}>
                {e.imageUrl ? (
                  <img src={e.imageUrl} alt="" className="thumb" loading="lazy" />
                ) : (
                  <div className="thumb empty">tanpa foto</div>
                )}
                <div className="event-text">
                  <div className="event-top">
                    <TypeBadge type={e.type} />
                    <time className="muted small">{fmtTime(e.ts)}</time>
                  </div>
                  <strong>{vehicles[e.vehicleId]?.name || e.vehicleId}</strong>
                  {detail && <span className="muted small">{detail}</span>}
                  {latency && <span className="muted small">Tiba di dashboard {latency} dtk setelah kejadian</span>}
                </div>
              </button>
              {!e.acknowledged && <ContactDriver vehicle={vehicles[e.vehicleId]} compact
                message={`Halo ${vehicles[e.vehicleId]?.driverName || ''}, pusat kendali menerima peringatan "${info.label}" dari ${vehicles[e.vehicleId]?.name || e.vehicleId}. Mohon menepi dan beristirahat bila mengantuk.`} />}
              {e.acknowledged ? (
                <div className="ack-done small">Ditindaklanjuti{e.ackBy ? ` oleh ${e.ackBy}` : ''}</div>
              ) : (
                <button className="btn small" onClick={() => ack(e.id)}>Tandai sudah ditindaklanjuti</button>
              )}
            </li>
          );
        })}
      </ul>

      {open && (
        <EventDetail event={open} vehicles={vehicles} user={user} onClose={() => setOpenId(null)} />
      )}
    </>
  );
}
