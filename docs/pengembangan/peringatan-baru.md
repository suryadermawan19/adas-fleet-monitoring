# Tutorial: peringatan baru

**Hasil akhir:** buzzer berbunyi dan dashboard menerima peringatan **Kecepatan berlebih** saat kecepatan GPS melewati 80 km/jam selama 3 detik.

Ini tutorial terpenting di guidebook ini, karena langkahnya sama untuk jenis peringatan apa pun:

1. tulis logikanya di modul terpisah,
2. panggil `raise_event()`,
3. tentukan bunyi dan warna LED,
4. kenalkan jenisnya ke dashboard.

Kode di halaman ini sudah diuji dengan data GPS buatan, tetapi belum di kendaraan.

## 1. Tambahkan parameter

Di `1_jetson_adas/config.py`, sebelum bagian Firebase:

```python
# ======================= Kecepatan berlebih (OVERSPEED) =======================
OVERSPEED_KMH = 80.0           # batas kecepatan (km/jam)
OVERSPEED_MIN_SEC = 3.0        # harus bertahan >= 3 dtk
OVERSPEED_COOLDOWN_SEC = 30.0
```

## 2. Tulis logikanya

Buat file baru `1_jetson_adas/adas/speed.py`:

```python
"""Peringatan kecepatan berlebih (OVERSPEED) dari data GPS."""
import config


class OverspeedLogic(object):

    def __init__(self):
        self.since = None
        self.last_alert = -1e9

    def update(self, t, speed_kmh, has_fix):
        """Return dict detail peringatan, atau None."""
        if not has_fix or (speed_kmh or 0.0) < config.OVERSPEED_KMH:
            self.since = None
            return None
        if self.since is None:
            self.since = t
        dur = t - self.since
        if dur >= config.OVERSPEED_MIN_SEC and t - self.last_alert >= config.OVERSPEED_COOLDOWN_SEC:
            self.last_alert = t
            return {"speed_kmh": round(speed_kmh, 1), "duration": round(dur, 1)}
        return None


if __name__ == "__main__":
    # Uji logika tanpa GPS dan tanpa mobil:  python3 -m adas.speed
    logic = OverspeedLogic()
    batas = config.OVERSPEED_KMH
    data = [batas - 10] * 5 + [batas + 10] * 10 + [batas - 10] * 5
    hasil = [(t, logic.update(float(t), v, True)) for t, v in enumerate(data)]
    muncul = [(t, ev) for t, ev in hasil if ev]
    print("Peringatan muncul:", muncul)
    assert len(muncul) == 1, "harus tepat satu peringatan"
    assert OverspeedLogic().update(0.0, batas + 50, False) is None, "tanpa fix GPS tidak boleh ada peringatan"
    print("Logika OVERSPEED benar")
```

Tiga bagian ini selalu ada di setiap aturan peringatan:

| Bagian | Gunanya |
|---|---|
| `since` | Mencatat sejak kapan kondisi terjadi, agar gangguan sesaat tidak memicu bunyi |
| `MIN_SEC` | Lama minimal sebelum memperingatkan |
| `COOLDOWN_SEC` | Jeda agar bunyi tidak berulang terus |

Uji logikanya. Perintah ini bisa dijalankan di laptop tanpa perangkat apa pun:

```bash
cd 1_jetson_adas
python3 -m adas.speed
```

Hasil yang benar:

```text
Peringatan muncul: [(8, {'speed_kmh': 90.0, 'duration': 3.0})]
Logika OVERSPEED benar
```

## 3. Hubungkan ke program utama

Di `1_jetson_adas/main.py`, tambahkan fungsi ini di kelas `App`, tepat sebelum bagian `status /live`:

```python
    # ---------------- kecepatan berlebih ----------------
    def speed_loop(self):
        from adas.speed import OverspeedLogic
        logic = OverspeedLogic()
        while self.running:
            time.sleep(0.5)
            cam = "front" if self.front else "driver"
            frame = self.frames.get(cam)
            if frame is None:
                continue
            _, _, spd, _, fix, _ = self.position()
            t = time.time()
            ev = logic.update(t, spd, fix)
            if ev is not None:
                self.raise_event("OVERSPEED", cam, frame, t, ev)
```

