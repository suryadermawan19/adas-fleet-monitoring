import { isOnline, startOfToday } from '../lib/format';
import { COUNT_WINDOW_DAYS } from '../lib/hooks';

export default function StatsBar({ fleet, events, counts }) {
  const online = fleet.filter((v) => isOnline(v.live)).length;
  const today = startOfToday();
  // dihitung dari semua peringatan 7 hari terakhir, bukan hanya 100 terbaru di umpan
  const todayEvents = counts.filter((e) => e.ts >= today);
  const pending = counts.filter((e) => !e.acknowledged).length;
  const lat = events.filter((e) => e.receivedAt && e.ts).map((e) => e.receivedAt - e.ts);
  // median: tahan terhadap pencilan (mis. tab browser sempat tertidur / antrean offline)
  const sorted = [...lat].sort((a, b) => a - b);
  const medLat = sorted.length
    ? (sorted.length % 2 ? sorted[(sorted.length - 1) / 2]
      : (sorted[sorted.length / 2 - 1] + sorted[sorted.length / 2]) / 2)
    : null;

  const items = [
    { label: 'Armada online', value: `${online} / ${fleet.length}` },
    { label: 'Peringatan hari ini', value: todayEvents.length },
    { label: 'Belum ditindaklanjuti', value: pending, warn: pending > 0, hint: `${COUNT_WINDOW_DAYS} hari terakhir` },
    {
      label: 'Median latensi peringatan',
      value: medLat === null ? '–' : `${(medLat / 1000).toFixed(2)} dtk`,
      hint: lat.length
        ? `${lat.length} sampel · ${(sorted[0] / 1000).toFixed(2)}–${(sorted[sorted.length - 1] / 1000).toFixed(2)} dtk`
        : 'menunggu peringatan baru',
    },
  ];

  return (
    <div className="stats">
      {items.map((it) => (
        <div key={it.label} className={`stat ${it.warn ? 'warn' : ''}`}>
          <div className="stat-value">{it.value}</div>
          <div className="stat-label">{it.label}</div>
          {it.hint && <div className="stat-hint">{it.hint}</div>}
        </div>
      ))}
    </div>
  );
}
