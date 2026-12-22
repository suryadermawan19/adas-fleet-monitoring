import { useEffect, useRef, useState } from 'react';
import { onValue, ref, set } from 'firebase/database';
import { db } from '../firebase';

/*
  Live view on-demand, dua mode:
  - Mode "tunnel" (B): Jetson menjalankan MJPEG server + tunnel, lalu menulis
    /streamInfo/{id} = { url, token, updatedAt }. Dashboard cukup memasang <img src=url>.
  - Mode "firebase" (A): dashboard menulis /control/{id} = { live:true, camera, requestedAt }
    (diperbarui tiap 10 dtk sebagai heartbeat). Jetson mengirim frame JPEG base64 ke
    /stream/{id} = { frame, camera, ts, seq } selama heartbeat masih baru (< 30 dtk).
  Mode "auto" memakai tunnel kalau streamInfo masih segar (< 90 dtk), selain itu Firebase.
*/

const HEARTBEAT_MS = 10000;
const STREAMINFO_FRESH_MS = 90000;

export default function LiveView({ vehicleId, vehicleName, user, onClose }) {
  // Kedua kamera mulai dalam keadaan MATI; operator menyalakan yang dibutuhkan saja (hemat kuota & beban Jetson)
  const [on, setOn] = useState({ driver: false, front: false });
  const [modePref, setModePref] = useState('auto');
  const [info, setInfo] = useState(null);

  useEffect(() => onValue(ref(db, `streamInfo/${vehicleId}`), (s) => setInfo(s.val())), [vehicleId]);
  useEffect(() => setOn({ driver: false, front: false }), [vehicleId]);

  const tunnelReady = !!(info?.url && info?.updatedAt && Date.now() - info.updatedAt < STREAMINFO_FRESH_MS);
  const mode = modePref === 'auto' ? (tunnelReady ? 'tunnel' : 'firebase') : modePref;

  // Mode Firebase hanya bisa mengalirkan satu kamera sekaligus: menyalakan satu mematikan yang lain
  const toggle = (cam) => setOn((prev) => {
    const next = !prev[cam];
    if (mode === 'firebase' && next) return { driver: cam === 'driver', front: cam === 'front' };
    return { ...prev, [cam]: next };
  });
  useEffect(() => {
    if (mode === 'firebase' && on.driver && on.front) setOn({ driver: true, front: false });
  }, [mode]); // eslint-disable-line react-hooks/exhaustive-deps

  const anyOn = on.driver || on.front;

  return (
    <div className="live">
      <div className="live-head">
        <div>
          <strong>Kamera langsung, {vehicleName}</strong>
          <span className="muted small">
            {anyOn ? ` lewat ${mode === 'tunnel' ? 'MJPEG tunnel' : 'Firebase'}` : ' semua kamera mati'}
          </span>
        </div>
        <div className="live-controls">
          <select value={modePref} onChange={(e) => setModePref(e.target.value)} title="Jalur streaming" aria-label="Jalur streaming">
            <option value="auto">Jalur: otomatis</option>
            <option value="tunnel">Jalur: MJPEG tunnel</option>
            <option value="firebase">Jalur: Firebase</option>
          </select>
          <button className="btn small ghost" onClick={onClose}>Tutup</button>
        </div>
      </div>
      <div className="live-grid">
        {[['driver', 'Kamera pengemudi'], ['front', 'Kamera depan']].map(([cam, label]) => (
          <section key={cam} className={`cam-tile ${on[cam] ? 'is-on' : ''}`}>
            <header className="cam-head">
              <span className="cam-name"><span className={`cam-dot ${on[cam] ? 'on' : ''}`} />{label}</span>
              <button
                className={`switch ${on[cam] ? 'on' : ''}`}
                role="switch"
                aria-checked={on[cam]}
                aria-label={`${label} ${on[cam] ? 'menyala' : 'mati'}`}
                onClick={() => toggle(cam)}
              >
                <span className="switch-knob" />
                <span className="switch-text">{on[cam] ? 'Nyala' : 'Mati'}</span>
              </button>
            </header>
            <div className="cam-stage">
              {!on[cam] ? (
                <button className="cam-off" onClick={() => toggle(cam)}>
                  <span className="cam-off-icon" aria-hidden="true" />
                  Kamera mati. Klik untuk menyalakan.
                </button>
              ) : mode === 'tunnel' ? (
                <TunnelStream info={info} camera={cam} ready={tunnelReady} />
              ) : (
                <FirebaseStream vehicleId={vehicleId} camera={cam} user={user} />
              )}
            </div>
          </section>
        ))}
      </div>
      {mode === 'firebase' && (
        <p className="live-note">Jalur Firebase hanya bisa menampilkan satu kamera sekaligus. Jalur MJPEG tunnel bisa keduanya.</p>
      )}
    </div>
  );
}

