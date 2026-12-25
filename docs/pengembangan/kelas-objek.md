# Tutorial: kelas objek baru

**Hasil akhir:** sistem ikut memperingatkan kalau ada sapi atau anjing di depan kendaraan.

Model SSD-MobileNet-v2 sebenarnya sudah mengenali puluhan jenis objek dari dataset COCO, termasuk beberapa hewan. Sistem hanya memakai enam di antaranya. Jadi untuk kelas yang sudah dikenal model, tidak perlu melatih apa pun.

## 1. Tambahkan kelasnya

Di `1_jetson_adas/config.py`:

```python
FCW_CLASSES = ["person", "bicycle", "car", "motorcycle", "bus", "truck"]  # [!code --]
FCW_CLASSES = ["person", "bicycle", "car", "motorcycle", "bus", "truck", "cow", "dog"]  # [!code ++]
```

Nama kelas harus sama persis dengan nama di [daftar label COCO](https://github.com/dusty-nv/jetson-inference/blob/master/data/networks/ssd_coco_labels.txt). Hewan lain yang tersedia misalnya `cat`, `horse`, dan `sheep`.

## 2. Tambahkan nama Indonesianya

Di `2_dashboard/src/lib/format.js`:

```js
export const OBJECT_LABEL = {
  person: 'orang', car: 'mobil', motorcycle: 'motor', truck: 'truk', bus: 'bus', bicycle: 'sepeda',
  cow: 'sapi', dog: 'anjing', // [!code ++]
};
```

## 3. Uji dengan video

```bash
python3 main.py --display --no-firebase --no-driver --front-cam sapi.mp4
```

Sapi sekarang diberi kotak hijau, dan kotaknya menjadi merah saat terlalu dekat.

## Yang perlu diperhatikan

- **Hewan kecil jarang memicu peringatan.** Aturan FCW melihat ukuran kotak. Anjing baru memenuhi syarat saat sudah sangat dekat.
- **Model bisa salah mengenali.** Pada uji video hewan, sapi cukup sering terbaca sebagai orang.
- **Alat evaluasi ikut berubah.** `tools/hitung_metrik.py` punya daftar `NAMA` sendiri, jadi tambahkan juga di sana. Selain itu, `tools/uji_hewan.py` mengasumsikan hewan tidak dipakai sistem.

Untuk objek yang tidak ada di COCO, misalnya becak atau bajaj, kamu perlu [melatih model sendiri](/pengembangan/model-sendiri).
