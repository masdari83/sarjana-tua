#!/usr/bin/env bash
# Demo pemeriksa video: buat video contoh bagus dan contoh jelek
# (visual berulang + adegan diam), lalu periksa keduanya.
# Semua visual contoh dibuat ffmpeg sendiri, bukan video orang.
set -u
cd "$(dirname "$0")/.."
mkdir -p contoh-periksa
cd contoh-periksa

# Tiga adegan bergerak berbeda, masing-masing 4 detik, 1080x1920.
ffmpeg -y -v error -f lavfi -i "testsrc2=size=1080x1920:rate=30:duration=4" \
  -f lavfi -i "gradients=size=1080x1920:rate=30:duration=4" \
  -f lavfi -i "mandelbrot=size=1080x1920:rate=30" \
  -f lavfi -i "sine=frequency=440:duration=12" \
  -filter_complex "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v];[3:a]volume=0.8[a]" \
  -map "[v]" -map "[a]" -t 12 -c:v libx264 -preset ultrafast \
  -pix_fmt yuv420p -c:a aac -shortest contoh-bagus.mp4

# Contoh jelek: adegan 1 diulang lagi + adegan warna diam.
ffmpeg -y -v error -f lavfi -i "testsrc2=size=1080x1920:rate=30:duration=4" \
  -f lavfi -i "color=color=red:size=1080x1920:rate=30:duration=4" \
  -f lavfi -i "testsrc2=size=1080x1920:rate=30:duration=4" \
  -f lavfi -i "sine=frequency=440:duration=12" \
  -filter_complex "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v];[3:a]volume=0.8[a]" \
  -map "[v]" -map "[a]" -t 12 -c:v libx264 -preset ultrafast \
  -pix_fmt yuv420p -c:a aac -shortest contoh-jelek.mp4

echo "=== Contoh bagus (harus LULUS) ==="
python3 ../tools/periksa_video.py contoh-bagus.mp4 --json laporan-bagus.json
echo "kode keluar: $?"

echo
echo "=== Contoh jelek (harus BELUM LULUS: berulang + diam) ==="
python3 ../tools/periksa_video.py contoh-jelek.mp4 --json laporan-jelek.json
echo "kode keluar: $?"
