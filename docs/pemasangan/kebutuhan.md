# Kebutuhan dan cara kerja

Sistem ini terdiri dari dua bagian: **program Jetson** di kendaraan dan **dashboard** di pusat kendali. Keduanya bertukar data lewat Firebase.

![Diagram: kamera dan GPS masuk ke Jetson Nano, hasil deteksi memicu buzzer dan dikirim ke Firebase, lalu dibaca dashboard](/gambar/arsitektur.svg)

Semua deteksi berjalan di Jetson. Kalau internet putus, buzzer dan LED tetap bekerja. Peringatan disimpan di antrean dan dikirim setelah koneksi kembali.

## Perangkat keras

| Komponen | Jumlah | Keterangan |
|---|---|---|
| Jetson Nano 2GB Developer Kit | 1 | Komputer utama |
| Kartu microSD | 1 | 64 GB, kelas UHS-I |
| Webcam USB | 2 | Kamera pengemudi dan kamera depan |
| GPS u-blox NEO-6M | 1 | Lokasi dan kecepatan |
| Modul buzzer aktif 3 pin | 1 | Jenis aktif LOW |
| LED RGB KY-009 | 1 | Katoda bersama |
| Resistor 220–330 Ω | 3 | Satu untuk tiap warna LED |
| Kipas 5 V 2 pin | 1 | Pendingin Jetson |
| Adaptor atau powerbank USB-C 5 V 3 A | 1 | Daya Jetson |
| Koneksi internet | 1 | WiFi, modem 4G, atau hotspot |
| Kabel jumper | secukupnya | |

Hanya ingin mencoba dashboard? Kamu cukup butuh laptop, karena repo ini punya simulator armada.

## Perangkat lunak

| Tempat | Yang dibutuhkan |
|---|---|
| Laptop | [Git](https://git-scm.com), [Node.js](https://nodejs.org) 20 atau lebih baru, Chrome atau Edge |
| Jetson | JetPack 4.6.x (sudah berisi Python 3.6, CUDA, TensorRT, dan OpenCV) |
| Akun | Akun Google untuk Firebase |

## Urutan pemasangan

1. [Siapkan Firebase](/pemasangan/firebase)
2. [Pasang dashboard](/pemasangan/dashboard) dan coba dengan simulator
3. [Rangkai perangkat](/pemasangan/wiring)
4. [Pasang program Jetson](/pemasangan/jetson), sekitar 2 jam karena ada kompilasi

Kerjakan dashboard lebih dulu. Setelah dashboard terbukti jalan dengan simulator, masalah yang muncul berikutnya pasti ada di sisi Jetson.
