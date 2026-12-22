import { useEffect, useState } from 'react';
import { deleteDoc, doc, setDoc } from 'firebase/firestore';
import { ref, remove } from 'firebase/database';
import { db, fs } from '../firebase';
import { fmtPhone, isValidPhone, normPhone } from '../lib/format';

// Tambah, ubah, dan hapus data armada (koleksi Firestore `vehicles`).
// ID armada = VEHICLE_ID di file .env Jetson; data live/peringatan dikaitkan lewat ID ini.

const EMPTY = { id: '', name: '', plate: '', driverName: '', driverPhone: '' };
const ID_RE = /^[a-z0-9][a-z0-9_-]{1,31}$/;

export default function FleetManager({ fleet, initial, onClose }) {
  const [mode, setMode] = useState(initial ? 'edit' : 'list');
  const [form, setForm] = useState(initial ? toForm(initial) : EMPTY);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [confirmId, setConfirmId] = useState(null);
  const [notice, setNotice] = useState('');

  useEffect(() => {
    const onKey = (ev) => ev.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  const startAdd = (prefillId = '') => { setForm({ ...EMPTY, id: prefillId }); setError(''); setMode('add'); };
  const startEdit = (v) => { setForm(toForm(v)); setError(''); setMode('edit'); };

  const save = async (e) => {
    e.preventDefault();
    const id = form.id.trim().toLowerCase();
    if (!ID_RE.test(id)) { setError('ID hanya huruf kecil, angka, - atau _, 2–32 karakter (contoh: truk03).'); return; }
    if (!form.name.trim()) { setError('Nama armada wajib diisi.'); return; }
    if (form.driverPhone.trim() && !isValidPhone(form.driverPhone)) {
      setError('No. HP pengemudi tidak valid. Contoh: 0812-3456-7890 atau +62 812 3456 7890.'); return;
    }
    if (mode === 'add' && fleet.some((v) => v.id === id && v.registered)) {
      setError(`ID ${id} sudah dipakai armada lain.`); return;
    }
    setBusy(true); setError('');
    try {
      await setDoc(doc(fs, 'vehicles', id), {
        name: form.name.trim(), plate: form.plate.trim(), driverName: form.driverName.trim(),
        driverPhone: form.driverPhone.trim() ? normPhone(form.driverPhone) : '',
      }, { merge: true });
      setNotice(mode === 'add'
        ? `${form.name.trim()} ditambahkan. Isi VEHICLE_ID=${id} di file .env Jetson armada ini.`
        : `Perubahan ${form.name.trim()} disimpan.`);
      setMode('list');
    } catch (err) {
      setError(`Gagal menyimpan: ${err.message}`);
    } finally { setBusy(false); }
  };

  const removeVehicle = async (v) => {
    setBusy(true);
    try {
      await deleteDoc(doc(fs, 'vehicles', v.id));
      await Promise.all(['live', 'streamInfo', 'control', 'stream'].map((p) => remove(ref(db, `${p}/${v.id}`))));
      setNotice(`${v.name || v.id} dihapus. Riwayat peringatannya tetap tersimpan.`);
    } catch (err) {
      setNotice(`Gagal menghapus: ${err.message}`);
    } finally { setBusy(false); setConfirmId(null); }
  };

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <aside className="drawer" role="dialog" aria-label="Kelola armada" onClick={(ev) => ev.stopPropagation()}>
        <header className="drawer-head">
          <div>
            <h2>{mode === 'add' ? 'Tambah armada' : mode === 'edit' ? 'Ubah data armada' : 'Kelola armada'}</h2>
            <p className="muted">
              {mode === 'list' ? `${fleet.filter((v) => v.registered).length} armada terdaftar` : 'ID armada harus sama dengan VEHICLE_ID di Jetson.'}
            </p>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Tutup">✕</button>
        </header>

        {notice && mode === 'list' && <div className="notice" role="status">{notice}</div>}

        {mode === 'list' ? (
          <>
            <button className="btn primary" onClick={() => startAdd()}>Tambah armada</button>
            <ul className="manage-list">
              {fleet.map((v) => (
                <li key={v.id} className="manage-item">
                  <div className="manage-main">
                    <strong>{v.name || v.id}</strong>
                    <span className="muted small">
                      ID {v.id}{v.plate ? `, ${v.plate}` : ''}{v.driverName ? `, pengemudi ${v.driverName}` : ''}{v.driverPhone ? ` (${fmtPhone(v.driverPhone)})` : ''}
                    </span>
                    {!v.registered && <span className="tag-warn small">Mengirim data tetapi belum terdaftar</span>}
                  </div>
                  {confirmId === v.id ? (
                    <div className="confirm-row">
                      <span className="small">Hapus {v.name || v.id}?</span>
                      <button className="btn small danger" disabled={busy} onClick={() => removeVehicle(v)}>Ya, hapus</button>
                      <button className="btn small" onClick={() => setConfirmId(null)}>Batal</button>
                    </div>
                  ) : (
                    <div className="manage-actions">
                      {v.registered
                        ? <button className="btn small" onClick={() => startEdit(v)}>Ubah</button>
                        : <button className="btn small" onClick={() => startAdd(v.id)}>Daftarkan</button>}
                      <button className="btn small ghost danger-text" onClick={() => { setNotice(''); setConfirmId(v.id); }}>Hapus</button>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </>
        ) : (
          <form className="manage-form" onSubmit={save} noValidate>
            <label htmlFor="fm-id">ID armada</label>
            <input id="fm-id" value={form.id} disabled={mode === 'edit'} placeholder="truk03" autoFocus={mode === 'add'}
              onChange={(e) => setForm({ ...form, id: e.target.value })} />
            <span className="hint">Dipakai Jetson untuk mengirim data. Tidak bisa diubah setelah disimpan.</span>
            <label htmlFor="fm-name">Nama armada</label>
            <input id="fm-name" value={form.name} placeholder="Truk 03" autoFocus={mode === 'edit'}
              onChange={(e) => setForm({ ...form, name: e.target.value })} />
            <label htmlFor="fm-plate">Plat nomor</label>
            <input id="fm-plate" value={form.plate} placeholder="B 1234 XYZ"
              onChange={(e) => setForm({ ...form, plate: e.target.value })} />
            <label htmlFor="fm-driver">Nama pengemudi</label>
            <input id="fm-driver" value={form.driverName} placeholder="Budi"
              onChange={(e) => setForm({ ...form, driverName: e.target.value })} />
            <label htmlFor="fm-phone">No. HP pengemudi</label>
            <input id="fm-phone" type="tel" inputMode="tel" value={form.driverPhone} placeholder="0812-3456-7890"
              onChange={(e) => setForm({ ...form, driverPhone: e.target.value })} />
            <span className="hint">Dipakai operator untuk menelepon atau mengirim WhatsApp ke pengemudi saat ada peringatan.</span>
            {error && <div className="error">{error}</div>}
            <div className="form-actions">
              <button className="btn primary" disabled={busy}>{busy ? 'Menyimpan…' : 'Simpan'}</button>
              <button type="button" className="btn" onClick={() => (initial ? onClose() : setMode('list'))}>Batal</button>
            </div>
          </form>
        )}
      </aside>
    </div>
  );
}

function toForm(v) {
  return { id: v.id, name: v.name || '', plate: v.plate || '', driverName: v.driverName || '', driverPhone: v.driverPhone ? fmtPhone(v.driverPhone) : '' };
}
