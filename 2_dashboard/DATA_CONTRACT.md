# Kontrak Data: Jetson ↔ Firebase ↔ Dashboard

Dokumen ini adalah "kesepakatan format data" antara perangkat (Jetson / simulator) dan dashboard.
Program Jetson **wajib** mengirim data dengan format ini. Bisa langsung dipakai sebagai tabel
rancangan basis data di **Bab 3**.

Semua waktu (`ts`, `updatedAt`, `requestedAt`) dalam **milidetik epoch** (Unix time × 1000).
Jam Jetson harus sinkron (NTP aktif) supaya perhitungan latensi benar.

## 1. Realtime Database (data yang sering berubah)

### `/live/{vehicleId}`: status terkini armada (dikirim Jetson tiap 1–2 dtk)
| Field | Tipe | Contoh | Keterangan |
|---|---|---|---|
| lat, lng | number | -6.1754, 106.8272 | Dari GPS NEO-6M |
| speed | number | 42.5 | km/jam (dari GPS) |
| heading | number | 90 | derajat, opsional |
| driverStatus | string | `NORMAL` / `DROWSY` / `YAWN` / `PERCLOS` / `NO_FACE` / `FCW` | Status terakhir |
| online | boolean | true | |
| fps | object | `{ driver: 12.3, front: 9.1 }` | FPS tiap pipeline |
| updatedAt | number | 1759730000000 | Dashboard menganggap **offline** jika > 15 dtk |

### `/control/{vehicleId}`: perintah live view mode Firebase (ditulis dashboard)
| Field | Tipe | Keterangan |
|---|---|---|
| live | boolean | `true` = minta stream |
| camera | string | `front` / `driver` |
| requestedAt | number | Heartbeat dari dashboard tiap 10 dtk. Jetson **berhenti** kirim jika > 30 dtk |
| requestedBy | string | Email operator |

### `/stream/{vehicleId}`: frame live view mode Firebase (ditulis Jetson, ±2–5 FPS)
| Field | Tipe | Keterangan |
|---|---|---|
| frame | string | JPEG base64, disarankan 320×240, kualitas ±60 (≈10–20 KB) |
| camera | string | `front` / `driver` |
| ts | number | Waktu frame diambil |
| seq | number | Nomor urut frame |

### `/streamInfo/{vehicleId}`: alamat live view mode MJPEG + tunnel (ditulis Jetson)
| Field | Tipe | Keterangan |
|---|---|---|
| url | string | Alamat publik tunnel, mis. `https://xxx.trycloudflare.com` |
| token | string | Token acak; endpoint `/video?cam=front&token=...` menolak request tanpa token benar |
| updatedAt | number | Diperbarui tiap ±30 dtk. Dashboard pakai mode tunnel jika < 90 dtk |

## 2. Firestore (data terstruktur & riwayat)

### `vehicles/{vehicleId}`: data master armada
`{ name: "Truk 01", plate: "B 1234 XX", driverName: "Budi", driverPhone: "6281234567890" }` (driverPhone = No. HP pengemudi format internasional tanpa tanda +, dipakai tombol Telepon/WhatsApp)

### `events/{autoId}`: riwayat peringatan
| Field | Tipe | Keterangan |
|---|---|---|
| vehicleId | string | |
| type | string | `DROWSY` / `YAWN` / `PERCLOS` / `NO_FACE` / `FCW` |
| ts | number | Waktu kejadian **di Jetson** (dipakai menghitung latensi) |
| lat, lng | number | Lokasi saat kejadian |
| camera | string | Kamera sumber snapshot |
| imageUrl | string \| null | URL download snapshot di Storage |
| details | map | mis. `{ duration: 2.4 }`, `{ yawn_count: 3 }`, `{ perclos: 0.18 }`, `{ object: "car" }` |
| ear, mar | number | Nilai saat kejadian |
| acknowledged | boolean | `false` saat dibuat; diubah operator |
| ackBy, ackAt | string, number | Diisi dashboard saat ditindaklanjuti |

## 3. Cloud Storage

`snapshots/{vehicleId}/{eventId}.jpg`: JPEG, maksimal 2 MB (disarankan 640×480, kualitas 70).

## 4. Akun (Firebase Authentication)

| Akun | Dipakai oleh |
|---|---|
| Operator (email/password) | Login dashboard |
| Perangkat (email/password) | Jetson & simulator. Jetson login lewat REST API untuk mendapat ID token |

Security rules saat ini: semua data hanya bisa dibaca/ditulis oleh pengguna yang login.
(Pemisahan hak akses operator vs perangkat bisa menjadi saran pengembangan.)

## 5. Metrik pengujian yang bisa diambil dari dashboard (Bab 4)

| Metrik | Cara |
|---|---|
| Latensi peringatan (Jetson → dashboard) | `receivedAt − ts`, tombol **⬇ CSV** di panel Peringatan |
| FPS & latensi live view mode Firebase | Ditampilkan di pojok kiri bawah panel live view |
| Waktu frame pertama live view | Ditampilkan di panel live view (kedua mode) |
| FPS pipeline AI | Dari `/live/{id}.fps` (tampil di daftar armada) |
