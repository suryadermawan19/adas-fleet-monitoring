"""
Pipeline kamera pengemudi:
frame -> deteksi wajah (facenet GPU / OpenCV DNN) -> 68 landmark (dlib) -> EAR/MAR
-> state machine kantuk (DROWSY / YAWN / PERCLOS / NO_FACE) -> peringatan + event.
"""
import os
import statistics
import threading
import time
from collections import deque

import cv2

import config
from adas import jetson_ai
from adas.drowsiness import DrowsinessDetector
from adas.metrics import INNER_MOUTH, LEFT_EYE, RIGHT_EYE, compute_ear_mar


class FaceLandmarker(object):

    def __init__(self, method):
        import dlib
        lm = os.path.join(config.MODEL_DIR, config.LANDMARK_MODEL)
        if not os.path.exists(lm):
            raise IOError("Model landmark tidak ada: {} (jalankan: ./setup_jetson.sh models)".format(lm))
        self.predictor = dlib.shape_predictor(lm)
        self._dlib = dlib
        self.method = method
        self.clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4)) if getattr(config, "LANDMARK_CLAHE", False) else None
        if method == "facenet":
            if not jetson_ai.available():
                raise RuntimeError("jetson-inference tidak ditemukan; pakai --face-detector dnn")
            self.net = jetson_ai.load_detectnet("facenet", config.FACENET_THRESHOLD)
        else:
            proto = os.path.join(config.MODEL_DIR, config.FACE_PROTO)
            model = os.path.join(config.MODEL_DIR, config.FACE_MODEL)
            self.net = cv2.dnn.readNetFromCaffe(proto, model)

    def detect_face(self, frame):
        h, w = frame.shape[:2]
        best, best_area = None, 0
        if self.method == "facenet":
            dets = jetson_ai.detect(self.net, frame, getattr(config, "SERIALIZE_GPU", True))
            for d in dets:
                x1, y1, x2, y2 = int(d.Left), int(d.Top), int(d.Right), int(d.Bottom)
                area = (x2 - x1) * (y2 - y1)
                if area > best_area:
                    best, best_area = (max(0, x1), max(0, y1), min(w - 1, x2), min(h - 1, y2)), area
            return best
        blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 1.0, (300, 300), (104.0, 177.0, 123.0))
        self.net.setInput(blob)
        out = self.net.forward()
        for i in range(out.shape[2]):
            if float(out[0, 0, i, 2]) < config.FACE_CONFIDENCE:
                continue
            x1, y1 = int(max(0, out[0, 0, i, 3] * w)), int(max(0, out[0, 0, i, 4] * h))
            x2, y2 = int(min(w - 1, out[0, 0, i, 5] * w)), int(min(h - 1, out[0, 0, i, 6] * h))
            area = (x2 - x1) * (y2 - y1)
            if area > best_area:
                best, best_area = (x1, y1, x2, y2), area
        return best

    def landmarks(self, frame, box):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self.clahe is not None:
            x1, y1, x2, y2 = box
            if x2 > x1 and y2 > y1:
                gray[y1:y2, x1:x2] = self.clahe.apply(gray[y1:y2, x1:x2])
        shape = self.predictor(gray, self._dlib.rectangle(box[0], box[1], box[2], box[3]))
        return [(shape.part(i).x, shape.part(i).y) for i in range(68)]


def _poly(frame, pts, idx, color):
    p = [pts[i] for i in idx]
    for i in range(len(p)):
        cv2.line(frame, p[i], p[(i + 1) % len(p)], color, 1)


