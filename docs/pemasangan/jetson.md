# Pasang program Jetson

Siapkan waktu sekitar 2 jam. Sebagian besar hanya menunggu kompilasi.

## 1. Pasang JetPack

Kalau Jetson masih kosong, ikuti [panduan resmi NVIDIA untuk Jetson Nano 2GB](https://developer.nvidia.com/embedded/learn/get-started-jetson-nano-2gb-devkit) untuk menulis JetPack 4.6 ke microSD dan membuat akun pertama. Terima tawaran membuat **swap** saat pengaturan awal, karena RAM 2 GB tidak cukup untuk kompilasi.

Setelah Jetson terhubung ke internet, cari alamat IP-nya di terminal Jetson:

```bash
hostname -I
```

Lalu masuk dari laptop. Ganti `USER` dan `IP_JETSON`:

```bash
ssh USER@IP_JETSON
```

## 2. Ambil kode

Di Jetson:

```bash
cd ~
git clone https://github.com/suryadermawan19/adas-fleet-monitoring.git
cd adas-fleet-monitoring/1_jetson_adas
```

## 3. Salin `.env` dari laptop

Jetson memakai file `.env` yang sama dengan dashboard. Dari folder `2_dashboard` **di laptop**:

```bash
scp .env USER@IP_JETSON:~/adas-fleet-monitoring/1_jetson_adas/
```

Lalu tentukan ID armada. Di Jetson:

```bash
echo "" >> .env
echo "VEHICLE_ID=truk01" >> .env
```

Setiap Jetson harus punya `VEHICLE_ID` yang berbeda. Nama, plat, dan pengemudi bisa diisi nanti lewat dashboard.

## 4. Pasang bertahap

Aktifkan mode performa, lalu jalankan satu per satu. Tunggu tiap langkah selesai:

```bash
sudo nvpmodel -m 0 && sudo jetson_clocks
chmod +x setup_jetson.sh
./setup_jetson.sh deps
./setup_jetson.sh models
./setup_jetson.sh cloudflared
./setup_jetson.sh jetson-inference
./setup_jetson.sh dlib
./setup_jetson.sh hardware
sudo reboot
```

| Langkah | Isinya | Perkiraan waktu |
|---|---|---|
| `deps` | Paket dasar | 5–10 menit |
| `models` | Model wajah dan 68 titik landmark | tergantung internet |
| `cloudflared` | Jalur video langsung | 1 menit |
| `jetson-inference` | Kompilasi pustaka deteksi | 40–60 menit |
| `dlib` | Kompilasi pustaka landmark | 30–60 menit |
| `hardware` | Izin GPIO dan UART | 1 menit |

Saat `jetson-inference` menampilkan menu, biarkan pilihan model bawaan dan **lewati** PyTorch.

## 5. Periksa hasilnya

Setelah menyala lagi:

```bash
cd ~/adas-fleet-monitoring/1_jetson_adas
./setup_jetson.sh check
```

Tidak boleh ada baris yang diawali `!!`. Lalu uji komponen:

```bash
python3 -m adas.alerts    # LED merah, hijau, biru, lalu buzzer 2 kali
python3 -m adas.gps       # tunggu fix=YA di tempat terbuka, Ctrl + C untuk berhenti
v4l2-ctl --list-devices   # kedua webcam harus muncul
```

## 6. Jalankan bertahap

Sambungkan monitor ke Jetson, buka terminal **di Jetson**, lalu jalankan berurutan. Tekan `q` di jendela video untuk keluar.

| Tahap | Perintah | Berhasil kalau |
|---|---|---|
| 1. Kantuk | `python3 main.py --display --no-firebase --no-front` | Kotak wajah dan nilai EAR muncul |
| 2. Objek | `python3 main.py --display --no-firebase --no-driver` | Kendaraan dan orang diberi kotak |
| 3. Keduanya | `python3 main.py --display --no-firebase` | Dua video tampil bersamaan |
| 4. Penuh | `python3 main.py --display` | Armada online di dashboard |

Tahap pertama butuh beberapa menit saat baru sekali dijalankan, karena TensorRT mengoptimalkan model. Proses ini hanya terjadi sekali.

::: tip Menjalankan lewat SSH
Untuk menampilkan jendela di monitor Jetson dari sesi SSH, jalankan `export DISPLAY=:0` lebih dulu.
:::

## 7. Menyala otomatis

Supaya program langsung jalan saat Jetson mendapat daya:

```bash
cd ~/adas-fleet-monitoring/1_jetson_adas
sed "s|/home/USERNAME/adas-jetson|$PWD|g; s|USERNAME|$USER|g" adas-jetson.service \
  | sudo tee /etc/systemd/system/adas-jetson.service
sudo systemctl daemon-reload
sudo systemctl enable --now adas-jetson
systemctl status adas-jetson
```

Statusnya harus `active (running)`. Tekan `q` untuk keluar dari tampilan status.

## Memperbarui kode

```bash
cd ~/adas-fleet-monitoring
git stash          # simpan dulu perubahan config.py milikmu
git pull
git stash pop      # kembalikan perubahanmu
sudo systemctl restart adas-jetson
```
