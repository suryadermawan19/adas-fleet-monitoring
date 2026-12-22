"""
Perhitungan metrik mata dan mulut dari 68 titik facial landmark (format dlib/iBUG 300-W).

Indeks (0-based):
  Mata kiri  (sisi kanan gambar) : 36-41
  Mata kanan (sisi kiri gambar)  : 42-47
  Bibir dalam                    : 60-67

Kompatibel Python 3.6 (JetPack 4.6).
"""
import math
from collections import deque

LEFT_EYE = list(range(36, 42))
RIGHT_EYE = list(range(42, 48))
INNER_MOUTH = list(range(60, 68))


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def eye_aspect_ratio(eye):
    """
    EAR (Soukupova & Cech, 2016):
        EAR = (|p2-p6| + |p3-p5|) / (2 * |p1-p4|)
    eye: 6 titik (x, y) berurutan p1..p6.
    """
    vertical = _dist(eye[1], eye[5]) + _dist(eye[2], eye[4])
    horizontal = _dist(eye[0], eye[3])
    if horizontal == 0:
        return 0.0
    return vertical / (2.0 * horizontal)


def mouth_aspect_ratio(mouth):
    """
    MAR dari 8 titik bibir dalam (indeks 60-67):
        MAR = (|61-67| + |62-66| + |63-65|) / (2 * |60-64|)
    mouth: 8 titik (x, y) berurutan 60..67.
    """
    vertical = (_dist(mouth[1], mouth[7]) +
                _dist(mouth[2], mouth[6]) +
                _dist(mouth[3], mouth[5]))
    horizontal = _dist(mouth[0], mouth[4])
    if horizontal == 0:
        return 0.0
    return vertical / (2.0 * horizontal)


def compute_ear_mar(points):
    """points: list 68 titik (x, y). Return (ear_rata2, mar)."""
    left = [points[i] for i in LEFT_EYE]
    right = [points[i] for i in RIGHT_EYE]
    mouth = [points[i] for i in INNER_MOUTH]
    ear = (eye_aspect_ratio(left) + eye_aspect_ratio(right)) / 2.0
    mar = mouth_aspect_ratio(mouth)
    return ear, mar


class PerclosTracker(object):
    """
    PERCLOS = proporsi WAKTU mata tertutup dalam jendela waktu tertentu.
    Dihitung berbobot waktu (bukan jumlah frame) agar tidak bergantung pada FPS.
    """

    def __init__(self, window_sec):
        self.window_sec = window_sec
        self.samples = deque()   # (timestamp, closed_bool)

    def update(self, t, closed):
        self.samples.append((t, bool(closed)))
        while self.samples and t - self.samples[0][0] > self.window_sec:
            self.samples.popleft()

    def span(self):
        if len(self.samples) < 2:
            return 0.0
        return self.samples[-1][0] - self.samples[0][0]

    def value(self):
        if len(self.samples) < 2:
            return 0.0
        closed_time = 0.0
        total = 0.0
        items = list(self.samples)
        for i in range(len(items) - 1):
            dt = items[i + 1][0] - items[i][0]
            total += dt
            if items[i][1]:
                closed_time += dt
        if total <= 0:
            return 0.0
        return closed_time / total

    def reset(self):
        self.samples.clear()
