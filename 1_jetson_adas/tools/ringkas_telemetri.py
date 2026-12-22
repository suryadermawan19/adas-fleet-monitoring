"""
Ringkas file telemetri (logs/telemetry_*.csv) menjadi tabel rata-rata / min / maks (bahan Bab 4).

Pakai (di Jetson, dari folder adas-jetson):
  python3 tools/ringkas_telemetri.py                 # file telemetri TERBARU
  python3 tools/ringkas_telemetri.py logs/telemetry_20261007_155800.csv
  python3 tools/ringkas_telemetri.py --skip 20       # abaikan 20 dtk awal (model masih dimuat)
"""
import argparse
import csv
import glob
import os

KOLOM = [
    ("fps_kantuk", "FPS deteksi kantuk", ""),
    ("fps_objek", "FPS deteksi objek", ""),
    ("ram_mb", "RAM terpakai", "MB"),
    ("swap_mb", "Swap terpakai", "MB"),
    ("gpu_load_pct", "Beban GPU", "%"),
    ("suhu_cpu_c", "Suhu CPU", "C"),
    ("suhu_gpu_c", "Suhu GPU", "C"),
]


def angka(v):
    try:
        x = float(v)
        return x
    except (TypeError, ValueError):
        return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file", nargs="?")
    p.add_argument("--skip", type=int, default=20, help="abaikan N detik (baris) pertama")
    a = p.parse_args()

    path = a.file
    if not path:
        files = sorted(glob.glob(os.path.join("logs", "telemetry_*.csv")), key=os.path.getmtime)
        if not files:
            raise SystemExit("Belum ada file logs/telemetry_*.csv")
        path = files[-1]

    with open(path) as f:
        rows = list(csv.DictReader(f))[a.skip:]
    if not rows:
        raise SystemExit("File terlalu pendek (kurangi --skip).")

    print("File : {}  ({} detik data, {} detik awal diabaikan)".format(path, len(rows), a.skip))
    print("{:<22} {:>10} {:>10} {:>10}".format("Parameter", "Rata-rata", "Min", "Maks"))
    print("-" * 56)
    out = [["Parameter", "Satuan", "Rata-rata", "Min", "Maks"]]
    for key, nama, sat in KOLOM:
        vals = [angka(r.get(key)) for r in rows]
        vals = [v for v in vals if v is not None and v > 0] if key.startswith("fps") else \
               [v for v in vals if v is not None]
        if not vals:
            continue
        avg, lo, hi = sum(vals) / len(vals), min(vals), max(vals)
        label = nama + (" ({})".format(sat) if sat else "")
        print("{:<22} {:>10.1f} {:>10.1f} {:>10.1f}".format(label, avg, lo, hi))
        out.append([nama, sat, round(avg, 1), round(lo, 1), round(hi, 1)])

    dst = path.replace(".csv", "_ringkasan.csv")
    with open(dst, "w", newline="") as f:
        csv.writer(f).writerows(out)
    print("\nTersimpan: {}".format(dst))


if __name__ == "__main__":
    main()
