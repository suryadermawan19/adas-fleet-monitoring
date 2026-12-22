"""
Uji objek di luar kelas sistem (permintaan pembimbing): video berisi hewan, tanpa kendaraan/orang.

Yang dibuktikan:
  * Model SSD-MobileNet-v2 (COCO) memang bisa mengenali hewan (kelas cat, dog, cow, ...),
    tetapi sistem MENYARING hasil model dan hanya memakai FCW_CLASSES
    (orang, sepeda, mobil, motor, bus, truk) -> hewan diabaikan, tidak ada kotak/peringatan.
  * Jika hewan salah dikenali sebagai salah satu FCW_CLASSES (mis. sapi -> "person"),
    deteksi itu tercatat sebagai DETEKSI KELIRU dan dihitung apakah sampai memicu FCW.

Setiap frame video diproses (sama seperti sistem), logika FCW disimulasikan dengan
waktu video, dan 1 frame tiap --interval detik disimpan beranotasi:
  abu-abu = terdeteksi model tapi DIABAIKAN sistem, merah = dipakai sistem (keliru).

Contoh (di Jetson, dari folder adas-jetson; hentikan dulu layanan: sudo systemctl stop adas-jetson):
  python3 tools/uji_hewan.py hewan1.mp4 --hewan "sapi di jalan"
  python3 tools/uji_hewan.py hewan2.mp4 --hewan "kucing"
  python3 tools/ringkas_hewan.py            # gabungkan semua hasil -> tabel untuk Bab IV
Hasil per video: folder uji_hewan_<nama>/ (deteksi.csv, ringkasan.json, frames/, montase.jpg)
"""
import argparse
import csv
import json
import os
import sys

import cv2

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import config  # noqa: E402
from adas import jetson_ai  # noqa: E402
from adas.front_pipeline import FcwLogic, is_close  # noqa: E402

