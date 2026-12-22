# ADAS Terintegrasi Dashboard

Sistem pemantauan kantuk pengemudi dan deteksi objek kendaraan secara real-time di Jetson Nano 2GB,
terhubung ke dashboard pemantauan armada berbasis web. Kode skripsi Surya Dermawan, Teknik Elektro UMY, 2026.

## Fitur

- **Deteksi kantuk**: mata tertutup, menguap, PERCLOS, dan wajah tidak terdeteksi, dengan kalibrasi otomatis per pengemudi
- **Peringatan jarak dekat (FCW)** dengan SSD-MobileNet-v2 dan TensorRT
- **Peringatan keluar jalur (LDW)** dengan Canny dan Hough
- **Peringatan lokal** lewat buzzer dan LED RGB
- **Dashboard**: peta armada, peringatan dengan foto, kamera langsung, riwayat, dan statistik

## Isi repo

| Folder | Isi |
|---|---|
| [`1_jetson_adas/`](1_jetson_adas/README.md) | Program Jetson Nano (Python 3.6, JetPack 4.6) dan alat evaluasi |
| [`2_dashboard/`](2_dashboard/README.md) | Dashboard (React 18, Vite 5, Firebase) dan simulator armada |

Fungsi setiap berkas ada di [`DAFTAR_KODE.md`](DAFTAR_KODE.md).

## Mulai cepat

```bash
cd 2_dashboard
npm install
cp .env.example .env     # isi dengan konfigurasi Firebase milikmu
npm run dev
```

Untuk Jetson, ikuti [`1_jetson_adas/README.md`](1_jetson_adas/README.md).

## Yang tidak disertakan

Kunci Firebase, akun operator dan perangkat, koordinat lokasi uji, serta data dan rekaman pengujian tidak ada di repo ini.
Email di aturan Firebase ditulis sebagai `EMAIL_OPERATOR` dan `EMAIL_PERANGKAT`. Ganti sebelum deploy.

## Batasan

Sistem ini prototipe penelitian, bukan perangkat keselamatan. Pengujian dilakukan tanpa kendaraan melaju.
Model 68 landmark dlib dilatih dengan dataset iBUG 300-W, yang hanya boleh dipakai untuk keperluan nonkomersial.
