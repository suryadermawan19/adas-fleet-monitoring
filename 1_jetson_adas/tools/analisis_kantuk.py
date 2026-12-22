"""
Analisis hasil uji kantuk: cocokkan catatan sesi (logs/sesi_*.csv dari sesi_kantuk.py)
dengan log peringatan sistem (logs/events_*.csv), lalu hitung confusion matrix & metrik.

Pakai (di Jetson atau laptop, Python 3 tanpa library tambahan):
  python3 tools/analisis_kantuk.py                       # semua sesi di folder logs
  python3 tools/analisis_kantuk.py logs/sesi_R1_*.csv     # sesi tertentu

Aturan penilaian (sesuai Subbab 3.12):
  S3 (YAWN), S4 (NO_FACE), S5 (DROWSY), S6 (PERCLOS): tiap ulangan -> TP jika peringatan yang
     diharapkan muncul di jendela ulangan, FN jika tidak.
  S1 dan tiap ulangan S2: TN jika tidak ada peringatan, FP jika ada peringatan apa pun.
  DROWSY pada S6, dan peringatan di luar jendela skenario selama sesi -> FP tambahan.
  JEDA tidak dinilai (hanya dicatat).
"""
import csv
import glob
import io
import os
import statistics
import sys

GRACE_MS = 2000
DRIVER_TYPES = {"DROWSY", "YAWN", "PERCLOS", "NO_FACE"}
EXPECT = {"S3": "YAWN", "S4": "NO_FACE", "S5": "DROWSY", "S6": "PERCLOS"}
NEGATIVE = {"S1", "S2"}
LOG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logs"))


def load_events():
    ev = []
    for p in glob.glob(os.path.join(LOG_DIR, "events_*.csv")):
        # file log yang terpotong (listrik mati / program dihentikan paksa) bisa berisi byte NUL
        with open(p, "rb") as f:
            text = f.read().replace(b"\x00", b"").decode("utf-8", "ignore")
        if True:
            for r in csv.DictReader(io.StringIO(text)):
                if r.get("tipe") in DRIVER_TYPES:
                    try:
                        ev.append({"ts": int(float(r["ts_ms"])), "tipe": r["tipe"],
                                   "buzzer_ms": float(r["respon_buzzer_ms"]) if r.get("respon_buzzer_ms") else None,
                                   "file": os.path.basename(p)})
                    except ValueError:
                        pass
    ev.sort(key=lambda e: e["ts"])
    return ev


def fmt_pct(x):
    return "{:.1f}%".format(x * 100) if x is not None else "-"


def metrics(tp, fp, fn, tn):
    n = tp + fp + fn + tn
    acc = (tp + tn) / n if n else None
    pr = tp / (tp + fp) if tp + fp else None
    rc = tp / (tp + fn) if tp + fn else None
    f1 = 2 * pr * rc / (pr + rc) if pr and rc else None
    return acc, pr, rc, f1


