"""
Analisis sinyal EAR/MAR per frame (logs/sinyal_*.csv, dari main.py --log-sinyal) terhadap
catatan sesi (logs/sesi_*.csv). Dipakai untuk mengetahui MENGAPA peringatan meleset dan
ambang berapa yang memisahkan mata terbuka vs terpejam pada setiap responden.

Pakai:  python3 tools/analisis_sinyal.py            (semua sesi yang punya file sinyal)
"""
import csv
import glob
import io
import os
import statistics

LOG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logs"))


def read_csv(path):
    with open(path, "rb") as f:
        text = f.read().replace(b"\x00", b"").decode("utf-8", "ignore")
    return list(csv.DictReader(io.StringIO(text)))


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def pct(vals, q):
    if not vals:
        return None
    v = sorted(vals)
    k = max(0, min(len(v) - 1, int(round(q / 100.0 * (len(v) - 1)))))
    return v[k]


def f3(x):
    return "-" if x is None else "{:.3f}".format(x)


def main():
    sig = []
    for p in glob.glob(os.path.join(LOG_DIR, "sinyal_*.csv")):
        for r in read_csv(p):
            t = num(r.get("ts_ms"))
            if t is not None:
                sig.append((t, r))
    sig.sort(key=lambda x: x[0])
    if not sig:
        raise SystemExit("Belum ada logs/sinyal_*.csv. Jalankan main.py dengan --log-sinyal.")

    for sp in sorted(glob.glob(os.path.join(LOG_DIR, "sesi_*.csv"))):
        rows = [r for r in read_csv(sp) if r.get("mulai_ms") and r.get("ulangan") not in ("0", None)]
        if not rows:
            continue
        a0, b0 = num(rows[0]["mulai_ms"]), num(rows[-1]["selesai_ms"])
        ses = [(t, r) for t, r in sig if a0 - 600000 <= t <= b0]
        if not [1 for t, _ in ses if t >= a0]:
            continue
        print("\n" + "=" * 72)
        print(os.path.basename(sp))

        cal = [num(r["ear"]) for t, r in ses if r.get("kalibrasi") == "1" and r.get("wajah") == "1" and t < a0]
        thr = [num(r["ambang"]) for t, r in ses if t >= a0 and num(r.get("ambang"))]
        thr = thr[-1] if thr else None
        base = statistics.median(cal) if cal else None
        print("Kalibrasi: EAR normal (median {} frame) = {} -> ambang = {}".format(len(cal), f3(base), f3(thr)))

        def win(kode, off_a, off_b):
            out = []
            for r in rows:
                if r["skenario"] == kode:
                    a = num(r["mulai_ms"]) + off_a * 1000
                    b = num(r["mulai_ms"]) + off_b * 1000 if off_b is not None else num(r["selesai_ms"])
                    out.extend(x for t, x in ses if a <= t <= b)
            return out

        s1 = win("S1", 0, None)
        s1e = [num(r["ear"]) for r in s1 if r.get("wajah") == "1"]
        s5 = win("S5", 1.0, 3.0)                          # inti mata terpejam (setelah waktu reaksi)
        s5e = [num(r["ear"]) for r in s5 if r.get("wajah") == "1"]
        print("S1 mata terbuka : n={:<4} median EAR {}  persentil-5 {}  wajah terdeteksi {:.0f}%".format(
            len(s1e), f3(statistics.median(s1e) if s1e else None), f3(pct(s1e, 5)),
            100.0 * len(s1e) / len(s1) if s1 else 0))
        print("S5 mata terpejam: n={:<4} median EAR {}  persentil-95 {}  wajah terdeteksi {:.0f}%".format(
            len(s5e), f3(statistics.median(s5e) if s5e else None), f3(pct(s5e, 95)),
            100.0 * len(s5e) / len(s5) if s5 else 0))
        if thr and s1e:
            print("  -> {:.0f}% frame S1 (mata terbuka) terbaca TERTUTUP oleh ambang {}".format(
                100.0 * sum(1 for e in s1e if e < thr) / len(s1e), f3(thr)))
        if thr and s5e:
            print("  -> {:.0f}% frame S5 (mata terpejam) terbaca TERTUTUP oleh ambang {}".format(
                100.0 * sum(1 for e in s5e if e < thr) / len(s5e), f3(thr)))
        if s1e and s5e:
            lo, hi = pct(s5e, 95), pct(s1e, 5)
            if lo < hi:
                best = (lo + hi) / 2
                print("  Ambang pemisah yang disarankan ~ {} ({}x EAR normal)".format(
                    f3(best), "{:.2f}".format(best / base) if base else "-"))
            else:
                print("  !! EAR mata terbuka dan terpejam TUMPANG TINDIH (p5 terbuka {} <= p95 terpejam {}):"
                      " landmark mata tidak dapat membedakan keduanya pada sesi ini".format(f3(hi), f3(lo)))

        # Menguap: 3 kali per set, mulai detik 0, 15, 30, masing-masing 3 dtk
        mx = []
        for off in (0, 15, 30):
            w = win("S3", off + 0.5, off + 3.5)
            m = [num(r["mar"]) for r in w if r.get("wajah") == "1"]
            mx.append(max(m) if m else None)
        ok = [m for m in mx if m is not None]
        print("S3 menguap: MAR maksimum per menguap (median) {}  | menguap yang melewati 0,60: {}/{}".format(
            f3(statistics.median(ok) if ok else None), sum(1 for m in ok if m > 0.6), len(mx)))

        s4 = win("S4", 1.0, 4.0)
        if s4:
            print("S4 menoleh: wajah MASIH terdeteksi pada {:.0f}% frame saat menoleh".format(
                100.0 * sum(1 for r in s4 if r.get("wajah") == "1") / len(s4)))


if __name__ == "__main__":
    main()
