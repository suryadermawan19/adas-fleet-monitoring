import { useEffect, useRef, useState } from 'react';
import { onValue, ref } from 'firebase/database';
import { collection, doc, getDocs, limit, onSnapshot, orderBy, query, setDoc, where } from 'firebase/firestore';
import { db, fs } from '../firebase';
import { addDays, beep, dayStart } from './format';

// Batas awal data yang ditampilkan (Firestore settings/dashboard.dataStart, milidetik).
// Peringatan sebelum batas ini TIDAK dihapus, hanya disembunyikan dari dashboard.
export function useDataStart() {
  const [s, setS] = useState({ dataStart: 0 });
  useEffect(() => {
    const unsub = onSnapshot(doc(fs, 'settings', 'dashboard'),
      (snap) => setS({ dataStart: 0, ...(snap.exists() ? snap.data() : {}) }),
      () => setS({ dataStart: 0 }));
    return unsub;
  }, []);
  return s;
}
export function saveDataStart(ms, email) {
  return setDoc(doc(fs, 'settings', 'dashboard'), { dataStart: ms, setBy: email || '', setAt: Date.now() }, { merge: true });
}

// Data real-time semua armada: /live/{vehicleId}
export function useLive() {
  const [live, setLive] = useState({});
  useEffect(() => {
    const unsub = onValue(ref(db, 'live'), (snap) => setLive(snap.val() || {}));
    return unsub;
  }, []);
  return live;
}

// Data master armada: Firestore vehicles/{vehicleId}
export function useVehicles() {
  const [vehicles, setVehicles] = useState({});
  useEffect(() => {
    const unsub = onSnapshot(collection(fs, 'vehicles'), (snap) => {
      const out = {};
      snap.forEach((d) => { out[d.id] = { id: d.id, ...d.data() }; });
      setVehicles(out);
    });
    return unsub;
  }, []);
  return vehicles;
}

// Hitungan untuk kartu ringkasan: SEMUA peringatan 7 hari terakhir (tidak dibatasi 100),
// supaya "Peringatan hari ini" dan "Belum ditindaklanjuti" tetap bertambah walau sudah > 100.
export const COUNT_WINDOW_DAYS = 7;
export function useEventCounts(dataStart = 0) {
  const [rows, setRows] = useState([]);
  useEffect(() => {
    const since = Math.max(Date.now() - COUNT_WINDOW_DAYS * 24 * 3600 * 1000, dataStart || 0);
    const q = query(collection(fs, 'events'), where('ts', '>=', since));
    const unsub = onSnapshot(q, (snap) => {
      setRows(snap.docs.map((d) => {
        const x = d.data();
        return { ts: x.ts, acknowledged: !!x.acknowledged };
      }));
    });
    return unsub;
  }, [dataStart]);
  return rows;
}

// 100 peringatan terbaru + pencatatan waktu diterima (untuk ukur latensi)
export function useEvents(dataStart = 0) {
  const [events, setEvents] = useState([]);
  const [newIds, setNewIds] = useState(new Set());
  const receivedAt = useRef({});
  const firstLoad = useRef(true);

  useEffect(() => {
    firstLoad.current = true;
    const q = query(collection(fs, 'events'), where('ts', '>=', dataStart || 0), orderBy('ts', 'desc'), limit(100));
    const unsub = onSnapshot(q, (snap) => {
      const now = Date.now();
      const fresh = [];
      snap.docChanges().forEach((ch) => {
        if (ch.type === 'added' && !firstLoad.current && !receivedAt.current[ch.doc.id]) {
          receivedAt.current[ch.doc.id] = now;
          fresh.push(ch.doc.id);
        }
      });
      firstLoad.current = false;
      setEvents(snap.docs.map((d) => ({ id: d.id, ...d.data(), receivedAt: receivedAt.current[d.id] })));
      if (fresh.length) {
        beep();
        setNewIds((prev) => new Set([...prev, ...fresh]));
        setTimeout(() => {
          setNewIds((prev) => {
            const n = new Set(prev);
            fresh.forEach((id) => n.delete(id));
            return n;
          });
        }, 6000);
      }
    });
    return unsub;
  }, [dataStart]);

  return { events, newIds };
}

// Memaksa render ulang berkala (untuk status online & "x detik lalu")
export function useTick(ms = 5000) {
  const [, setT] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setT((t) => t + 1), ms);
    return () => clearInterval(id);
  }, [ms]);
}

// Riwayat peringatan untuk rentang tanggal [fromKey, toKey] (yyyy-mm-dd, inklusif).
// Diambil sekali (bukan real-time) supaya hemat kuota; tombol "Muat ulang" memanggil reload().
export function useEventHistory(fromKey, toKey, maxDocs = 3000, minTs = 0) {
  const [state, setState] = useState({ events: [], loading: true, error: null, truncated: false });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setState((s) => ({ ...s, loading: true, error: null }));
    const start = Math.max(dayStart(fromKey), minTs || 0);
    const end = dayStart(addDays(toKey, 1)) - 1;
    const q = query(
      collection(fs, 'events'),
      where('ts', '>=', start),
      where('ts', '<=', end),
      orderBy('ts', 'desc'),
      limit(maxDocs)
    );
    getDocs(q)
      .then((snap) => {
        if (cancelled) return;
        const events = snap.docs.map((d) => ({ id: d.id, ...d.data() }));
        setState({ events, loading: false, error: null, truncated: events.length >= maxDocs });
      })
      .catch((err) => {
        if (!cancelled) setState({ events: [], loading: false, error: err.message, truncated: false });
      });
    return () => { cancelled = true; };
  }, [fromKey, toKey, maxDocs, nonce, minTs]);

  return { ...state, reload: () => setNonce((n) => n + 1) };
}
