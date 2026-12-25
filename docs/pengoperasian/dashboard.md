# Memakai dashboard

Buka alamat dashboard, lalu masuk dengan akun **operator**. Ada tiga halaman: Pemantauan, Riwayat, dan Statistik.

## Pemantauan

| Bagian | Isinya |
|---|---|
| Kartu di atas | Jumlah armada online, peringatan hari ini, yang belum ditindaklanjuti, dan median latensi |
| Kiri | Daftar armada, status pengemudi, kecepatan, FPS, dan status jalur |
| Tengah | Peta lokasi dan kamera langsung |
| Kanan | Peringatan masuk |

Armada dianggap **offline** kalau tidak mengirim data selama 15 detik.

### Menangani peringatan

1. Dashboard berbunyi dan peringatan baru muncul di kanan.
2. Klik peringatan untuk melihat foto, waktu, dan lokasinya.
3. Pastikan dari foto bahwa peringatannya benar.
4. Hubungi pengemudi dengan tombol **Telepon** atau **WhatsApp**.
5. Klik **Tandai sudah ditindaklanjuti**.

Email operator dan waktu tindak lanjut akan tersimpan. Langkah terakhir ini tidak bisa dibatalkan lewat dashboard.

::: tip Bunyi tidak terdengar?
Browser memblokir suara sebelum halaman diklik. Klik di mana saja sekali setelah membuka dashboard.
:::

### Melihat kamera langsung

1. Klik **Lihat kamera langsung** pada armada yang online.
2. Nyalakan kamera pengemudi atau kamera depan.
3. Matikan lagi setelah selesai, karena video memakai kuota internet armada.

| Jalur | Kelebihan | Batasan |
|---|---|---|
| MJPEG tunnel | Lebih halus, dua kamera sekaligus | Butuh `cloudflared` di Jetson |
| Firebase | Selalu tersedia | Sekitar 3 gambar per detik, satu kamera |

Pilihan **otomatis** memakai tunnel kalau tersedia.

## Mengelola armada

Klik **Kelola armada** untuk menambah, mengubah, atau menghapus armada.

- **ID armada** harus sama dengan `VEHICLE_ID` di `.env` Jetson dan tidak bisa diubah setelah disimpan.
- **No. HP pengemudi** dibutuhkan agar tombol Telepon dan WhatsApp berfungsi.
- Menghapus armada tidak menghapus riwayat peringatannya.

Kalau Jetson yang armadanya dihapus masih menyala, armada itu muncul lagi dengan tanda **Belum terdaftar**.

## Riwayat

Saring menurut periode, armada, status tindak lanjut, dan jenis peringatan. Dari sini kamu bisa:

- **Ekspor CSV** untuk diolah di Excel,
- **Cetak laporan**, lalu pilih *Save as PDF* di jendela cetak.

Riwayat tidak berubah sendiri. Klik **Muat ulang** untuk mengambil data terbaru.

## Statistik

Menampilkan peringatan per hari atau per jam, sebaran jenis, perbandingan antararmada, dan objek pemicu jarak dekat. Pakai halaman ini untuk mencari pola, misalnya jam yang paling sering muncul kantuk.

## Menyembunyikan data uji coba

Di halaman Riwayat atau Statistik, klik **Mulai data resmi dari sekarang**. Data sebelumnya hanya disembunyikan, tidak dihapus. Klik **Tampilkan semua lagi** untuk mengembalikannya.
