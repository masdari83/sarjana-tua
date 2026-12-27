#!/usr/bin/env bash
# Demo penormal suara: nada pelan harus naik ke sekitar -14 LUFS dan
# lulus, tempo mempercepat (>1,0) harus ditolak, tempo pelan 0,92
# harus diterima dan memanjangkan durasi.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p contoh-suara

# Nada uji pelan buatan sendiri (bukan materi orang lain).
ffmpeg -y -v error -f lavfi \
  -i "sine=frequency=440:duration=4,volume=0.05" \
  -ar 48000 contoh-suara/nada-pelan.wav

python3 tools/normalisasi_suara.py contoh-suara/nada-pelan.wav \
  -o contoh-suara/nada-normal.wav --json contoh-suara/laporan.json

python3 - <<'PY'
import json
r = json.load(open("contoh-suara/laporan.json"))
assert r["sebelum"]["lufs"] < -20, r["sebelum"]
assert r["lulus"], r
assert abs(r["sesudah"]["lufs"] - (-14.0)) <= 1.0, r["sesudah"]
assert r["sesudah"]["true_peak_dbtp"] <= -0.7, r["sesudah"]
print(f"Nada pelan {r['sebelum']['lufs']} -> {r['sesudah']['lufs']} LUFS, "
      f"true peak {r['sesudah']['true_peak_dbtp']} dBTP — LULUS")
PY

if python3 tools/normalisasi_suara.py contoh-suara/nada-pelan.wav \
     -o contoh-suara/cepat.wav --tempo 1.2 2>/dev/null; then
  echo "GAGAL: tempo 1,2 seharusnya ditolak" >&2
  exit 1
fi
echo "Tempo mempercepat 1,2 ditolak — LULUS"

python3 tools/normalisasi_suara.py contoh-suara/nada-pelan.wav \
  -o contoh-suara/nada-pelan-tempo.wav --tempo 0.92 >/dev/null
python3 - <<'PY'
import subprocess
def durasi(p):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(out.stdout.strip())
asal, pelan = durasi("contoh-suara/nada-pelan.wav"), \
    durasi("contoh-suara/nada-pelan-tempo.wav")
assert pelan > asal * 1.05, (asal, pelan)
print(f"Tempo pelan 0,92: durasi {asal:.2f} -> {pelan:.2f} detik — LULUS")
PY
