# Mengatasi masalah

Mulai dari log, karena penyebabnya hampir selalu tertulis di sana:

```bash
journalctl -u adas-jetson -n 100 --no-pager
```

Untuk pemasangan, jalankan juga `./setup_jetson.sh check`.

## Kamera tidak bisa dibuka

Pesannya: `Kamera 'driver' (0) tidak bisa dibuka`.

1. Penyebab tersering adalah kamera sedang dipakai program otomatis. Jalankan `sudo systemctl stop adas-jetson`.
2. Cek kamera yang terbaca dengan `v4l2-ctl --list-devices`.
3. Kalau nomornya berbeda, ubah `DRIVER_CAM` dan `FRONT_CAM` di `config.py`.
4. Kalau hanya satu kamera yang muncul, cabut lalu pasang lagi USB-nya.

Kalau kedua kamera tertukar, jalankan `python3 main.py --driver-cam 1 --front-cam 0` untuk memastikan, lalu tukar nilainya di `config.py`.

## Armada offline di dashboard

| Pesan di log | Penyebab | Solusi |
|---|---|---|
| `Offline: lanjut tanpa internet` | Tidak ada internet | Cek dengan `ping -c 3 google.com` |
| `Login perangkat gagal: 400` | Email atau kata sandi salah | Cek `SIM_EMAIL` dan `SIM_PASSWORD` di `.env` |
| `File .env belum lengkap` | Ada baris kosong | Isi baris yang disebut |
| `RTDB ... 401` atau `Permission denied` | Akun tidak cocok dengan aturan | Pastikan `EMAIL_PERANGKAT` di aturan sama dengan `SIM_EMAIL`, lalu [deploy ulang](/pemasangan/firebase#_5-pasang-aturan-ke-firebase) |

Kalau log bersih tetapi armada tetap offline, cek jam Jetson dengan `timedatectl`. Kalau jamnya tertinggal lebih dari 15 detik, armada dianggap offline.

## Dashboard kosong setelah login

Tekan `F12` dan buka tab **Console**. Kalau tertulis `permission-denied`, berarti email operator di aturan keamanan tidak sama dengan akun yang dipakai login. Perbaiki aturannya, lalu deploy ulang.

## GPS tidak mendapat lokasi

Hentikan program otomatis lebih dulu, lalu jalankan `python3 -m adas.gps`:

| Hasil | Artinya | Solusi |
|---|---|---|
| `baris=0` | Tidak ada data | Cek kabel TX ke pin 10, VCC, dan GND. Jalankan `./setup_jetson.sh hardware`, lalu reboot |
| Ada baris, `valid=0` | Data rusak | Cek kabel yang longgar dan nilai `GPS_BAUD` |
| Valid, `fix=belum` | Belum dapat satelit | Pindah ke tempat terbuka, tunggu 1–5 menit |

### GPS dan Jetson saling mengganggu

GPS bisa berfungsi saat diuji sendiri, tetapi gagal saat seluruh sistem berjalan. Ada tiga dugaan penyebab, dan belum dipastikan mana yang paling berpengaruh:

1. **Gangguan radio** dari Jetson, kabel USB, dan modem yang terlalu dekat dengan antena GPS.
2. **Daya 3,3 V bersama** yang ikut turun saat beban naik.
3. **UART bersama**, karena `/dev/ttyTHS1` juga dipakai konsol bawaan JetPack kalau `nvgetty` belum dimatikan.

Coba berurutan: jauhkan GPS dari Jetson, matikan `nvgetty` lewat `./setup_jetson.sh hardware`, lalu beri GPS catu daya terpisah dengan GND tetap tersambung ke Jetson.

Sementara GPS bermasalah, isi lokasi cadangan di `config.py` supaya armada tetap tampil di peta. Ganti dengan koordinatmu:

```python
FALLBACK_LOCATION = (-6.2000, 106.8166)
```

Lokasi ini tetap dan tidak mengikuti gerak kendaraan.

## Buzzer bunyi terus atau tidak bunyi

- **Bunyi terus:** biasanya VCC buzzer terpasang ke 5 V, atau jenis modulnya aktif HIGH. Pindahkan ke pin 17. Untuk modul aktif HIGH, ubah `BUZZER_ACTIVE_LOW = False`.
- **Tidak bunyi:** jalankan `python3 -m adas.alerts`. Kalau muncul `GPIO tidak tersedia`, cek bahwa `groups` memuat `gpio`, lalu reboot.

## Program lambat atau berhenti sendiri

1. Lihat pemakaian RAM dan suhu dengan `python3 tools/ringkas_telemetri.py`.
2. Matikan video tunnel dengan `--no-mjpeg`.
3. Matikan tampilan desktop: `sudo systemctl set-default multi-user.target && sudo reboot`. Kembalikan dengan `graphical.target`.
4. Turunkan resolusi di `config.py`: `CAM_WIDTH = 480` dan `CAM_HEIGHT = 360`.
5. Pastikan adaptor benar-benar 5 V 3 A. Daya yang kurang membuat Jetson mati mendadak.

## Kantuk sering salah deteksi

- Ulangi [kalibrasi](/pengoperasian/menyalakan#kalibrasi-mata).
- Pastikan wajah terang dan tidak ada silau di kacamata.
- Pastikan kamera lurus ke wajah, bukan dari samping atau bawah.
- Kalau masih salah, [atur ambangnya](/pengembangan/ambang).
