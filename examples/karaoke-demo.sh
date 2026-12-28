#!/usr/bin/env bash
# Demo pemeriksa karaoke: contoh bagus + waktu ucap asli harus LULUS,
# contoh jelek (font kecil, MarginV tertutup UI, blok kepanjangan, kata
# aktif meleset 0,76 detik dari suara) harus BELUM LULUS.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p contoh-karaoke

cat > contoh-karaoke/bagus.ass <<'ASS'
[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Karaoke,Noto Sans,60,&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,0,2,60,60,520,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:00.40,Karaoke,,0,0,0,,{\c&H00FFFF&}TIGA{\c&HFFFFFF&} RATUS DRONE
Dialogue: 0,0:00:00.40,0:00:00.80,Karaoke,,0,0,0,,TIGA {\c&H00FFFF&}RATUS{\c&HFFFFFF&} DRONE
Dialogue: 0,0:00:00.80,0:00:01.20,Karaoke,,0,0,0,,TIGA RATUS {\c&H00FFFF&}DRONE{\c&HFFFFFF&}
Dialogue: 0,0:00:01.20,0:00:01.60,Karaoke,,0,0,0,,{\c&H00FFFF&}TERBANG{\c&HFFFFFF&} DALAM SEMALAM
ASS

cat > contoh-karaoke/waktu-kata.json <<'JSON'
[
  {"kata": "Tiga", "mulai": 0.02},
  {"kata": "ratus", "mulai": 0.42},
  {"kata": "drone", "mulai": 0.78},
  {"kata": "terbang", "mulai": 1.25}
]
JSON

python3 tools/periksa_karaoke.py contoh-karaoke/bagus.ass \
  --waktu-kata contoh-karaoke/waktu-kata.json \
  --json contoh-karaoke/laporan-bagus.json

# Contoh jelek: font 40, MarginV 40 (tertutup UI), blok 7 kata, dan
# waktu ucap asli 0,76 detik lebih lambat dari kata aktifnya.
sed -e 's/,60,&H00FFFFFF/,40,\&H00FFFFFF/' -e 's/,520,1$/,40,1/' \
  contoh-karaoke/bagus.ass > contoh-karaoke/jelek.ass
printf '%s\n' \
  'Dialogue: 0,0:00:01.60,0:00:02.00,Karaoke,,0,0,0,,{\c&H00FFFF&}SATU{\c&HFFFFFF&} DUA TIGA EMPAT LIMA ENAM TUJUH' \
  >> contoh-karaoke/jelek.ass
python3 - <<'PY'
import json
ucap = json.load(open("contoh-karaoke/waktu-kata.json"))
for x in ucap:
    x["mulai"] = round(x["mulai"] + 0.76, 2)
ucap.append({"kata": "satu", "mulai": 2.36})
json.dump(ucap, open("contoh-karaoke/waktu-kata-jelek.json", "w"), indent=2)
PY

if python3 tools/periksa_karaoke.py contoh-karaoke/jelek.ass \
     --waktu-kata contoh-karaoke/waktu-kata-jelek.json \
     --json contoh-karaoke/laporan-jelek.json; then
  echo "GAGAL: contoh jelek seharusnya BELUM LULUS" >&2
  exit 1
fi
echo "Contoh jelek ditolak sebagaimana mestinya — LULUS"