def _text(frame, s, y, color=(255, 255, 255)):
    cv2.putText(frame, s, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
    cv2.putText(frame, s, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)


class EarCalibrator(object):
    """Ukur EAR normal (mata terbuka) pengemudi selama CALIBRATION_SEC lalu tentukan ambang."""

    def __init__(self):
        self.samples = []
        self.t_start = None
        self.done = False
        self.result = None   # (ear_normal, ambang)

    def reset(self):
        self.__init__()

    def add(self, t, ear):
        if self.done:
            return
        if self.t_start is None:
            self.t_start = t
        self.samples.append(ear)
        if t - self.t_start >= config.CALIBRATION_SEC and len(self.samples) >= 10:
            base = statistics.median(self.samples)
            thr = min(config.EAR_THRESHOLD_MAX, max(config.EAR_THRESHOLD_MIN, base * config.CALIBRATION_RATIO))
            self.result = (base, thr)
            self.done = True

    def remaining(self, t):
        return max(0.0, config.CALIBRATION_SEC - (t - self.t_start)) if self.t_start else config.CALIBRATION_SEC


class DriverPipeline(threading.Thread):

    def __init__(self, camera, app):
        threading.Thread.__init__(self, name="driver-pipeline", daemon=True)
        self.camera = camera
        self.app = app
        self.running = True
        self.fps = 0.0
        self.error = None
        self.calibrator = EarCalibrator()
        self.calibrate_requested = bool(getattr(config, "AUTO_CALIBRATE", False))
        self.ear_threshold = config.EAR_THRESHOLD

    def recalibrate(self):
        """Dipanggil dari tombol 'k' di jendela tampilan."""
        self.calibrator.reset()
        self.calibrate_requested = True

    def run(self):
        try:
            lm = FaceLandmarker(self.app.args.face_detector)
        except Exception as e:  # noqa
            self.error = str(e)
            print("[KANTUK] Gagal memuat model:", e)
            return
        det = DrowsinessDetector()
        print("[KANTUK] Siap (detektor wajah: {})".format(self.app.args.face_detector))
        last_id, prev = -1, time.time()
        ear_hist = deque(maxlen=max(1, int(getattr(config, "EAR_SMOOTH_FRAMES", 1))))
        sig_f = sig_w = None
        if getattr(self.app.args, "log_sinyal", False):
            import csv as _csv
            os.makedirs(config.LOG_DIR, exist_ok=True)
            sig_path = os.path.join(config.LOG_DIR, "sinyal_{}.csv".format(time.strftime("%Y%m%d_%H%M%S")))
            sig_f = open(sig_path, "w")
            sig_w = _csv.writer(sig_f)
            sig_w.writerow(["ts_ms", "wajah", "ear_mentah", "ear", "mar", "ambang", "mata_tertutup", "kalibrasi"])
            print("[KANTUK] Sinyal per frame dicatat ke", sig_path)
        if self.calibrate_requested:
            print("[KANTUK] Kalibrasi {} dtk: lihat ke depan, mata terbuka normal".format(config.CALIBRATION_SEC))
        while self.running:
            last_id, frame, _ = self.camera.read(last_id)
            if frame is None:
                continue
            t = time.time()
            box = lm.detect_face(frame)
            if box is not None:
                pts = lm.landmarks(frame, box)
                ear_raw, mar = compute_ear_mar(pts)
                ear_hist.append(ear_raw)
                ear = sum(ear_hist) / len(ear_hist)
                if self.calibrate_requested:
                    self.calibrator.add(t, ear)
                    det.ear, det.mar = ear, mar
                    events = []
                    if self.calibrator.done:
                        base, thr = self.calibrator.result
                        det.ear_threshold = self.ear_threshold = thr
                        self.calibrate_requested = False
                        print("[KANTUK] Kalibrasi selesai: EAR normal {:.3f} -> ambang mata tertutup {:.3f}".format(base, thr))
                else:
                    events = det.update(t, True, ear, mar)
                cv2.rectangle(frame, box[:2], box[2:], (255, 200, 0), 1)
                _poly(frame, pts, LEFT_EYE, (0, 255, 0))
                _poly(frame, pts, RIGHT_EYE, (0, 255, 0))
                _poly(frame, pts, INNER_MOUTH, (0, 200, 255))
            elif self.calibrate_requested:
                events = []
            else:
                events = det.update(t, False)

            if sig_w is not None:
                try:
                    if box is not None:
                        sig_w.writerow([int(t * 1000), 1, round(ear_raw, 4), round(ear, 4), round(mar, 4),
                                        round(det.ear_threshold, 4), int(det.eyes_closed), int(self.calibrate_requested)])
                    else:
                        sig_w.writerow([int(t * 1000), 0, "", "", "", round(det.ear_threshold, 4), "", int(self.calibrate_requested)])
                    sig_f.flush()
                except Exception:  # noqa
                    pass

            dt = time.time() - prev
            prev = time.time()
            if dt > 0:
                self.fps = 0.9 * self.fps + 0.1 * (1.0 / dt) if self.fps else 1.0 / dt

            _text(frame, "FPS {:.1f}".format(self.fps), 18)
            _text(frame, "EAR {:.3f}  MAR {:.3f}".format(det.ear, det.mar), 38,
                  (0, 0, 255) if det.eyes_closed else (0, 255, 0))
            _text(frame, "Mata tertutup {:.1f}s  PERCLOS {:.0%}  ambang {:.2f}".format(
                det.closed_duration, det.perclos.value(), det.ear_threshold), 58)
            if box is None:
                _text(frame, "WAJAH TIDAK TERDETEKSI", 78, (0, 255, 255))
            if self.calibrate_requested:
                _text(frame, "KALIBRASI: lihat ke depan, mata terbuka ({:.0f}s)".format(
                    self.calibrator.remaining(t)), 98, (0, 255, 255))
            status = self.app.status.current()
            if status in ("DROWSY", "YAWN", "PERCLOS", "NO_FACE"):
                cv2.putText(frame, "PERINGATAN: " + status, (8, frame.shape[0] - 14),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            self.app.frames.put("driver", frame)

            for ev in events:
                if ev["type"] == "NO_FACE" and not config.ALERT_ON_NO_FACE:
                    continue
                details = {}
                for k in ("duration", "yawn_count"):
                    if k in ev:
                        details[k] = ev[k]
                if ev["type"] == "PERCLOS":
                    details["perclos"] = ev.get("perclos")
                self.app.raise_event(ev["type"], "driver", frame, ev["timestamp"] / 1000.0,
                                     details, ear=ev.get("ear"), mar=ev.get("mar"))

    def stop(self):
        self.running = False
