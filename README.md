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
- Tanpa label teks SARJANA TUA, tanpa judul besar di dalam video dan tanpa panel hitam tengah; frame pertama visual bergerak penuh + logo kecil pojok atas saja.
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

## Tool 25 Desember 2026: pemeriksa video sebelum unggah

Analisis GitHub hari ini (pencarian repo video, diurutkan bintang,
diperbarui sejak Sep 2026): pola paling ramai masih editor video untuk
agen AI (mis. HyperFrames, ~113 ribu bintang), disusul editor lossless,
tool ffmpeg untuk agen AI berkontrak terbaca mesin (~18 ribu bintang),
dan auto-clipper video pendek ber-subtitle karaoke. Renderer HTML-ke-MP4
sudah dibuat kemarin, jadi jenis hari ini berbeda: **pemeriksa mutu**
video jadi sebelum unggah, dengan laporan JSON agar bisa dipakai agen AI.
Semua kode ditulis sendiri (Python stdlib + ffmpeg lokal, tanpa jaringan);
tidak ada kode yang disalin dan tidak ada paket luar yang dijalankan.

`tools/periksa_video.py` memeriksa: ukuran/durasi/fps, batas dan lama
adegan (target 3-6 detik), tiap adegan benar-benar bergerak, visual
adegan tidak berulang (sidik frame), layar hitam, hening panjang, dan
volume. Hal yang tidak bisa dibuktikan dari file (karaoke bawah 60px
kata aktif kuning, logo pojok atas, narasi tempo pelan ~92%, lisensi
visual) dilaporkan sebagai cek manual, bukan diklaim lulus.

```bash
# periksa video pendek 1080x1920
python3 tools/periksa_video.py video.mp4 --json laporan.json

# video panjang horizontal 1920x1080
python3 tools/periksa_video.py video-panjang.mp4 --mode panjang

# demo: contoh bagus harus LULUS, contoh berulang+diam harus BELUM LULUS
bash examples/periksa-demo.sh
```

Kode keluar 0 = lulus, 1 = ada yang gagal, 2 = file/alat bermasalah.
Contoh laporan: `examples/contoh-laporan-periksa.json`.
Log jenis tool tiap hari: `LOG.md`.

## Tool 26 Desember 2026: perencana adegan dari naskah

Analisis GitHub hari ini (pencarian repo video editing, diurutkan bintang,
diperbarui sejak Okt 2026): yang paling ramai editor/sistem produksi video
untuk agen AI — HyperFrames (~113,9 ribu bintang, HTML jadi MP4),
OpenMontage (~91 ribu, prompt jadi video lengkap dari naskah sampai render),
video-use (~32,8 ribu), video-shotcraft (~29 ribu, kartu resep adegan +
beat sync), dan ffmpeg-skill (~18,7 ribu, caption/hening/loudness untuk
agen). Renderer sudah dibuat 24 Des dan pemeriksa mutu 25 Des, jadi jenis
hari ini berbeda: **perencana adegan** — tahap naskah sebelum render.
Semua kode ditulis sendiri (Python stdlib saja, tanpa jaringan); tidak ada
kode yang disalin dan tidak ada paket luar yang dijalankan.

`tools/rencana_adegan.py` memecah naskah narasi bahasa Indonesia menjadi
adegan 3–6 detik pada tempo suara pelan 92% (125 kata/menit × 0,92 = 115
efektif), memberi tiap adegan nama klip unik (`klip-01.mp4`, dst. — wajib
klip bergerak berbeda), blok karaoke 2–5 kata untuk satu blok bawah 60px
kata aktif kuning, kata kunci visual untuk mencari klip yang terkait
narasi, serta peringatan bila total durasi meleset dari target, hook
kalimat pertama tanpa angka/pertanyaan/konflik, atau penutup tanpa
pendapat teratribusi dan pertanyaan komentar. Keluarannya JSON yang
kompatibel dengan `tools/render.py` plus daftar adegan Markdown.

```bash
# naskah -> rencana adegan JSON + daftar adegan Markdown
python3 tools/rencana_adegan.py examples/naskah-contoh.txt \
  --judul "Judul video" --ketat -o rencana.json --md rencana.md

# demo: contoh bagus harus LULUS, contoh jelek harus ditolak --ketat
bash examples/rencana-demo.sh
```

