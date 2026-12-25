# Saran fitur berikutnya

Daftar ini diurutkan menurut manfaatnya terhadap kelemahan yang sudah terukur, bukan menurut mana yang paling menarik.

## Prioritas 1: perbaiki yang sudah ada

### Deteksi kantuk untuk pengemudi berkacamata

- **Masalah:** recall hanya 25% saat memakai kacamata, dibanding 91,7% tanpa kacamata.
- **Cara mulai:** rekam sinyal dengan `--log-sinyal`, lalu bandingkan EAR saat terbuka dan terpejam. Coba `CALIBRATION_RATIO` 0,80 dan 0,85.
- **Langkah lanjut:** pakai kamera inframerah untuk mengurangi pantulan, atau latih model kecil yang menilai gambar mata langsung, sebagai pengganti EAR.
- **File:** `config.py`, `adas/driver_pipeline.py`
- **Tingkat:** sedang sampai sulit

### Peringatan jarak yang lebih peka

- **Masalah:** recall FCW hanya 4,1%, karena ambangnya terlalu ketat.
- **Cara mulai:** turunkan `FCW_HEIGHT_RATIO` bertahap, lalu ukur dengan `eval_video.py`.
- **Langkah lanjut:** pakai ambang berbeda untuk tiap kelas, karena motor lebih kecil dari truk pada jarak yang sama. Setelah itu, hitung laju membesarnya kotak untuk memperkirakan waktu menuju tabrakan.
- **File:** `is_close()` dan `FcwLogic` di `adas/front_pipeline.py`
- **Tingkat:** mudah sampai sedang

### GPS yang tidak terganggu Jetson

- **Masalah:** GPS dan Jetson saling memengaruhi, sehingga lokasi sering tidak didapat.
- **Cara mulai:** uji satu dugaan setiap kali: jarak antena, catu daya terpisah, lalu UART. Catat jumlah satelit dan waktu sampai `fix=YA`.
- **Langkah lanjut:** pindahkan GPS ke adaptor USB-UART supaya tidak memakai UART bawaan. Setelah itu cukup ubah `GPS_PORT`, misalnya ke `/dev/ttyUSB0`.
- **File:** `config.py`
- **Tingkat:** mudah

### Pengujian dengan lebih banyak orang

- **Masalah:** hasil kantuk baru berasal dari satu responden, jadi belum bisa digeneralisasi.
- **Cara mulai:** ajak 5–10 orang, dengan dan tanpa kacamata, memakai `sesi_kantuk.py`.
- **Tingkat:** mudah, tetapi butuh waktu

## Prioritas 2: fitur baru

| Fitur | Gambaran | Mulai dari | Tingkat |
|---|---|---|---|
| Kecepatan berlebih | Sudah ada [tutorialnya](/pengembangan/peringatan-baru) | `adas/speed.py` | Mudah |
| Tahan LDW saat sein menyala | Baca sinyal sein lewat GPIO dan *optocoupler*, lalu abaikan LDW | `adas/lane.py` | Sedang |
| Arah kepala | Hitung dari 68 titik landmark untuk membedakan menoleh dan menunduk | `adas/metrics.py` | Sedang |
| Suara instruksi | Ganti buzzer dengan pengeras suara dan rekaman kalimat | `adas/alerts.py` | Mudah |
| Notifikasi ke HP operator | Kirim pesan saat dokumen baru masuk ke `events`, lewat Cloud Functions | Firebase | Sedang |
| Skor pengemudi | Ringkas jumlah peringatan per jam mengemudi | `src/pages/Stats.jsx` | Sedang |
| Banyak operator | Ganti pengecekan email di aturan dengan *custom claims* | `*.rules` | Sedang |

::: danger Jangan sambungkan 12 V kendaraan ke GPIO
Pin Jetson hanya tahan 3,3 V. Sinyal dari kendaraan harus lewat *optocoupler*.
:::

## Prioritas 3: riset lanjutan

- **Model untuk jalan Indonesia.** Recall objek baru 47,9%. Ikuti [tutorial melatih model](/pengembangan/model-sendiri).
- **Perangkat yang lebih baru.** Jetson Nano terikat pada JetPack 4.6 dan Python 3.6. Jetson yang lebih baru punya RAM lebih besar, tetapi `jetson-inference`, dlib, dan GPIO perlu diuji ulang.
- **Uji di kendaraan nyata.** Semua pengujian sejauh ini dilakukan tanpa kendaraan melaju. Mulai dari area tertutup dengan pengemudi yang tidak mengantuk, dan ada pendamping yang memantau sistem.

## Sebelum menambah fitur

Jawab tiga pertanyaan ini lebih dulu:

1. Masalah pengguna mana yang diselesaikan?
2. Angka apa yang akan membuktikan fiturnya berhasil?
3. Apakah RAM dan FPS masih cukup? Cek dengan `ringkas_telemetri.py`.
