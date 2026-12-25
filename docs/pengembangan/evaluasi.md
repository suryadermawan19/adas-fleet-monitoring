# Mengukur hasil perubahan

Tanpa angka, sulit membedakan perbaikan dari perasaan. Ukur sebelum dan sesudah perubahan, dengan data yang sama.

## Kinerja perangkat

Jalankan sistem 5 menit, lalu ringkas:

```bash
python3 main.py --duration 300
python3 tools/ringkas_telemetri.py
```

## Deteksi objek dan FCW

```bash
python3 tools/eval_video.py siang.mp4 --kondisi siang --interval 2 --max-frames 60
```

1. Salin folder `eval_siang` ke laptop dan buka `review.html`.
2. Isi jumlah objek sebenarnya dan kotak yang benar di tiap frame.
3. Klik **Ekspor CSV**, lalu hitung:

```bash
python tools/hitung_metrik.py review_siang_siang.csv
```

## Keluar jalur

```bash
python3 tools/eval_lane.py siang.mp4 --kondisi siang --interval 2 --max-frames 60
```

Buka `review_lane.html` dan pilih kondisi sebenarnya. Akurasinya langsung dihitung di halaman itu.

## Kantuk

```bash
# Terminal 1
python3 main.py --no-front --display --log-sinyal
# Terminal 2
python3 tools/sesi_kantuk.py --responden R1 --kacamata tidak
# Setelah selesai
python3 tools/analisis_kantuk.py
python3 tools/analisis_sinyal.py
```

Uji kantuk dilakukan sambil duduk di dalam ruangan atau kendaraan yang diam. **Jangan pernah mengujinya sambil mengemudi.** Minta izin tertulis dari responden, karena wajah mereka terekam.

## Membaca hasil

| Ukuran | Pertanyaan yang dijawab |
|---|---|
| Presisi | Dari semua peringatan, berapa yang benar? |
| Recall | Dari semua kejadian nyata, berapa yang tertangkap? |
| F1 | Seberapa seimbang keduanya? |

Untuk sistem keselamatan, recall rendah berarti bahaya terlewat. Presisi rendah berarti pengemudi terganggu dan lama-lama mengabaikan bunyi.

## Angka acuan

Bandingkan hasilmu dengan versi skripsi:

| Bagian | Hasil |
|---|---|
| Deteksi kantuk | 7,5 FPS |
| Deteksi objek | 17,2 FPS |
| RAM rata-rata | 1.881 MB |
| Objek | Presisi 92,6%, recall 47,9%, F1 63,2% |
| FCW | Presisi 100%, recall 4,1% |
| Status jalur | Akurasi 94,0% |
| Kantuk | Recall 91,7% tanpa kacamata, 25% dengan kacamata (1 responden) |
| Kejadian sampai tampil di dashboard | Median 1,12 detik |
