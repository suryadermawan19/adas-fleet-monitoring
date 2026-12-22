# Kode Final Sistem ADAS Terintegrasi Dashboard
Surya Dermawan, Teknik Elektro UMY, 2026

Paket ini berisi seluruh kode yang dipakai pada versi final sistem (Jetson update 11, dashboard update 7).
Tidak disertakan: file `.env` (kunci Firebase dan akun perangkat), folder `models/` (diunduh `setup_jetson.sh models`),
`node_modules/`, `dist/`, log, dan data pengujian.
Koordinat lokasi uji tidak disertakan; isi `FALLBACK_LOCATION` di `config.py` dengan lokasimu sendiri bila GPS belum mendapat fix.

## 1. Program Jetson Nano (`1_jetson_adas/`, Python 3.6, JetPack 4.6.6)

| Berkas | Baris | Fungsi |
|---|---|---|
| main.py | 363 | Program utama: membaca konfigurasi dan .env, menjalankan kedua pipeline, GPS, telemetri, pengiriman status /live tiap 1 dtk, `raise_event` (buzzer + log + antrean kirim), opsi baris perintah |
| config.py | 103 | Semua parameter: kamera, ambang EAR/MAR/PERCLOS, kalibrasi, FCW, pin GPIO, GPS, live view, log |
| adas/camera.py | 107 | Membaca webcam atau file video di thread terpisah, selalu menyimpan frame terbaru |
| adas/driver_pipeline.py | 229 | Kamera pengemudi: deteksi wajah (facenet), 68 landmark dlib + CLAHE, kalibrasi EAR 5 dtk, perataan EAR, log sinyal |
| adas/metrics.py | 97 | Rumus EAR, MAR, dan PERCLOS berbobot waktu |
| adas/drowsiness.py | 136 | Logika keputusan DROWSY, YAWN, PERCLOS, NO_FACE beserta jeda ulang |
| adas/front_pipeline.py | 141 | Kamera depan: SSD-MobileNet-v2, filter 6 kelas, zona virtual dan logika FCW, memanggil LDW |
| adas/lane.py | 230 | Deteksi marka (Canny, ROI trapesium, Hough), offset jalur, logika LDW |
| adas/jetson_ai.py | 47 | Memuat detectNet (TensorRT) bergiliran dan inferensi GPU bergantian |
| adas/alerts.py | 155 | Pola bunyi buzzer dan warna LED RGB per jenis peringatan; uji wiring `python3 -m adas.alerts` |
| adas/gps.py | 132 | Membaca NEO-6M lewat UART, parser NMEA RMC dan GGA |
| adas/firebase_client.py | 159 | Akses Firebase lewat REST API: login perangkat, Realtime Database, Firestore, Storage |
| adas/uploader.py | 93 | Antrean SQLite offline, unggah foto + dokumen peringatan, coba ulang otomatis |
| adas/livestream.py | 211 | Kamera langsung mode Firebase dan mode MJPEG + tunnel cloudflared |
| adas/telemetry.py | 83 | Log FPS, RAM, swap, GPU, suhu tiap 1 dtk |
| adas/envfile.py | 19 | Pembaca file .env |
| download_models.py | 59 | Mengunduh model wajah dan landmark dlib |
| setup_jetson.sh | 115 | Instalasi bertahap: paket, model, cloudflared, jetson-inference, dlib, izin GPIO/UART, pengecekan |
| adas-jetson.service | 21 | Layanan systemd untuk autostart |

### Program evaluasi (`1_jetson_adas/tools/`)

