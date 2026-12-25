<div align="center">

# ADAS Fleet Monitoring

**Pemantauan kantuk pengemudi dan deteksi objek kendaraan secara real-time di Jetson Nano, terintegrasi dengan dashboard armada**

![Python](https://img.shields.io/badge/Python-3.6-3776AB?logo=python&logoColor=white)
![Jetson Nano](https://img.shields.io/badge/Jetson_Nano-2GB-76B900?logo=nvidia&logoColor=white)
![TensorRT](https://img.shields.io/badge/TensorRT-8.2-76B900?logo=nvidia&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-5-646CFF?logo=vite&logoColor=white)
![Firebase](https://img.shields.io/badge/Firebase-Backend-DD2C00?logo=firebase&logoColor=white)

**[📖 Guidebook](https://suryadermawan19.github.io/adas-fleet-monitoring/)** · [Fitur](#fitur) · [Arsitektur](#arsitektur) · [Hasil pengujian](#hasil-pengujian) · [Instalasi](#instalasi) · [Keamanan](#keamanan) · [Batasan](#batasan)

</div>

---

## Tentang proyek

Sistem ini menjalankan tiga fungsi *Advanced Driver Assistance System* (ADAS) sekaligus pada satu Jetson Nano 2GB: deteksi kantuk, peringatan jarak dekat, dan peringatan keluar jalur. Pengemudi diperingatkan langsung lewat buzzer dan LED. Operator menerima peringatan yang sama di dashboard web, lengkap dengan foto dan lokasi.

Seluruh inferensi berjalan di perangkat, sehingga peringatan lokal tetap bekerja tanpa internet. Peringatan yang belum terkirim disimpan dalam antrean dan diunggah saat koneksi kembali.

Proyek ini dikembangkan sebagai skripsi di Program Studi Teknik Elektro, Universitas Muhammadiyah Yogyakarta (2026).

## Fitur

### Perangkat di kendaraan

| Fungsi | Metode | Pemicu peringatan |
|---|---|---|
| **Deteksi kantuk** | facenet, 68 landmark dlib, EAR, MAR, PERCLOS | Mata tertutup ≥ 2 detik, menguap 3 kali dalam 60 detik, PERCLOS ≥ 15%, atau wajah tidak terdeteksi ≥ 3 detik |
| **Jarak dekat (FCW)** | SSD-MobileNet-v2 dengan TensorRT | Objek di zona tengah dengan tinggi ≥ 45% atau luas ≥ 12% frame selama ≥ 0,5 detik |
| **Keluar jalur (LDW)** | Canny dan transformasi Hough | Offset dari tengah jalur ≥ 0,6 selama ≥ 1 detik pada kecepatan ≥ 40 km/jam |

- Ambang mata dikalibrasi otomatis untuk setiap pengemudi dalam 5 detik pertama.
- Pola bunyi buzzer dan warna LED berbeda menurut jenis peringatan.
- Semua ambang dapat diatur di [`config.py`](1_jetson_adas/config.py).

### Dashboard operator

- Peta dan status armada secara real-time
- Peringatan masuk dengan foto, lokasi, dan pencatatan tindak lanjut
- Kamera pengemudi dan kamera depan yang aktif hanya saat diminta
- Riwayat dengan filter, ekspor CSV, dan cetak laporan
- Statistik per hari, jam, jenis peringatan, dan armada

## Arsitektur

```mermaid
flowchart LR
    subgraph K["Kendaraan"]
        C1["Kamera pengemudi"] --> D["Deteksi kantuk"]
        C2["Kamera depan"] --> O["Deteksi objek, FCW, LDW"]
        G["GPS NEO-6M"] --> M["Program utama<br/>Jetson Nano 2GB"]
        D --> M
        O --> M
        M --> B["Buzzer dan LED RGB"]
        M --> Q["Antrean offline SQLite"]
    end
    subgraph F["Firebase"]
        R["Realtime Database<br/>status live"]
        S["Firestore dan Storage<br/>peringatan dan foto"]
    end
    M --> R
    Q --> S
    R <--> W["Dashboard React"]
    S <--> W
```

Format data antara Jetson, Firebase, dan dashboard dijelaskan di [`DATA_CONTRACT.md`](2_dashboard/DATA_CONTRACT.md).

## Hasil pengujian

Diukur pada Jetson Nano 2GB dengan semua fungsi berjalan bersamaan, kecuali disebutkan lain.

| Aspek | Hasil |
|---|---|
| Kecepatan deteksi kantuk | 7,5 FPS |
| Kecepatan deteksi objek | 17,2 FPS |
| RAM terpakai rata-rata | 1.881 MB |
| Suhu CPU maksimum | 39,5 °C |
| Respons buzzer pada uji kantuk (median) | 57–66 ms |
| Kejadian sampai tampil di dashboard (median) | 1,12 detik |

| Fungsi | Data uji | Hasil |
|---|---|---|
| Deteksi objek | 8 video jalan, 1.429 objek | Presisi 92,6%, recall 47,9%, F1 63,2% |
| FCW | 282 frame | Akurasi 83,4%, presisi 100%, recall 4,1% |
| Status jalur (LDW) | 282 frame | Akurasi 94,0% |
| Deteksi kantuk | 1 responden, 2 sesi | Akurasi 36,5%. Recall 91,7% tanpa kacamata dan 25% dengan kacamata |

Baca angka ini bersama bagian [Batasan](#batasan).

## Struktur repo

```text
.
├── 1_jetson_adas/          Program Jetson Nano
│   ├── main.py             Program utama
│   ├── config.py           Semua parameter
│   ├── adas/               Modul deteksi, peringatan, GPS, dan Firebase
│   └── tools/              Alat evaluasi dan pengolahan data uji
├── 2_dashboard/            Dashboard operator
│   ├── src/                Aplikasi React
│   ├── simulator/          Simulator dua armada, tanpa perangkat keras
│   └── *.rules             Aturan keamanan Firebase
├── docs/                   Guidebook pemasangan, pengoperasian, dan pengembangan
└── DAFTAR_KODE.md          Fungsi setiap berkas
```

## Instalasi

### Kebutuhan

| Bagian | Kebutuhan |
|---|---|
| Dashboard | Node.js 20 atau lebih baru, dan proyek Firebase dengan Authentication, Realtime Database, Firestore, dan Storage |
| Perangkat | Jetson Nano 2GB dengan JetPack 4.6, dua webcam USB, GPS NEO-6M, modul buzzer aktif, dan LED RGB |

### 1. Dashboard

```bash
git clone https://github.com/suryadermawan19/adas-fleet-monitoring.git
cd adas-fleet-monitoring/2_dashboard
npm install
cp .env.example .env      # isi dengan konfigurasi Firebase milikmu
npm run dev
```

Untuk mencoba dashboard tanpa Jetson, jalankan simulator di terminal kedua:

```bash
npm run simulate
```

Pembuatan akun dan deploy dijelaskan di [panduan dashboard](2_dashboard/README.md).

### 2. Jetson Nano

Salin `.env` yang sama ke folder `1_jetson_adas`, lalu jalankan:

```bash
cd adas-fleet-monitoring/1_jetson_adas
chmod +x setup_jetson.sh
./setup_jetson.sh deps
./setup_jetson.sh models
./setup_jetson.sh cloudflared
./setup_jetson.sh jetson-inference
./setup_jetson.sh dlib
./setup_jetson.sh hardware    # lalu: sudo reboot
./setup_jetson.sh check
python3 main.py --display
```

Pemasangan memakan waktu sekitar 2 jam, sebagian besar untuk kompilasi. Wiring, opsi perintah, dan autostart ada di [panduan Jetson](1_jetson_adas/README.md).

## Keamanan

- Repo ini tidak memuat kunci Firebase, akun, koordinat lokasi uji, atau rekaman pengujian.
- Simpan kredensial hanya di `.env`. File ini sudah dikecualikan oleh `.gitignore`.
- Sebelum deploy, ganti `EMAIL_OPERATOR` dan `EMAIL_PERANGKAT` di file aturan Firebase dengan akunmu. Jangan commit hasilnya ke repo publik.

## Batasan

> [!WARNING]
> Sistem ini adalah prototipe penelitian, bukan perangkat keselamatan bersertifikat.

- Pengujian dilakukan tanpa kendaraan melaju, dengan simulasi kabin dan rekaman video jalan.
- Uji kantuk hanya melibatkan satu responden, sehingga hasilnya tidak dapat digeneralisasi. Akurasinya masih rendah, dan kacamata menurunkan recall.
- Recall FCW rendah karena ambang sistem jauh lebih ketat daripada penilaian manual.
- Video uji tidak memuat kejadian keluar jalur, sehingga recall LDW belum terukur.
- LDW bergantung pada marka yang jelas dan belum terhubung ke lampu sein.

## Kredit

Proyek ini memakai [jetson-inference](https://github.com/dusty-nv/jetson-inference), [dlib](http://dlib.net), [OpenCV](https://opencv.org), [React](https://react.dev), [Leaflet](https://leafletjs.com), dan [OpenStreetMap](https://www.openstreetmap.org). Sebagian video uji berasal dari Udacity (lisensi MIT).

Model 68 landmark dlib dilatih dengan dataset iBUG 300-W, yang hanya boleh dipakai untuk keperluan nonkomersial.

## Penulis

**Surya Dermawan**, Teknik Elektro, Universitas Muhammadiyah Yogyakarta
GitHub: [@suryadermawan19](https://github.com/suryadermawan19)
