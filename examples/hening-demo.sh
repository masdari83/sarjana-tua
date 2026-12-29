#!/usr/bin/env bash
# Demo pemotong hening: narasi contoh (nada = suara) dengan hening panjang
# di tengah dan akhir harus terpangkas menyisakan jeda alami, waktu kata
# ikut terpeta, dan contoh hampir semua hening harus BELUM LULUS.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p contoh-hening

# Suara 1 dtk, hening 1,2 dtk, suara 1 dtk, jeda pendek 0,2 dtk,
# suara 1 dtk, hening akhir 0,8 dtk. Total 5,2 detik.
buat() { ffmpeg -hide_banner -loglevel error -y -f lavfi -i "$1" -t "$2" -ar 44100 -ac 1 "$3"; }
buat "sine=frequency=440" 1   contoh-hening/seg1.wav
buat "anullsrc=r=44100:cl=mono" 1.2 contoh-hening/seg2.wav
buat "sine=frequency=660" 1   contoh-hening/seg3.wav
buat "anullsrc=r=44100:cl=mono" 0.2 contoh-hening/seg4.wav
buat "sine=frequency=880" 1   contoh-hening/seg5.wav
buat "anullsrc=r=44100:cl=mono" 0.8 contoh-hening/seg6.wav
printf "file 'seg%s.wav'\n" 1 2 3 4 5 6 > contoh-hening/daftar.txt
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 \
  -i contoh-hening/daftar.txt -c copy contoh-hening/narasi-contoh.wav

cat > contoh-hening/waktu-kata.json <<'JSON'
[
  {"kata": "Tiga", "mulai": 0.10},
  {"kata": "ratus", "mulai": 2.30},
  {"kata": "drone", "mulai": 3.50}
]
JSON

python3 tools/potong_hening.py contoh-hening/narasi-contoh.wav \
  -o contoh-hening/narasi-rapat.wav \
  --waktu-kata contoh-hening/waktu-kata.json \
  --waktu-kata-baru contoh-hening/waktu-kata-baru.json \
  --json contoh-hening/laporan-bagus.json

python3 - <<'PY'
import json
lap = json.load(open("contoh-hening/laporan-bagus.json"))
kata = json.load(open("contoh-hening/waktu-kata-baru.json"))
assert lap["lulus"] and not lap["tempo_diubah"], lap
assert lap["durasi_rencana_detik"] < 4.0, lap["durasi_rencana_detik"]
assert abs(lap["durasi_terukur_detik"] - lap["durasi_rencana_detik"]) < 0.25
assert len(kata) == 3 and kata[1]["mulai"] < 2.0, kata
print("peta waktu kata benar:", kata)
PY

# Contoh jelek: hampir semua hening + satu kata jatuh di hening terpotong.
buat "anullsrc=r=44100:cl=mono" 4   contoh-hening/j1.wav
buat "sine=frequency=440" 0.5 contoh-hening/j2.wav
buat "anullsrc=r=44100:cl=mono" 4   contoh-hening/j3.wav
printf "file 'j%s.wav'\n" 1 2 3 > contoh-hening/daftar-jelek.txt
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 \
  -i contoh-hening/daftar-jelek.txt -c copy contoh-hening/jelek.wav
printf '%s\n' '[{"kata": "hilang", "mulai": 1.00}]' \
  > contoh-hening/waktu-kata-jelek.json

if python3 tools/potong_hening.py contoh-hening/jelek.wav \
     -o contoh-hening/jelek-rapat.wav \
     --waktu-kata contoh-hening/waktu-kata-jelek.json \
     --json contoh-hening/laporan-jelek.json; then
  echo "GAGAL: contoh jelek seharusnya BELUM LULUS" >&2
  exit 1
fi
echo "Contoh jelek ditolak sebagaimana mestinya — LULUS"
