# SARJANA TUA — Tool & Skill Editing Video

Tool original untuk membuat video vertikal dokumenter/berita/olahraga
gaya SARJANA TUA: visual bergerak berbeda tiap adegan, caption karaoke,
logo pojok atas, dan narasi tempo pelan.

Dibuat setelah menganalisis pola yang sedang ramai di GitHub
(HTML menjadi MP4, bedah video per adegan, video explainer pendek).
Ini **bukan salinan** proyek mana pun dan **bukan alat remake video orang**:
semua kode ditulis sendiri, dan hanya untuk materi milik sendiri atau
berlisensi bebas yang dikreditkan.

## Aturan bawaan

- Vertikal 1080×1920 (9:16), adegan 3–6 detik, hard cut.
- Tiap adegan klip bergerak **berbeda** — tool menolak klip yang sama
  (path atau isi file sama) dipakai dua kali dalam satu video.
- Pemeriksaan gerak: frame awal vs akhir tiap klip dibandingkan;
  klip yang hampir diam ditolak (bisa dimatikan dengan `--allow-still`,
  tapi alasannya wajib dicatat manual).
- Caption karaoke satu blok di bawah, kata aktif kuning, maks 2 baris.
- Judul hook 2 baris huruf kapital di frame pertama.
- Logo kecil pojok atas (~13% lebar, opacity 85%), tidak menutupi teks.
- Narasi tempo sekitar 92% (`voice_tempo`), jangan dipercepat agar muat;
  pendekkan naskah.
- Pendapat teratribusi di akhir + pertanyaan komentar (di naskah, lihat
  `skill/SKILL.md`).
- Tanpa musik berhak cipta: musik hanya original/berlisensi bebas atau tanpa musik.

## Cara pakai

Butuh Python 3.10+ dan ffmpeg di PATH.

```bash
# 1) buat klip demo bergerak + render contoh
bash examples/make-demo.sh

# 2) render video sendiri dari spec
python3 tools/render.py examples/scenes.json -o out.mp4 --logo logo.png
```

Spec adegan (`examples/scenes.json`):

```json
{
  "title": "JUDUL HOOK\nDUA BARIS",
  "voice_tempo": 0.92,
  "narration": "narasi.mp3",
  "scenes": [
    {"clip": "klip1.mp4", "seconds": 4, "text": "Kata karaoke adegan satu"},
    {"clip": "klip2.mp4", "seconds": 5, "text": "Adegan dua visualnya berbeda"}
  ]
}
```

`narration` boleh dikosongkan (video bisu untuk dicek visualnya dulu).

Pratinjau HTML per adegan (pola "HTML jadi video" versi ringan):

```bash
python3 tools/preview.py examples/scenes.json -o preview.html
```

## Struktur

- `tools/render.py` — render MP4 (ffmpeg + caption ASS karaoke + logo)
- `tools/preview.py` — pratinjau HTML daftar adegan sebelum render
- `skill/SKILL.md` — instruksi untuk agen AI membuat video gaya ini
- `examples/` — spec contoh + skrip demo

## Lisensi

MIT. Klip, musik, dan suara yang dipakai tetap tanggung jawab pemakai:
gunakan milik sendiri / lisensi bebas dan cantumkan kreditnya.
