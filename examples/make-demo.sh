#!/usr/bin/env bash
# Klip demo bergerak (pola uji ffmpeg, bukan footage orang) + render contoh.
set -euo pipefail
cd "$(dirname "$0")"
ffmpeg -y -v error -f lavfi -i "testsrc2=size=720x1280:rate=30:duration=4" -c:v libx264 demo1.mp4
ffmpeg -y -v error -f lavfi -i "smptebars=size=720x1280:rate=30:duration=4" \
  -vf "hue=h='t*60',scroll=horizontal=0.02" -c:v libx264 demo2.mp4
ffmpeg -y -v error -f lavfi -i "gradients=size=720x1280:rate=30:duration=4:speed=0.05" \
  -c:v libx264 demo3.mp4
python3 ../tools/render.py scenes.json -o demo-out.mp4
python3 ../tools/preview.py scenes.json -o preview.html
echo "Demo: examples/demo-out.mp4 + examples/preview.html"
