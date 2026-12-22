"""
Program utama ADAS di Jetson Nano 2GB.

Kamera pengemudi -> deteksi kantuk (EAR/MAR/PERCLOS)  ┐
Kamera depan     -> deteksi objek + FCW sederhana     ├-> buzzer + event + snapshot -> Firebase -> Dashboard
GPS NEO-6M       -> lokasi & kecepatan                ┘
Live view on-demand: mode A (Firebase) dan mode B (MJPEG + tunnel).

Contoh:
  python3 main.py --display --no-firebase --no-front        # uji kantuk saja
  python3 main.py --display --no-firebase --no-driver       # uji deteksi objek saja
  python3 main.py --display --no-firebase                   # uji keduanya bersamaan
  python3 main.py                                           # mode penuh (kirim ke dashboard)
  python3 main.py --front-cam rekaman_jalan.mp4 --no-driver --no-firebase   # uji dengan video
"""
import argparse
import csv
import json
import os
import signal
import threading
import time

import cv2

import config
from adas.alerts import Alerter
from adas.camera import CameraStream
from adas.envfile import load_env


class FrameStore(object):
    """Frame terakhir yang sudah diberi anotasi, per kamera (dipakai snapshot & live view)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.frames = {}

    def put(self, name, frame):
        with self.lock:
            self.frames[name] = frame

    def get(self, name):
        with self.lock:
            f = self.frames.get(name)
            return None if f is None else f.copy()


class StatusTracker(object):
    """Status pengemudi yang ditampilkan di dashboard (peringatan terakhir selama 6 dtk)."""

    HOLD_SEC = 6.0

    def __init__(self):
        self.lock = threading.Lock()
        self.status, self.until = "NORMAL", 0.0

    def set(self, s):
        with self.lock:
            self.status, self.until = s, time.time() + self.HOLD_SEC

    def current(self):
        with self.lock:
            return self.status if time.time() < self.until else "NORMAL"


def parse_cam(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return v


class App(object):

    def __init__(self, args):
        self.args = args
        self.frames = FrameStore()
        self.status = StatusTracker()
        self.running = True
        self.driver = self.front = self.gps = self.client = self.uploader = None
        self.control = self.mjpeg = self.tunnel = self.telemetry = None
        self.cams = []
        stamp = time.strftime("%Y%m%d_%H%M%S")
        if not os.path.isdir(config.LOG_DIR):
            os.makedirs(config.LOG_DIR)
        self.event_log = os.path.join(config.LOG_DIR, "events_{}.csv".format(stamp))
        self.upload_log = os.path.join(config.LOG_DIR, "uploads_{}.csv".format(stamp))
        self.telemetry_log = os.path.join(config.LOG_DIR, "telemetry_{}.csv".format(stamp))
        self.alerter = Alerter(config.BUZZER_PIN, config.LED_PIN, enabled=not args.no_buzzer,
                               active_low=getattr(config, "BUZZER_ACTIVE_LOW", False),
                               rgb_pins=getattr(config, "RGB_LED_PINS", None))
        self.log_lock = threading.Lock()

    # ---------------- peringatan & event ----------------
    def raise_event(self, etype, camera, frame, t_detect, details, ear=None, mar=None):
        t_alert = self.alerter.trigger(etype)
        self.status.set(etype)
        lat, lng, _, _, fix, _ = self.position()
        ts = int(t_detect * 1000)
        alert_ms = round((t_alert - t_detect) * 1000, 1)
        print("[EVENT] {} kamera={} detail={} (buzzer +{} ms)".format(etype, camera, details, alert_ms))
        with self.log_lock:
            new = not os.path.exists(self.event_log)
            with open(self.event_log, "a") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["ts_ms", "waktu", "tipe", "kamera", "respon_buzzer_ms", "lat", "lng", "gps_fix", "detail"])
                w.writerow([ts, time.strftime("%H:%M:%S", time.localtime(t_detect)), etype, camera, alert_ms,
                            lat, lng, int(bool(fix)), json.dumps(details)])
        if self.uploader is None:
            return
        snap = frame.copy()
        h, w = snap.shape[:2]
        if w != config.SNAPSHOT_WIDTH:
            snap = cv2.resize(snap, (config.SNAPSHOT_WIDTH, int(h * config.SNAPSHOT_WIDTH / float(w))))
        ok, buf = cv2.imencode(".jpg", snap, [int(cv2.IMWRITE_JPEG_QUALITY), config.SNAPSHOT_QUALITY])
        ev = {"vehicleId": self.vehicle_id, "type": etype, "ts": ts, "camera": camera,
              "details": details, "acknowledged": False, "source": "jetson", "alertLatencyMs": alert_ms}
        if lat is not None:
            ev["lat"], ev["lng"] = lat, lng
        if ear is not None:
            ev["ear"] = float(ear)
        if mar is not None:
            ev["mar"] = float(mar)
        self.uploader.enqueue(ev, buf.tobytes() if ok else None)

    def position(self):
        if self.gps is not None:
            lat, lng, spd, hdg, fix, sats = self.gps.position()
            if fix:
                return lat, lng, spd, hdg, True, sats
        if config.FALLBACK_LOCATION:
            return config.FALLBACK_LOCATION[0], config.FALLBACK_LOCATION[1], 0.0, None, False, 0
        return None, None, 0.0, None, False, 0

    # ---------------- status /live ----------------
    def live_status_loop(self):
        while self.running:
            t0 = time.time()
            lat, lng, spd, hdg, fix, sats = self.position()
            data = {"driverStatus": self.status.current(), "online": True, "updatedAt": int(time.time() * 1000),
                    "speed": round(spd or 0.0, 1), "gpsFix": bool(fix), "satellites": sats,
                    "fps": {"driver": round(self.driver.fps, 1) if self.driver else None,
                            "front": round(self.front.fps, 1) if self.front else None},
                    "lane": self.front.lane_status if self.front else None,
                    "source": "jetson"}
            if lat is not None:
                data["lat"], data["lng"] = lat, lng
            if hdg is not None:
                data["heading"] = hdg
            if self.telemetry is not None and self.telemetry.last:
                data["ramMb"] = self.telemetry.last.get("ram")
                data["tempGpu"] = self.telemetry.last.get("tgpu")
            try:
                self.client.rtdb_put("live/" + self.vehicle_id, data)
                if not getattr(self, "_vehicle_registered", False):
                    self._register_vehicle()   # baru online setelah sempat offline saat menyala
            except Exception as e:  # noqa
                print("[LIVE] Gagal kirim status: {}".format(str(e)[:120]))
            time.sleep(max(0.0, config.LIVE_STATUS_INTERVAL - (time.time() - t0)))

    # ---------------- start / stop ----------------

    def _register_vehicle(self):
        """Buat data armada di Firestore HANYA jika belum ada, supaya nama, plat,
        nama pengemudi, dan no. HP yang diubah lewat dashboard tidak tertimpa saat Jetson menyala."""
        try:
            self.client.fs_set("vehicles", self.vehicle_id, {"name": config.VEHICLE_NAME,
                                                             "plate": config.VEHICLE_PLATE,
                                                             "driverName": config.DRIVER_NAME},
                               merge=False, must_not_exist=True)
            print("[FIREBASE] Armada {} didaftarkan".format(self.vehicle_id))
        except Exception as e:  # noqa
            if "ALREADY_EXISTS" in str(e) or "409" in str(e):
                print("[FIREBASE] Armada {} sudah terdaftar, data dari dashboard dipakai".format(self.vehicle_id))
            else:
                print("[FIREBASE] Gagal menulis data armada: {}".format(str(e)[:120]))
        self._vehicle_registered = True

    def start(self):
        a = self.args
        env = load_env(a.env)
        self.vehicle_id = a.vehicle or env.get("VEHICLE_ID") or config.VEHICLE_ID

        # Firebase
        if not a.no_firebase:
            from adas.firebase_client import FirebaseClient
            need = ["VITE_FIREBASE_API_KEY", "VITE_FIREBASE_DATABASE_URL", "VITE_FIREBASE_PROJECT_ID",
                    "VITE_FIREBASE_STORAGE_BUCKET", "SIM_EMAIL", "SIM_PASSWORD"]
            miss = [k for k in need if not env.get(k)]
            if miss:
                raise SystemExit("File {} belum lengkap: {}".format(a.env, ", ".join(miss)))
            self.client = FirebaseClient(env["VITE_FIREBASE_API_KEY"], env["VITE_FIREBASE_DATABASE_URL"],
                                         env["VITE_FIREBASE_PROJECT_ID"], env["VITE_FIREBASE_STORAGE_BUCKET"],
                                         env["SIM_EMAIL"], env["SIM_PASSWORD"], endpoints=getattr(a, "endpoints", None))
            # Login ke Firebase. Jika internet belum ada (mis. baru menyala, WiFi/4G belum tersambung),
            # program TETAP jalan: deteksi + buzzer bekerja offline, data masuk antrean dan dikirim
            # otomatis begitu koneksi tersedia.
            online = False
            for attempt in range(6):
                try:
                    self.client.token()
                    online = True
                    break
                except Exception as e:  # noqa
                    print("[FIREBASE] Belum bisa login ({}), coba lagi {}/6 ...".format(str(e)[:80], attempt + 1))
                    time.sleep(5)
            if online:
                print("[FIREBASE] Login perangkat berhasil ({})".format(env["SIM_EMAIL"]))
                self._register_vehicle()
            else:
                print("[FIREBASE] Offline: lanjut tanpa internet, data dikirim saat koneksi tersedia")
            from adas.uploader import EventUploader
            self.uploader = EventUploader(self.client, self.vehicle_id, config.QUEUE_DB, self.upload_log)
            self.uploader.start()

        # Kamera + pipeline
        if not a.no_driver:
            from adas.driver_pipeline import DriverPipeline
            cam = CameraStream(parse_cam(a.driver_cam), "driver", config.CAM_WIDTH, config.CAM_HEIGHT,
                               config.CAM_FPS, config.CAM_USE_MJPG).start()
            self.cams.append(cam)
            self.driver = DriverPipeline(cam, self)
            self.driver.start()
        if not a.no_front:
            from adas.front_pipeline import FrontPipeline
            cam = CameraStream(parse_cam(a.front_cam), "front", config.CAM_WIDTH, config.CAM_HEIGHT,
                               config.CAM_FPS, config.CAM_USE_MJPG).start()
            self.cams.append(cam)
            self.front = FrontPipeline(cam, self)
            self.front.start()

        # GPS
        if not a.no_gps:
            from adas.gps import GpsReader
            self.gps = GpsReader(config.GPS_PORT, config.GPS_BAUD)
            self.gps.start()

        # Live status + live view
        if self.client is not None:
            threading.Thread(target=self.live_status_loop, name="live-status", daemon=True).start()
            from adas.livestream import ControlWatcher
            self.control = ControlWatcher(self.client, self.vehicle_id, self.frames)
            self.control.start()
        if config.MJPEG_ENABLED and not a.no_mjpeg:
            from adas.livestream import MjpegServer, TunnelManager, new_token
            token = new_token()
            self.mjpeg = MjpegServer(self.frames, config.MJPEG_PORT, token)
            self.mjpeg.start()
            print("[LIVE-B] MJPEG lokal: http://<ip-jetson>:{}/video?cam=front&token={}".format(config.MJPEG_PORT, token))
            if config.TUNNEL_ENABLED and not a.no_tunnel and self.client is not None:
                self.tunnel = TunnelManager(self.client, self.vehicle_id, config.MJPEG_PORT, token)
                self.tunnel.start()

        from adas.telemetry import Telemetry
        self.telemetry = Telemetry(self, self.telemetry_log)
        self.telemetry.start()
        print("[INFO] Armada: {} | Log: {}".format(self.vehicle_id, config.LOG_DIR))

    def stop(self):
        self.running = False
        for comp in (self.driver, self.front, self.gps, self.control, self.tunnel, self.telemetry):
            if comp is not None:
                comp.stop()
        if self.mjpeg is not None:
            self.mjpeg.stop()
        if self.uploader is not None:
            deadline = time.time() + 5
            while self.uploader.pending and time.time() < deadline:
                time.sleep(0.2)
            self.uploader.stop()
        if self.client is not None:
            try:
                self.client.rtdb_patch("live/" + self.vehicle_id, {"online": False})
                self.client.rtdb_put("control/" + self.vehicle_id, None)
            except Exception:  # noqa
                pass
        for c in self.cams:
            c.stop()
        self.alerter.cleanup()

    def display_loop(self):
        blank = None
        while self.running:
            views = [self.frames.get(n) for n in ("driver", "front")]
            views = [v for v in views if v is not None]
            if views:
                h = 360
                views = [cv2.resize(v, (int(v.shape[1] * h / float(v.shape[0])), h)) for v in views]
                cv2.imshow("ADAS Jetson (q = keluar)", cv2.hconcat(views) if len(views) > 1 else views[0])
            elif blank is None:
                blank = True
            key = cv2.waitKey(30) & 0xFF
            if key in (ord("q"), ord("Q")):
                break
            if key in (ord("k"), ord("K")) and self.driver is not None:
                print("[KANTUK] Kalibrasi ulang diminta")
                self.driver.recalibrate()
            if self.args.duration and time.time() - self.t_start > self.args.duration:
                break
        cv2.destroyAllWindows()


def main():
    p = argparse.ArgumentParser(description="Program utama ADAS Jetson")
    p.add_argument("--driver-cam", default=str(config.DRIVER_CAM), help="indeks kamera atau path video")
    p.add_argument("--front-cam", default=str(config.FRONT_CAM), help="indeks kamera atau path video")
    p.add_argument("--vehicle", default=None, help="ID armada (default dari .env / config)")
    p.add_argument("--env", default=".env", help="path file .env")
    p.add_argument("--face-detector", default=config.FACE_DETECTOR, choices=["facenet", "dnn"])
    p.add_argument("--display", action="store_true", help="tampilkan jendela video (butuh desktop/monitor)")
    p.add_argument("--no-driver", action="store_true", help="matikan pipeline kantuk")
    p.add_argument("--no-lane", action="store_true", help="matikan deteksi keluar jalur (LDW)")
    p.add_argument("--no-front", action="store_true", help="matikan pipeline deteksi objek")
    p.add_argument("--no-firebase", action="store_true", help="jalan offline tanpa kirim data")
    p.add_argument("--no-gps", action="store_true")
    p.add_argument("--no-buzzer", action="store_true")
    p.add_argument("--no-mjpeg", action="store_true", help="matikan live view mode B")
    p.add_argument("--no-tunnel", action="store_true", help="MJPEG hanya di jaringan lokal")
    p.add_argument("--log-sinyal", action="store_true", help="catat EAR/MAR per frame ke logs/sinyal_*.csv (analisis ambang)")
    p.add_argument("--duration", type=float, default=0, help="berhenti otomatis setelah N detik (uji)")
    args = p.parse_args()

    app = App(args)
    app.t_start = time.time()
    stop_flag = {"stop": False}

    def on_signal(*_):
        stop_flag["stop"] = True
        app.running = False

    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)

    try:
        app.start()
        if args.display:
            app.display_loop()
        else:
            print("[INFO] Berjalan tanpa tampilan. Tekan Ctrl + C untuk berhenti.")
            last = 0
            while not stop_flag["stop"]:
                time.sleep(0.5)
                if args.duration and time.time() - app.t_start > args.duration:
                    break
                if time.time() - last > 10 and app.telemetry and app.telemetry.last:
                    last = time.time()
                    t = app.telemetry.last
                    print("[STAT] FPS kantuk={} objek={} | RAM={} MB swap={} MB | GPU={}% | suhu GPU={}C | antrean={}"
                          .format(t["fps_driver"], t["fps_front"], t["ram"], t["swap"], t["gpu"], t["tgpu"], t["queue"]))
                for comp, name in ((app.driver, "kantuk"), (app.front, "objek")):
                    if comp is not None and comp.error:
                        print("[ERROR] Pipeline {} berhenti: {}".format(name, comp.error))
                        comp.error = None
    finally:
        print("\n[INFO] Menghentikan program...")
        app.stop()
        print("[INFO] Selesai. Log tersimpan di folder '{}'".format(config.LOG_DIR))


if __name__ == "__main__":
    main()
