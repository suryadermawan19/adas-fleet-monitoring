import { telLink, waLink, fmtPhone } from '../lib/format';

// Tombol hubungi pengemudi: telepon langsung atau WhatsApp (pesan sudah terisi).
export default function ContactDriver({ vehicle, message, compact = false }) {
  const phone = vehicle?.driverPhone;
  if (!phone) {
    return compact ? null : <span className="muted small">No. HP pengemudi belum diisi (Kelola armada)</span>;
  }
  return (
    <div className={`contact-row ${compact ? 'compact' : ''}`}>
      {!compact && <span className="small">{vehicle.driverName || 'Pengemudi'}: {fmtPhone(phone)}</span>}
      <a className="btn small" href={telLink(phone)} onClick={(e) => e.stopPropagation()}>Telepon</a>
      <a className="btn small" href={waLink(phone, message)} target="_blank" rel="noreferrer" onClick={(e) => e.stopPropagation()}>WhatsApp</a>
    </div>
  );
}
