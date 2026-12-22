"""
Evaluasi deteksi objek pada rekaman video jalan (bahan Bab 4).

Langkah:
  1) Ambil 1 frame tiap --interval detik dari video.
  2) Jalankan model yang SAMA dengan sistem (detectNet ssd-mobilenet-v2, TensorRT) + catat waktu inferensi.
  3) Simpan frame beranotasi (kotak bernomor) + keputusan FCW sistem (dekat / aman).
  4) Buat halaman review.html -> kamu isi jumlah objek sebenarnya & jumlah kotak yang benar
     di browser (laptop), lalu ekspor CSV -> hitung dengan tools/hitung_metrik.py

Contoh (jalankan di Jetson, dari folder adas-jetson):
  python3 tools/eval_video.py rekaman_siang.mp4 --kondisi siang --interval 2 --max-frames 60
  python3 tools/eval_video.py rekaman_sore.mp4  --kondisi sore  --interval 2 --max-frames 60
Hasil: folder eval_<nama_video>/ (salin ke laptop, buka review.html di Chrome/Edge).
"""
import argparse
import csv
import json
import os
import statistics
import sys
import time

import cv2

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import config  # noqa: E402
from adas import jetson_ai  # noqa: E402
from adas.front_pipeline import is_close  # noqa: E402

