import { eventInfo } from '../lib/format';

// Label jenis peringatan: titik berwarna + teks (identitas tidak bergantung warna saja).
export default function TypeBadge({ type }) {
  const info = eventInfo(type);
  return (
    <span className="type-badge" title={info.desc}>
      <span className="type-dot" style={{ background: info.color }} />
      {info.short}
    </span>
  );
}
