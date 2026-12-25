# Siapkan Firebase

Firebase menyimpan data, foto, dan akun. Semua langkah di halaman ini dilakukan di [Firebase Console](https://console.firebase.google.com).

## 1. Buat proyek dan aktifkan layanan

Buat proyek baru, lalu aktifkan empat layanan ini:

| Layanan | Pengaturan | Dipakai untuk |
|---|---|---|
| Authentication | Aktifkan metode **Email/Password** | Login operator dan perangkat |
| Realtime Database | Pilih lokasi Singapura, mulai dalam mode terkunci | Status armada dan kamera langsung |
| Firestore | Pilih lokasi Jakarta atau Singapura, mulai dalam mode produksi | Peringatan dan data armada |
| Storage | Mulai dalam mode produksi | Foto peringatan |

::: info Storage butuh paket Blaze
Storage hanya bisa diaktifkan di paket Blaze (bayar sesuai pemakaian). Paket ini tetap punya kuota gratis, tetapi kamu perlu memasukkan metode pembayaran. Pasang **budget alert** supaya ada pemberitahuan kalau tagihan naik.
:::

## 2. Buat dua akun

Buka **Authentication → Users → Add user**, lalu buat:

| Akun | Dipakai di |
|---|---|
| Operator | Halaman login dashboard |
| Perangkat | Jetson dan simulator |

Emailnya boleh karangan, misalnya `operator@armada.local`. Pakai kata sandi yang berbeda dan kuat untuk keduanya.

Setelah kedua akun jadi, buka **Authentication → Settings → User actions** dan matikan **Enable create (sign-up)**. Dengan begitu orang lain tidak bisa membuat akun di proyekmu.

## 3. Ambil konfigurasi

1. Buka **Project settings → General → Your apps**.
2. Tambahkan aplikasi **Web** kalau belum ada.
3. Biarkan bagian `firebaseConfig` terbuka. Nilainya dipakai di [langkah pemasangan dashboard](/pemasangan/dashboard#_2-isi-env).
4. Buka halaman Realtime Database dan catat alamatnya, misalnya `https://nama-proyek-default-rtdb.asia-southeast1.firebasedatabase.app`.

## 4. Isi email di aturan keamanan

Aturan keamanan menentukan siapa yang boleh membaca dan menulis. Repo ini memakai penanda `EMAIL_OPERATOR` dan `EMAIL_PERANGKAT` yang harus diganti dengan email kedua akunmu.

Clone repo ini dulu kalau belum, lalu ganti penandanya. Sesuaikan dua email di awal perintah:

::: code-group

```powershell [Windows PowerShell]
git clone https://github.com/suryadermawan19/adas-fleet-monitoring.git
cd adas-fleet-monitoring\2_dashboard

$op = "operator@armada.local"
$dev = "perangkat@armada.local"
foreach ($f in "database.rules.json","firestore.rules","storage.rules") {
  (Get-Content $f) -replace "EMAIL_OPERATOR",$op -replace "EMAIL_PERANGKAT",$dev | Set-Content $f
}
Select-String -Path *.rules,database.rules.json -Pattern "EMAIL_"
```

```bash [Linux / macOS]
git clone https://github.com/suryadermawan19/adas-fleet-monitoring.git
cd adas-fleet-monitoring/2_dashboard

OP="operator@armada.local"
DEV="perangkat@armada.local"
sed -i.bak "s/EMAIL_OPERATOR/$OP/g; s/EMAIL_PERANGKAT/$DEV/g" database.rules.json firestore.rules storage.rules
rm -f *.bak
grep -n "EMAIL_" database.rules.json *.rules
```

:::

Perintah terakhir tidak boleh menampilkan apa pun. Kalau masih ada baris yang muncul, berarti ada penanda yang belum terganti.

::: danger Jangan commit file aturan yang sudah berisi email
Repo ini publik. Supaya Git mengabaikan perubahanmu di tiga file itu, jalankan:

```bash
git update-index --skip-worktree database.rules.json firestore.rules storage.rules
```
:::

## 5. Pasang aturan ke Firebase

```bash
npm install -g firebase-tools
firebase login
firebase use --add
firebase deploy --only database,firestore:rules,storage
```

`firebase use --add` akan menanyakan proyek yang dipakai. Pilih proyekmu dan beri nama alias `default`.

Hasil akhirnya seperti ini:

| Data | Perangkat | Operator | Orang lain |
|---|---|---|---|
| Status dan video langsung | tulis | baca, hapus saat armada dihapus | ditolak |
| Peringatan | membuat | baca, menandai tindak lanjut | ditolak |
| Data armada | mendaftarkan diri | kelola penuh | ditolak |
| Foto | unggah | baca | ditolak |

Peringatan tidak bisa dihapus oleh siapa pun lewat aplikasi, supaya riwayatnya utuh.
