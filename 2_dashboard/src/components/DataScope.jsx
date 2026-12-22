import { useState } from 'react';
import { saveDataStart } from '../lib/hooks';
import { fmtFull } from '../lib/format';

// Batas awal data resmi (settings/dashboard.dataStart).
// Peringatan sebelum batas ini hanya DISEMBUNYIKAN di dashboard, tidak dihapus dari Firebase.
export default function DataScope({ settings, user, includeOld, onIncludeOld }) {
  const [confirm, setConfirm] = useState(null); // 'start' | 'reset' | null
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const start = settings?.dataStart || 0;

  const apply = async (ms) => {
    setBusy(true); setErr('');
    try { await saveDataStart(ms, user?.email); setConfirm(null); onIncludeOld?.(false); }
    catch (e) { setErr(`Gagal menyimpan: ${e.message}`); }
    finally { setBusy(false); }
  };

  return (
    <div className="data-scope no-print">
      {start > 0 ? (
        <span className="small">
          Menampilkan data mulai <b>{fmtFull(start)}</b>. Data uji coba sebelumnya disembunyikan, <b>tidak dihapus</b>.
        </span>
      ) : (
        <span className="small muted">Menampilkan semua data, termasuk data uji coba.</span>
      )}

      {start > 0 && (
        <label className="check small">
          <input type="checkbox" checked={!!includeOld} onChange={(e) => onIncludeOld?.(e.target.checked)} />
          Tampilkan juga data lama
        </label>
      )}

      {user && (confirm ? (
        <span className="confirm-row">
          <span className="small">
            {confirm === 'start'
              ? 'Sembunyikan semua peringatan sebelum saat ini dari dashboard?'
              : 'Tampilkan lagi semua data lama di seluruh dashboard?'}
          </span>
          <button className="btn small primary" disabled={busy} onClick={() => apply(confirm === 'start' ? Date.now() : 0)}>Ya</button>
          <button className="btn small" onClick={() => setConfirm(null)}>Batal</button>
        </span>
      ) : (
        <span className="confirm-row">
          <button className="btn small" onClick={() => setConfirm('start')}>Mulai data resmi dari sekarang</button>
          {start > 0 && <button className="btn small ghost" onClick={() => setConfirm('reset')}>Tampilkan semua lagi</button>}
        </span>
      ))}
      {err && <span className="error small">{err}</span>}
    </div>
  );
}
