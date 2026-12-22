"""
Pembaca GPS u-blox NEO-6M lewat UART (NMEA 0183, 9600 baud).
Parser ringan untuk kalimat RMC (posisi, kecepatan, arah) dan GGA (kualitas fix, satelit).
"""
import threading
import time


def _checksum_ok(sentence):
    if "*" not in sentence:
        return False
    body, cs = sentence[1:].split("*", 1)
    calc = 0
    for ch in body:
        calc ^= ord(ch)
    try:
        return calc == int(cs[:2], 16)
    except ValueError:
        return False


def _to_deg(value, hemi):
    if not value:
        return None
    dot = value.index(".")
    deg = float(value[:dot - 2])
    minutes = float(value[dot - 2:])
    d = deg + minutes / 60.0
    return -d if hemi in ("S", "W") else d


def parse_nmea(line, state):
    """Perbarui dict state dari satu baris NMEA. Return True jika ada perubahan posisi."""
    line = line.strip()
    if not line.startswith("$") or not _checksum_ok(line):
        return False
    parts = line.split("*")[0].split(",")
    kind = parts[0][3:]  # GPRMC / GNRMC -> RMC
    if kind == "RMC" and len(parts) >= 10:
        state["rmc_valid"] = parts[2] == "A"
        if state["rmc_valid"]:
            state["lat"] = _to_deg(parts[3], parts[4])
            state["lng"] = _to_deg(parts[5], parts[6])
            state["speed"] = float(parts[7]) * 1.852 if parts[7] else 0.0   # knot -> km/j
            state["heading"] = float(parts[8]) if parts[8] else None
            state["fix_time"] = time.time()
            return True
    elif kind == "GGA" and len(parts) >= 8:
        state["quality"] = int(parts[6]) if parts[6] else 0
        state["satellites"] = int(parts[7]) if parts[7] else 0
    return False


class GpsReader(threading.Thread):

    def __init__(self, port, baud):
        threading.Thread.__init__(self, name="gps", daemon=True)
        self.port, self.baud = port, baud
        self.state = {"lat": None, "lng": None, "speed": 0.0, "heading": None, "fix_time": 0.0,
                      "quality": 0, "satellites": 0, "rmc_valid": False}
        self.lock = threading.Lock()
        self.running = True
        self.connected = False

    def run(self):
        try:
            import serial
        except ImportError:
            print("[GPS] pyserial belum terpasang (sudo apt install python3-serial). GPS dinonaktifkan.")
            return
        while self.running:
            try:
                with serial.Serial(self.port, self.baud, timeout=1) as ser:
                    self.connected = True
                    print("[GPS] Terhubung ke {} @ {}".format(self.port, self.baud))
                    while self.running:
                        raw = ser.readline()
                        if not raw:
                            continue
                        line = raw.decode("ascii", errors="ignore")
                        with self.lock:
                            parse_nmea(line, self.state)
            except Exception as e:  # noqa
                self.connected = False
                print("[GPS] {} tidak bisa dibuka: {} (coba lagi 10 dtk)".format(self.port, e))
                time.sleep(10)

    def position(self):
        """Return (lat, lng, speed_kmh, heading, has_fix). Fix dianggap basi jika > 5 dtk."""
        with self.lock:
            s = dict(self.state)
        fix = s["rmc_valid"] and s["lat"] is not None and time.time() - s["fix_time"] < 5
        return s["lat"], s["lng"], s["speed"], s["heading"], fix, s["satellites"]

    def stop(self):
        self.running = False


if __name__ == "__main__":
    # Uji GPS tanpa program utama:  python3 -m adas.gps   (Ctrl+C untuk berhenti)
    import os
    import sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
    import config
    import serial
    print("Membaca {} @ {} ... (fix pertama di luar ruangan bisa 1-5 menit)".format(config.GPS_PORT, config.GPS_BAUD))
    st = {"lat": None, "lng": None, "speed": 0.0, "heading": None, "fix_time": 0.0,
          "quality": 0, "satellites": 0, "rmc_valid": False}
    n_lines, n_valid, last_print, t0 = 0, 0, 0.0, time.time()
    try:
        with serial.Serial(config.GPS_PORT, config.GPS_BAUD, timeout=1) as ser:
            while True:
                raw = ser.readline()
                if raw:
                    n_lines += 1
                    line = raw.decode("ascii", errors="ignore").strip()
                    if line.startswith("$") and _checksum_ok(line):
                        n_valid += 1
                    if n_lines <= 5:
                        print("  contoh NMEA:", line[:80])
                    parse_nmea(line, st)
                if time.time() - last_print >= 2:
                    last_print = time.time()
                    fix = st["rmc_valid"] and st["lat"] is not None
                    print("[{:4.0f}s] baris={} valid={} satelit={} fix={} {}".format(
                        time.time() - t0, n_lines, n_valid, st["satellites"], "YA" if fix else "belum",
                        "lat={:.6f} lng={:.6f} {:.1f} km/j".format(st["lat"], st["lng"], st["speed"]) if fix else ""))
                    if n_lines == 0 and time.time() - t0 > 6:
                        print("  !! Tidak ada data sama sekali: cek kabel TX GPS -> pin 10, VCC & GND, "
                              "dan nvgetty sudah dimatikan (./setup_jetson.sh hardware).")
    except KeyboardInterrupt:
        pass
