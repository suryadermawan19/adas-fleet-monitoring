# Menyalakan dan mematikan

## Sebelum berangkat

1. Bersihkan lensa kedua kamera.
2. Pastikan sumber internet menyala, misalnya hotspot atau modem 4G.
3. Pastikan modul GPS menghadap langit.
4. Colokkan daya Jetson.

Kalau [mode otomatis](/pemasangan/jetson#_7-menyala-otomatis) sudah dipasang, tidak ada tombol yang perlu ditekan. **LED hijau** berarti program sudah berjalan. Deteksi baru mulai setelah model selesai dimuat.

::: info Tanpa internet saat dinyalakan
Program mencoba login beberapa kali lebih dulu, lalu tetap berjalan secara offline. Karena itu, mulai deteksi bisa tertunda sekitar setengah menit atau lebih.
:::

## Kalibrasi mata

Setelah wajah terdeteksi, program mengukur bukaan mata normal selama **5 detik**. Selama itu:

- duduk di posisi mengemudi biasa,
- lihat lurus ke depan,
- buka mata seperti biasa dan jangan menguap.

Kalibrasi harus diulang kalau pengemudi berganti atau kacamata dilepas dan dipasang. Caranya, tekan `k` di jendela video, atau mulai ulang program:

```bash
sudo systemctl restart adas-jetson
```

## Menjalankan manual

Hentikan dulu program otomatis, karena kamera hanya bisa dipakai satu program:

```bash
sudo systemctl stop adas-jetson
cd ~/adas-fleet-monitoring/1_jetson_adas
python3 main.py --display
```

| Opsi | Kegunaan |
|---|---|
| `--display` | Tampilkan video di monitor |
| `--no-driver` | Matikan deteksi kantuk |
| `--no-front` | Matikan deteksi objek dan jalur |
| `--no-lane` | Matikan deteksi keluar jalur saja |
| `--no-firebase` | Jalan tanpa mengirim data |
| `--no-gps`, `--no-buzzer` | Matikan GPS atau buzzer dan LED |
| `--no-mjpeg` | Matikan video tunnel, menghemat RAM |
| `--front-cam video.mp4` | Pakai file video sebagai kamera depan |
| `--duration 300` | Berhenti sendiri setelah 300 detik |
| `--log-sinyal` | Catat EAR dan MAR tiap frame untuk analisis |

Tombol di jendela video: `q` untuk keluar, `k` untuk kalibrasi ulang.

## Mematikan

Jangan langsung mencabut daya, karena kartu microSD bisa rusak. Jalankan:

```bash
sudo shutdown -h now
```

Tunggu sampai lampu daya di papan Jetson padam, baru cabut kabelnya.

## Memantau program

```bash
journalctl -u adas-jetson -f              # lihat log langsung
python3 tools/ringkas_telemetri.py        # ringkasan FPS, RAM, dan suhu
```

Setiap sesi menghasilkan tiga file di folder `logs`: `telemetry_*.csv` (kinerja), `events_*.csv` (peringatan), dan `uploads_*.csv` (pengiriman).