| Berkas | Baris | Dipakai untuk |
|---|---|---|
| ringkas_telemetri.py | 73 | Ringkasan beban pemrosesan (Tabel 4.1) |
| eval_video.py | 155 | Menjalankan model pada video uji, membuat halaman penilaian (Tabel 4.2–4.4) |
| review_template.html | 193 | Halaman penilaian manual per frame di peramban |
| hitung_metrik.py | 122 | Menghitung presisi, recall, F1, FCW dari CSV penilaian |
| eval_lane.py | 152 | Evaluasi LDW per frame (Tabel 4.6–4.7) |
| uji_hewan.py | 158 | Uji objek di luar kelas sistem pada video hewan (Tabel 4.5) |
| ringkas_hewan.py | 23 | Menggabungkan hasil uji hewan |
| sesi_kantuk.py | 135 | Pemandu sesi uji kantuk S1–S6, mencatat waktu tiap ulangan |
| analisis_kantuk.py | 170 | Mencocokkan sesi dengan log peringatan: TP/FP/FN/TN, waktu deteksi, waktu buzzer (Tabel 4.8–4.11) |
| analisis_sinyal.py | 122 | Analisis EAR/MAR per frame untuk diagnosis ambang |

## 2. Dashboard pusat kendali (`2_dashboard/`, React 18 + Vite 5, Firebase)

| Berkas | Baris | Fungsi |
|---|---|---|
| src/main.jsx | 11 | Titik masuk aplikasi |
| src/App.jsx | 138 | Kerangka halaman, login, navigasi Pemantauan / Riwayat / Statistik |
| src/firebase.js | 28 | Inisialisasi Firebase dari .env |
| src/lib/hooks.js | 145 | Langganan data real-time (/live, events, settings), pencatatan waktu diterima untuk latensi, batas data resmi |
| src/lib/format.js | 186 | Label, warna, format waktu, CSV, nomor HP, tautan telepon/WhatsApp, bunyi notifikasi |
| src/components/Login.jsx | 43 | Halaman masuk operator |
| src/components/StatsBar.jsx | 42 | Ringkasan armada online, peringatan hari ini, belum ditindaklanjuti, latensi |
| src/components/FleetList.jsx | 67 | Daftar armada, status pengemudi, FPS, tombol kamera langsung |
| src/components/FleetManager.jsx | 146 | Kelola armada: tambah/ubah/hapus, nama dan nomor HP pengemudi |
| src/components/MapView.jsx | 53 | Peta lokasi armada (Leaflet + OpenStreetMap) |
| src/components/LiveView.jsx | 193 | Tampilan kamera langsung mode Firebase dan MJPEG |
| src/components/EventFeed.jsx | 103 | Umpan peringatan terbaru, tindak lanjut, ekspor CSV |
| src/components/EventDetail.jsx | 95 | Detail peringatan: foto, EAR/MAR, latensi, peta, tindak lanjut |
| src/components/ContactDriver.jsx | 16 | Tombol Telepon dan WhatsApp ke pengemudi |
| src/components/DataScope.jsx | 56 | Batas awal data resmi (data lama disembunyikan, tidak dihapus) |
| src/components/PeriodPicker.jsx | 47 | Pemilih periode riwayat/statistik |
| src/components/TypeBadge.jsx | 12 | Label warna jenis peringatan |
| src/components/charts.jsx | 163 | Grafik halaman statistik |
| src/pages/History.jsx | 200 | Halaman riwayat: filter, ekspor CSV, cetak laporan |
| src/pages/Stats.jsx | 201 | Halaman statistik: per hari/jam, jenis, armada, persentase tindak lanjut |
| src/styles.css | 426 | Tampilan |
| simulator/simulate.js, assets.js | 163 | Simulator 2 armada untuk menguji dashboard tanpa Jetson |
| database.rules.json, firestore.rules, storage.rules | 79 | Aturan keamanan Firebase (dibatasi per akun operator dan perangkat) |
| firebase.json | 10 | Konfigurasi Hosting dan rules |
| package.json, vite.config.js, index.html | 46 | Dependensi dan konfigurasi build |
| .env.example | 14 | Contoh isi .env (tanpa nilai) |

## Cara pakai singkat
- Jetson: lihat `1_jetson_adas/README.md` atau Lampiran 5 naskah.
- Dashboard: `npm install`, isi `.env`, `npm run dev` (lokal) atau `npm run build && firebase deploy`.
