# Mulai mengembangkan

Halaman ini berisi cara kerja yang aman, supaya sistem yang sudah jalan tidak rusak saat kamu mencoba hal baru.

## Alur kerja

1. Buat cabang baru untuk tiap fitur:

   ```bash
   git checkout main
   git pull
   git checkout -b fitur-nama-fitur
   ```

2. Ubah kode, lalu uji dari yang paling murah: logika saja, dengan video, baru dengan perangkat.
3. Simpan perubahan:

   ```bash
   git add -p
   git commit -m "Tambah peringatan kecepatan berlebih"
   git push -u origin fitur-nama-fitur
   ```

4. Buka **Pull request** di GitHub, periksa sekali lagi, lalu gabungkan ke `main`.

`git add -p` menampilkan perubahan satu per satu. Pakai ini supaya `.env`, email, atau koordinat lokasi tidak ikut terkirim. File baru perlu ditambahkan sendiri, misalnya `git add 1_jetson_adas/adas/speed.py`.

## Uji tanpa perangkat

| Yang diubah | Cara menguji di laptop |
|---|---|
| Dashboard | `npm run dev` dan `npm run simulate` |
| Aturan peringatan | Jalankan modulnya dengan data buatan, seperti di [tutorial peringatan](/pengembangan/peringatan-baru) |
| Deteksi jalur | `python3 tools/eval_lane.py video.mp4` (butuh OpenCV dan NumPy) |

Deteksi wajah dengan facenet dan deteksi objek butuh Jetson, karena memakai `jetson-inference`.

## Uji dengan video di Jetson

```bash
python3 main.py --display --no-firebase --no-driver --front-cam jalan.mp4
```

Video diputar berulang sesuai kecepatan aslinya, jadi hasilnya mendekati kondisi kamera langsung.

## Empat aturan penting

1. **Pakai Python 3.6 di Jetson.** Fitur yang lebih baru seperti `:=`, `match`, atau `list[int]` akan gagal.
2. **Hitung dalam detik, bukan frame.** FPS naik turun saat Jetson sibuk, jadi aturan "10 frame" tidak pernah konsisten.
3. **Jaga RAM.** Dengan semua fungsi aktif, sistem sudah memakai sekitar 1,9 GB. Bandingkan `ringkas_telemetri.py` sebelum dan sesudah menambah fitur.
4. **Ubah tiga tempat sekaligus.** Format data baru harus cocok di Jetson, dashboard, dan `DATA_CONTRACT.md`.

## Pilih tutorial

| Tutorial | Tingkat | Yang dipelajari |
|---|---|---|
| [Mengatur ambang](/pengembangan/ambang) | Mudah | `config.py` |
| [Kelas objek baru](/pengembangan/kelas-objek) | Mudah | Menyaring hasil model |
| [Data baru di dashboard](/pengembangan/data-dashboard) | Mudah | React dan Realtime Database |
| [Peringatan baru](/pengembangan/peringatan-baru) | Sedang | Alur lengkap dari Jetson ke dashboard |
| [Melatih model sendiri](/pengembangan/model-sendiri) | Sulit | Dataset, pelatihan, dan TensorRT |
