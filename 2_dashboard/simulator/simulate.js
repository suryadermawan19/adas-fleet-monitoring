/*
  Simulator Jetson untuk menguji dashboard TANPA hardware.

  Meniru 2 armada yang:
  - bergerak di peta & mengirim status ke /live/{id} tiap 2 detik
  - sesekali membuat peringatan (event) + foto snapshot ke Storage & Firestore
  - merespons permintaan live view mode Firebase (/control/{id} -> /stream/{id})

  Format data mengikuti DATA_CONTRACT.md, sama persis dengan yang nanti dikirim Jetson.
  Jalankan: npm run simulate   (berhenti: Ctrl + C)
*/
import 'dotenv/config';
import { initializeApp } from 'firebase/app';
import { getAuth, signInWithEmailAndPassword } from 'firebase/auth';
import { getDatabase, onValue, ref, set, update } from 'firebase/database';
import { addDoc, collection, doc, getFirestore, setDoc } from 'firebase/firestore';
import { getDownloadURL, getStorage, ref as sref, uploadString } from 'firebase/storage';
import { DRIVER_JPEG, FRONT_JPEG } from './assets.js';

const env = process.env;
const config = {
  apiKey: env.VITE_FIREBASE_API_KEY,
  authDomain: env.VITE_FIREBASE_AUTH_DOMAIN,
  databaseURL: env.VITE_FIREBASE_DATABASE_URL,
  projectId: env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: env.VITE_FIREBASE_APP_ID,
};
const missing = Object.entries(config).filter(([, v]) => !v).map(([k]) => k);
if (missing.length || !env.SIM_EMAIL || !env.SIM_PASSWORD) {
  console.error('Isi dulu file .env (lihat .env.example). Kurang:', [...missing, ...(!env.SIM_EMAIL ? ['SIM_EMAIL'] : []), ...(!env.SIM_PASSWORD ? ['SIM_PASSWORD'] : [])].join(', '));
  process.exit(1);
}

const app = initializeApp(config);
const auth = getAuth(app);
const db = getDatabase(app);
const fs = getFirestore(app);
const storage = getStorage(app);

// Rute keliling sekitar Monas, Jakarta
const ROUTE = [
  [-6.17539, 106.82718], [-6.17531, 106.83002], [-6.17861, 106.83112], [-6.18245, 106.83078],
  [-6.18330, 106.82726], [-6.18301, 106.82272], [-6.17964, 106.82121], [-6.17598, 106.82199],
];

const VEHICLES = [
  { id: 'truk01', name: 'Truk 01', plate: 'B 9123 SIM', driverName: 'Budi', offset: 0 },
  { id: 'truk02', name: 'Truk 02', plate: 'B 9456 SIM', driverName: 'Andi', offset: 4 },
];

const EVENT_WEIGHTS = [['DROWSY', 3], ['YAWN', 2], ['PERCLOS', 1], ['NO_FACE', 1], ['FCW', 3]];
const pickEvent = () => {
  const total = EVENT_WEIGHTS.reduce((a, [, w]) => a + w, 0);
  let r = Math.random() * total;
  for (const [t, w] of EVENT_WEIGHTS) { if ((r -= w) <= 0) return t; }
  return 'DROWSY';
};

const lerp = (a, b, t) => a + (b - a) * t;
const rand = (a, b) => a + Math.random() * (b - a);

function makeVehicleState(v) {
  return { ...v, seg: v.offset % ROUTE.length, t: 0, status: 'NORMAL', statusUntil: 0, nextEventAt: Date.now() + rand(8000, 20000), live: null, seq: 0 };
}