LABEL_ID = {"person": "Orang", "bicycle": "Sepeda", "car": "Mobil", "motorcycle": "Motor", "bus": "Bus", "truck": "Truk"}
COLORS = {"person": (0, 200, 255), "bicycle": (255, 200, 0), "car": (0, 255, 0),
          "motorcycle": (255, 0, 255), "bus": (255, 128, 0), "truck": (0, 128, 255)}

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--kondisi", default="umum", help="label kondisi, mis. siang / sore / macet / malam")
    p.add_argument("--interval", type=float, default=2.0, help="ambil 1 frame tiap N detik")
    p.add_argument("--start", type=float, default=0.0, help="mulai dari detik ke-")
    p.add_argument("--max-frames", type=int, default=60)
    p.add_argument("--threshold", type=float, default=config.OBJECT_THRESHOLD)
    p.add_argument("--out", default=None)
    a = p.parse_args()

    if not jetson_ai.available():
        raise SystemExit("jetson-inference tidak ditemukan. Jalankan di Jetson (./setup_jetson.sh jetson-inference).")

    name = os.path.splitext(os.path.basename(a.video))[0]
    out = a.out or "eval_{}".format(name)
    img_dir = os.path.join(out, "frames")
    if not os.path.isdir(img_dir):
        os.makedirs(img_dir)

    cap = cv2.VideoCapture(a.video)
    if not cap.isOpened():
        raise SystemExit("Video tidak bisa dibuka: " + a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
    duration = total / fps if total else 0
    print("Video: {} | {:.1f} FPS | durasi {:.0f} dtk".format(a.video, fps, duration))

    net = jetson_ai.jinf.detectNet(config.OBJECT_NETWORK, threshold=a.threshold)
    wanted = set(config.FCW_CLASSES)

    frames, det_rows, times = [], [], []
    t_video = a.start
    warm = True
    while len(frames) < a.max_frames and (not duration or t_video < duration):
        cap.set(cv2.CAP_PROP_POS_MSEC, t_video * 1000)
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.resize(frame, (config.CAM_WIDTH, config.CAM_HEIGHT))
        h, w = frame.shape[:2]
        cuda = jetson_ai.to_cuda(frame)
        if warm:  # pemanasan GPU, tidak dihitung
            for _ in range(3):
                net.Detect(cuda, overlay="none")
            warm = False
        t0 = time.time()
        dets = net.Detect(cuda, overlay="none")
        ms = (time.time() - t0) * 1000
        times.append(ms)

        fid = len(frames) + 1
        annot = frame.copy()
        pred, boxes, fcw = {}, [], False
        n = 0
        for d in dets:
            label = net.GetClassDesc(d.ClassID)
            if label not in wanted:
                continue
            n += 1
            box = (int(d.Left), int(d.Top), int(d.Right), int(d.Bottom))
            close = is_close(box, w, h)
            fcw = fcw or close
            pred[label] = pred.get(label, 0) + 1
            col = (0, 0, 255) if close else COLORS.get(label, (0, 255, 0))
            cv2.rectangle(annot, box[:2], box[2:], col, 2)
            tag = "#{} {} {:.2f}".format(n, LABEL_ID.get(label, label), d.Confidence)
            cv2.rectangle(annot, (box[0], max(0, box[1] - 16)), (box[0] + 9 * len(tag), box[1]), col, -1)
            cv2.putText(annot, tag, (box[0] + 2, max(11, box[1] - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1)
            boxes.append({"no": n, "label": label, "conf": round(float(d.Confidence), 3), "box": box, "close": close})
            det_rows.append([fid, round(t_video, 1), a.kondisi, n, label, round(float(d.Confidence), 3)] + list(box) + [int(close)])
        zx1, zx2 = int(config.FCW_ZONE_X[0] * w), int(config.FCW_ZONE_X[1] * w)
        cv2.line(annot, (zx1, int(h * 0.4)), (zx1, h), (0, 255, 255), 1)
        cv2.line(annot, (zx2, int(h * 0.4)), (zx2, h), (0, 255, 255), 1)
        cv2.putText(annot, "FCW: {}".format("DEKAT" if fcw else "aman"), (8, h - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255) if fcw else (0, 255, 0), 2)

        fname = "f{:03d}.jpg".format(fid)
        cv2.imwrite(os.path.join(img_dir, fname), annot, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        frames.append({"id": fid, "file": "frames/" + fname, "t": round(t_video, 1), "kondisi": a.kondisi,
                       "pred": pred, "fcw": fcw, "ms": round(ms, 1), "boxes": boxes})
        print("  frame {:3d} @ {:6.1f}s | {} objek | {:.1f} ms | FCW {}".format(fid, t_video, n, ms, "DEKAT" if fcw else "aman"))
        t_video += a.interval
    cap.release()

    if not frames:
        raise SystemExit("Tidak ada frame yang terbaca.")

    with open(os.path.join(out, "deteksi.csv"), "w") as f:
        w_ = csv.writer(f)
        w_.writerow(["frame", "waktu_detik", "kondisi", "no_kotak", "kelas", "confidence", "x1", "y1", "x2", "y2", "fcw_dekat"])
        w_.writerows(det_rows)

    summary = {
        "video": os.path.basename(a.video), "kondisi": a.kondisi, "model": config.OBJECT_NETWORK,
        "threshold": a.threshold, "jumlah_frame": len(frames),
        "inferensi_ms_rata2": round(statistics.mean(times), 2),
        "inferensi_ms_median": round(statistics.median(times), 2),
        "inferensi_ms_min": round(min(times), 2), "inferensi_ms_maks": round(max(times), 2),
        "fps_inferensi_rata2": round(1000.0 / statistics.mean(times), 1),
    }
    with open(os.path.join(out, "ringkasan_inferensi.json"), "w") as f:
        json.dump(summary, f, indent=2)

    with open(os.path.join(HERE, "review_template.html"), encoding="utf-8") as f:
        html = f.read()
    payload = {"meta": summary, "frames": frames, "labels": LABEL_ID}
    html = html.replace("/*__DATA__*/null", json.dumps(payload))
    with open(os.path.join(out, "review.html"), "w", encoding="utf-8") as f:
        f.write(html)

    print("\nSelesai: {} frame".format(len(frames)))
    print("Waktu inferensi rata-rata {} ms (≈ {} FPS)".format(summary["inferensi_ms_rata2"], summary["fps_inferensi_rata2"]))
    print("Salin folder '{}' ke laptop, buka review.html, isi, lalu klik 'Ekspor CSV'.".format(out))


if __name__ == "__main__":
    main()
