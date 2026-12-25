# Mengatur ambang

Semua ambang ada di `1_jetson_adas/config.py`. Setelah mengubahnya, mulai ulang program:

```bash
sudo systemctl restart adas-jetson
```

::: tip Ubah satu nilai setiap kali
Kalau dua nilai diubah bersamaan, kamu tidak akan tahu mana yang berpengaruh. Catat nilai lama dan ukur hasilnya dengan [alat evaluasi](/pengembangan/evaluasi).
:::

## Kantuk

| Parameter | Bawaan | Kalau dinaikkan |
|---|---|---|
| `CALIBRATION_RATIO` | 0,75 | Mata lebih mudah dianggap tertutup |
| `EAR_THRESHOLD_MIN`, `EAR_THRESHOLD_MAX` | 0,15 dan 0,30 | Menggeser batas hasil kalibrasi |
| `EYE_CLOSED_SEC` | 2,0 detik | Peringatan lebih lambat, salah deteksi berkurang |
| `MAR_THRESHOLD` | 0,60 | Mulut harus terbuka lebih lebar |
| `YAWN_COUNT_ALERT` | 3 kali | Peringatan menguap lebih jarang |
| `PERCLOS_THRESHOLD` | 0,15 | Peringatan mata sayu lebih jarang |
| `NO_FACE_SEC` | 3,0 detik | Lebih toleran saat menoleh |

`EAR_THRESHOLD` hanya dipakai kalau `AUTO_CALIBRATE = False`. Selama kalibrasi otomatis aktif, yang berpengaruh adalah `CALIBRATION_RATIO`.

### Mencari nilai yang tepat

Rekam sinyal EAR dan MAR, lalu lihat perbedaan saat mata terbuka dan terpejam:

```bash
# Terminal 1
python3 main.py --no-front --display --log-sinyal
# Terminal 2, ikuti perintah di layar
python3 tools/sesi_kantuk.py --responden R1 --kacamata tidak
# Setelah selesai
python3 tools/analisis_sinyal.py
```

## Jarak dekat (FCW)

| Parameter | Bawaan | Kalau diturunkan |
|---|---|---|
| `FCW_HEIGHT_RATIO` | 0,45 | Peringatan muncul dari jarak lebih jauh |
| `FCW_AREA_RATIO` | 0,12 | Sama, dihitung dari luas kotak |
| `FCW_MIN_SEC` | 0,5 detik | Lebih cepat, tetapi lebih mudah salah |
| `OBJECT_THRESHOLD` | 0,5 | Lebih banyak objek terdeteksi, termasuk yang keliru |

`FCW_ZONE_X = (0.30, 0.70)` menentukan zona tengah gambar. Pada uji video, presisi FCW 100% tetapi recall hanya 4,1%. Artinya ambang ini terlalu ketat dan masih ada ruang untuk diturunkan. Coba `FCW_HEIGHT_RATIO = 0.35`, lalu ukur lagi.

## Keluar jalur (LDW)

Parameter LDW punya nilai bawaan di `adas/lane.py` dan belum tertulis di `config.py`. Tambahkan baris yang ingin diubah ke `config.py`:

```python
LANE_CAR_CENTER_X = 0.50     # geser kalau kamera tidak tepat di tengah
LANE_ROI = (0.60, 0.95, 0.40, 0.60, 0.05, 0.95)
LANE_OFFSET_WARN = 0.60      # turunkan agar lebih peka
LANE_MIN_SPEED_KMH = 40.0
```

`LANE_ROI` adalah area jalan yang dibaca, dalam pecahan ukuran gambar: batas atas, batas bawah, kiri atas, kanan atas, kiri bawah, dan kanan bawah. Kalau kap mobil ikut terbaca, turunkan nilai kedua, misalnya menjadi `0.85`.

## Performa

| Parameter | Bawaan | Saran saat lambat |
|---|---|---|
| `CAM_WIDTH`, `CAM_HEIGHT` | 640 × 480 | 480 × 360 |
| `LANE_EVERY` | 2 | 3 atau 4 |
| `MJPEG_ENABLED` | `True` | `False` |

Biarkan `SERIALIZE_GPU = True`. Kalau dimatikan, dua model memakai GPU bersamaan dan program bisa tidak stabil di Jetson 2 GB.
