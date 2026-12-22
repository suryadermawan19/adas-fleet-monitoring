# ADAS Fleet Monitor: Dashboard Operator

Dashboard web untuk memantau armada: status pengemudi, lokasi di peta, peringatan + foto snapshot,
dan **live view on-demand** (klik armada → stream kamera depan/pengemudi).

Stack: React 18 + Vite, Firebase (Auth, Realtime Database, Firestore, Storage, Hosting), Leaflet + OpenStreetMap.

## 1. Persiapan (sekali saja)

1. Install **Node.js 20 LTS** (atau lebih baru) dari https://nodejs.org
2. Di Firebase Console, pastikan sudah aktif: **Authentication (Email/Password)**, **Realtime Database**,
   **Firestore**, **Storage**.
3. Buat **dua akun** di *Authentication → Users → Add user*:
   - akun **operator** → untuk login dashboard
   - akun **perangkat** → untuk simulator & nanti Jetson
4. Salin `.env.example` menjadi `.env`, lalu isi:
   - nilai `firebaseConfig` dari *Project settings → Your apps → Web app*
   - `VITE_FIREBASE_DATABASE_URL`: lihat di halaman Realtime Database (contoh:
     `https://nama-project-default-rtdb.asia-southeast1.firebasedatabase.app`)
   - `SIM_EMAIL` dan `SIM_PASSWORD` = akun **perangkat**
5. Install dependensi:
   ```bash
   npm install
   ```

## 2. Menjalankan

**Terminal 1: dashboard**
```bash
npm run dev
```
Browser terbuka di http://localhost:5173 → login dengan akun **operator**.

**Terminal 2: simulator** (meniru 2 armada tanpa hardware)
```bash
npm run simulate
```
Dalam beberapa detik, dua truk muncul bergerak di peta. Peringatan + snapshot muncul tiap ±20–45 detik.
Klik **▶ Live view** untuk mencoba live view mode Firebase. Hentikan simulator dengan `Ctrl + C`.

## 3. Pasang security rules + online-kan dashboard

Sebelum deploy, ganti `EMAIL_OPERATOR` dan `EMAIL_PERANGKAT` di `database.rules.json`, `firestore.rules`,
dan `storage.rules` dengan email kedua akunmu. Kalau tidak diganti, semua akses akan ditolak.
Jangan commit file rules yang sudah berisi email asli ke repo publik.

> Rules ini hanya mengizinkan akun perangkat **membuat** data armada, bukan mengubahnya. Simulator menulis ulang
> data armada tiap dijalankan, jadi hapus dulu `truk01` dan `truk02` lewat dashboard sebelum menjalankannya lagi.

```bash
npm install -g firebase-tools
firebase login
firebase use --add          # pilih project kamu
npm run build
firebase deploy             # rules (Database, Firestore, Storage) + Hosting
```
Setelah itu dashboard bisa dibuka dari mana saja di `https://<project-id>.web.app`.

> Setelah rules di-deploy, mode test tidak berlaku lagi: semua akses wajib login.

## 4. Live view: dua mode

| Mode | Cara kerja | Kapan dipakai |
|---|---|---|
| **Firebase** | Dashboard menulis `/control/{id}`, Jetson mengirim frame JPEG kecil ke `/stream/{id}` | Default/cadangan, paling sederhana |
| **MJPEG tunnel** | Jetson menjalankan MJPEG server + tunnel, mengumumkan alamatnya di `/streamInfo/{id}` | Lebih halus, jika RAM Jetson cukup |

Pilihan **otomatis** memakai tunnel bila Jetson sedang mengumumkan alamatnya, selain itu Firebase.
Detail format data ada di **DATA_CONTRACT.md**.

## 5. Data untuk Bab 4

- Tombol **⬇ CSV** di panel Peringatan → latensi tiap peringatan (Jetson → dashboard).
- Panel live view menampilkan FPS, latensi, dan waktu frame pertama.
- Kartu "Rata-rata latensi peringatan" di bagian atas (dihitung dari peringatan yang masuk selama sesi).

## Struktur

```
src/
  App.jsx                 layout utama
  firebase.js             inisialisasi Firebase dari .env
  lib/hooks.js            langganan data real-time
  lib/format.js           label, warna, format waktu, CSV
  components/             Login, StatsBar, FleetList, MapView, EventFeed, LiveView
simulator/simulate.js     simulator armada (pengganti Jetson saat uji dashboard)
DATA_CONTRACT.md          format data Jetson ↔ Firebase ↔ dashboard
*.rules / firebase.json   security rules & konfigurasi hosting
```