Lalu jalankan fungsinya setelah GPS mulai:

```python
            self.gps = GpsReader(config.GPS_PORT, config.GPS_BAUD)
            self.gps.start()
            threading.Thread(target=self.speed_loop, name="speed", daemon=True).start()  # [!code ++]
```

`raise_event()` mengurus sisanya: buzzer, log, foto, antrean offline, dan pengiriman ke Firebase.

## 4. Tentukan bunyi dan warna

Di `1_jetson_adas/adas/alerts.py`:

```python
    "LDW": [(0.3, 0.15)] * 3,
    "OVERSPEED": [(0.6, 0.3)] * 2,  # [!code ++]
}
```

Setiap pasangan angka berarti lama bunyi dan lama diam, dalam detik. Di file yang sama, tambahkan `"OVERSPEED": "yellow"` ke `ALERT_COLOR`. Pilih pola yang mudah dibedakan dari [pola yang sudah ada](/pengoperasian/peringatan).

## 5. Kenalkan ke dashboard

Di `2_dashboard/src/lib/format.js`, tambahkan di akhir `EVENT_TYPES`:

```js
  OVERSPEED: { label: 'Kecepatan berlebih', color: '#7a5af5', short: 'Kecepatan berlebih',
    desc: 'Kecepatan GPS melewati batas selama 3 detik atau lebih.' },
```

Lalu tambahkan ke urutannya:

```js
export const TYPE_ORDER = ['DROWSY', 'YAWN', 'PERCLOS', 'NO_FACE', 'FCW', 'LDW']; // [!code --]
export const TYPE_ORDER = ['DROWSY', 'YAWN', 'PERCLOS', 'NO_FACE', 'FCW', 'LDW', 'OVERSPEED']; // [!code ++]
```

Umpan peringatan, saringan Riwayat, dan grafik Statistik langsung mengikuti dua daftar ini.

::: tip Data rincian baru
Nilai `speed_kmh` dan `duration` sudah dikenal `eventDetailText()`. Kalau peringatanmu mengirim rincian lain, tambahkan satu baris di fungsi itu supaya ikut tampil.
:::

## 6. Tambahkan ke simulator

Di `2_dashboard/simulator/simulate.js`, supaya tampilannya bisa dicek tanpa mengemudi:

```js
const EVENT_WEIGHTS = [['DROWSY', 3], ['YAWN', 2], ['PERCLOS', 1], ['NO_FACE', 1], ['FCW', 3]]; // [!code --]
const EVENT_WEIGHTS = [['DROWSY', 3], ['YAWN', 2], ['PERCLOS', 1], ['NO_FACE', 1], ['FCW', 3], ['OVERSPEED', 3]]; // [!code ++]
```

```js
const camera = type === 'FCW' ? 'front' : 'driver'; // [!code --]
const camera = ['FCW', 'OVERSPEED'].includes(type) ? 'front' : 'driver'; // [!code ++]
```

```js
if (type === 'OVERSPEED') { details.speed_kmh = +rand(82, 100).toFixed(1); details.duration = 3; } // [!code ++]
if (type === 'FCW') details.object = Math.random() < 0.5 ? 'car' : 'motorcycle';
```

Jalankan `npm run dev` dan `npm run simulate`, lalu tunggu peringatan ungu muncul.

## 7. Uji di Jetson

Turunkan batasnya sementara supaya mudah dicapai, misalnya `OVERSPEED_KMH = 5.0`. Bawa sistem ke tempat terbuka sampai GPS mendapat sinyal, lalu bergerak sebagai **penumpang**, bukan sambil mengemudi. Kembalikan nilainya setelah selesai.

## 8. Rapikan

- Tambahkan `OVERSPEED` ke `DATA_CONTRACT.md` di kedua folder.
- Commit, lalu [pasang ke Jetson](/pemasangan/jetson#memperbarui-kode) dan [deploy dashboard](/pemasangan/dashboard#_5-online-kan).
