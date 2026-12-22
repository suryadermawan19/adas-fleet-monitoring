# ADAS Jetson: Program Utama

Program yang berjalan di **Jetson Nano 2GB** (JetPack 4.6.x, Python 3.6):

| Bagian | Fungsi |
|---|---|
| Kamera pengemudi | Deteksi wajah (facenet, GPU) → 68 landmark (dlib) → EAR / MAR / PERCLOS → `DROWSY`, `YAWN`, `PERCLOS`, `NO_FACE` |
| Kamera depan | Deteksi objek SSD-MobileNet-v2 (TensorRT) → mobil, motor, bus, truk, orang, sepeda → **FCW** (jarak relatif terlalu dekat) |
| Buzzer | Pola bunyi berbeda per jenis peringatan |
| GPS NEO-6M | Lokasi + kecepatan (UART `/dev/ttyTHS1`) |
| Firebase | Status live tiap 1 dtk, peringatan + snapshot (buffer offline SQLite) |
| Live view | Mode A (Firebase) & mode B (MJPEG + Cloudflare tunnel), aktif hanya saat operator klik |
| Log | `logs/telemetry_*.csv` (FPS, RAM, GPU, suhu), `logs/events_*.csv`, `logs/uploads_*.csv` → bahan Bab 4 |

Format data mengikuti `DATA_CONTRACT.md` di folder dashboard.

---

## 1. Pindahkan folder ini ke Jetson

**Cara A: dari laptop lewat kabel micro-USB / jaringan**
```bash
scp adas-jetson.zip USERNAME@192.168.55.1:~
ssh USERNAME@192.168.55.1
unzip adas-jetson.zip && cd adas-jetson
```
**Cara B:** `git clone` repo ini langsung di Jetson, lalu masuk ke folder `1_jetson_adas`.

Lalu **salin file `.env` dari folder dashboard** ke folder `adas-jetson/` (formatnya sama persis).
Tambahkan baris `VEHICLE_ID=truk01` kalau mau mengganti ID armada.

## 2. Setup (sekali saja, ±2 jam, sebagian besar menunggu kompilasi)

```bash
chmod +x setup_jetson.sh
./setup_jetson.sh deps              # paket dasar
./setup_jetson.sh models            # model wajah & landmark
./setup_jetson.sh cloudflared       # untuk live view mode B
./setup_jetson.sh jetson-inference  # ±40-60 mnt
./setup_jetson.sh dlib              # ±30-60 mnt
./setup_jetson.sh hardware          # izin GPIO & UART, lalu: sudo reboot
./setup_jetson.sh check             # semua harus OK
```
Sebelum kompilasi, aktifkan mode performa: `sudo nvpmodel -m 0 && sudo jetson_clocks`.

## 3. Uji bertahap (urutan PENTING, catat hasil tiap tahap untuk Bab 4)

Buka `jtop` di terminal lain selama pengujian.

| Tahap | Perintah | Yang dicatat |
|---|---|---|
| 1. Kantuk saja | `python3 main.py --display --no-firebase --no-front` | FPS kantuk, RAM |
| 2. Objek saja | `python3 main.py --display --no-firebase --no-driver` | FPS objek, RAM |
| 3. **Keduanya** | `python3 main.py --display --no-firebase` | FPS keduanya, RAM, swap, suhu → **titik keputusan** |
| 4. + Firebase | `python3 main.py --display` | Truk muncul di dashboard, peringatan masuk |
| 5. Live view | Klik ▶ Live view di dashboard | FPS & latensi mode A / B |

**Kalibrasi otomatis (kantuk):** 5 detik pertama setelah wajah terdeteksi, pengemudi cukup melihat ke
depan dengan mata terbuka normal. Program mengukur EAR normal lalu menetapkan ambang = 0,75 × EAR normal
(dibatasi 0,15–0,30). Ini penting untuk pengemudi **berkacamata** (EAR normalnya lebih kecil). Ganti
pengemudi / lepas-pasang kacamata → tekan **k** di jendela video untuk kalibrasi ulang.

Saat pertama kali dijalankan, jetson-inference mengoptimasi model ke TensorRT (**beberapa menit**,
hanya sekali). Tunggu saja.