async function sendEvent(s, pos) {
  const type = pickEvent();
  const ts = Date.now();
  const id = `${s.id}_${ts}`;
  const camera = type === 'FCW' ? 'front' : 'driver';
  let imageUrl = null;
  try {
    const r = sref(storage, `snapshots/${s.id}/${id}.jpg`);
    await uploadString(r, camera === 'front' ? FRONT_JPEG : DRIVER_JPEG, 'base64', { contentType: 'image/jpeg' });
    imageUrl = await getDownloadURL(r);
  } catch (e) {
    console.warn('  (upload snapshot gagal, event tetap dikirim):', e.code || e.message);
  }
  const details = {};
  if (type === 'DROWSY') details.duration = +rand(2, 4).toFixed(1);
  if (type === 'YAWN') details.yawn_count = 3;
  if (type === 'NO_FACE') details.duration = +rand(3, 6).toFixed(1);
  if (type === 'PERCLOS') details.perclos = +rand(0.15, 0.3).toFixed(2);
  if (type === 'FCW') details.object = Math.random() < 0.5 ? 'car' : 'motorcycle';

  await addDoc(collection(fs, 'events'), {
    vehicleId: s.id, type, ts, lat: pos[0], lng: pos[1], camera, imageUrl, details,
    ear: type === 'DROWSY' ? 0.17 : 0.29, mar: type === 'YAWN' ? 0.72 : 0.3,
    acknowledged: false, source: 'simulator',
  });
  s.status = type;
  s.statusUntil = Date.now() + 6000;
  console.log(`[EVENT] ${s.id} ${type}`);
}

async function tick(s) {
  s.t += 0.25;
  if (s.t >= 1) { s.t = 0; s.seg = (s.seg + 1) % ROUTE.length; }
  const a = ROUTE[s.seg];
  const b = ROUTE[(s.seg + 1) % ROUTE.length];
  const pos = [lerp(a[0], b[0], s.t), lerp(a[1], b[1], s.t)];
  if (s.status !== 'NORMAL' && Date.now() > s.statusUntil) s.status = 'NORMAL';

  if (Date.now() > s.nextEventAt) {
    s.nextEventAt = Date.now() + rand(20000, 45000);
    sendEvent(s, pos).catch((e) => console.error('  event gagal:', e.code || e.message));
  }

  await set(ref(db, `live/${s.id}`), {
    lat: pos[0], lng: pos[1], speed: +rand(20, 55).toFixed(1), heading: 0,
    driverStatus: s.status, online: true,
    fps: { driver: +rand(11, 14).toFixed(1), front: +rand(8, 11).toFixed(1) },
    updatedAt: Date.now(), source: 'simulator',
  });
}

// Live view mode Firebase: kirim frame ±3 FPS selama heartbeat < 30 dtk
function watchControl(s) {
  onValue(ref(db, `control/${s.id}`), (snap) => { s.control = snap.val(); });
  setInterval(async () => {
    const c = s.control;
    if (!c?.live || Date.now() - (c.requestedAt || 0) > 30000) return;
    s.seq += 1;
    await set(ref(db, `stream/${s.id}`), {
      frame: c.camera === 'driver' ? DRIVER_JPEG : FRONT_JPEG,
      camera: c.camera || 'front', ts: Date.now(), seq: s.seq,
    });
  }, 333);
}

async function main() {
  console.log('Login sebagai', env.SIM_EMAIL, '…');
  await signInWithEmailAndPassword(auth, env.SIM_EMAIL, env.SIM_PASSWORD);
  console.log('Login berhasil. Menyiapkan armada simulasi…');

  for (const v of VEHICLES) {
    await setDoc(doc(fs, 'vehicles', v.id), { name: v.name, plate: v.plate, driverName: v.driverName }, { merge: true });
  }
  const states = VEHICLES.map(makeVehicleState);
  states.forEach(watchControl);
  console.log('Simulasi berjalan. Buka dashboard. Tekan Ctrl + C untuk berhenti.');

  setInterval(() => {
    states.forEach((s) => tick(s).catch((e) => console.error('update live gagal:', e.code || e.message)));
  }, 2000);

  const stop = async () => {
    console.log('\nMenghentikan simulasi…');
    await Promise.all(states.map((s) => update(ref(db, `live/${s.id}`), { online: false, updatedAt: Date.now() - 60000 })));
    process.exit(0);
  };
  process.on('SIGINT', stop);
}

main().catch((e) => {
  console.error('Simulator gagal:', e.code || e.message);
  process.exit(1);
});
