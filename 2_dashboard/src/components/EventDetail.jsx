import { useEffect } from 'react';
import { doc, updateDoc } from 'firebase/firestore';
import { CircleMarker, MapContainer, TileLayer } from 'react-leaflet';
import { fs } from '../firebase';
import { eventDetailText, eventInfo, fmtDuration, fmtFull, fmtPhone } from '../lib/format';
import ContactDriver from './ContactDriver';
import TypeBadge from './TypeBadge';

// Panel detail satu peringatan: foto, data deteksi, lokasi, dan tindak lanjut operator.
export default function EventDetail({ event: e, vehicles, user, onClose, onAcked }) {
  useEffect(() => {
    const onKey = (ev) => ev.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  if (!e) return null;
  const info = eventInfo(e.type);
  const v = vehicles[e.vehicleId] || {};
  const hasPos = typeof e.lat === 'number' && typeof e.lng === 'number';
  const detail = eventDetailText(e);

  const ack = async () => {
    const patch = { acknowledged: true, ackBy: user.email, ackAt: Date.now() };
    await updateDoc(doc(fs, 'events', e.id), patch);
    onAcked?.(e.id, patch);
  };

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="drawer" role="dialog" aria-label="Detail peringatan" onClick={(ev) => ev.stopPropagation()}>
        <header className="drawer-head">
          <div>
            <TypeBadge type={e.type} />
            <h2>{info.label}</h2>
            <p className="muted">{v.name || e.vehicleId}{v.plate ? `, ${v.plate}` : ''}</p>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Tutup">✕</button>
        </header>

        {e.imageUrl ? (
          <a href={e.imageUrl} target="_blank" rel="noreferrer" className="drawer-photo">
            <img src={e.imageUrl} alt={`Foto saat ${info.short}`} />
          </a>
        ) : (
          <div className="drawer-photo empty">Foto tidak tersedia</div>
        )}

        <dl className="facts">
          <dt>Waktu kejadian</dt><dd>{fmtFull(e.ts)}</dd>
          <dt>Pengemudi</dt><dd>{v.driverName || '-'}{v.driverPhone ? `, ${fmtPhone(v.driverPhone)}` : ''}</dd>
          <dt>Kamera</dt><dd>{e.camera === 'front' ? 'Kamera depan' : e.camera === 'driver' ? 'Kamera pengemudi' : '-'}</dd>
          {detail && (<><dt>Hasil deteksi</dt><dd>{detail}</dd></>)}
          {typeof e.ear === 'number' && (<><dt>EAR / MAR</dt><dd>{e.ear.toFixed(3)} / {typeof e.mar === 'number' ? e.mar.toFixed(3) : '-'}</dd></>)}
          {e.receivedAt && e.ts && (<><dt>Latensi ke dashboard</dt><dd>{((e.receivedAt - e.ts) / 1000).toFixed(2)} dtk</dd></>)}
        </dl>

        {hasPos && (
          <div className="drawer-map">
            <MapContainer center={[e.lat, e.lng]} zoom={16} className="mini-map" zoomControl={false} attributionControl={false}>
              <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
              <CircleMarker center={[e.lat, e.lng]} radius={9}
                pathOptions={{ color: '#fff', weight: 2, fillColor: info.color, fillOpacity: 1 }} />
            </MapContainer>
            <a href={`https://www.google.com/maps?q=${e.lat},${e.lng}`} target="_blank" rel="noreferrer">
              Buka di Google Maps ({e.lat.toFixed(5)}, {e.lng.toFixed(5)})
            </a>
          </div>
        )}

        <section className="contact-box">
          <strong>Hubungi pengemudi</strong>
          <ContactDriver vehicle={v} message={`Halo ${v.driverName || ''}, pusat kendali menerima peringatan "${info.label}" dari ${v.name || e.vehicleId} pukul ${fmtFull(e.ts)}. Mohon menepi dan beristirahat bila mengantuk.`} />
        </section>

        <section className="ack-box">
          {e.acknowledged ? (
            <>
              <strong className="ok">Sudah ditindaklanjuti</strong>
              <span className="muted">
                oleh {e.ackBy || '-'} pada {fmtFull(e.ackAt)}
                {e.ackAt && e.ts ? `, ${fmtDuration(e.ackAt - e.ts)} setelah kejadian` : ''}
              </span>
            </>
          ) : (
            <>
              <span className="muted">Belum ditindaklanjuti operator.</span>
              <button className="btn primary" onClick={ack}>Tandai sudah ditindaklanjuti</button>
            </>
          )}
        </section>
      </aside>
    </div>
  );
}
