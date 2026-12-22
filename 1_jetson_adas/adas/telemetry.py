"""
Pencatatan performa sistem tiap 1 detik ke CSV (bahan Bab 4):
FPS tiap pipeline, RAM, swap, beban GPU, suhu CPU/GPU, antrean offline, status live view.
"""
import csv
import glob
import os
import threading
import time


def read_meminfo():
    vals = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                vals[k] = int(v.strip().split()[0])  # kB
    except Exception:  # noqa
        return None, None
    used = (vals.get("MemTotal", 0) - vals.get("MemAvailable", 0)) / 1024.0
    swap = (vals.get("SwapTotal", 0) - vals.get("SwapFree", 0)) / 1024.0
    return round(used, 1), round(swap, 1)


def read_temps():
    out = {}
    for zone in glob.glob("/sys/class/thermal/thermal_zone*"):
        try:
            with open(os.path.join(zone, "type")) as f:
                name = f.read().strip()
            with open(os.path.join(zone, "temp")) as f:
                out[name] = int(f.read().strip()) / 1000.0
        except Exception:  # noqa
            pass
    return out.get("CPU-therm"), out.get("GPU-therm")


def read_gpu_load():
    for p in ("/sys/devices/gpu.0/load", "/sys/devices/platform/gpu.0/load"):
        try:
            with open(p) as f:
                return int(f.read().strip()) / 10.0  # persen
        except Exception:  # noqa
            continue
    return None


class Telemetry(threading.Thread):

    def __init__(self, app, path):
        threading.Thread.__init__(self, name="telemetry", daemon=True)
        self.app = app
        self.path = path
        self.running = True
        self.last = {}

    def run(self):
        with open(self.path, "w") as f:
            w = csv.writer(f)
            w.writerow(["waktu", "fps_kantuk", "fps_objek", "ram_mb", "swap_mb", "gpu_load_pct",
                        "suhu_cpu_c", "suhu_gpu_c", "antrean_offline", "live_firebase", "penonton_mjpeg"])
            while self.running:
                ram, swap = read_meminfo()
                tc, tg = read_temps()
                gl = read_gpu_load()
                a = self.app
                row = {
                    "fps_driver": round(a.driver.fps, 1) if a.driver else None,
                    "fps_front": round(a.front.fps, 1) if a.front else None,
                    "ram": ram, "swap": swap, "gpu": gl, "tcpu": tc, "tgpu": tg,
                    "queue": a.uploader.pending if a.uploader else 0,
                    "liveA": int(bool(a.control and a.control.active)),
                    "viewers": a.mjpeg.viewers if a.mjpeg else 0,
                }
                self.last = row
                w.writerow([time.strftime("%H:%M:%S"), row["fps_driver"], row["fps_front"], ram, swap, gl, tc, tg,
                            row["queue"], row["liveA"], row["viewers"]])
                f.flush()
                time.sleep(1.0)

    def stop(self):
        self.running = False
