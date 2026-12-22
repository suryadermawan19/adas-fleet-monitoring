"""
Peringatan keluar jalur (Lane Departure Warning, LDW) dengan computer vision klasik.

Alur per frame (kamera depan):
  1. Perkecil frame (lebar LANE_PROC_WIDTH) -> grayscale -> Gaussian blur
  2. Canny edge detection
  3. Masker trapesium (ROI): hanya area jalan di depan kendaraan
  4. Hough Transform probabilistik -> segmen garis
  5. Pisahkan garis condong kiri (marka kiri) & condong kanan (marka kanan) berdasarkan kemiringan,
     lalu rata-ratakan (bobot = panjang garis) -> satu garis per sisi, dihaluskan antar-frame
  6. Titik tengah jalur di dasar ROI dibandingkan dengan titik tengah kendaraan
     offset = (tengah_kendaraan - tengah_jalur) / (setengah lebar jalur)
       0 = tepat di tengah, -1 = tepat di marka kiri, +1 = tepat di marka kanan
  7. Keputusan (LaneDepartureLogic): |offset| >= LANE_OFFSET_WARN selama >= LANE_MIN_SEC
     dan kecepatan GPS >= LANE_MIN_SPEED_KMH -> peringatan LDW

Semua parameter bisa diubah di config.py (nama LANE_*); jika tidak ada, dipakai nilai bawaan di bawah.
Tidak memakai GPU, sehingga tidak menambah beban model AI yang sudah ada.
"""
import time

import cv2
import numpy as np

try:
    import config
except ImportError:  # pragma: no cover
    config = None


def cfg(name, default):
    return getattr(config, name, default) if config is not None else default


# ---------------- nilai bawaan (bisa ditimpa di config.py) ----------------
DEFAULTS = {
    "LANE_ENABLED": True,
    "LANE_EVERY": 2,              # proses lajur tiap N frame kamera depan
    "LANE_PROC_WIDTH": 320,       # lebar gambar saat diproses (piksel)
    # ROI trapesium dalam pecahan lebar/tinggi frame: (y_atas, y_bawah, x_kiri_atas, x_kanan_atas, x_kiri_bawah, x_kanan_bawah)
    "LANE_ROI": (0.60, 0.95, 0.40, 0.60, 0.05, 0.95),
    "LANE_CANNY": (50, 150),
    "LANE_HOUGH": (20, 20, 40),   # (threshold, minLineLength, maxLineGap) pada lebar LANE_PROC_WIDTH
    "LANE_MIN_SLOPE": 0.4,        # |kemiringan| minimum agar dianggap marka (buang garis mendatar)
    "LANE_CAR_CENTER_X": 0.50,    # posisi tengah kendaraan di gambar (kalibrasi pemasangan kamera)
    "LANE_SMOOTH": 0.6,           # bobot frame lama untuk penghalusan garis (0 = tanpa penghalusan)
    "LANE_HOLD_SEC": 0.6,         # garis terakhir dipakai sebentar bila marka hilang sesaat
    "LANE_OFFSET_WARN": 0.60,     # |offset| >= ini = mendekati / melewati marka
    "LANE_MIN_SEC": 1.0,          # kondisi harus bertahan >= detik ini
    "LANE_MIN_SPEED_KMH": 40.0,   # LDW hanya aktif di atas kecepatan ini (dari GPS)
    "LANE_SPEED_UNKNOWN_OK": True,  # tanpa fix GPS (uji dengan video/di dalam ruangan) tetap aktif
    "LANE_COOLDOWN_SEC": 5.0,
}


def C(name):
    return cfg(name, DEFAULTS[name])


STATUS_TEXT = {"OK": "Di jalur", "LEFT": "Keluar jalur kiri", "RIGHT": "Keluar jalur kanan",
               "NO_LANE": "Marka tidak terlihat"}