Contoh hasil: `examples/contoh-rencana.json` dan
`examples/contoh-rencana.md` (11 adegan, 57,4 detik, tanpa peringatan).
Mode `--ketat` memberi kode keluar 1 bila ada peringatan, agar agen AI
tidak lanjut render dengan naskah yang belum beres. Tool ini hanya
merencanakan; bukti visual benar-benar bergerak/berbeda tetap dari
`tools/periksa_video.py` pada file jadi. Log harian: `LOG.md`.

## Tool 27 Desember 2026: penormal suara narasi -14 LUFS

Analisis GitHub hari ini (pencarian repo video editing, diurutkan bintang,
diperbarui sejak Okt 2026): yang paling ramai masih editor/sistem produksi
video untuk agen AI — HyperFrames (~114,4 ribu bintang, HTML jadi MP4),
OpenMontage (~91,2 ribu, prompt jadi video lengkap), lossless-cut
(~47,6 ribu), video-use (~32,8 ribu), video-shotcraft (~29,2 ribu), dan
ffmpeg-skill (~18,8 ribu, caption/hening/loudness untuk agen). Renderer
sudah dibuat 24 Des, pemeriksa mutu 25 Des, dan perencana adegan 26 Des,
jadi jenis hari ini berbeda: **penormal suara** — tahap loudness sebelum
unggah. Semua kode ditulis sendiri (Python stdlib + ffmpeg lokal, tanpa
jaringan); tidak ada kode yang disalin dan tidak ada paket luar yang
dijalankan.

`tools/normalisasi_suara.py` mengukur loudness berkas masuk, menerapkan
koreksi dari hasil ukur itu (dua tahap, bukan tebakan), lalu mengukur
ulang berkas keluar dan melaporkan lulus/belum apa adanya. Target bawaan
aturan SARJANA TUA: -14 LUFS terintegrasi, true peak maksimal -1 dBTP.
Tempo hanya boleh diperlambat 0,5-1,0 (patokan suara pelan sekitar 92% =
`--tempo 0.92`); mempercepat suara agar muat ditolak — pendekkan naskah.
Berkas video `.mp4/.mov/.mkv`: stream video disalin tanpa diubah, hanya
audio yang dinormalkan, jadi visual bergerak berbeda tiap adegan dan
karaoke satu blok di bawah 60px tetap utuh (tetap wajib dicek dengan
`tools/periksa_video.py` dan mata manusia).

```bash
# narasi -> -14 LUFS, dengan laporan JSON
python3 tools/normalisasi_suara.py narasi.mp3 -o narasi-normal.m4a \
  --json laporan-suara.json

# video jadi: visual disalin, audio dinormalkan, tempo pelan 92%
python3 tools/normalisasi_suara.py hasil.mp4 -o hasil-normal.mp4 \
  --tempo 0.92

# demo: nada pelan harus naik ke -14 LUFS, tempo 1,2 harus ditolak
bash examples/suara-demo.sh
```

Kode keluar 0 = lulus target, 1 = hasil di luar toleransi (jangan diklaim
beres), 2 = berkas/alat/argumen bermasalah. Contoh laporan:
`examples/contoh-laporan-suara.json`. Log harian: `LOG.md`.

## Tool 28 Desember 2026: pemeriksa sinkron & gaya karaoke

Analisis GitHub hari ini (pencarian repo video editing, diurutkan bintang,
diperbarui sejak Okt 2026): yang paling ramai masih editor/sistem produksi
video untuk agen AI — HyperFrames (~115,0 ribu bintang, HTML jadi MP4),
OpenMontage (~91,5 ribu, prompt jadi video lengkap), lossless-cut
(~47,7 ribu), video-use (~32,8 ribu), video-shotcraft (~29,4 ribu), dan
ffmpeg-skill (~18,9 ribu, caption/buang hening/loudness untuk agen).
Renderer sudah dibuat 24 Des, pemeriksa mutu 25 Des, perencana adegan
26 Des, dan penormal suara 27 Des, jadi jenis hari ini berbeda:
**pemeriksa karaoke** — tahap caption sebelum render/unggah. Semua kode
ditulis sendiri (Python stdlib saja, tanpa jaringan, tanpa transkripsi
cloud); tidak ada kode yang disalin dan tidak ada paket luar yang
dijalankan.

