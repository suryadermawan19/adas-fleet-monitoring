import { useMemo, useState } from 'react';
import { useEventHistory } from '../lib/hooks';
import {
  OBJECT_LABEL, TYPE_ORDER, addDays, dayKey, dayStart, eventInfo, fmtDate,
} from '../lib/format';
import PeriodPicker, { presetRange } from '../components/PeriodPicker';
import { BarList, ColumnChart, Legend } from '../components/charts';
import DataScope from '../components/DataScope';

const SERIES = TYPE_ORDER.map((t) => ({ key: t, label: eventInfo(t).short, color: eventInfo(t).color }));
const HOUR_SERIES = [{ key: 'n', label: 'Peringatan', color: '#2a78d6' }];

export default function Stats({ vehicles, user, settings }) {
  const [period, setPeriod] = useState(() => presetRange('7d'));
  const [vehicle, setVehicle] = useState('all');
  const [showTable, setShowTable] = useState(false);
  const [includeOld, setIncludeOld] = useState(false);
  const minTs = includeOld ? 0 : (settings?.dataStart || 0);
  const { events, loading, error, reload } = useEventHistory(period.from, period.to, 3000, minTs);
  const vName = (id) => vehicles[id]?.name || id;

  const vehicleIds = useMemo(
    () => [...new Set([...Object.keys(vehicles), ...events.map((e) => e.vehicleId)])].sort(),
    [vehicles, events]
  );
  const rows = useMemo(
    () => events.filter((e) => vehicle === 'all' || e.vehicleId === vehicle),
    [events, vehicle]
  );

  const s = useMemo(() => {
    const days = [];
    for (let k = period.from; k <= period.to; k = addDays(k, 1)) days.push(k);
    const singleDay = days.length === 1;

    // Tren: per hari (atau per jam bila periode 1 hari), bertumpuk per jenis
    const buckets = singleDay
      ? Array.from({ length: 24 }, (_, h) => ({ key: String(h), label: String(h).padStart(2, '0'), title: `Pukul ${String(h).padStart(2, '0')}.00–${String(h).padStart(2, '0')}.59`, values: {} }))
      : days.map((k) => {
        const d = new Date(dayStart(k));
        return {
          key: k,
          label: d.toLocaleDateString('id-ID', { day: 'numeric', month: days.length > 14 ? 'numeric' : 'short' }),
          title: fmtDate(dayStart(k)),
          values: {},
        };
      });
    const idx = Object.fromEntries(buckets.map((b, i) => [b.key, i]));
    const hours = Array.from({ length: 24 }, (_, h) => ({
      key: String(h), label: String(h).padStart(2, '0'), title: `Pukul ${String(h).padStart(2, '0')}.00–${String(h).padStart(2, '0')}.59`, values: { n: 0 },
    }));
    const byType = {};
    const byVehicle = {};
    const byObject = {};
    rows.forEach((e) => {
      const h = new Date(e.ts).getHours();
      const b = buckets[idx[singleDay ? String(h) : dayKey(e.ts)]];
      if (b) b.values[e.type] = (b.values[e.type] || 0) + 1;
      hours[h].values.n += 1;
      byType[e.type] = (byType[e.type] || 0) + 1;
      byVehicle[e.vehicleId] = (byVehicle[e.vehicleId] || 0) + 1;
      if (e.type === 'FCW' && e.details?.object) byObject[e.details.object] = (byObject[e.details.object] || 0) + 1;
    });

    const acked = rows.filter((e) => e.acknowledged);
    const topType = TYPE_ORDER.reduce((a, t) => ((byType[t] || 0) > (byType[a] || 0) ? t : a), TYPE_ORDER[0]);
    const peakHour = hours.reduce((a, h) => (h.values.n > a.values.n ? h : a), hours[0]);
    const drowsyLike = (byType.DROWSY || 0) + (byType.PERCLOS || 0) + (byType.YAWN || 0);

    return {
      days, singleDay, buckets, hours, byType, byVehicle, byObject,
      total: rows.length,
      perDay: rows.length / days.length,
      ackPct: rows.length ? Math.round((acked.length / rows.length) * 100) : null,
      topType: rows.length ? topType : null,
      peakHour: rows.length ? peakHour : null,
      drowsyShare: rows.length ? Math.round((drowsyLike / rows.length) * 100) : null,
    };
  }, [rows, period.from, period.to]);

  const typeItems = TYPE_ORDER.map((t) => ({
    key: t, label: eventInfo(t).short, color: eventInfo(t).color, value: s.byType[t] || 0,
    extra: s.total ? `(${Math.round(((s.byType[t] || 0) / s.total) * 100)}%)` : '',
  }));
  const vehicleItems = Object.entries(s.byVehicle)
    .sort((a, b) => b[1] - a[1])
    .map(([id, n]) => ({ key: id, label: vName(id), value: n }));
  const objectItems = Object.entries(s.byObject)
    .sort((a, b) => b[1] - a[1])
    .map(([o, n]) => ({ key: o, label: OBJECT_LABEL[o] || o, value: n, color: eventInfo('FCW').color }));
  const periodText = period.from === period.to
    ? fmtDate(dayStart(period.from))
    : `${fmtDate(dayStart(period.from))} s.d. ${fmtDate(dayStart(period.to))}`;

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Statistik</h1>
          <p className="muted">Pola peringatan armada pada {periodText}.</p>
        </div>
        <div className="page-actions">
          <button className="btn" onClick={reload} disabled={loading}>{loading ? 'Memuat…' : 'Muat ulang'}</button>
        </div>
      </div>

      <DataScope settings={settings} user={user} includeOld={includeOld} onIncludeOld={setIncludeOld} />

      <div className="toolbar">
        <PeriodPicker value={period} onChange={setPeriod} />
        <label className="select-field">
          <span>Armada</span>
          <select value={vehicle} onChange={(e) => setVehicle(e.target.value)}>
            <option value="all">Semua armada</option>
            {vehicleIds.map((id) => <option key={id} value={id}>{vName(id)}</option>)}
          </select>
        </label>
      </div>

      {error && <p className="error">Gagal memuat data: {error}</p>}

      <div className="kpis">
        <div className="kpi lead">
          <b>{s.total}</b>
          <span>peringatan, rata-rata {s.perDay.toFixed(1)} per hari</span>
        </div>
        <div className="kpi">
          <b>{s.drowsyShare === null ? '–' : `${s.drowsyShare}%`}</b>
          <span>terkait kantuk (mengantuk, mata sayu, menguap)</span>
        </div>
        <div className="kpi">
          <b>{s.peakHour ? `${s.peakHour.label}.00` : '–'}</b>
          <span>jam paling rawan{s.peakHour ? `, ${s.peakHour.values.n} peringatan` : ''}</span>
        </div>
        <div className="kpi">
          <b>{s.ackPct === null ? '–' : `${s.ackPct}%`}</b>
          <span>sudah ditindaklanjuti operator</span>
        </div>
      </div>

      <div className="chart-grid">
        <section className="chart-card wide">
          <header>
            <h2>{s.singleDay ? 'Peringatan per jam' : 'Peringatan per hari'}</h2>
            <Legend series={SERIES} />
          </header>
          <ColumnChart
            rows={s.buckets}
            series={SERIES}
            labelEvery={s.singleDay ? 2 : Math.ceil(s.buckets.length / 15)}
            ariaLabel="Jumlah peringatan per periode, bertumpuk per jenis"
          />
          <button className="link-btn" onClick={() => setShowTable((v) => !v)}>
            {showTable ? 'Sembunyikan tabel' : 'Lihat sebagai tabel'}
          </button>
          {showTable && (
            <div className="table-wrap compact">
              <table className="data-table">
                <thead>
                  <tr><th>{s.singleDay ? 'Jam' : 'Tanggal'}</th>{SERIES.map((x) => <th key={x.key}>{x.label}</th>)}<th>Total</th></tr>
                </thead>
                <tbody>
                  {s.buckets.map((b) => {
                    const tot = SERIES.reduce((a, x) => a + (b.values[x.key] || 0), 0);
                    return (
                      <tr key={b.key}>
                        <td className="nowrap">{b.title}</td>
                        {SERIES.map((x) => <td key={x.key}>{b.values[x.key] || 0}</td>)}
                        <td><b>{tot}</b></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="chart-card">
          <header><h2>Jenis peringatan</h2></header>
          <BarList items={typeItems} />
        </section>

        <section className="chart-card">
          <header><h2>Sebaran menurut jam</h2></header>
          <ColumnChart rows={s.hours} series={HOUR_SERIES} height={180} labelEvery={3} ariaLabel="Jumlah peringatan menurut jam" />
        </section>

        <section className="chart-card">
          <header><h2>Per armada</h2></header>
          <BarList items={vehicleItems} />
        </section>

        <section className="chart-card">
          <header><h2>Objek pemicu jarak dekat</h2></header>
          <BarList items={objectItems} emptyText="Belum ada peringatan jarak dekat pada periode ini." />
        </section>
      </div>
    </div>
  );
}
