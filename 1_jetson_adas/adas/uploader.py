"""
Antrean pengiriman peringatan dengan buffer offline (SQLite).

Setiap peringatan disimpan dulu ke SQLite di microSD, lalu dikirim oleh thread terpisah:
  1) upload snapshot ke Storage  2) simpan dokumen ke Firestore 'events'  3) hapus dari antrean.
Jika internet putus, data tetap tersimpan dan dikirim ulang otomatis saat online
(waktu kejadian 'ts' tetap waktu asli di Jetson).
"""
import csv
import json
import os
import queue
import sqlite3
import threading
import time


class EventUploader(threading.Thread):

    def __init__(self, client, vehicle_id, db_path, log_path=None):
        threading.Thread.__init__(self, name="uploader", daemon=True)
        self.client = client
        self.vehicle_id = vehicle_id
        self.db_path = db_path
        self.inbox = queue.Queue()
        self.running = True
        self.pending = 0
        self.log_path = log_path
        d = os.path.dirname(db_path)
        if d and not os.path.isdir(d):
            os.makedirs(d)

    def enqueue(self, event, jpeg_bytes):
        """Dipanggil dari pipeline (thread mana saja)."""
        self.inbox.put((event, jpeg_bytes))

    def _log(self, row):
        if not self.log_path:
            return
        new = not os.path.exists(self.log_path)
        with open(self.log_path, "a") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["event_ts", "type", "uploaded_at", "jetson_to_firebase_ms", "attempts", "image"])
            w.writerow(row)

    def run(self):
        con = sqlite3.connect(self.db_path)
        con.execute("CREATE TABLE IF NOT EXISTS q (id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT, "
                    "image BLOB, attempts INTEGER DEFAULT 0, next_try REAL DEFAULT 0)")
        con.commit()
        while self.running:
            # pindahkan isi inbox ke SQLite
            moved = False
            while True:
                try:
                    ev, img = self.inbox.get_nowait()
                except queue.Empty:
                    break
                con.execute("INSERT INTO q (payload, image) VALUES (?, ?)",
                            (json.dumps(ev), sqlite3.Binary(img) if img else None))
                moved = True
            if moved:
                con.commit()

            self.pending = con.execute("SELECT COUNT(*) FROM q").fetchone()[0]
            row = con.execute("SELECT id, payload, image, attempts FROM q WHERE next_try <= ? ORDER BY id LIMIT 1",
                              (time.time(),)).fetchone()
            if row is None or self.client is None:
                time.sleep(0.2)
                continue

            rid, payload, image, attempts = row
            ev = json.loads(payload)
            try:
                if image:
                    path = "snapshots/{}/{}_{}.jpg".format(self.vehicle_id, ev["type"], ev["ts"])
                    ev["imageUrl"] = self.client.storage_upload(path, bytes(image))
                self.client.fs_add("events", ev)
                con.execute("DELETE FROM q WHERE id = ?", (rid,))
                con.commit()
                now_ms = int(time.time() * 1000)
                print("[KIRIM] {} terkirim ({} ms setelah kejadian)".format(ev["type"], now_ms - ev["ts"]))
                self._log([ev["ts"], ev["type"], now_ms, now_ms - ev["ts"], attempts + 1, "ya" if image else "tidak"])
            except Exception as e:  # noqa
                wait = min(60, 2 ** min(attempts, 6))
                con.execute("UPDATE q SET attempts = attempts + 1, next_try = ? WHERE id = ?", (time.time() + wait, rid))
                con.commit()
                print("[KIRIM] Gagal ({}), dicoba lagi {} dtk. Antrean: {}".format(str(e)[:120], wait, self.pending))
        con.close()

    def stop(self):
        self.running = False