`tools/periksa_karaoke.py` memeriksa berkas `.ass`: PlayRes 1080x1920,
font setara 60px tebal rata bawah-tengah, MarginV di zona aman (tidak
tertutup UI platform, tidak di tengah), tiap blok 2-5 kata maks 2 baris,
tepat satu kata aktif kuning, timing tidak tumpang tindih/berkedip, dan
jeda antarblok. Bila waktu ucap asli per kata diberikan lewat
`--waktu-kata` (JSON dari penyelarasan audio sendiri), kata aktif tiap
blok dicocokkan berurutan dengan suara asli dan selisih di atas 0,25
detik dinyatakan gagal — pembagian timing dari panjang huruf saja tidak
lolos. Tanpa berkas itu sinkron suara tidak diklaim lulus. Visual
bergerak berbeda, logo pojok atas, wajah tidak tertutup teks, dan narasi
tempo pelan sekitar 92% tetap cek manual di laporan.

```bash
# periksa karaoke + sinkron terhadap waktu ucap asli
python3 tools/periksa_karaoke.py karaoke.ass \
  --waktu-kata waktu-kata.json --audio narasi.mp3 \
  --json laporan-karaoke.json

# demo: contoh bagus harus LULUS, contoh jelek harus BELUM LULUS
bash examples/karaoke-demo.sh
```

Kode keluar 0 = lulus, 1 = ada yang gagal (jangan unggah), 2 = berkas
bermasalah. Contoh laporan: `examples/contoh-laporan-karaoke.json`.
Log harian: `LOG.md`.

## Tool 29 Desember 2026: pemotong hening narasi

Analisis GitHub hari ini (pencarian repo video editing, diurutkan bintang,
diperbarui sejak Okt 2026): yang paling ramai masih editor/sistem produksi
video untuk agen AI — HyperFrames (~115,7 ribu bintang, HTML jadi MP4),
OpenMontage (~91,7 ribu, prompt jadi video lengkap), lossless-cut
(~47,7 ribu), video-use (~32,9 ribu), video-shotcraft (~29,6 ribu, kartu
resep adegan + beat sync), dan ffmpeg-skill (~19,0 ribu,
caption/buang hening/loudness untuk agen). Renderer sudah dibuat 24 Des,
pemeriksa mutu 25 Des, perencana adegan 26 Des, penormal suara 27 Des,
dan pemeriksa karaoke 28 Des, jadi jenis hari ini berbeda: **pemotong
hening narasi** — tahap merapatkan jeda sebelum render. Semua kode
ditulis sendiri (Python stdlib + ffmpeg lokal, tanpa jaringan); tidak ada
kode yang disalin, tidak ada paket luar yang dijalankan, dan tidak ada
video orang yang di-remake.

`tools/potong_hening.py` mencari hening dengan `silencedetect`, lalu
memotong hanya kelebihannya: jeda alami 0,35 detik di tengah tetap
dipertahankan dan ruang napas kecil di awal/akhir tidak dibuang habis.
Suara **tidak dipercepat** — tempo pelan sekitar 92% tetap utuh; bila
hasil masih kepanjangan, pendekkan naskah. Laporan JSON memuat peta
segmen lama ke baru, dan `--waktu-kata` memetakan waktu ucap asli per
kata ke garis waktu baru supaya karaoke satu blok di bawah 60px tetap
sinkron dan bisa dicek ulang dengan `tools/periksa_karaoke.py`. Kata
yang jatuh di bagian terpotong dinyatakan gagal, bukan dibuang diam-diam.
Tool ini hanya mengolah audio narasi; visual bergerak berbeda tiap
adegan dan logo pojok atas tetap diperiksa pada video jadi.

```bash
# rapikan jeda narasi + petakan waktu kata untuk karaoke
python3 tools/potong_hening.py narasi.mp3 -o narasi-rapat.m4a \
  --waktu-kata waktu-kata.json \
  --waktu-kata-baru waktu-kata-baru.json \
  --json laporan-hening.json

# demo: contoh bagus harus LULUS, contoh hampir semua hening BELUM LULUS
bash examples/hening-demo.sh
```

Kode keluar 0 = lulus, 1 = potongan terlalu banyak/kata terbuang
(tinjau dulu, jangan langsung render), 2 = berkas/alat bermasalah.
Contoh laporan: `examples/contoh-laporan-hening.json`.
Log harian: `LOG.md`.
