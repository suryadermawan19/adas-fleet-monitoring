#!/bin/bash
# =====================================================================
#  Setup Jetson Nano 2GB (JetPack 4.6.x) untuk program ADAS
#  Pemakaian:
#     ./setup_jetson.sh all              # semua langkah (±1,5-2,5 jam)
#     ./setup_jetson.sh deps             # paket dasar (5-10 mnt)
#     ./setup_jetson.sh jetson-inference # build jetson-inference (±40-60 mnt)
#     ./setup_jetson.sh dlib             # build dlib tanpa CUDA (±30-60 mnt)
#     ./setup_jetson.sh models           # download model wajah & landmark
#     ./setup_jetson.sh cloudflared      # tunnel untuk live view mode B
#     ./setup_jetson.sh hardware         # izin GPIO & UART (GPS), perlu reboot
#     ./setup_jetson.sh check            # cek semua komponen
# =====================================================================
set -e
cd "$(dirname "$0")"
STEP="${1:-all}"

say() { echo; echo "=============== $* ==============="; }

do_deps() {
  say "Paket dasar"
  sudo apt-get update
  sudo apt-get install -y git cmake python3-pip python3-dev python3-numpy python3-serial python3-requests \
       libopenblas-dev liblapack-dev libjpeg-dev v4l-utils
  sudo timedatectl set-ntp true || true   # jam harus sinkron untuk hitung latensi
}

do_jetson_inference() {
  say "jetson-inference (build dari source)"
  if python3 -c "import jetson_inference" 2>/dev/null || python3 -c "import jetson.inference" 2>/dev/null; then
    echo "Sudah terpasang, lewati."; return
  fi
  # header GStreamer/WebRTC yang dibutuhkan jetson-utils (kadang tidak terpasang otomatis)
  sudo apt-get install -y libgstreamer-plugins-bad1.0-dev gstreamer1.0-plugins-bad libsoup2.4-dev \
       libjson-glib-dev libgstrtspserver-1.0-dev libglew-dev glew-utils qtbase5-dev
  cd ~
  [ -d jetson-inference ] || git clone --recursive --depth=1 https://github.com/dusty-nv/jetson-inference
  cd jetson-inference && mkdir -p build && cd build
  echo ">> Jika muncul menu download model / PyTorch: pilih default untuk model, SKIP PyTorch."
  cmake ../
  make -j2          # -j2 supaya RAM 2GB tidak kehabisan
  sudo make install
  sudo ldconfig
  cd - >/dev/null
}

do_dlib() {
  say "dlib (tanpa CUDA, hanya untuk landmark wajah)"
  if python3 -c "import dlib" 2>/dev/null; then echo "Sudah terpasang, lewati."; return; fi
  # libpng sistem: libpng bawaan dlib di aarch64 gagal (undefined symbol png_riffle_palette_neon)
  sudo apt-get install -y libpng-dev
  sudo rm -rf /tmp/dlib_build
  mkdir -p /tmp/dlib_build && cd /tmp/dlib_build
  pip3 download dlib==19.22.1 --no-binary :all: --no-deps
  tar xzf dlib-19.22.1.tar.gz && cd dlib-19.22.1
  echo ">> Kompilasi dlib butuh 30-60 menit. Biarkan berjalan."
  sudo python3 setup.py install --no DLIB_USE_CUDA --compiler-flags "-DPNG_ARM_NEON_OPT=0"
  cd ~ && sudo rm -rf /tmp/dlib_build
}

do_models() {
  say "Model wajah (OpenCV DNN) & landmark (dlib)"
  python3 download_models.py
}

do_cloudflared() {
  say "cloudflared (tunnel live view mode B)"
  if command -v cloudflared >/dev/null; then echo "Sudah terpasang: $(cloudflared --version)"; return; fi
  wget -O /tmp/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-arm64
  chmod +x /tmp/cloudflared && sudo mv /tmp/cloudflared /usr/local/bin/cloudflared
  cloudflared --version
}

do_hardware() {
  say "Izin GPIO (buzzer) & UART (GPS)"
  sudo groupadd -f -r gpio
  sudo usermod -a -G gpio,dialout "$USER"
  for f in /opt/nvidia/jetson-gpio/etc/99-gpio.rules /usr/lib/python3/dist-packages/Jetson/GPIO/99-gpio.rules; do
    [ -f "$f" ] && sudo cp "$f" /etc/udev/rules.d/ && break
  done
  sudo udevadm control --reload-rules && sudo udevadm trigger || true
  # UART /dev/ttyTHS1 dipakai serial console bawaan -> matikan agar bisa dipakai GPS
  sudo systemctl stop nvgetty 2>/dev/null || true
  sudo systemctl disable nvgetty 2>/dev/null || true
  echo ">> SELESAI. Wajib REBOOT agar izin grup berlaku: sudo reboot"
}

do_check() {
  say "Pengecekan"
  python3 --version
  python3 -c "import cv2; print('OpenCV', cv2.__version__)" || echo "!! OpenCV tidak ada"
  (python3 -c "import jetson_inference; print('jetson-inference OK')" 2>/dev/null || \
   python3 -c "import jetson.inference; print('jetson-inference OK (nama lama)')") || echo "!! jetson-inference belum terpasang"
  python3 -c "import dlib; print('dlib', dlib.__version__)" || echo "!! dlib belum terpasang"
  python3 -c "import serial; print('pyserial OK')" || echo "!! pyserial belum terpasang"
  python3 -c "import requests; print('requests OK')" || echo "!! requests belum terpasang"
  python3 -c "import Jetson.GPIO; print('Jetson.GPIO OK')" || echo "!! Jetson.GPIO tidak ada"
  command -v cloudflared >/dev/null && echo "cloudflared OK" || echo "-- cloudflared belum ada (live view mode B nonaktif)"
  ls models/ 2>/dev/null || echo "!! folder models belum ada (./setup_jetson.sh models)"
  [ -f .env ] && echo ".env OK" || echo "!! .env belum ada (salin dari folder dashboard)"
  v4l2-ctl --list-devices 2>/dev/null || true
  groups
}

case "$STEP" in
  deps) do_deps ;;
  jetson-inference) do_jetson_inference ;;
  dlib) do_dlib ;;
  models) do_models ;;
  cloudflared) do_cloudflared ;;
  hardware) do_hardware ;;
  check) do_check ;;
  all) do_deps; do_models; do_cloudflared; do_jetson_inference; do_dlib; do_hardware; do_check ;;
  *) echo "Langkah tidak dikenal: $STEP"; exit 1 ;;
esac
