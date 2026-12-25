# Arti bunyi dan lampu

## Untuk pengemudi

| Bunyi buzzer | LED | Arti | Yang dilakukan |
|---|---|---|---|
| 1 kali panjang | Merah | Mata terpejam 2 detik, atau mata sering terpejam | Segera menepi dan istirahat |
| 2 kali pendek | Kuning | Menguap 3 kali dalam 1 menit, atau wajah tidak terlihat 3 detik | Lihat ke depan, rencanakan istirahat |
| 4 kali cepat | Merah | Jarak ke depan terlalu dekat | Kurangi kecepatan, jaga jarak |
| 3 kali sedang | Merah | Keluar jalur | Kembali ke tengah jalur |
| Tidak ada | Hijau | Normal | Lanjutkan |

Kalau dua peringatan muncul hampir bersamaan, buzzer hanya membunyikan yang pertama. Keduanya tetap tercatat di dashboard.

## Kapan peringatan muncul

| Nama di dashboard | Kode | Syarat |
|---|---|---|
| Mengantuk | `DROWSY` | Mata terpejam terus selama 2 detik |
| Menguap | `YAWN` | 3 kali menguap dalam 60 detik, masing-masing minimal 1,5 detik |
| Mata sayu | `PERCLOS` | Mata terpejam 15% atau lebih dari 60 detik terakhir |
| Wajah tidak terdeteksi | `NO_FACE` | Wajah tidak terlihat selama 3 detik |
| Jarak dekat | `FCW` | Objek di tengah gambar tampak sangat besar selama 0,5 detik |
| Keluar jalur | `LDW` | Bergeser 60% atau lebih dari tengah jalur selama 1 detik, di atas 40 km/jam |

Jenis yang sama tidak berulang dalam 5 detik. Khusus mata sayu, jedanya 30 detik.

## Batas kemampuan

Pengguna perlu tahu hal-hal ini sebelum mengandalkan peringatan:

- **Tidak ada bunyi bukan berarti aman.** Pada pengujian dengan satu responden, sistem menangkap 91,7% kejadian kantuk tanpa kacamata, tetapi hanya 25% dengan kacamata.
- **Peringatan jarak jarang muncul.** Pada uji video, hanya 4,1% kondisi yang dinilai terlalu dekat memicu FCW. Kamera menilai jarak dari ukuran objek, bukan meter.
- **Keluar jalur butuh marka yang jelas.** Sistem tidak tahu kapan lampu sein menyala, jadi pindah jalur dengan sengaja pun bisa memicu bunyi.
- **Tanpa sinyal GPS, LDW tetap aktif** berapa pun kecepatannya, karena sistem tidak tahu kendaraan sedang pelan.