function TunnelStream({ info, camera, ready }) {
  const [state, setState] = useState('loading');
  const [startedAt, setStartedAt] = useState(Date.now());
  const [firstFrameMs, setFirstFrameMs] = useState(null);

  useEffect(() => {
    setState('loading');
    setStartedAt(Date.now());
    setFirstFrameMs(null);
  }, [camera, info?.url]);

  if (!ready) {
    return <div className="live-empty">Alamat tunnel dari Jetson belum tersedia. Pilih jalur Firebase.</div>;
  }
  const base = info.url.replace(/\/$/, '');
  const src = `${base}/video?cam=${camera}&token=${encodeURIComponent(info.token || '')}`;

  return (
    <div className="live-stage">
      <img
        key={src}
        src={src}
        alt="live"
        onLoad={() => {
          if (state !== 'ok') {
            setState('ok');
            setFirstFrameMs(Date.now() - startedAt);
          }
        }}
        onError={() => setState('error')}
      />
      <div className="live-stats">
        {state === 'loading' && 'Menghubungkan ke Jetson…'}
        {state === 'error' && 'Gagal terhubung. Coba jalur Firebase.'}
        {state === 'ok' && `Terhubung, frame pertama ${(firstFrameMs / 1000).toFixed(2)} dtk`}
      </div>
    </div>
  );
}

function FirebaseStream({ vehicleId, camera, user }) {
  const [frame, setFrame] = useState(null);
  const [fps, setFps] = useState(0);
  const [latency, setLatency] = useState(null);
  const [firstFrameMs, setFirstFrameMs] = useState(null);
  const arrivals = useRef([]);
  const requestedAt = useRef(Date.now());
  const gotFirst = useRef(false);

  // Kirim perintah + heartbeat; hentikan saat ditutup
  useEffect(() => {
    const ctrl = ref(db, `control/${vehicleId}`);
    requestedAt.current = Date.now();
    gotFirst.current = false;
    setFrame(null);
    setFirstFrameMs(null);
    arrivals.current = [];
    const send = () => set(ctrl, { live: true, camera, requestedAt: Date.now(), requestedBy: user.email });
    send();
    const id = setInterval(send, HEARTBEAT_MS);
    return () => {
      clearInterval(id);
      set(ctrl, { live: false, camera, requestedAt: Date.now(), requestedBy: user.email });
    };
  }, [vehicleId, camera, user.email]);

  // Terima frame
  useEffect(() => {
    return onValue(ref(db, `stream/${vehicleId}`), (snap) => {
      const v = snap.val();
      if (!v?.frame || v.camera !== camera || (v.ts && v.ts < requestedAt.current - 2000)) return;
      const now = Date.now();
      if (!gotFirst.current) {
        gotFirst.current = true;
        setFirstFrameMs(now - requestedAt.current);
      }
      arrivals.current = [...arrivals.current.filter((t) => now - t < 5000), now];
      setFps(arrivals.current.length / 5);
      if (v.ts) setLatency(now - v.ts);
      setFrame(v.frame);
    });
  }, [vehicleId, camera]);

  return (
    <div className="live-stage">
      {frame ? (
        <img src={`data:image/jpeg;base64,${frame}`} alt="live" />
      ) : (
        <div className="live-empty">Meminta gambar ke Jetson…</div>
      )}
      <div className="live-stats">
        {fps.toFixed(1)} FPS, latensi {latency === null ? '–' : `${(latency / 1000).toFixed(2)} dtk`}, frame pertama {firstFrameMs === null ? '–' : `${(firstFrameMs / 1000).toFixed(2)} dtk`}
      </div>
    </div>
  );
}
