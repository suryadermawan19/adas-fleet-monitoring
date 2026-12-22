"""
Download model ke folder models/:
- deploy.prototxt + res10_300x300_ssd_iter_140000.caffemodel  (deteksi wajah OpenCV DNN, cadangan)
- shape_predictor_68_face_landmarks.dat                        (68 landmark wajah, dlib)

Model deteksi objek (ssd-mobilenet-v2) & facenet otomatis diunduh oleh jetson-inference.
Catatan lisensi: model landmark dlib (dataset iBUG 300-W) hanya untuk penggunaan non-komersial.
"""
import bz2
import os
import sys
from urllib.request import urlretrieve

import config

FILES = [
    (config.FACE_PROTO,
     "https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt"),
    (config.FACE_MODEL,
     "https://raw.githubusercontent.com/opencv/opencv_3rdparty/"
     "dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel"),
]
LANDMARK_URL = "http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2"


def progress(block, size, total):
    if total > 0:
        sys.stdout.write("\r  {}%".format(min(100, block * size * 100 // total)))
        sys.stdout.flush()


def main():
    if not os.path.isdir(config.MODEL_DIR):
        os.makedirs(config.MODEL_DIR)
    for name, url in FILES:
        path = os.path.join(config.MODEL_DIR, name)
        if os.path.exists(path):
            print("[OK] {} sudah ada".format(name))
            continue
        print("[DL] {}".format(name))
        urlretrieve(url, path, progress)
        print()
    lm = os.path.join(config.MODEL_DIR, config.LANDMARK_MODEL)
    if os.path.exists(lm):
        print("[OK] {} sudah ada".format(config.LANDMARK_MODEL))
    else:
        bz = lm + ".bz2"
        print("[DL] {} (±60 MB)".format(config.LANDMARK_MODEL))
        urlretrieve(LANDMARK_URL, bz, progress)
        print("\n[..] Mengekstrak...")
        with bz2.BZ2File(bz) as src, open(lm, "wb") as dst:
            dst.write(src.read())
        os.remove(bz)
        print("[OK] {}".format(config.LANDMARK_MODEL))
    print("Selesai. Model ada di folder '{}'.".format(config.MODEL_DIR))


if __name__ == "__main__":
    main()
