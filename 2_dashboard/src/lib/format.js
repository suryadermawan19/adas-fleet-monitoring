// Label, warna, dan helper format yang dipakai di seluruh dashboard.

// Warna per jenis peringatan = palet kategorikal tervalidasi (urutan tetap, aman buta warna).
// Warna mengikuti JENIS, dipakai sama di badge, peta, dan grafik.
export const EVENT_TYPES = {
  DROWSY: { label: 'Mengantuk (mata terpejam)', color: '#2a78d6', short: 'Mengantuk',
    desc: 'Mata terpejam terus-menerus 2 detik atau lebih.' },
  YAWN: { label: 'Menguap berulang', color: '#eb6834', short: 'Menguap',
    desc: 'Menguap 3 kali dalam 1 menit.' },
  PERCLOS: { label: 'Mata sayu (sering terpejam)', color: '#1baf7a', short: 'Mata sayu',
    desc: 'Mata terpejam 15% atau lebih dari waktu 1 menit terakhir (ukuran PERCLOS). Tanda awal kantuk.' },
  NO_FACE: { label: 'Wajah tidak terdeteksi', color: '#eda100', short: 'Wajah tidak terdeteksi',
    desc: 'Wajah pengemudi tidak terlihat kamera 3 detik atau lebih, misalnya menoleh atau menunduk.' },
  FCW: { label: 'Jarak terlalu dekat', color: '#e87ba4', short: 'Jarak dekat',
    desc: 'Kendaraan atau orang di depan terlalu dekat di jalur kendaraan.' },
  LDW: { label: 'Keluar jalur', color: '#008300', short: 'Keluar jalur',
    desc: 'Kendaraan bergeser melewati marka jalur selama 1 detik atau lebih pada kecepatan 40 km/jam ke atas.' },
};
export const TYPE_ORDER = ['DROWSY', 'YAWN', 'PERCLOS', 'NO_FACE', 'FCW', 'LDW'];

export const LANE_STATUS = {
  OK: 'Di jalur', LEFT: 'Mendekati marka kiri', RIGHT: 'Mendekati marka kanan', NO_LANE: 'Marka tidak terlihat',
};

export const STATUS = {
  NORMAL: { label: 'Normal', color: '#16a34a' },
  OFFLINE: { label: 'Offline', color: '#94a3b8' },
};

export function eventInfo(type) {
  return EVENT_TYPES[type] || { label: type || 'Lainnya', color: '#475569', short: type };
}

export function statusInfo(status, online) {
  if (!online) return STATUS.OFFLINE;
  if (!status || status === 'NORMAL') return STATUS.NORMAL;
  const e = EVENT_TYPES[status];
  return e ? { label: e.short, color: e.color } : { label: status, color: '#475569' };
}

// Armada dianggap online kalau update terakhir < 15 detik yang lalu
export const ONLINE_WINDOW_MS = 15000;
export const isOnline = (live) =>
  !!live && live.online !== false && !!live.updatedAt && Date.now() - live.updatedAt < ONLINE_WINDOW_MS;

export function fmtTime(ms) {
  if (!ms) return '-';
  return new Date(ms).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

export function fmtDateTime(ms) {
  if (!ms) return '-';
  return new Date(ms).toLocaleString('id-ID', {
    day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', second: '2-digit',
  });
}

export function fmtAgo(ms) {
  if (!ms) return '-';
  const s = Math.max(0, Math.round((Date.now() - ms) / 1000));
  if (s < 60) return `${s} dtk lalu`;
  if (s < 3600) return `${Math.floor(s / 60)} mnt lalu`;
  return `${Math.floor(s / 3600)} jam lalu`;
}

export function startOfToday() {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  return d.getTime();
}

// Bunyi peringatan singkat di browser (tanpa file audio)
export function beep() {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    const ctx = new Ctx();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'square';
    osc.frequency.value = 880;
    gain.gain.value = 0.05;
    osc.connect(gain).connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 0.25);
    osc.onended = () => ctx.close();
  } catch {
    /* browser memblokir audio: abaikan */
  }
}

export function downloadCsv(filename, rows) {
  const esc = (v) => {
    const s = v === null || v === undefined ? '' : String(v);
    return /[",\n;]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const text = rows.map((r) => r.map(esc).join(',')).join('\n');
  const blob = new Blob(['﻿' + text], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function fmtDate(ms) {
  if (!ms) return '-';
  return new Date(ms).toLocaleDateString('id-ID', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric' });
}

export function fmtFull(ms) {
  if (!ms) return '-';
  return new Date(ms).toLocaleString('id-ID', {
    day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit',
  });
}

export function fmtDuration(ms) {
  if (ms === null || ms === undefined) return '-';
  const s = Math.round(ms / 1000);
  if (s < 60) return `${s} dtk`;
  if (s < 3600) return `${Math.floor(s / 60)} mnt ${s % 60} dtk`;
  return `${Math.floor(s / 3600)} jam ${Math.floor((s % 3600) / 60)} mnt`;
}

// yyyy-mm-dd waktu lokal (untuk input tanggal & pengelompokan per hari)
export function dayKey(ms) {
  const d = new Date(ms);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function dayStart(key) {
  const [y, m, d] = key.split('-').map(Number);
  return new Date(y, m - 1, d, 0, 0, 0, 0).getTime();
}

export function addDays(key, n) {
  const d = new Date(dayStart(key));
  d.setDate(d.getDate() + n);
  return dayKey(d.getTime());
}

// Ringkasan detail kejadian dalam satu kalimat
export function eventDetailText(e) {
  const d = e.details || {};
  const parts = [];
  if (d.side) parts.push(`keluar ke ${d.side}`);
  if (d.offset !== undefined && d.offset !== null) parts.push(`geser ${Math.round(Math.abs(d.offset) * 100)}% dari tengah jalur`);
  if (d.speed_kmh !== undefined && d.speed_kmh !== null) parts.push(`${d.speed_kmh} km/jam`);
  if (d.duration !== undefined) parts.push(`durasi ${d.duration} dtk`);
  if (d.yawn_count !== undefined) parts.push(`${d.yawn_count}× menguap / menit`);
  if (d.perclos !== undefined) parts.push(`mata terpejam ${Math.round(d.perclos * 100)}% dari 1 menit`);
  if (d.object) parts.push(`objek: ${OBJECT_LABEL[d.object] || d.object}`);
  if (d.confidence !== undefined) parts.push(`keyakinan ${Math.round(d.confidence * 100)}%`);
  return parts.join(', ');
}

export const OBJECT_LABEL = {
  person: 'orang', car: 'mobil', motorcycle: 'motor', truck: 'truk', bus: 'bus', bicycle: 'sepeda',
};

export function median(arr) {
  if (!arr.length) return null;
  const s = [...arr].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

// ---- Nomor HP pengemudi ----
// Disimpan dalam format internasional tanpa tanda, mis. "6281234567890".
export function normPhone(raw) {
  let d = String(raw || '').replace(/\D/g, '');
  if (d.startsWith('0')) d = '62' + d.slice(1);
  else if (d.startsWith('8')) d = '62' + d;
  return d;
}
export const isValidPhone = (raw) => /^62\d{8,13}$/.test(normPhone(raw));
export const telLink = (p) => `tel:+${normPhone(p)}`;
export const waLink = (p, text) => `https://wa.me/${normPhone(p)}${text ? `?text=${encodeURIComponent(text)}` : ''}`;
export function fmtPhone(p) {
  const d = normPhone(p);
  if (!d) return '';
  const local = '0' + d.slice(2);
  return local.replace(/^(\d{4})(\d{4})(\d+)$/, '$1-$2-$3');
}
