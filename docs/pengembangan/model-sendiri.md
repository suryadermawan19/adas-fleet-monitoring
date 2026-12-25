# Tutorial: melatih model sendiri

**Hasil akhir:** sistem memakai model deteksi yang dilatih dengan gambar jalan Indonesia, termasuk objek seperti becak atau gerobak.

::: warning Belum diuji di proyek ini
Langkah ini disusun dari dokumentasi `jetson-inference` dan kode sistem, tetapi belum pernah dijalankan sampai selesai di proyek ini. Kerjakan di cabang terpisah dan bandingkan hasilnya dengan model lama.
:::

## 1. Kumpulkan gambar

- Ambil frame dari rekaman kamera depan: siang, sore, malam, hujan, dan macet.
- Usahakan ratusan contoh untuk tiap kelas, dengan ukuran dan sudut yang beragam.
- Pisahkan data latih dan data uji menurut **video**, bukan frame. Frame dari video yang sama terlalu mirip, sehingga hasil ujinya akan tampak lebih baik dari kenyataan.
- Samarkan wajah dan plat nomor kalau dataset akan dibagikan.

## 2. Beri label

Pakai alat anotasi seperti [CVAT](https://www.cvat.ai) atau [LabelImg](https://github.com/HumanSignal/labelImg), lalu ekspor dalam format **Pascal VOC**. Susunannya:

```text
data/jalan/
├── Annotations/        file .xml
├── ImageSets/Main/     trainval.txt (latih), test.txt (uji)
├── JPEGImages/         file .jpg
└── labels.txt          satu nama kelas per baris
```

Kalau memungkinkan, pakai nama kelas yang sama (`car`, `motorcycle`, `person`, dan seterusnya) agar kode lain tidak perlu diubah.

## 3. Latih

Pelatihan sebaiknya dilakukan di komputer dengan GPU NVIDIA. Jetson Nano bisa, tetapi sangat lambat dan RAM 2 GB mudah habis.

```bash
git clone --recursive https://github.com/dusty-nv/jetson-inference
cd jetson-inference/python/training/detection/ssd
python3 train_ssd.py --dataset-type=voc --data=data/jalan --model-dir=models/jalan \
  --batch-size=4 --epochs=30
python3 onnx_export.py --model-dir=models/jalan
```

Hasilnya `ssd-mobilenet.onnx` dan `labels.txt` di `models/jalan`. Rincian pilihan perintah ada di [dokumentasi jetson-inference](https://github.com/dusty-nv/jetson-inference/blob/master/docs/pytorch-ssd.md).

## 4. Pasang di Jetson

Salin kedua file ke `1_jetson_adas/models/jalan/`, lalu tambahkan fungsi ini di `adas/jetson_ai.py`:

```python
def load_custom_detectnet(model, labels, threshold):
    """Muat model SSD ONNX hasil pelatihan sendiri."""
    with _LOAD_LOCK:
        return jinf.detectNet(model=model, labels=labels, input_blob="input_0",
                              output_cvg="scores", output_bbox="boxes", threshold=threshold)
```

Tambahkan di `config.py`:

```python
CUSTOM_MODEL = "models/jalan/ssd-mobilenet.onnx"   # None = pakai model bawaan
CUSTOM_LABELS = "models/jalan/labels.txt"
```

Lalu ubah pemuatan model di `adas/front_pipeline.py`:

```python
net = jetson_ai.load_detectnet(config.OBJECT_NETWORK, config.OBJECT_THRESHOLD)  # [!code --]
if getattr(config, "CUSTOM_MODEL", None):  # [!code ++]
    net = jetson_ai.load_custom_detectnet(config.CUSTOM_MODEL, config.CUSTOM_LABELS,  # [!code ++]
                                          config.OBJECT_THRESHOLD)  # [!code ++]
else:  # [!code ++]
    net = jetson_ai.load_detectnet(config.OBJECT_NETWORK, config.OBJECT_THRESHOLD)  # [!code ++]
```

Isi `FCW_CLASSES` dengan nama kelas yang sesuai `labels.txt`. Seperti model bawaan, pemuatan pertama butuh beberapa menit.

## 5. Bandingkan

Uji model lama dan baru pada **video yang sama**, lalu bandingkan presisi, recall, FPS, dan RAM. Caranya ada di [Mengukur hasil perubahan](/pengembangan/evaluasi). Ubah juga pemuatan model di `tools/eval_video.py` supaya alat evaluasi memakai model baru.

Ganti model lama hanya kalau recall naik tanpa menurunkan presisi dan FPS terlalu jauh.
