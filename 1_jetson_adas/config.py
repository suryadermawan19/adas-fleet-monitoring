"""
Konfigurasi program utama ADAS di Jetson Nano.

Kredensial Firebase dibaca dari file .env (formatnya SAMA dengan .env dashboard,
jadi cukup salin file .env dari laptop ke folder ini). Nilai lain diatur di sini.
Semua ambang waktu dalam DETIK (tidak bergantung FPS).
"""

# ======================= Identitas armada =======================
VEHICLE_ID = "truk01"          # bisa ditimpa dengan VEHICLE_ID di .env atau --vehicle
VEHICLE_NAME = "Truk 01"
VEHICLE_PLATE = "B 1234 ADAS"
DRIVER_NAME = "Pengemudi Uji"

# ======================= Kamera =======================
DRIVER_CAM = 0                 # /dev/video0 (bisa diganti path video untuk uji)
FRONT_CAM = 1                  # /dev/video1
CAM_WIDTH = 640
CAM_HEIGHT = 480
CAM_FPS = 30
CAM_USE_MJPG = True            # MJPG wajib agar 2 webcam USB 2.0 muat bandwidth-nya

# ======================= Deteksi kantuk =======================
FACE_DETECTOR = "facenet"      # "facenet" (GPU, jetson-inference) atau "dnn" (OpenCV, CPU)
FACENET_THRESHOLD = 0.5
FACE_CONFIDENCE = 0.6          # untuk detektor "dnn"
MODEL_DIR = "models"
FACE_PROTO = "deploy.prototxt"
FACE_MODEL = "res10_300x300_ssd_iter_140000.caffemodel"
LANDMARK_MODEL = "shape_predictor_68_face_landmarks.dat"

EAR_THRESHOLD = 0.25           # EAR < nilai ini = mata tertutup  (hasil kalibrasi Bab 4)
EYE_CLOSED_SEC = 2.0           # mata tertutup >= 2 dtk -> DROWSY
MAR_THRESHOLD = 0.60           # MAR > nilai ini = mulut terbuka lebar
YAWN_MIN_SEC = 1.5
YAWN_WINDOW_SEC = 60.0
YAWN_COUNT_ALERT = 3
PERCLOS_WINDOW_SEC = 60.0
PERCLOS_THRESHOLD = 0.15
PERCLOS_MIN_SEC = 20.0
NO_FACE_SEC = 3.0
ALERT_COOLDOWN_SEC = 5.0
PERCLOS_COOLDOWN_SEC = 30.0    # PERCLOS berubah lambat -> jangan diulang tiap 5 dtk

# Kalibrasi otomatis per pengemudi (penting untuk pengemudi berkacamata: EAR normalnya lebih kecil)
AUTO_CALIBRATE = True          # 5 dtk pertama: ukur EAR mata terbuka -> ambang = EAR_normal x RATIO
CALIBRATION_SEC = 5.0
CALIBRATION_RATIO = 0.75
EAR_THRESHOLD_MIN = 0.15       # batas aman hasil kalibrasi
EAR_THRESHOLD_MAX = 0.30
EAR_SMOOTH_FRAMES = 3          # rata-rata EAR 3 frame (meredam loncatan landmark akibat pantulan kacamata)
LANDMARK_CLAHE = True          # perbaiki kontras area wajah sebelum landmark (silau / cahaya kurang)

SERIALIZE_GPU = True           # dua pipeline bergantian memakai GPU (lebih stabil di Jetson 2GB)

# ======================= Deteksi objek depan (FCW sederhana) =======================
OBJECT_NETWORK = "ssd-mobilenet-v2"
OBJECT_THRESHOLD = 0.5
FCW_CLASSES = ["person", "bicycle", "car", "motorcycle", "bus", "truck"]
FCW_ZONE_X = (0.30, 0.70)      # pusat kotak objek harus di tengah (30%-70% lebar frame)
FCW_HEIGHT_RATIO = 0.45        # tinggi kotak >= 45% tinggi frame -> dianggap terlalu dekat
FCW_AREA_RATIO = 0.12          # ATAU luas kotak >= 12% luas frame
FCW_MIN_SEC = 0.5              # kondisi harus bertahan >= 0.5 dtk sebelum peringatan
FCW_COOLDOWN_SEC = 5.0

# ======================= Peringatan (buzzer) =======================
BUZZER_PIN = 12                # nomor pin BOARD (fisik) di header 40-pin Jetson
BUZZER_ACTIVE_LOW = True       # modul buzzer 3 pin "低电平触发" = aktif LOW (VCC modul ke 3.3V!)
                               # False jika memakai rangkaian 2N2222 sendiri
RGB_LED_PINS = (16, 18, 22)    # LED RGB KY-009: pin BOARD untuk (R, G, B); None jika tidak dipakai
LED_PIN = None                 # LED satu warna (opsional)
ALERT_ON_NO_FACE = True

# ======================= GPS NEO-6M =======================
GPS_PORT = "/dev/ttyTHS1"      # UART pin 8 (TX) & 10 (RX)
GPS_BAUD = 9600
FALLBACK_LOCATION = None       # mis. (-6.2000, 106.8166) agar tetap tampil di peta saat uji dalam ruangan

# ======================= Firebase & pengiriman data =======================
LIVE_STATUS_INTERVAL = 1.0     # kirim /live tiap 1 dtk
SNAPSHOT_WIDTH = 640
SNAPSHOT_QUALITY = 70
QUEUE_DB = "data/event_queue.sqlite3"   # buffer offline peringatan

# ======================= Live view =======================
# Mode A (Firebase)
STREAM_FPS = 3
STREAM_WIDTH = 320
STREAM_QUALITY = 60
CONTROL_POLL_SEC = 1.0
CONTROL_TIMEOUT_SEC = 30.0     # berhenti kirim jika heartbeat dashboard > 30 dtk
# Mode B (MJPEG + tunnel)
MJPEG_ENABLED = True
MJPEG_PORT = 8080
MJPEG_FPS = 8
MJPEG_WIDTH = 480
MJPEG_QUALITY = 70
TUNNEL_ENABLED = True          # butuh program 'cloudflared' (lihat setup_jetson.sh)
TUNNEL_PUBLISH_SEC = 30

# ======================= Log =======================
LOG_DIR = "logs"
TELEMETRY_INTERVAL = 1.0