class LaneDetector(object):

    def __init__(self):
        self.left = None      # (a, b) untuk x = a*y + b, koordinat frame asli
        self.right = None
        self.left_t = 0.0
        self.right_t = 0.0
        self.lane_width = None   # lebar jalur terakhir di dasar ROI (piksel frame asli)
        self.last = {"status": "NO_LANE", "offset": None, "left": None, "right": None, "roi": None}

    # ---------- langkah 1-4 ----------
    def _segments(self, frame):
        h, w = frame.shape[:2]
        pw = int(C("LANE_PROC_WIDTH"))
        scale = pw / float(w)
        small = cv2.resize(frame, (pw, int(h * scale)))
        sh, sw = small.shape[:2]
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (5, 5), 0)
        lo, hi = C("LANE_CANNY")
        edges = cv2.Canny(gray, lo, hi)
        roi = self.roi_polygon(sw, sh)
        mask = np.zeros_like(edges)
        cv2.fillPoly(mask, [roi], 255)
        edges = cv2.bitwise_and(edges, mask)
        th, min_len, gap = C("LANE_HOUGH")
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, int(th), minLineLength=int(min_len), maxLineGap=int(gap))
        segs = [] if lines is None else [tuple(l[0] / scale) for l in lines]
        return segs

    @staticmethod
    def roi_polygon(w, h):
        yt, yb, xlt, xrt, xlb, xrb = C("LANE_ROI")
        return np.array([[int(xlb * w), int(yb * h)], [int(xlt * w), int(yt * h)],
                         [int(xrt * w), int(yt * h)], [int(xrb * w), int(yb * h)]], dtype=np.int32)

    # ---------- langkah 5 ----------
    def _fit(self, segs, w):
        min_slope = C("LANE_MIN_SLOPE")
        cx = C("LANE_CAR_CENTER_X") * w
        groups = {"left": [], "right": []}
        for x1, y1, x2, y2 in segs:
            if x2 == x1:
                continue
            slope = (y2 - y1) / float(x2 - x1)
            if abs(slope) < min_slope:
                continue
            length = np.hypot(x2 - x1, y2 - y1)
            a = (x2 - x1) / float(y2 - y1)          # x = a*y + b
            b = x1 - a * y1
            mid_x = (x1 + x2) / 2.0
            # marka kiri condong ke kiri-bawah (slope < 0 di koordinat gambar) dan berada di kiri tengah
            if slope < 0 and mid_x < cx * 1.15:
                groups["left"].append((a, b, length))
            elif slope > 0 and mid_x > cx * 0.85:
                groups["right"].append((a, b, length))
        out = {}
        for side, items in groups.items():
            if items:
                wsum = sum(i[2] for i in items)
                out[side] = (sum(i[0] * i[2] for i in items) / wsum, sum(i[1] * i[2] for i in items) / wsum)
        return out

    def _smooth(self, old, new):
        k = C("LANE_SMOOTH")
        if old is None:
            return new
        return (k * old[0] + (1 - k) * new[0], k * old[1] + (1 - k) * new[1])

    # ---------- langkah 6 ----------
    def process(self, frame, t=None):
        t = time.time() if t is None else t
        h, w = frame.shape[:2]
        fit = self._fit(self._segments(frame), w)
        hold = C("LANE_HOLD_SEC")
        if "left" in fit:
            self.left, self.left_t = self._smooth(self.left, fit["left"]), t
        elif t - self.left_t > hold:
            self.left = None
        if "right" in fit:
            self.right, self.right_t = self._smooth(self.right, fit["right"]), t
        elif t - self.right_t > hold:
            self.right = None

        yt, yb = C("LANE_ROI")[0] * h, C("LANE_ROI")[1] * h
        xl = None if self.left is None else self.left[0] * yb + self.left[1]
        xr = None if self.right is None else self.right[0] * yb + self.right[1]
        if xl is not None and xr is not None and xr - xl > 0.15 * w:
            self.lane_width = 0.7 * self.lane_width + 0.3 * (xr - xl) if self.lane_width else (xr - xl)
        elif xl is not None and xr is None and self.lane_width:
            xr = xl + self.lane_width          # satu marka terlihat: perkirakan yang lain dari lebar terakhir
        elif xr is not None and xl is None and self.lane_width:
            xl = xr - self.lane_width
        if xl is None or xr is None or xr - xl <= 0.15 * w:
            res = {"status": "NO_LANE", "offset": None}
        else:
            car = C("LANE_CAR_CENTER_X") * w
            center = (xl + xr) / 2.0
            offset = (car - center) / ((xr - xl) / 2.0)
            warn = C("LANE_OFFSET_WARN")
            # kendaraan bergeser ke kanan (offset > 0) = mendekati marka kanan
            status = "RIGHT" if offset >= warn else "LEFT" if offset <= -warn else "OK"
            res = {"status": status, "offset": round(float(offset), 3)}
        res["left"] = None if self.left is None else self._line_pts(self.left, yt, yb)
        res["right"] = None if self.right is None else self._line_pts(self.right, yt, yb)
        res["roi"] = self.roi_polygon(w, h)
        self.last = res
        return res

    @staticmethod
    def _line_pts(ab, yt, yb):
        a, b = ab
        return (int(a * yb + b), int(yb), int(a * yt + b), int(yt))

    # ---------- gambar di frame ----------
    def draw(self, frame, res=None, departing=False):
        res = res or self.last
        h, w = frame.shape[:2]
        if res.get("left") and res.get("right"):
            l, r = res["left"], res["right"]
            poly = np.array([[l[0], l[1]], [l[2], l[3]], [r[2], r[3]], [r[0], r[1]]], dtype=np.int32)
            overlay = frame.copy()
            cv2.fillPoly(overlay, [poly], (0, 0, 255) if departing else (0, 180, 0))
            cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)
        for side in ("left", "right"):
            if res.get(side):
                p = res[side]
                cv2.line(frame, (p[0], p[1]), (p[2], p[3]), (0, 0, 255) if departing else (0, 255, 255), 3)
        cx = int(C("LANE_CAR_CENTER_X") * w)
        cv2.line(frame, (cx, h - 4), (cx, h - 28), (255, 255, 255), 2)
        txt = STATUS_TEXT.get(res["status"], res["status"])
        if res.get("offset") is not None:
            txt += " ({:+.0f}%)".format(res["offset"] * 100)
        color = (0, 0, 255) if departing else (0, 255, 0) if res["status"] == "OK" else (0, 200, 255)
        cv2.putText(frame, "Jalur: " + txt, (8, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
        cv2.putText(frame, "Jalur: " + txt, (8, 38), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)


class LaneDepartureLogic(object):
    """State machine LDW berbasis waktu (dipisah agar bisa diuji tanpa kamera)."""

    def __init__(self):
        self.since = None
        self.side = None
        self.last_alert = -1e9
        self.departing = False

    def active_for_speed(self, speed_kmh, has_fix):
        if not has_fix:
            return C("LANE_SPEED_UNKNOWN_OK")
        return (speed_kmh or 0.0) >= C("LANE_MIN_SPEED_KMH")

    def update(self, t, res, speed_kmh=None, has_fix=False):
        """Return dict detail event LDW, atau None."""
        if res["status"] not in ("LEFT", "RIGHT") or not self.active_for_speed(speed_kmh, has_fix):
            self.since, self.side, self.departing = None, None, False
            return None
        if self.since is None or self.side != res["status"]:
            self.since, self.side = t, res["status"]
        dur = t - self.since
        self.departing = dur >= C("LANE_MIN_SEC")
        if self.departing and t - self.last_alert >= C("LANE_COOLDOWN_SEC"):
            self.last_alert = t
            return {"side": "kiri" if res["status"] == "LEFT" else "kanan", "offset": res["offset"],
                    "duration": round(dur, 2),
                    "speed_kmh": round(speed_kmh, 1) if (has_fix and speed_kmh is not None) else None}
        return None
