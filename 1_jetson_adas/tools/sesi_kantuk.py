"""
Pemandu sesi pengujian deteksi kantuk per responden (skenario K, S1-S6 pada Tabel 3.12).

Jalankan di TERMINAL KEDUA saat program utama sudah berjalan (terminal pertama):
  Terminal 1:  python3 main.py --no-front --display
  Terminal 2:  python3 tools/sesi_kantuk.py --responden R1 --kacamata tidak

Operator membacakan perintah di layar kepada responden. Waktu mulai/selesai setiap
ulangan dicatat otomatis ke logs/sesi_<responden>_<kacamata>_<waktu>.csv, lalu dicocokkan
dengan log peringatan (logs/events_*.csv) oleh tools/analisis_kantuk.py.
"""
import argparse
import csv
import os
import sys
import time

LOG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logs"))

# (kode, nama, ekspektasi, daftar langkah). Langkah = (teks perintah, detik, aksi?)
#   aksi=True  -> bagian inti ulangan (dicatat sebagai jendela ulangan)
SKENARIO = [
    ("S1", "Normal", "tidak ada peringatan", 1,
     [("Lihat ke depan, berkedip & berbicara seperti biasa", 60, True)]),
    ("S2", "Kedip cepat", "tidak ada DROWSY", 5,
     [("PEJAMKAN mata sebentar", 1, True), ("BUKA mata, lihat depan", 5, True)]),
    ("S3", "Menguap", "YAWN 1x per set", 3,
     [("MENGUAP (buka mulut lebar)", 3, True), ("Tutup mulut, lihat depan", 12, True),
      ("MENGUAP (buka mulut lebar)", 3, True), ("Tutup mulut, lihat depan", 12, True),
      ("MENGUAP (buka mulut lebar)", 3, True), ("Tutup mulut, lihat depan", 5, True),
      ("Istirahat, duduk normal (antar set)", 62, False)]),
    ("S4", "Menoleh/menunduk", "NO_FACE", 3,
     [("MENOLEH ke samping / MENUNDUK", 4, True), ("Kembali lihat depan", 10, True)]),
    ("S5", "Mata terpejam", "DROWSY", 5,
     [("PEJAMKAN mata rapat", 3, True), ("BUKA mata, lihat depan", 10, True)]),
    ("JEDA", "Jeda", "PERCLOS turun kembali", 1,
     [("Duduk normal, lihat depan", 60, True)]),
    ("S6", "Mata sayu", "PERCLOS tanpa DROWSY", 1,
     [("PEJAM 1,5 dtk lalu buka (ikuti aba-aba)", 60, True)]),
]


def beep():
    sys.stdout.write("\a")
    sys.stdout.flush()


def countdown(text, sec, big=False):
    end = time.time() + sec
    while True:
        left = end - time.time()
        if left <= 0:
            break
        sys.stdout.write("\r  {:<48s} {:5.1f} dtk ".format(text if not big else text.upper(), left))
        sys.stdout.flush()
        time.sleep(0.1)
    sys.stdout.write("\r  {:<48s}   selesai   \n".format(text))


def run_s6(sec):
    """60 dtk: pejam 1,5 dtk setiap 5 dtk (aba-aba otomatis)."""
    t0 = time.time()
    while time.time() - t0 < sec:
        beep()
        countdown("PEJAM", 1.5, big=True)
        rest = min(3.5, sec - (time.time() - t0))
        if rest > 0:
            countdown("buka", rest)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--responden", required=True, help="kode responden, mis. R1")
    p.add_argument("--kacamata", choices=["ya", "tidak"], required=True)
    p.add_argument("--mulai", default="S1", help="mulai dari skenario tertentu (mis. S4) bila sesi terputus")
    a = p.parse_args()

    os.makedirs(LOG_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    path = os.path.join(LOG_DIR, "sesi_{}_{}_{}.csv".format(a.responden, a.kacamata, stamp))
    f = open(path, "w", newline="")
    w = csv.writer(f)
    w.writerow(["responden", "kacamata", "skenario", "nama", "ulangan", "mulai_ms", "selesai_ms", "ekspektasi", "catatan"])

    print("=" * 70)
    print(" Sesi uji kantuk  responden={}  kacamata={}".format(a.responden, a.kacamata))
    print(" Pastikan terminal 1 sudah menampilkan 'Kalibrasi selesai' (skenario K).")
    print(" Operator membacakan perintah ke responden. Ctrl+C untuk berhenti.")
    print("=" * 70)

    started = False
    try:
        for kode, nama, harap, ulangan, langkah in SKENARIO:
            if not started and kode != a.mulai:
                continue
            started = True
            print("\n### {} - {}  ({} ulangan, harapan: {})".format(kode, nama, ulangan, harap))
            try:
                input("    Tekan Enter jika responden siap ...")
            except EOFError:
                pass
            for u in range(1, ulangan + 1):
                print("  -- ulangan {}/{}".format(u, ulangan))
                t_start = time.time()
                t_end = t_start
                if kode == "S6":
                    run_s6(langkah[0][1])
                    t_end = time.time()
                else:
                    for teks, sec, inti in langkah:
                        if inti:
                            beep()
                            countdown(teks, sec, big=teks.isupper() or teks.split()[0].isupper())
                            t_end = time.time()
                        else:
                            if u < ulangan:
                                countdown(teks, sec)
                w.writerow([a.responden, a.kacamata, kode, nama, u, int(t_start * 1000), int(t_end * 1000), harap, ""])
                f.flush()
            try:
                note = input("    Catatan pengamatan {} (Enter = kosong): ".format(kode)).strip()
            except EOFError:
                note = ""
            if note:
                w.writerow([a.responden, a.kacamata, kode, nama, 0, "", "", "", note])
                f.flush()
    except KeyboardInterrupt:
        print("\n[!] Sesi dihentikan. Lanjutkan nanti dengan --mulai <kode skenario berikutnya>.")
    finally:
        f.close()
    print("\nTersimpan: {}".format(path))


if __name__ == "__main__":
    main()