HEWAN_COCO = {"bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe"}
NAMA = {"bird": "burung", "cat": "kucing", "dog": "anjing", "horse": "kuda", "sheep": "domba", "cow": "sapi",
        "elephant": "gajah", "bear": "beruang", "zebra": "zebra", "giraffe": "jerapah",
        "person": "orang", "bicycle": "sepeda", "car": "mobil", "motorcycle": "motor", "bus": "bus", "truck": "truk"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--hewan", default="", help="keterangan isi video, mis. 'sapi di jalan'")
    p.add_argument("--interval", type=float, default=1.0, help="simpan 1 frame beranotasi tiap N detik")
    p.add_argument("--max-detik", type=float, default=120.0, help="proses paling lama N detik video")
    p.add_argument("--out", default=None)
    a = p.parse_args()

    if not jetson_ai.available():
        raise SystemExit("jetson-inference tidak ditemukan. Jalankan di Jetson.")
    name = os.path.splitext(os.path.basename(a.video))[0]
    out = a.out or "uji_hewan_{}".format(name)
    fdir = os.path.join(out, "frames")
    if not os.path.isdir(fdir):
        os.makedirs(fdir)

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit("Video tidak bisa dibuka: " + a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    # model & ambang SAMA dengan sistem
    net = jetson_ai.load_detectnet(config.OBJECT_NETWORK, config.OBJECT_THRESHOLD)
    wanted = set(config.FCW_CLASSES)
    fcw = FcwLogic()

    rows = []
    n = 0
    frames_model_hewan = frames_sistem = 0
    fcw_events = []
    saved = []
    next_save = 0.0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = n / fps
        n += 1
        if t > a.max_detik:
            break
        h, w = frame.shape[:2]
        dets = jetson_ai.detect(net, frame, True)
        kept, closest, ada_hewan = [], None, False
        for d in dets:
            label = net.GetClassDesc(d.ClassID)
            box = (int(d.Left), int(d.Top), int(d.Right), int(d.Bottom))
            dipakai = label in wanted
            dekat = dipakai and is_close(box, w, h)
            ada_hewan |= label in HEWAN_COCO
            rows.append([name, round(t, 2), label, NAMA.get(label, label), round(d.Confidence, 3),
                         "ya" if dipakai else "tidak", "ya" if dekat else "tidak"] + list(box))
            if dipakai:
                kept.append((label, d.Confidence, box))
                area = (box[2] - box[0]) * (box[3] - box[1]) / float(w * h)
                if dekat and (closest is None or area > closest["area_ratio"]):
                    closest = {"label": label, "conf": d.Confidence, "area_ratio": area}
            if t >= next_save:
                col = (0, 0, 255) if dipakai else (160, 160, 160)
                cv2.rectangle(frame, box[:2], box[2:], col, 2)
                txt = "{} {:.2f} {}".format(NAMA.get(label, label), d.Confidence,
                                            "DIPAKAI SISTEM" if dipakai else "diabaikan")
                cv2.putText(frame, txt, (box[0], max(14, box[1] - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
                cv2.putText(frame, txt, (box[0], max(14, box[1] - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1)
        frames_model_hewan += int(ada_hewan)
        frames_sistem += int(bool(kept))
        ev = fcw.update(t, closest)
        if ev is not None:
            fcw_events.append({"detik": round(t, 2), **ev})
        if t >= next_save:
            status = "Sistem: {} objek, {}".format(len(kept), "PERINGATAN FCW" if ev else "tanpa peringatan")
            cv2.putText(frame, status, (8, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
            cv2.putText(frame, status, (8, h - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                        (0, 0, 255) if kept else (0, 255, 0), 1)
            fn = os.path.join(fdir, "f{:04d}_{:06.1f}s.jpg".format(len(saved) + 1, t))
            cv2.imwrite(fn, frame)
            saved.append((fn, ada_hewan, bool(kept)))
            next_save += a.interval
    cap.release()

    with open(os.path.join(out, "deteksi.csv"), "w") as f:
        wr = csv.writer(f)
        wr.writerow(["video", "detik", "kelas", "kelas_id", "keyakinan", "dipakai_sistem", "zona_dekat",
                     "x1", "y1", "x2", "y2"])
        wr.writerows(rows)

    per_kelas = {}
    for r in rows:
        k = per_kelas.setdefault(r[3], {"deteksi": 0, "dipakai_sistem": r[5] == "ya"})
        k["deteksi"] += 1
    ring = {"video": name, "isi": a.hewan, "frame_diproses": n, "durasi_detik": round(n / fps, 1),
            "frame_model_melihat_hewan": frames_model_hewan,
            "frame_sistem_mendeteksi_objek": frames_sistem,
            "deteksi_per_kelas": per_kelas, "peringatan_fcw": fcw_events,
            "ambang": config.OBJECT_THRESHOLD, "kelas_sistem": sorted(wanted)}
    with open(os.path.join(out, "ringkasan.json"), "w") as f:
        json.dump(ring, f, indent=2)

    # montase 2x3 untuk gambar di naskah: utamakan frame yang hewannya terlihat oleh model
    pilih = [s for s in saved if s[1]][:6] or saved[:6]
    if pilih:
        import numpy as np
        ims = [cv2.resize(cv2.imread(s[0]), (480, 270)) for s in pilih]
        while len(ims) % 3:
            ims.append(np.zeros_like(ims[0]) + 255)
        baris = [np.hstack(ims[i:i + 3]) for i in range(0, len(ims), 3)]
        cv2.imwrite(os.path.join(out, "montase.jpg"), np.vstack(baris))

    print("\n=== {} ({}) ===".format(name, a.hewan or "-"))
    print("Frame diproses           : {} ({:.1f} dtk)".format(n, n / fps))
    print("Frame model melihat hewan: {}".format(frames_model_hewan))
    print("Frame sistem deteksi objek (seharusnya 0): {}".format(frames_sistem))
    print("Peringatan FCW (seharusnya 0): {}".format(len(fcw_events)))
    for k, v in sorted(per_kelas.items(), key=lambda x: -x[1]["deteksi"]):
        print("  {:<8} {:>5} deteksi  -> {}".format(k, v["deteksi"], "DIPAKAI SISTEM (keliru)" if v["dipakai_sistem"] else "diabaikan"))
    print("Hasil di folder:", out)


if __name__ == "__main__":
    main()
