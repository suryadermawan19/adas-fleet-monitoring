# Memahami kode

Halaman ini menjelaskan letak dan alur kode, supaya kamu tahu file mana yang harus dibuka saat ingin mengubah sesuatu.

## Alur satu peringatan

Contohnya saat mata pengemudi terpejam 2 detik:

1. `adas/camera.py` menyimpan frame terbaru dari webcam.
2. `adas/driver_pipeline.py` mencari wajah dan 68 titik landmark.
3. `adas/metrics.py` menghitung EAR (bukaan mata) dan MAR (bukaan mulut).
4. `adas/drowsiness.py` memutuskan apakah kondisinya sudah termasuk `DROWSY`.
5. `raise_event()` di `main.py` membunyikan buzzer, mencatat log, dan memasukkan peringatan ke antrean.
6. `adas/uploader.py` mengunggah foto ke Storage, lalu dokumen ke koleksi `events` di Firestore.
7. `src/lib/hooks.js` di dashboard menerima dokumen baru dan memperbarui layar.

Semua jenis peringatan melewati `raise_event()`. Karena itu, menambah peringatan baru cukup dengan memanggil fungsi ini. Lihat [tutorialnya](/pengembangan/peringatan-baru).

## Program Jetson

| Ingin mengubah | Buka |
|---|---|
| Ambang, pin, kamera, atau resolusi | `config.py` |
| Aturan kantuk, menguap, dan PERCLOS | `adas/drowsiness.py` |
| Rumus EAR, MAR, dan PERCLOS | `adas/metrics.py` |
| Deteksi wajah dan kalibrasi | `adas/driver_pipeline.py` |
| Deteksi objek dan jarak dekat (FCW) | `adas/front_pipeline.py` |
| Deteksi marka dan keluar jalur (LDW) | `adas/lane.py` |
| Bunyi buzzer dan warna LED | `adas/alerts.py` |
| Pembacaan GPS | `adas/gps.py` |
| Pengiriman data dan antrean offline | `adas/firebase_client.py`, `adas/uploader.py` |
| Video langsung | `adas/livestream.py` |
| Data yang dikirim tiap detik | `live_status_loop()` di `main.py` |

Tiap bagian berjalan di *thread* terpisah, sehingga unggahan yang lambat tidak menghambat deteksi. Dua model memakai GPU bergantian lewat kunci di `adas/jetson_ai.py`. Jangan memuat model langsung dengan `detectNet()` dari dua *thread*, karena program bisa berhenti mendadak. Selalu pakai `load_detectnet()`.

## Dashboard

| Ingin mengubah | Buka |
|---|---|
| Nama, warna, dan penjelasan jenis peringatan | `src/lib/format.js` |
| Pengambilan data dari Firebase | `src/lib/hooks.js` |
| Menu dan susunan halaman | `src/App.jsx` |
| Kartu armada | `src/components/FleetList.jsx` |
| Daftar dan rincian peringatan | `src/components/EventFeed.jsx`, `EventDetail.jsx` |
| Halaman Riwayat dan Statistik | `src/pages/History.jsx`, `Stats.jsx` |
| Tampilan | `src/styles.css` |
| Armada tiruan | `simulator/simulate.js` |

## Letak data

| Data | Tempat | Ditulis oleh |
|---|---|---|
| Status terkini | Realtime Database `/live/{id}` | Jetson, tiap 1 detik |
| Perintah kamera | Realtime Database `/control/{id}` | Dashboard |
| Frame video | Realtime Database `/stream/{id}` | Jetson, saat diminta |
| Alamat video tunnel | Realtime Database `/streamInfo/{id}` | Jetson |
| Peringatan | Firestore `events` | Jetson |
| Data armada | Firestore `vehicles/{id}` | Dashboard, atau Jetson saat pertama kali |
| Pengaturan dashboard | Firestore `settings/dashboard` | Dashboard |
| Foto | Storage `snapshots/{id}/` | Jetson |

Daftar field lengkap ada di [DATA_CONTRACT.md](https://github.com/suryadermawan19/adas-fleet-monitoring/blob/main/2_dashboard/DATA_CONTRACT.md). Perbarui dokumen itu setiap kali format data berubah.
