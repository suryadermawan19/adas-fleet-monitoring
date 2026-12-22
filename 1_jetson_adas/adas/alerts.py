"""
Peringatan ke pengemudi lewat buzzer aktif + LED RGB indikator (GPIO Jetson, mode BOARD).

Perangkat yang didukung (atur di config.py):
  * Modul buzzer aktif 3 pin (VCC, I/O, GND) dengan transistor bawaan. Modul "低电平触发" =
    aktif LOW -> BUZZER_ACTIVE_LOW = True. VCC modul WAJIB ke 3.3V (bukan 5V) agar GPIO 3.3V
    bisa mematikannya.
  * Buzzer + transistor NPN 2N2222 rakitan sendiri -> aktif HIGH -> BUZZER_ACTIVE_LOW = False.
  * LED RGB KY-009 (katoda bersama, pin R/G/B/-) -> RGB_LED_PINS = (R, G, B). Pakai resistor
    220-330 ohm di tiap kaki R/G/B (KY-009 tidak punya resistor).

Warna LED:  hijau = sistem berjalan normal
            kuning = peringatan ringan (YAWN, NO_FACE)
            merah  = peringatan berat (DROWSY, PERCLOS, FCW), berkedip bersama buzzer
Kalau Jetson.GPIO tidak tersedia (mis. uji di laptop), bunyi diganti print + bell terminal.

Pola bunyi berbeda per jenis peringatan supaya pengemudi bisa membedakan:
  DROWSY / PERCLOS : 1 bunyi panjang (1.5 dtk)
  YAWN / NO_FACE   : 2 bunyi pendek
  FCW              : 4 bunyi cepat
  LDW (keluar jalur): 3 bunyi sedang
"""
import sys
import threading
import time

PATTERNS = {
    "DROWSY": [(1.5, 0.0)],
    "PERCLOS": [(1.5, 0.0)],
    "YAWN": [(0.25, 0.2), (0.25, 0.0)],
    "NO_FACE": [(0.25, 0.2), (0.25, 0.0)],
    "FCW": [(0.12, 0.08)] * 4,
    "LDW": [(0.3, 0.15)] * 3,
}

COLORS = {"off": (0, 0, 0), "green": (0, 1, 0), "yellow": (1, 1, 0), "red": (1, 0, 0), "blue": (0, 0, 1)}
ALERT_COLOR = {"DROWSY": "red", "PERCLOS": "red", "FCW": "red", "LDW": "red", "YAWN": "yellow", "NO_FACE": "yellow"}


class Alerter(object):

    def __init__(self, buzzer_pin=None, led_pin=None, enabled=True, active_low=False, rgb_pins=None):
        self.gpio = None
        self.buzzer_pin = buzzer_pin
        self.led_pin = led_pin
        self.active_low = active_low
        self.rgb_pins = tuple(rgb_pins) if rgb_pins else None
        self.lock = threading.Lock()
        self.busy = False
        if enabled and buzzer_pin is not None:
            try:
                import Jetson.GPIO as GPIO
                GPIO.setwarnings(False)
                GPIO.setmode(GPIO.BOARD)
                GPIO.setup(buzzer_pin, GPIO.OUT, initial=self._level(GPIO, False))
                if led_pin is not None:
                    GPIO.setup(led_pin, GPIO.OUT, initial=GPIO.LOW)
                if self.rgb_pins:
                    for p in self.rgb_pins:
                        GPIO.setup(p, GPIO.OUT, initial=GPIO.LOW)
                self.gpio = GPIO
                print("[ALERT] Buzzer di pin BOARD {} ({})".format(
                    buzzer_pin, "aktif LOW" if active_low else "aktif HIGH"))
                if self.rgb_pins:
                    print("[ALERT] LED RGB di pin BOARD R/G/B = {}".format(self.rgb_pins))
                self.set_color("green")
            except Exception as e:  # noqa
                print("[ALERT] GPIO tidak tersedia ({}), peringatan hanya di layar/terminal".format(e))

    def _level(self, GPIO, on):
        return GPIO.HIGH if (on != self.active_low) else GPIO.LOW

    def set_color(self, name):
        if self.gpio is None or not self.rgb_pins:
            return
        for pin, v in zip(self.rgb_pins, COLORS.get(name, COLORS["off"])):
            self.gpio.output(pin, self.gpio.HIGH if v else self.gpio.LOW)

    def trigger(self, event_type):
        """Bunyikan pola di thread terpisah. Return waktu (time.time()) buzzer mulai berbunyi."""
        with self.lock:
            if self.busy:
                return time.time()
            self.busy = True
        t_on = time.time()
        threading.Thread(target=self._play,
                         args=(PATTERNS.get(event_type, [(0.5, 0.0)]), ALERT_COLOR.get(event_type, "red")),
                         daemon=True).start()
        return t_on

    def _set(self, on, color="red"):
        if self.gpio is None:
            return
        self.gpio.output(self.buzzer_pin, self._level(self.gpio, on))
        if self.led_pin is not None:
            self.gpio.output(self.led_pin, self.gpio.HIGH if on else self.gpio.LOW)
        if self.rgb_pins:
            self.set_color(color if on else "off")

    def _play(self, pattern, color):
        try:
            if self.gpio is None:
                sys.stdout.write("\a")
                sys.stdout.flush()
            for on_s, off_s in pattern:
                self._set(True, color)
                time.sleep(on_s)
                self._set(False)
                time.sleep(off_s)
        finally:
            self.set_color("green")
            with self.lock:
                self.busy = False

    def test(self):
        """Uji wiring: LED merah/hijau/biru bergantian + buzzer bunyi 2x."""
        for c in ("red", "green", "blue"):
            print("  LED", c)
            self.set_color(c)
            time.sleep(0.8)
        self.set_color("off")
        for _ in range(2):
            print("  buzzer ON")
            self._set(True, "red")
            time.sleep(0.4)
            self._set(False)
            time.sleep(0.4)
        self.set_color("green")

    def cleanup(self):
        if self.gpio is not None:
            try:
                self._set(False)
                self.set_color("off")
                self.gpio.cleanup()
            except Exception:  # noqa
                pass


if __name__ == "__main__":
    # Uji wiring tanpa menjalankan program utama:  python3 -m adas.alerts
    import os
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
    import config
    a = Alerter(config.BUZZER_PIN, getattr(config, "LED_PIN", None),
                active_low=getattr(config, "BUZZER_ACTIVE_LOW", False),
                rgb_pins=getattr(config, "RGB_LED_PINS", None))
    if a.gpio is None:
        raise SystemExit("GPIO tidak tersedia. Jalankan di Jetson (cek: groups harus memuat gpio).")
    try:
        a.test()
        print("Selesai. Lampu harusnya hijau sekarang.")
        time.sleep(2)
    finally:
        a.cleanup()
