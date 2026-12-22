"""Gabungkan hasil tools/uji_hewan.py dari semua folder uji_hewan_*/ menjadi satu tabel (hasil_uji_hewan.csv)."""
import csv
import glob
import json
import os

rows = []
for f in sorted(glob.glob("uji_hewan_*/ringkasan.json")):
    r = json.load(open(f))
    hewan = {k: v["deteksi"] for k, v in r["deteksi_per_kelas"].items() if not v["dipakai_sistem"]}
    keliru = {k: v["deteksi"] for k, v in r["deteksi_per_kelas"].items() if v["dipakai_sistem"]}
    fmt = lambda d: ", ".join("{} {}".format(k, v) for k, v in sorted(d.items(), key=lambda x: -x[1])) or "-"
    rows.append([r["video"], r["isi"], r["frame_diproses"], r["durasi_detik"], r["frame_model_melihat_hewan"],
                 fmt(hewan), r["frame_sistem_mendeteksi_objek"], fmt(keliru), len(r["peringatan_fcw"])])
head = ["video", "isi", "frame", "durasi_dtk", "frame_model_lihat_hewan", "deteksi_diabaikan",
        "frame_sistem_deteksi", "deteksi_keliru_dipakai", "peringatan_fcw"]
with open("hasil_uji_hewan.csv", "w") as f:
    w = csv.writer(f)
    w.writerow(head)
    w.writerows(rows)
for r in [head] + rows:
    print(" | ".join(str(x) for x in r))
print("\nTersimpan: hasil_uji_hewan.csv")
