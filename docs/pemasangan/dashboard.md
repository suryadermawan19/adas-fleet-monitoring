# Pasang dashboard

Lakukan di laptop, setelah [Firebase siap](/pemasangan/firebase). Semua perintah dijalankan dari folder `2_dashboard`.

## 1. Pasang dependensi

```bash
cd adas-fleet-monitoring/2_dashboard
npm install
```

## 2. Isi `.env`

Salin contohnya, lalu buka dengan editor teks:

::: code-group

```powershell [Windows PowerShell]
Copy-Item .env.example .env
notepad .env
```

```bash [Linux / macOS]
cp .env.example .env
nano .env
```

:::

| Baris | Isi dengan |
|---|---|
| `VITE_FIREBASE_API_KEY` | `apiKey` dari `firebaseConfig` |
| `VITE_FIREBASE_AUTH_DOMAIN` | `authDomain` |
| `VITE_FIREBASE_DATABASE_URL` | Alamat Realtime Database |
| `VITE_FIREBASE_PROJECT_ID` | `projectId` |
| `VITE_FIREBASE_STORAGE_BUCKET` | `storageBucket` |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | `messagingSenderId` |
| `VITE_FIREBASE_APP_ID` | `appId` |
| `SIM_EMAIL`, `SIM_PASSWORD` | Akun **perangkat**, bukan operator |

::: danger Jangan bagikan `.env`
File ini berisi kata sandi akun perangkat. Git sudah mengabaikannya. Jangan mengirimnya lewat grup atau mengunggahnya ke Drive publik.
:::

## 3. Jalankan di laptop

```bash
npm run dev
```

Browser terbuka di `http://localhost:5173`. Masuk dengan akun **operator**. Peta dan daftar armada masih kosong.

## 4. Coba dengan simulator

Buka terminal kedua di folder yang sama:

```bash
npm run simulate
```

Yang seharusnya terjadi:

- Dua truk muncul dan bergerak di peta dalam beberapa detik.
- Peringatan pertama masuk dalam 8–20 detik, lengkap dengan foto dan bunyi.
- **Lihat kamera langsung** menampilkan gambar contoh setelah salah satu kamera dinyalakan.

Tekan `Ctrl + C` untuk menghentikan simulator.

::: warning Simulator gagal di percobaan kedua?
Akun perangkat hanya boleh mendaftarkan armada baru, tidak boleh mengubahnya. Kalau muncul `permission-denied`, hapus `truk01` dan `truk02` lewat **Kelola armada** di dashboard, lalu jalankan simulator lagi.
:::

## 5. Online-kan

```bash
npm run build
firebase deploy --only hosting
```

Dashboard bisa dibuka dari mana saja di `https://ID-PROYEK.web.app`. Ulangi dua perintah ini setiap kali kode dashboard berubah. Kalau tampilan belum berganti, tekan `Ctrl + F5`.
