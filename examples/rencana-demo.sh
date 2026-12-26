#!/usr/bin/env bash
# Demo perencana adegan: naskah contoh harus bersih dari peringatan,
# naskah pendek tanpa hook/penutup harus ditolak pada mode --ketat.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p contoh-rencana

python3 tools/rencana_adegan.py examples/naskah-contoh.txt \
  --judul "Contoh rencana adegan" --ketat \
  -o contoh-rencana/rencana.json --md contoh-rencana/rencana.md

python3 - <<'PY'
import json
r = json.load(open("contoh-rencana/rencana.json"))
assert not r["peringatan"], r["peringatan"]
assert 45 <= r["total_detik"] <= 59, r["total_detik"]
klip = [s["clip"] for s in r["scenes"]]
assert len(set(klip)) == len(klip), "nama klip harus berbeda tiap adegan"
for s in r["scenes"]:
    assert 2.8 <= s["seconds"] <= 6.2, s
    assert all(1 <= len(b.split()) <= 5 for b in s["karaoke"]), s["karaoke"]
    assert s["kata_kunci_visual"], s
print(f"Contoh bagus: {len(r['scenes'])} adegan, {r['total_detik']} detik, "
      "klip berbeda, karaoke 2-5 kata — LULUS")
PY

printf 'Video ini tentang sesuatu. Isinya biasa saja.\n' > contoh-rencana/naskah-jelek.txt
if python3 tools/rencana_adegan.py contoh-rencana/naskah-jelek.txt --ketat \
     -o contoh-rencana/rencana-jelek.json; then
  echo "GAGAL: naskah jelek seharusnya ditolak mode --ketat" >&2
  exit 1
fi
echo "Contoh jelek ditolak mode --ketat (hook/penutup/durasi) — LULUS"
