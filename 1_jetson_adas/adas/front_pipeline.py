"""
Pipeline kamera depan:
frame -> detectNet (SSD-MobileNet-v2, TensorRT) -> filter kelas kendaraan/pejalan kaki
-> logika Forward Collision Warning sederhana (objek di zona tengah & cukup besar
   selama >= FCW_MIN_SEC) -> peringatan FCW + event.

Estimasi jarak bersifat RELATIF (berdasarkan ukuran kotak), bukan jarak meter.

Di frame yang sama juga dijalankan deteksi marka jalan (adas/lane.py) untuk peringatan
keluar jalur (LDW). Deteksi marka memakai CPU (Canny + Hough), tidak menambah beban GPU.
"""
import threading
import time

import cv2

import config
from adas import jetson_ai
from adas import lane as lanemod


def is_close(box, frame_w, frame_h):
    """Return True jika objek berada di zona tengah dan ukurannya melewati ambang 'terlalu dekat'."""
    x1, y1, x2, y2 = box
    cx = (x1 + x2) / 2.0 / frame_w
    if not (config.FCW_ZONE_X[0] <= cx <= config.FCW_ZONE_X[1]):
        return False
    h_ratio = (y2 - y1) / float(frame_h)
    a_ratio = (x2 - x1) * (y2 - y1) / float(frame_w * frame_h)
    return h_ratio >= config.FCW_HEIGHT_RATIO or a_ratio >= config.FCW_AREA_RATIO


class FcwLogic(object):
    """State machine FCW berbasis waktu (dipisah agar bisa diuji tanpa GPU)."""

    def __init__(self):
        self.close_since = None
        self.last_alert = -1e9

    def update(self, t, close_obj):
        """close_obj: dict objek terdekat yang memenuhi syarat, atau None. Return dict event / None."""
        if close_obj is None:
            self.close_since = None
            return None
        if self.close_since is None:
            self.close_since = t
        if t - self.close_since >= config.FCW_MIN_SEC and t - self.last_alert >= config.FCW_COOLDOWN_SEC:
            self.last_alert = t
            return {"duration": round(t - self.close_since, 2), "object": close_obj["label"],
                    "confidence": round(close_obj["conf"], 2), "area_ratio": round(close_obj["area_ratio"], 3)}
        return None


class FrontPipeline(threading.Thread):

    def __init__(self, camera, app):
        threading.Thread.__init__(self, name="front-pipeline", daemon=True)
        self.camera = camera
        self.app = app
        self.running = True
        self.fps = 0.0
        self.error = None
        self.lane_enabled = lanemod.C("LANE_ENABLED") and not getattr(app.args, "no_lane", False)
        self.lane_status = None   # {"status": ..., "offset": ...} untuk /live
    def run(self):
        if not jetson_ai.available():
            self.error = "jetson-inference tidak ditemukan"
            print("[OBJEK] jetson-inference tidak ditemukan. Jalankan ./setup_jetson.sh jetson-inference")
            return
        try:
            net = jetson_ai.load_detectnet(config.OBJECT_NETWORK, config.OBJECT_THRESHOLD)
        except Exception as e:  # noqa
            self.error = str(e)
            print("[OBJEK] Gagal memuat model:", e)
            return
        wanted = set(config.FCW_CLASSES)
        fcw = FcwLogic()
        lane_det = lanemod.LaneDetector() if self.lane_enabled else None
        ldw = lanemod.LaneDepartureLogic()
        lane_every = max(1, int(lanemod.C("LANE_EVERY")))
        n = 0
        print("[OBJEK] Siap ({}){}".format(config.OBJECT_NETWORK, ", deteksi jalur aktif" if lane_det else ""))
        last_id, prev = -1, time.time()
        while self.running:
            last_id, frame, _ = self.camera.read(last_id)
            if frame is None:
                continue
            h, w = frame.shape[:2]
            t = time.time()
            n += 1
            lane_ev = None
            if lane_det is not None:
                if n % lane_every == 0:
                    res = lane_det.process(frame, t)   # dijalankan sebelum kotak objek digambar
                    _, _, spd, _, fix, _ = self.app.position()
                    lane_ev = ldw.update(t, res, spd, fix)
                    self.lane_status = {"status": res["status"], "offset": res["offset"],
                                        "departing": bool(ldw.departing)}
            dets = jetson_ai.detect(net, frame, getattr(config, "SERIALIZE_GPU", True))

            closest = None
            for d in dets:
                label = net.GetClassDesc(d.ClassID)
                if label not in wanted:
                    continue
                box = (int(d.Left), int(d.Top), int(d.Right), int(d.Bottom))
                close = is_close(box, w, h)
                area_ratio = (box[2] - box[0]) * (box[3] - box[1]) / float(w * h)
                color = (0, 0, 255) if close else (0, 255, 0)
                cv2.rectangle(frame, box[:2], box[2:], color, 2)
                cv2.putText(frame, "{} {:.2f}".format(label, d.Confidence), (box[0], max(12, box[1] - 4)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
                if close and (closest is None or area_ratio > closest["area_ratio"]):
                    closest = {"label": label, "conf": d.Confidence, "area_ratio": area_ratio}

            ev = fcw.update(t, closest)

            dt = time.time() - prev
            prev = time.time()
            if dt > 0:
                self.fps = 0.9 * self.fps + 0.1 * (1.0 / dt) if self.fps else 1.0 / dt

            if lane_det is not None:
                lane_det.draw(frame, departing=ldw.departing)
            zx1, zx2 = int(config.FCW_ZONE_X[0] * w), int(config.FCW_ZONE_X[1] * w)
            cv2.line(frame, (zx1, int(h * 0.4)), (zx1, h), (0, 255, 255), 1)
            cv2.line(frame, (zx2, int(h * 0.4)), (zx2, h), (0, 255, 255), 1)
            cv2.putText(frame, "FPS {:.1f}".format(self.fps), (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            if closest is not None:
                cv2.putText(frame, "JARAK TERLALU DEKAT!", (8, h - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            elif lane_det is not None and ldw.departing:
                cv2.putText(frame, "KELUAR JALUR!", (8, h - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            self.app.frames.put("front", frame)

            if ev is not None:
                self.app.raise_event("FCW", "front", frame, t, ev)
            if lane_ev is not None:
                self.app.raise_event("LDW", "front", frame, t, lane_ev)

    def stop(self):
        self.running = False
