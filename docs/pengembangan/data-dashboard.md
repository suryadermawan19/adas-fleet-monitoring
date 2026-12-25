# Tutorial: data baru di dashboard

**Hasil akhir:** kartu armada menampilkan suhu GPU dan pemakaian RAM Jetson.

Data ini sebenarnya sudah dikirim Jetson setiap detik, tetapi belum ditampilkan. Tutorial ini cocok untuk latihan pertama karena perubahan utamanya hanya di satu file.

## 1. Lihat data yang dikirim

Buka `live_status_loop()` di `1_jetson_adas/main.py`:

```python
if self.telemetry is not None and self.telemetry.last:
    data["ramMb"] = self.telemetry.last.get("ram")
    data["tempGpu"] = self.telemetry.last.get("tgpu")
```

Semua isi `data` masuk ke `/live/{id}` di Realtime Database dan otomatis tersedia di dashboard sebagai `v.live`.

## 2. Tampilkan di kartu armada

Di `2_dashboard/src/components/FleetList.jsx`, sisipkan sebelum bagian yang menampilkan jalur:

```jsx{1-6}
{online && v.live?.tempGpu != null && (
  <div className="fleet-meta muted small">
    <span>Suhu GPU: {v.live.tempGpu.toFixed(1)} °C</span>
    <span>RAM: {Math.round(v.live.ramMb || 0)} MB</span>
  </div>
)}
{online && v.live?.lane && (
```

Pengecekan `!= null` penting, karena simulator dan Jetson yang baru menyala belum mengirim nilai ini.

## 3. Uji dan pasang

Simulator belum mengirim suhu, jadi tambahkan di fungsi `tick()` pada `simulator/simulate.js`:

```js
updatedAt: Date.now(), source: 'simulator',
tempGpu: +rand(35, 45).toFixed(1), ramMb: Math.round(rand(1700, 1900)), // [!code ++]
```

Jalankan `npm run dev` dan `npm run simulate`. Kalau sudah benar:

```bash
npm run build
firebase deploy --only hosting
```

## Menambah data yang belum dikirim

Untuk data yang benar-benar baru, misalnya jumlah satelit atau tegangan baterai, tambahkan satu baris di `live_status_loop()`:

```python
data["namaData"] = nilai
```

Lalu tampilkan dengan cara yang sama, dan catat field barunya di `DATA_CONTRACT.md`. Jangan mengirim data besar seperti gambar lewat `/live`, karena dikirim setiap detik.
