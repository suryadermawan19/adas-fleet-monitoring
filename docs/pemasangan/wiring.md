# Rangkai perangkat

::: danger Cabut daya dulu
Matikan Jetson dan cabut kabel dayanya sebelum memasang atau memindahkan kabel. Salah pasang saat menyala bisa merusak Jetson.
:::

![Header 40-pin Jetson Nano beserta pin yang dipakai GPS, buzzer, LED RGB, dan kipas](/gambar/wiring.svg)

Nomor pin di atas adalah **nomor fisik**, sama dengan yang dipakai `config.py`. Pin 1 ditandai dengan angka atau segitiga kecil di papan.

## Tabel sambungan

| Komponen | Kaki | Pin Jetson | Fungsi |
|---|---|---|---|
| GPS NEO-6M | VCC | 1 | 3,3 V |
| | GND | 9 | GND |
| | RX | 8 | Data dari Jetson |
| | TX | 10 | Data ke Jetson |
| Buzzer | VCC | 17 | 3,3 V |
| | I/O | 12 | Kendali |
| | GND | 14 | GND |
| LED RGB | R | 16 | Lewat resistor |
| | G | 18 | Lewat resistor |
| | B | 22 | Lewat resistor |
| | − | 20 | GND |
| Kipas | merah | 4 | 5 V |
| | hitam | 6 | GND |

## Tiga hal yang sering keliru

- **VCC buzzer ke 3,3 V, bukan 5 V.** Modul ini aktif LOW. Kalau diberi 5 V, sinyal 3,3 V dari Jetson tidak cukup untuk mematikannya, sehingga buzzer bunyi terus.
- **TX dan RX GPS disilang.** TX GPS masuk ke RX Jetson (pin 10), RX GPS ke TX Jetson (pin 8).
- **LED butuh resistor.** KY-009 tidak punya resistor bawaan. Pasang 220–330 Ω di tiap kaki R, G, dan B.

## Kamera

Colokkan kamera pengemudi lebih dulu, baru kamera depan. Biasanya urutannya menjadi:

| Kamera | Alamat | Pengaturan di `config.py` |
|---|---|---|
| Pengemudi | `/dev/video0` | `DRIVER_CAM = 0` |
| Depan | `/dev/video1` | `FRONT_CAM = 1` |

Arahkan kamera pengemudi lurus ke wajah. Letakkan kamera depan di tengah dashboard kendaraan dengan garis cakrawala kira-kira di tengah gambar.

::: tip Jauhkan antena GPS
Letakkan modul GPS sejauh mungkin dari Jetson, kabel USB, dan modem, dengan antena menghadap langit. Pada pengujian, GPS sering gagal mendapat sinyal saat berdekatan dengan Jetson. Lihat [masalah GPS](/pengoperasian/masalah#gps-tidak-mendapat-lokasi).
:::
