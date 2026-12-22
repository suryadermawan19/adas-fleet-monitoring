"""Import jetson-inference / jetson-utils (nama modul baru maupun lama).

Catatan thread: pembuatan detectNet TIDAK thread-safe (parser JSON model di jetson-inference crash
"Assertion m_type != value_t::object" jika dua model dimuat bersamaan dari dua thread). Karena itu
model dimuat lewat load_detectnet() yang memakai kunci, dan inferensi lewat detect() yang (opsional)
juga dikunci supaya dua pipeline tidak memakai GPU bersamaan.
"""
import threading

_LOAD_LOCK = threading.Lock()
_INFER_LOCK = threading.Lock()
try:
    import jetson_inference as jinf  # noqa
    import jetson_utils as jutils  # noqa
except ImportError:  # versi lama
    try:
        import jetson.inference as jinf  # noqa
        import jetson.utils as jutils  # noqa
    except ImportError:
        jinf = None
        jutils = None


def available():
    return jinf is not None and jutils is not None


def to_cuda(bgr_frame):
    """Konversi frame BGR (numpy, OpenCV) menjadi cudaImage RGB untuk jetson-inference."""
    import cv2
    rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
    return jutils.cudaFromNumpy(rgb)


def load_detectnet(network, threshold):
    """Muat detectNet secara berurutan (aman dipanggil dari beberapa thread)."""
    with _LOAD_LOCK:
        return jinf.detectNet(network, threshold=threshold)


def detect(net, bgr_frame, serialize=True):
    """Jalankan deteksi. serialize=True: satu inferensi GPU pada satu waktu."""
    img = to_cuda(bgr_frame)
    if serialize:
        with _INFER_LOCK:
            return net.Detect(img, overlay="none")
    return net.Detect(img, overlay="none")
