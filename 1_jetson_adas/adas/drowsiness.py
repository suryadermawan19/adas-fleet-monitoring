"""
State machine deteksi kantuk berbasis waktu.

Input per frame : timestamp, ada_wajah, EAR, MAR
Output per frame: daftar event baru, misalnya
    {"type": "DROWSY", "timestamp": 1727861234567, "ear": 0.18, ...}

Format event ini sengaja dibuat sama dengan dokumen yang nanti dikirim
ke koleksi `events` di Firebase, jadi kode ini bisa dipakai ulang di Jetson.

Tipe event:
  DROWSY   : mata tertutup >= EYE_CLOSED_SEC
  YAWN     : menguap >= YAWN_COUNT_ALERT kali dalam YAWN_WINDOW_SEC
  PERCLOS  : PERCLOS >= PERCLOS_THRESHOLD
  NO_FACE  : wajah tidak terdeteksi >= NO_FACE_SEC (indikasi distraksi/menoleh)
"""
from collections import deque

import config
from adas.metrics import PerclosTracker


class DrowsinessDetector(object):

    def __init__(self, ear_threshold=None, mar_threshold=None):
        self.ear_threshold = ear_threshold if ear_threshold is not None else config.EAR_THRESHOLD
        self.mar_threshold = mar_threshold if mar_threshold is not None else config.MAR_THRESHOLD

        self.perclos = PerclosTracker(config.PERCLOS_WINDOW_SEC)
        self.eye_closed_since = None
        self.mouth_open_since = None
        self.yawn_counted = False
        self.yawn_times = deque()
        self.no_face_since = None
        self.last_alert = {}     # tipe -> timestamp terakhir

        # status terakhir (untuk ditampilkan di layar)
        self.ear = 0.0
        self.mar = 0.0
        self.eyes_closed = False
        self.closed_duration = 0.0

    # ------------------------------------------------------------------
    def _make_event(self, etype, t, **extra):
        last = self.last_alert.get(etype)
        cooldown = getattr(config, "PERCLOS_COOLDOWN_SEC", config.ALERT_COOLDOWN_SEC) \
            if etype == "PERCLOS" else config.ALERT_COOLDOWN_SEC
        if last is not None and t - last < cooldown:
            return None
        self.last_alert[etype] = t
        event = {
            "type": etype,
            "timestamp": int(t * 1000),
            "ear": round(self.ear, 3),
            "mar": round(self.mar, 3),
            "perclos": round(self.perclos.value(), 3),
        }
        event.update(extra)
        return event

    # ------------------------------------------------------------------
    def update(self, t, face_found, ear=None, mar=None):
        """Dipanggil sekali per frame. Return list event baru (bisa kosong)."""
        events = []

        # ---------- Wajah tidak terdeteksi ----------
        if not face_found:
            if self.no_face_since is None:
                self.no_face_since = t
            duration = t - self.no_face_since
            if duration >= config.NO_FACE_SEC:
                ev = self._make_event("NO_FACE", t, duration=round(duration, 2))
                if ev:
                    events.append(ev)
            # status mata/mulut tidak diketahui -> reset timer
            self.eye_closed_since = None
            self.mouth_open_since = None
            self.yawn_counted = False
            self.eyes_closed = False
            self.closed_duration = 0.0
            return events

        self.no_face_since = None
        self.ear = ear
        self.mar = mar

        # ---------- Mata ----------
        self.eyes_closed = ear < self.ear_threshold
        self.perclos.update(t, self.eyes_closed)

        if self.eyes_closed:
            if self.eye_closed_since is None:
                self.eye_closed_since = t
            self.closed_duration = t - self.eye_closed_since
            if self.closed_duration >= config.EYE_CLOSED_SEC:
                ev = self._make_event("DROWSY", t, duration=round(self.closed_duration, 2))
                if ev:
                    events.append(ev)
        else:
            self.eye_closed_since = None
            self.closed_duration = 0.0

        # ---------- Mulut (menguap) ----------
        if mar > self.mar_threshold:
            if self.mouth_open_since is None:
                self.mouth_open_since = t
                self.yawn_counted = False
            if (not self.yawn_counted and
                    t - self.mouth_open_since >= config.YAWN_MIN_SEC):
                self.yawn_counted = True
                self.yawn_times.append(t)
        else:
            self.mouth_open_since = None
            self.yawn_counted = False

        while self.yawn_times and t - self.yawn_times[0] > config.YAWN_WINDOW_SEC:
            self.yawn_times.popleft()

        if len(self.yawn_times) >= config.YAWN_COUNT_ALERT:
            ev = self._make_event("YAWN", t, yawn_count=len(self.yawn_times))
            if ev:
                events.append(ev)
                self.yawn_times.clear()

        # ---------- PERCLOS ----------
        if self.perclos.span() >= config.PERCLOS_MIN_SEC:
            if self.perclos.value() >= config.PERCLOS_THRESHOLD:
                ev = self._make_event("PERCLOS", t)
                if ev:
                    events.append(ev)

        return events

    @property
    def yawn_count(self):
        return len(self.yawn_times)
