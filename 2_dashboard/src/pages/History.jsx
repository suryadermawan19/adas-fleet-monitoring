import { useMemo, useState } from 'react';
import { useEventHistory } from '../lib/hooks';
import {
  TYPE_ORDER, dayStart, downloadCsv, eventDetailText, eventInfo, fmtDate, fmtDuration, fmtFull,
} from '../lib/format';
import PeriodPicker, { presetRange } from '../components/PeriodPicker';
import EventDetail from '../components/EventDetail';
import TypeBadge from '../components/TypeBadge';
import DataScope from '../components/DataScope';

const PAGE = 50;

export default function History({ vehicles, user, settings }) {
  const [period, setPeriod] = useState(() => presetRange('7d'));
  const [vehicle, setVehicle] = useState('all');
  const [types, setTypes] = useState(() => new Set(TYPE_ORDER));
  const [status, setStatus] = useState('all');
  const [shown, setShown] = useState(PAGE);
  const [openId, setOpenId] = useState(null);
  const [patches, setPatches] = useState({});
  const [includeOld, setIncludeOld] = useState(false);
  const minTs = includeOld ? 0 : (settings?.dataStart || 0);
  const { events: raw, loading, error, truncated, reload } = useEventHistory(period.from, period.to, 3000, minTs);

  const events = useMemo(() => raw.map((e) => (patches[e.id] ? { ...e, ...patches[e.id] } : e)), [raw, patches]);
  const vehicleIds = useMemo(
    () => [...new Set([...Object.keys(vehicles), ...events.map((e) => e.vehicleId)])].sort(),
    [vehicles, events]
  );

  const rows = events.filter((e) =>
    (vehicle === 'all' || e.vehicleId === vehicle) &&
    types.has(e.type) &&
    (status === 'all' || (status === 'pending' ? !e.acknowledged : !!e.acknowledged)));

  const pending = rows.filter((e) => !e.acknowledged).length;
  const perType = TYPE_ORDER.map((t) => ({ t, n: rows.filter((e) => e.type === t).length }));
  const open = rows.find((e) => e.id === openId) || events.find((e) => e.id === openId);
  const vName = (id) => vehicles[id]?.name || id;
  const periodText = period.from === period.to
    ? fmtDate(dayStart(period.from))
    : `${fmtDate(dayStart(period.from))} s.d. ${fmtDate(dayStart(period.to))}`;

  const toggleType = (t) => {
    const n = new Set(types);
    if (n.has(t)) n.delete(t); else n.add(t);
    setTypes(n.size ? n : new Set(TYPE_ORDER));
    setShown(PAGE);
  };

  const exportCsv = () => {
    const out = [[
      'event_id', 'armada', 'vehicle_id', 'pengemudi', 'jenis', 'waktu_kejadian', 'hasil_deteksi', 'ear', 'mar',
      'lat', 'lng', 'foto', 'ditindaklanjuti', 'oleh', 'waktu_tindak_lanjut', 'waktu_respons_operator_dtk',
    ]];
    rows.forEach((e) => out.push([
      e.id, vName(e.vehicleId), e.vehicleId, vehicles[e.vehicleId]?.driverName || '', eventInfo(e.type).short,
      e.ts ? new Date(e.ts).toISOString() : '', eventDetailText(e), e.ear ?? '', e.mar ?? '',
      e.lat ?? '', e.lng ?? '', e.imageUrl || '', e.acknowledged ? 'ya' : 'tidak', e.ackBy || '',
      e.ackAt ? new Date(e.ackAt).toISOString() : '',
      e.ackAt && e.ts ? ((e.ackAt - e.ts) / 1000).toFixed(1) : '',
    ]));
    downloadCsv(`riwayat_peringatan_${period.from}_${period.to}.csv`, out);
  };

  return (
    <div className="page">
      <div className="page-head no-print">
        <div>
          <h1>Riwayat peringatan</h1>
          <p className="muted">Telusuri kejadian per periode, buka detailnya, lalu ekspor atau cetak laporan.</p>
        </div>
        <div className="page-actions">
          <button className="btn" onClick={reload} disabled={loading}>{loading ? 'Memuat…' : 'Muat ulang'}</button>
          <button className="btn" onClick={exportCsv} disabled={!rows.length}>Ekspor CSV</button>
          <button className="btn primary" onClick={() => window.print()} disabled={!rows.length}>Cetak laporan</button>
        </div>
      </div>

      <DataScope settings={settings} user={user} includeOld={includeOld} onIncludeOld={setIncludeOld} />

      <div className="toolbar no-print">
        <PeriodPicker value={period} onChange={(p) => { setPeriod(p); setShown(PAGE); }} />
        <label className="select-field">
          <span>Armada</span>
          <select value={vehicle} onChange={(e) => { setVehicle(e.target.value); setShown(PAGE); }}>
            <option value="all">Semua armada</option>
            {vehicleIds.map((id) => <option key={id} value={id}>{vName(id)}</option>)}
          </select>
        </label>
        <label className="select-field">
          <span>Tindak lanjut</span>
          <select value={status} onChange={(e) => { setStatus(e.target.value); setShown(PAGE); }}>
            <option value="all">Semua</option>
            <option value="pending">Belum ditindaklanjuti</option>
            <option value="done">Sudah ditindaklanjuti</option>
          </select>
        </label>
      </div>
      <div className="chips no-print" role="group" aria-label="Jenis peringatan">
        {TYPE_ORDER.map((t) => {
          const info = eventInfo(t);
          const on = types.has(t);
          return (
            <button key={t} className={`chip ${on ? 'on' : ''}`} aria-pressed={on} onClick={() => toggleType(t)}>
              <span className="type-dot" style={{ background: on ? info.color : 'transparent', borderColor: info.color }} />
              {info.short}
              <span className="chip-count">{events.filter((e) => e.type === t).length}</span>
            </button>
          );
        })}
      </div>

      {/* Kepala laporan: hanya tampil saat dicetak */}
      <div className="print-only report-head">
        <h1>Laporan Peringatan ADAS</h1>
        <p>Periode: {periodText}. Armada: {vehicle === 'all' ? 'semua' : vName(vehicle)}.</p>
        <p>Dicetak oleh {user.email} pada {fmtFull(Date.now())}.</p>
      </div>

      <div className="summary-strip">
        <div><b>{rows.length}</b><span>peringatan pada {periodText}</span></div>
        <div className={pending ? 'warn' : ''}><b>{pending}</b><span>belum ditindaklanjuti</span></div>
        <div className="type-split">
          {perType.map(({ t, n }) => (
            <span key={t}><span className="type-dot" style={{ background: eventInfo(t).color }} />{eventInfo(t).short} {n}</span>
          ))}
        </div>
      </div>

      {error && <p className="error">Gagal memuat riwayat: {error}</p>}
      {truncated && <p className="muted small">Menampilkan 3.000 peringatan terbaru. Persempit periode untuk melihat sisanya.</p>}

      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th className="col-photo no-print">Foto</th>
              <th>Waktu</th>
              <th>Armada</th>
              <th>Jenis</th>
              <th>Hasil deteksi</th>
              <th>Lokasi</th>
              <th>Tindak lanjut</th>
            </tr>
          </thead>
          <tbody>
            {!loading && rows.length === 0 && (
              <tr><td colSpan={7} className="empty-row">Tidak ada peringatan untuk filter ini. Coba perluas periode atau aktifkan semua jenis.</td></tr>
            )}
            {rows.map((e, i) => (
              <tr
                key={e.id}
                className={`${i >= shown ? 'print-only-row' : ''} ${e.acknowledged ? '' : 'pending'}`}
                onClick={() => setOpenId(e.id)}
                tabIndex={0}
                onKeyDown={(ev) => ev.key === 'Enter' && setOpenId(e.id)}
              >
                <td className="col-photo no-print">
                  {e.imageUrl ? <img src={e.imageUrl} alt="" loading="lazy" /> : <span className="muted small">–</span>}
                </td>
                <td className="nowrap">{fmtFull(e.ts)}</td>
                <td>{vName(e.vehicleId)}</td>
                <td><TypeBadge type={e.type} /></td>
                <td className="muted">{eventDetailText(e) || '–'}</td>
                <td>
                  {typeof e.lat === 'number' ? (
                    <a href={`https://www.google.com/maps?q=${e.lat},${e.lng}`} target="_blank" rel="noreferrer"
                      onClick={(ev) => ev.stopPropagation()}>
                      {e.lat.toFixed(4)}, {e.lng.toFixed(4)}
                    </a>
                  ) : '–'}
                </td>
                <td>
                  {e.acknowledged
                    ? <span className="ack-done">Ya, {e.ackAt && e.ts ? fmtDuration(e.ackAt - e.ts) : ''}</span>
                    : <span className="ack-pending">Belum</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > shown && (
        <div className="more no-print">
          <button className="btn" onClick={() => setShown((s) => s + PAGE)}>
            Tampilkan {Math.min(PAGE, rows.length - shown)} lagi ({rows.length - shown} tersisa)
          </button>
        </div>
      )}

      {open && (
        <EventDetail
          event={open} vehicles={vehicles} user={user} onClose={() => setOpenId(null)}
          onAcked={(id, patch) => setPatches((p) => ({ ...p, [id]: patch }))}
        />
      )}
    </div>
  );
}
