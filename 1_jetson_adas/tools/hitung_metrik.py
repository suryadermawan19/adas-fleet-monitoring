"""
Hitung metrik deteksi objek & FCW dari CSV hasil review.html (bahan tabel Bab 4).

Contoh (bisa di laptop maupun Jetson, cukup Python 3 tanpa library tambahan):
  python tools/hitung_metrik.py review_rekaman_siang_siang.csv review_rekaman_sore_sore.csv

Definisi (per kelas, dijumlahkan dari semua frame):
  Precision = Benar / Prediksi            (berapa % kotak model yang benar)
  Recall    = Benar / Sebenarnya          (berapa % objek nyata yang berhasil terdeteksi)
  F1        = 2·P·R / (P + R)
FCW (peringatan jarak dekat) dihitung sebagai klasifikasi biner per frame:
  akurasi, precision, recall, F1 dari TP / FP / FN / TN.

Output: tabel di layar + file 'metrik_objek.csv' & 'metrik_fcw.csv' (siap ditempel ke Word/Excel).
"""
import csv
import glob
import sys

NAMA = {"car": "Mobil", "motorcycle": "Motor", "truck": "Truk", "bus": "Bus", "person": "Orang", "bicycle": "Sepeda"}


def safe_div(a, b):
    return a / b if b else 0.0


def prf(tp, pred, gt):
    p, r = safe_div(tp, pred), safe_div(tp, gt)
    return p, r, safe_div(2 * p * r, p + r)


def main(paths):
    files = []
    for p in paths:
        files.extend(glob.glob(p))
    if not files:
        raise SystemExit("Pakai: python tools/hitung_metrik.py review_*.csv")

    obj = {}            # (kondisi, kelas) -> [pred, gt, tp]
    fcw = {}            # kondisi -> [tp, fp, fn, tn]
    infer = []
    frames_seen = set()
    for path in files:
        with open(path, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                k = r["kondisi"]
                key_frame = (r["video"], r["frame"])
                if key_frame not in frames_seen:
                    frames_seen.add(key_frame)
                    infer.append(float(r["inferensi_ms"]))
                if r["jenis"] == "objek":
                    a = obj.setdefault((k, r["kelas"]), [0, 0, 0])
                    a[0] += int(r["prediksi"]); a[1] += int(r["sebenarnya"]); a[2] += int(r["benar"])
                else:
                    s, t = int(r["prediksi"]), int(r["sebenarnya"])
                    c = fcw.setdefault(k, [0, 0, 0, 0])
                    c[0] += s and t; c[1] += s and not t; c[2] += (not s) and t; c[3] += (not s) and (not t)

    kondisi = sorted({k for k, _ in obj})
    kelas = [c for c in NAMA if any((k, c) in obj for k in kondisi)]

    # ---------- Tabel per kelas (semua kondisi digabung) ----------
    rows_out = [["Kondisi", "Kelas", "Prediksi", "Sebenarnya", "Benar (TP)", "FP", "FN",
                 "Precision (%)", "Recall (%)", "F1 (%)"]]
    print("\n=== DETEKSI OBJEK ({} frame dari {} file) ===".format(len(frames_seen), len(files)))
    hdr = "{:<10} {:<8} {:>8} {:>10} {:>6} {:>5} {:>5} {:>10} {:>8} {:>7}"
    print(hdr.format("Kondisi", "Kelas", "Prediksi", "Sebenarnya", "Benar", "FP", "FN", "Precision", "Recall", "F1"))

    def emit(kond, kel, pred, gt, tp):
        p, r, f1 = prf(tp, pred, gt)
        print(hdr.format(kond, NAMA.get(kel, kel), pred, gt, tp, pred - tp, gt - tp,
                         "{:.1f}%".format(p * 100), "{:.1f}%".format(r * 100), "{:.1f}%".format(f1 * 100)))
        rows_out.append([kond, NAMA.get(kel, kel), pred, gt, tp, pred - tp, gt - tp,
                         round(p * 100, 1), round(r * 100, 1), round(f1 * 100, 1)])

    groups = kondisi + (["SEMUA"] if len(kondisi) > 1 else [])
    for k in groups:
        tot = [0, 0, 0]
        for c in kelas:
            if k == "SEMUA":
                a = [sum(obj.get((kk, c), [0, 0, 0])[i] for kk in kondisi) for i in range(3)]
            else:
                a = obj.get((k, c), [0, 0, 0])
            if a[0] == 0 and a[1] == 0:
                continue
            emit(k, c, *a)
            tot = [tot[i] + a[i] for i in range(3)]
        emit(k, "TOTAL", *tot)
        print("-" * 86)

    with open("metrik_objek.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows_out)

    # ---------- FCW ----------
    rows_f = [["Kondisi", "TP", "FP", "FN", "TN", "Akurasi (%)", "Precision (%)", "Recall (%)", "F1 (%)"]]
    print("\n=== PERINGATAN JARAK DEKAT (FCW), per frame ===")
    hdr2 = "{:<10} {:>4} {:>4} {:>4} {:>4} {:>9} {:>10} {:>8} {:>7}"
    print(hdr2.format("Kondisi", "TP", "FP", "FN", "TN", "Akurasi", "Precision", "Recall", "F1"))
    fgroups = sorted(fcw) + (["SEMUA"] if len(fcw) > 1 else [])
    for k in fgroups:
        c = [sum(v[i] for v in fcw.values()) for i in range(4)] if k == "SEMUA" else fcw[k]
        tp, fp, fn, tn = c
        acc = safe_div(tp + tn, tp + fp + fn + tn)
        p, r, f1 = prf(tp, tp + fp, tp + fn)
        print(hdr2.format(k, tp, fp, fn, tn, "{:.1f}%".format(acc * 100), "{:.1f}%".format(p * 100),
                          "{:.1f}%".format(r * 100), "{:.1f}%".format(f1 * 100)))
        rows_f.append([k, tp, fp, fn, tn, round(acc * 100, 1), round(p * 100, 1), round(r * 100, 1), round(f1 * 100, 1)])
    with open("metrik_fcw.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows(rows_f)

    if infer and sum(infer) > 0:
        infer.sort()
        mean = sum(infer) / len(infer)
        print("\nWaktu inferensi: rata-rata {:.1f} ms (≈ {:.1f} FPS), median {:.1f} ms, min {:.1f}, maks {:.1f}".format(
            mean, 1000 / mean, infer[len(infer) // 2], infer[0], infer[-1]))
    print("\nTersimpan: metrik_objek.csv, metrik_fcw.csv")
    if any(v[0] + v[2] == 0 for v in fcw.values()):
        print("Catatan: ada kondisi tanpa satu pun frame 'terlalu dekat' -> recall FCW tidak bermakna di kondisi itu.")


if __name__ == "__main__":
    main(sys.argv[1:])