**Titik keputusan (tahap 3):** jika RAM hampir penuh / swap besar / FPS < 5:
- turunkan resolusi: `CAM_WIDTH = 480`, `CAM_HEIGHT = 360` di `config.py`
- matikan desktop GUI: `sudo systemctl set-default multi-user.target && sudo reboot`
- matikan live view mode B: `--no-mjpeg` (hemat ±50-100 MB)

Uji dengan file video (untuk Bab 4 deteksi objek pada rekaman jalan):
```bash
python3 main.py --no-driver --no-firebase --display --front-cam rekaman_jalan.mp4
```

## 4. Wiring

**Modul buzzer aktif 3 pin (VCC, I/O, GND, "低电平触发" = aktif LOW)**, `BUZZER_ACTIVE_LOW = True`:
```
VCC → Pin 17 (3.3V)   ← JANGAN ke 5V, nanti buzzer tidak bisa dimatikan
I/O → Pin 12 (GPIO)
GND → Pin 14 (GND)
```
(Alternatif rakitan sendiri 2N2222: Pin 12 → 1kΩ → basis; buzzer 5V di kolektor; emitor ke GND;
set `BUZZER_ACTIVE_LOW = False`.)

**LED RGB KY-009** (katoda bersama), `RGB_LED_PINS = (16, 18, 22)`; tiap warna lewat resistor 220–330Ω:
```
R → resistor → Pin 16      G → resistor → Pin 18
B → resistor → Pin 22      − → Pin 20 (GND)
```
Hijau = normal, kuning = menguap / wajah hilang, merah berkedip = kantuk / FCW.
Uji wiring: `python3 -m adas.alerts`
**GPS NEO-6M:**
```
VCC → Pin 1 (3.3V)    GND → Pin 6
TX  → Pin 10 (RX)     RX  → Pin 8 (TX)
```
GPS butuh langit terbuka untuk mendapat fix pertama (bisa 1-5 menit). Saat uji di dalam ruangan,
isi `FALLBACK_LOCATION` di `config.py` supaya armada tetap tampil di peta.

## 5. Opsi perintah

| Opsi | Fungsi |
|---|---|
| `--display` | Tampilkan video (perlu desktop / TV) |
| `--no-driver` / `--no-front` | Matikan salah satu pipeline |
| `--no-firebase` | Jalan offline |
| `--no-gps`, `--no-buzzer` | Matikan GPS / buzzer |
| `--no-mjpeg`, `--no-tunnel` | Matikan live view mode B / hanya lokal |
| `--face-detector dnn` | Pakai OpenCV DNN (CPU) jika facenet bermasalah |
| `--driver-cam X`, `--front-cam Y` | Indeks kamera atau path file video |
| `--duration 300` | Berhenti otomatis setelah 300 dtk (uji terukur) |

## 6. Evaluasi deteksi objek dari rekaman video (Bab 4)

1. Rekam video jalan dengan HP (landscape, HP di dashboard), salin ke Jetson. Pisahkan per kondisi
   (mis. `siang.mp4`, `sore.mp4`, `macet.mp4`).
2. Di Jetson, jalankan per video (memakai model & ambang yang sama dengan sistem):
   ```bash
   python3 tools/eval_video.py siang.mp4 --kondisi siang --interval 2 --max-frames 60
   ```
   Hasil: folder `eval_siang/` (frame beranotasi, `deteksi.csv`, `ringkasan_inferensi.json`, `review.html`).
3. Salin folder `eval_*` ke laptop, buka `review.html` di Chrome/Edge. Untuk tiap frame isi
   **Sebenarnya** (jumlah objek nyata), **Benar** (kotak yang tepat), dan penilaian **FCW**.
   Tombol **✓ Semua benar** mempercepat pengisian. Isian tersimpan otomatis.
4. Klik **⬇ Ekspor CSV**, lalu hitung:
   ```bash
   python tools/hitung_metrik.py review_*.csv
   ```
   Keluar tabel Precision / Recall / F1 per kelas & per kondisi, metrik FCW (akurasi, precision,
   recall, F1) dan waktu inferensi, disimpan ke `metrik_objek.csv` & `metrik_fcw.csv`.

Saran jumlah: 2-3 kondisi × 40-60 frame (±1 jam pengisian). Pastikan ada cukup frame dengan
kendaraan yang benar-benar dekat agar metrik FCW bermakna.

## 7. Autostart (opsional, untuk di mobil)
Lihat petunjuk di `adas-jetson.service`.
