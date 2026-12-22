"""
Pembacaan kamera di thread terpisah: selalu menyimpan frame TERBARU saja,
sehingga pipeline AI tidak pernah memproses frame yang sudah basi (antrean menumpuk).
Bisa juga membaca file video (untuk pengujian), diputar sesuai FPS aslinya.
"""
import threading
import time

import cv2


class CameraStream(object):

    def __init__(self, source, name, width=640, height=480, fps=30, use_mjpg=True, loop_video=True):
        self.name = name
        self.source = source
        self.is_file = isinstance(source, str) and not source.startswith("/dev/video")
        self.loop_video = loop_video
        self.width, self.height, self.fps, self.use_mjpg = width, height, fps, use_mjpg
        self.lock = threading.Lock()
        self.frame = None
        self.frame_id = 0
        self.frame_time = 0.0
        self.running = False
        self.cap = None
        self.ended = False

    def _open(self):
        if self.is_file:
            cap = cv2.VideoCapture(self.source)
        else:
            idx = self.source
            if isinstance(idx, str) and idx.startswith("/dev/video"):
                idx = int(idx.replace("/dev/video", ""))
            cap = cv2.VideoCapture(idx, cv2.CAP_V4L2)
            if self.use_mjpg:
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_FPS, self.fps)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened():
            raise IOError("Kamera '{}' ({}) tidak bisa dibuka".format(self.name, self.source))
        return cap

    def start(self):
        self.cap = self._open()
        self.running = True
        t = threading.Thread(target=self._loop, name="cam-" + self.name, daemon=True)
        t.start()
        return self

    def _loop(self):
        delay = 0.0
        if self.is_file:
            src_fps = self.cap.get(cv2.CAP_PROP_FPS) or 25.0
            delay = 1.0 / max(1.0, src_fps)
        fails = 0
        while self.running:
            t0 = time.time()
            ok, frame = self.cap.read()
            if not ok:
                if self.is_file:
                    if self.loop_video:
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        continue
                    self.ended = True
                    break
                fails += 1
                if fails > 50:
                    print("[KAMERA] {} gagal membaca frame, mencoba membuka ulang...".format(self.name))
                    try:
                        self.cap.release()
                        time.sleep(1.0)
                        self.cap = self._open()
                    except Exception as e:  # noqa
                        print("[KAMERA] {} buka ulang gagal: {}".format(self.name, e))
                        time.sleep(2.0)
                    fails = 0
                time.sleep(0.01)
                continue
            fails = 0
            if frame.shape[1] != self.width:
                frame = cv2.resize(frame, (self.width, self.height))
            with self.lock:
                self.frame = frame
                self.frame_id += 1
                self.frame_time = time.time()
            if delay:
                time.sleep(max(0.0, delay - (time.time() - t0)))

    def read(self, last_id=-1, timeout=1.0):
        """Ambil frame terbaru. Jika last_id diberikan, tunggu sampai ada frame yang lebih baru."""
        end = time.time() + timeout
        while True:
            with self.lock:
                if self.frame is not None and self.frame_id != last_id:
                    return self.frame_id, self.frame.copy(), self.frame_time
            if time.time() > end or self.ended:
                return last_id, None, 0.0
            time.sleep(0.002)

    def stop(self):
        self.running = False
        time.sleep(0.05)
        if self.cap is not None:
            self.cap.release()