def main(args):
    files = []
    for a in args or [os.path.join(LOG_DIR, "sesi_*.csv")]:
        files.extend(glob.glob(a))
    files = sorted(set(files))
    if not files:
        raise SystemExit("Tidak ada file sesi_*.csv di {}".format(LOG_DIR))
    events = load_events()

    detail = [["responden", "kacamata", "skenario", "ulangan", "harapan", "peringatan_muncul", "hasil", "waktu_deteksi_dtk"]]
    sessions = []
    for path in files:
        with open(path, "rb") as f:
            text = f.read().replace(b"\x00", b"").decode("utf-8", "ignore")
        rows = [r for r in csv.DictReader(io.StringIO(text)) if r.get("ulangan") not in ("0", None) and r.get("mulai_ms")]
        if not rows:
            continue
        resp, kac = rows[0]["responden"], rows[0]["kacamata"]
        s_start, s_end = int(rows[0]["mulai_ms"]), int(rows[-1]["selesai_ms"]) + GRACE_MS
        sess_ev = [e for e in events if s_start <= e["ts"] <= s_end]
        used = set()
        c = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
        per = {}
        for r in rows:
            k, u = r["skenario"], r["ulangan"]
            a, b = int(r["mulai_ms"]), int(r["selesai_ms"]) + GRACE_MS
            inside = [e for e in sess_ev if a <= e["ts"] <= b]
            for e in inside:
                used.add(id(e))
            types = [e["tipe"] for e in inside]
            hasil, delay = "-", ""
            if k in EXPECT:
                hit = [e for e in inside if e["tipe"] == EXPECT[k]]
                hasil = "TP" if hit else "FN"
                if hit:
                    delay = round((hit[0]["ts"] - a) / 1000.0, 2)
                c[hasil] += 1
                if k == "S6" and "DROWSY" in types:
                    c["FP"] += 1
                    hasil += "+FP(DROWSY)"
            elif k in NEGATIVE:
                hasil = "FP" if inside else "TN"
                c[hasil] += 1
            per.setdefault(k, []).append(hasil)
            detail.append([resp, kac, k, u, r["ekspektasi"], " ".join(types) or "-", hasil, delay])
        outside = [e for e in sess_ev if id(e) not in used]
        c["FP"] += len(outside)
        for e in outside:
            detail.append([resp, kac, "LUAR", "", "tidak ada peringatan", e["tipe"], "FP", ""])
        sessions.append({"resp": resp, "kac": kac, "c": c, "per": per, "ev": sess_ev, "outside": len(outside)})

    # ---------- cetak ----------
    print("\n=== HASIL PER SESI ===")
    print("{:<6} {:<8} {:>4} {:>4} {:>4} {:>4}  {:>8} {:>9} {:>8} {:>7}  {}".format(
        "Resp", "Kacamata", "TP", "FP", "FN", "TN", "Akurasi", "Precision", "Recall", "F1", "luar skenario"))
    tot = {"ya": {"TP": 0, "FP": 0, "FN": 0, "TN": 0}, "tidak": {"TP": 0, "FP": 0, "FN": 0, "TN": 0}}
    for s in sessions:
        m = metrics(s["c"]["TP"], s["c"]["FP"], s["c"]["FN"], s["c"]["TN"])
        print("{:<6} {:<8} {:>4} {:>4} {:>4} {:>4}  {:>8} {:>9} {:>8} {:>7}  {}".format(
            s["resp"], s["kac"], s["c"]["TP"], s["c"]["FP"], s["c"]["FN"], s["c"]["TN"], *[fmt_pct(x) for x in m], s["outside"]))
        for k in tot[s["kac"]]:
            tot[s["kac"]][k] += s["c"][k]

    print("\n=== GABUNGAN ===")
    ringkas = [["kelompok", "TP", "FP", "FN", "TN", "akurasi", "precision", "recall", "f1"]]
    allc = {k: tot["ya"][k] + tot["tidak"][k] for k in ("TP", "FP", "FN", "TN")}
    for name, c in (("Tanpa kacamata", tot["tidak"]), ("Berkacamata", tot["ya"]), ("SEMUA", allc)):
        if sum(c.values()) == 0:
            continue
        m = metrics(c["TP"], c["FP"], c["FN"], c["TN"])
        print("{:<15} TP {:>3} FP {:>3} FN {:>3} TN {:>3} | akurasi {} precision {} recall {} F1 {}".format(
            name, c["TP"], c["FP"], c["FN"], c["TN"], *[fmt_pct(x) for x in m]))
        ringkas.append([name, c["TP"], c["FP"], c["FN"], c["TN"]] + [round(x * 100, 1) if x is not None else "" for x in m])

    print("\n=== DETEKSI PER SKENARIO (semua sesi) ===")
    for k in ("S1", "S2", "S3", "S4", "S5", "S6"):
        hs = [h for s in sessions for h in s["per"].get(k, [])]
        if hs:
            ok = sum(1 for h in hs if h.startswith("TP") or h == "TN")
            print("{:<4} {:>3}/{:<3} sesuai harapan ({})".format(k, ok, len(hs), fmt_pct(ok / len(hs))))

    print("\n=== WAKTU DETEKSI (mulai aksi -> peringatan) & RESPON BUZZER ===")
    dl = {}
    for r in detail[1:]:
        if r[7] != "":
            dl.setdefault(EXPECT.get(r[2], r[2]), []).append(r[7])
    bz = {}
    for s in sessions:
        for e in s["ev"]:
            if e["buzzer_ms"] is not None:
                bz.setdefault(e["tipe"], []).append(e["buzzer_ms"])
    lat = [["tipe", "n_deteksi", "deteksi_median_dtk", "deteksi_min", "deteksi_maks", "n_buzzer", "buzzer_median_ms", "buzzer_min", "buzzer_maks"]]
    for t in ("DROWSY", "YAWN", "NO_FACE", "PERCLOS"):
        d, b = dl.get(t, []), bz.get(t, [])
        row = [t, len(d)] + ([round(statistics.median(d), 2), min(d), max(d)] if d else ["", "", ""]) \
            + [len(b)] + ([round(statistics.median(b), 1), min(b), max(b)] if b else ["", "", ""])
        lat.append(row)
        print("{:<8} deteksi n={:<3} median {} dtk | buzzer n={:<3} median {} ms (min {}, maks {})".format(
            t, row[1], row[2] if d else "-", row[5], row[6] if b else "-", row[7] if b else "-", row[8] if b else "-"))

    out = os.path.join(LOG_DIR, "hasil_kantuk")
    for name, data in (("_ulangan.csv", detail), ("_ringkas.csv", ringkas), ("_waktu.csv", lat)):
        with open(out + name, "w", newline="") as f:
            csv.writer(f).writerows(data)
    print("\nTersimpan: {0}_ulangan.csv, {0}_ringkas.csv, {0}_waktu.csv".format(out))


if __name__ == "__main__":
    main(sys.argv[1:])
