"""
Live view on-demand untuk dashboard.

Mode A (Firebase):
  ControlWatcher membaca /control/{id} tiap 1 dtk. Selama live=true dan heartbeat
  (requestedAt) < 30 dtk, frame kamera terpilih dikirim ke /stream/{id} (JPEG kecil, ±3 FPS).

Mode B (MJPEG + tunnel):
  MjpegServer melayani http://<jetson>:8080/video?cam=front|driver&token=XYZ
  TunnelManager menjalankan 'cloudflared' (quick tunnel) untuk alamat publik HTTPS,
  lalu mengumumkannya di /streamInfo/{id} = {url, token, updatedAt}.
  Frame hanya di-encode saat ada penonton -> tanpa penonton tidak ada beban/kuota.
"""
import base64
import re
import secrets
import shutil
import subprocess
import threading
import time

try:
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from socketserver import ThreadingMixIn
    from urllib.parse import parse_qs, urlparse
except ImportError:  # pragma: no cover
    raise

import cv2

import config


def encode_jpeg(frame, width, quality):
    h, w = frame.shape[:2]
    if w != width:
        frame = cv2.resize(frame, (width, int(h * width / float(w))))
    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    return buf.tobytes() if ok else None


# ============================ Mode A ============================
class ControlWatcher(threading.Thread):

    def __init__(self, client, vehicle_id, frames):
        threading.Thread.__init__(self, name="live-firebase", daemon=True)
        self.client, self.vid, self.frames = client, vehicle_id, frames
        self.running = True
        self.active = False
        self.camera = "front"
        self.sent = 0

    def run(self):
        last_poll = 0.0
        seq = 0
        while self.running:
            now = time.time()
            if now - last_poll >= config.CONTROL_POLL_SEC:
                last_poll = now
                try:
                    c = self.client.rtdb_get("control/" + self.vid) or {}
                    fresh = (now * 1000 - (c.get("requestedAt") or 0)) < config.CONTROL_TIMEOUT_SEC * 1000
                    was = self.active
                    self.active = bool(c.get("live")) and fresh
                    self.camera = c.get("camera") or "front"
                    if self.active and not was:
                        print("[LIVE-A] Operator meminta live view ({})".format(self.camera))
                    if was and not self.active:
                        print("[LIVE-A] Live view dihentikan")
                except Exception as e:  # noqa
                    print("[LIVE-A] Gagal membaca perintah: {}".format(str(e)[:100]))
            if not self.active:
                time.sleep(0.2)
                continue
            t0 = time.time()
            frame = self.frames.get(self.camera)
            if frame is not None:
                jpg = encode_jpeg(frame, config.STREAM_WIDTH, config.STREAM_QUALITY)
                seq += 1
                try:
                    self.client.rtdb_put("stream/" + self.vid, {
                        "frame": base64.b64encode(jpg).decode("ascii"), "camera": self.camera,
                        "ts": int(time.time() * 1000), "seq": seq})
                    self.sent += 1
                except Exception as e:  # noqa
                    print("[LIVE-A] Gagal kirim frame: {}".format(str(e)[:100]))
            time.sleep(max(0.0, 1.0 / config.STREAM_FPS - (time.time() - t0)))

    def stop(self):
        self.running = False


# ============================ Mode B ============================
class _ThreadingServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class MjpegServer(threading.Thread):

    def __init__(self, frames, port, token):
        threading.Thread.__init__(self, name="mjpeg", daemon=True)
        self.frames, self.port, self.token = frames, port, token
        self.viewers = 0
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                u = urlparse(self.path)
                q = parse_qs(u.query)
                if u.path == "/health":
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b"ok")
                    return
                if u.path != "/video":
                    self.send_error(404)
                    return
                if q.get("token", [""])[0] != outer.token:
                    self.send_error(403, "token salah")
                    return
                cam = q.get("cam", ["front"])[0]
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-cache, no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                outer.viewers += 1
                print("[LIVE-B] Penonton terhubung ({}), total {}".format(cam, outer.viewers))
                try:
                    while True:
                        t0 = time.time()
                        frame = outer.frames.get(cam)
                        if frame is not None:
                            jpg = encode_jpeg(frame, config.MJPEG_WIDTH, config.MJPEG_QUALITY)
                            self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                             + str(len(jpg)).encode() + b"\r\n\r\n" + jpg + b"\r\n")
                        time.sleep(max(0.0, 1.0 / config.MJPEG_FPS - (time.time() - t0)))
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
                finally:
                    outer.viewers -= 1
                    print("[LIVE-B] Penonton terputus, sisa {}".format(outer.viewers))

        self.httpd = _ThreadingServer(("0.0.0.0", port), Handler)

    def run(self):
        self.httpd.serve_forever()

    def stop(self):
        self.httpd.shutdown()


class TunnelManager(threading.Thread):

    URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")

    def __init__(self, client, vehicle_id, port, token):
        threading.Thread.__init__(self, name="tunnel", daemon=True)
        self.client, self.vid, self.port, self.token = client, vehicle_id, port, token
        self.url = None
        self.proc = None
        self.running = True

    def _reader(self, stream):
        for raw in iter(stream.readline, b""):
            m = self.URL_RE.search(raw.decode("utf-8", errors="ignore"))
            if m and m.group(0) != self.url:
                self.url = m.group(0)
                print("[LIVE-B] Alamat tunnel: {}".format(self.url))

    def run(self):
        exe = shutil.which("cloudflared")
        if not exe:
            print("[LIVE-B] 'cloudflared' tidak ditemukan -> live view hanya mode Firebase "
                  "(pasang: ./setup_jetson.sh cloudflared)")
            return
        last_pub = 0.0
        while self.running:
            if self.proc is None or self.proc.poll() is not None:
                self.url = None
                self.proc = subprocess.Popen(
                    [exe, "tunnel", "--no-autoupdate", "--url", "http://localhost:{}".format(self.port)],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                threading.Thread(target=self._reader, args=(self.proc.stdout,), daemon=True).start()
                last_pub = 0.0
            if self.url and self.client is not None and time.time() - last_pub > config.TUNNEL_PUBLISH_SEC:
                try:
                    self.client.rtdb_put("streamInfo/" + self.vid,
                                         {"url": self.url, "token": self.token, "updatedAt": int(time.time() * 1000)})
                    last_pub = time.time()
                except Exception as e:  # noqa
                    print("[LIVE-B] Gagal umumkan alamat: {}".format(str(e)[:100]))
            time.sleep(1.0)

    def stop(self):
        self.running = False
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
        if self.client is not None:
            try:
                self.client.rtdb_delete("streamInfo/" + self.vid)
            except Exception:  # noqa
                pass


def new_token():
    return secrets.token_hex(16)
