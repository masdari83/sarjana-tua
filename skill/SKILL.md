# Skill: Video Pendek SARJANA TUA

Untuk agen AI yang membuat video vertikal dokumenter/berita/olahraga.

## Alur

1. Riset fakta dari sumber resmi/tepercaya; klaim diatribusikan, bukan fakta.
2. Naskah padat kalimat pendek: hook konflik/pertanyaan detik pertama →
   latar → proses → titik balik → dampak → pendapat orang teratribusi
   (nama + sumber, tidak dikarang) → pertanyaan komentar spesifik.
3. Pecah naskah jadi adegan 3–6 detik. Tiap adegan satu klip bergerak
   berbeda yang terkait kata kunci narasi. Dilarang mengulang klip yang
   sama (termasuk potongan/crop/loop berbeda) dan dilarang foto diam
   di-zoom sebagai visual utama.
4. Prioritas visual: arsip lisensi bebas/public domain terkait, lalu stok
   bergerak lisensi bebas dilabeli ilustrasi. Jangan pakai potongan berita
   atau video orang lain, meski dikreditkan.
5. Narasi: laki-laki Indonesia rendah-hangat tempo ~92% untuk
   dokumenter/berita; perempuan Indonesia hangat ~92% untuk olahraga.
   Jangan percepat audio agar muat — pendekkan naskah. Pengganti suara
   wajib dilaporkan, jangan diam-diam.
6. Render dengan `tools/render.py`; periksa hasil adegan demi adegan:
   bergerak, berbeda, caption satu blok di bawah, logo tidak menutupi.
7. Unggah: cek dobel dulu, label AI, kredit visual + sumber di caption,
   tanpa link afiliasi. Unggahan gagal dicoba ulang sampai berhasil
   dengan file yang sama, tanpa dobel.

## Format

- 1080×1920, 45–58 detik (dokumenter panjang: horizontal 8–10 menit).
- Frame pertama dan seluruh video: visual bergerak penuh layar + logo kecil pojok atas saja. TANPA label teks SARJANA TUA (kiri atas/di mana pun), TANPA teks putih besar/judul/hook di tengah dan TANPA panel hitam panjang di tengah.
- Karaoke 2–4 kata, kapital tebal outline hitam, kata aktif kuning,
  bawah-tengah, maks 2 baris, ukuran setara 60px pada 1080×1920.
- Hard cut saja, musik sangat pelan/original/berlisensi bebas atau tanpa musik.
- Logo pojok atas 12–14% lebar, opacity 80–90%.

## Pemeriksaan sebelum unggah (25 Des 2026)

Sebelum unggah, jalankan pemeriksa mutu pada file jadi dan baca hasilnya:

```bash
python3 tools/periksa_video.py hasil.mp4 --json laporan.json
```

- Kode keluar 1 berarti ada adegan diam/berulang, layar hitam, format
  salah, atau audio hilang: perbaiki dulu, jangan unggah.
- Peringatan lama adegan/hening/volume wajib ditinjau, bukan diabaikan.
- Bagian `cek_manual` di laporan (karaoke bawah 60px, logo pojok,
  narasi tempo ~92%, lisensi visual, pendapat teratribusi) tetap dicek
  mata manusia adegan demi adegan; tool tidak membuktikan bagian itu.

## Perencanaan adegan dari naskah (26 Des 2026)

Sebelum render, pecah naskah jadi rencana adegan dan bereskan
peringatan-nya dulu:

```bash
python3 tools/rencana_adegan.py naskah.txt --judul "Judul" --ketat \
  -o rencana.json --md rencana.md
```

- Kode keluar 1 pada `--ketat` berarti durasi meleset, hook lemah, atau
  penutup tanpa pendapat teratribusi/pertanyaan: perbaiki naskah, jangan
  percepat suara (tempo tetap sekitar 92%).
- Tiap baris daftar adegan = satu klip bergerak **berbeda** yang terkait
  kata kunci visualnya; ganti nama placeholder `klip-XX.mp4` dengan klip
  asli milik sendiri/lisensi bebas, jangan memakai ulang klip yang sama.
- Blok karaoke hasil rencana adalah patokan satu blok bawah 60px kata
  aktif kuning; timing akhir tetap mengikuti audio narasi asli.

## Normalisasi suara sebelum unggah (27 Des 2026)

Sebelum unggah, samakan loudness narasi/video jadi ke target dan baca
laporan ukur ulangnya, jangan menebak volume:

```bash
python3 tools/normalisasi_suara.py hasil.mp4 -o hasil-normal.mp4 \
  --json laporan-suara.json
```

- Target bawaan -14 LUFS terintegrasi, true peak maksimal -1 dBTP;
  kode keluar 1 berarti hasil di luar toleransi, perbaiki dulu.
- Tempo hanya boleh diperlambat (patokan pelan `--tempo 0.92`);
  tool menolak tempo di atas 1,0 — pendekkan naskah, jangan percepat
  suara agar muat.
- Stream video disalin tanpa diubah: visual bergerak berbeda dan
  karaoke bawah 60px tidak disentuh tool ini, tetap periksa dengan
  `tools/periksa_video.py` dan mata manusia adegan demi adegan.

## Pemeriksaan karaoke sebelum render/unggah (28 Des 2026)

Sebelum render atau unggah, periksa berkas karaoke `.ass` dan, bila ada,
cocokkan dengan waktu ucap asli per kata:

```bash
python3 tools/periksa_karaoke.py karaoke.ass \
  --waktu-kata waktu-kata.json --json laporan-karaoke.json
```

- Kode keluar 1 berarti font bukan setara 60px, MarginV tertutup UI atau
  terlalu tengah, blok lebih dari 5 kata/2 baris, kata aktif kuning tidak
  tepat satu, timing tumpang tindih, atau kata aktif meleset di atas 0,25
  detik dari suara asli: perbaiki timing dari audio asli, jangan membagi
  waktu dari panjang huruf dan jangan mempercepat suara (tempo tetap
  sekitar 92%).
- Tanpa `--waktu-kata`, yang lulus hanya struktur/gaya; sinkron suara
  tetap wajib didengar manusia dan tidak boleh diklaim lulus.
- Visual bergerak berbeda tiap adegan dan logo pojok atas tetap diperiksa
  dengan `tools/periksa_video.py` dan mata manusia.

## Merapatkan jeda narasi sebelum render (29 Des 2026)

Sebelum render, rapikan jeda hening narasi yang kepanjangan dan petakan
waktu katanya, jangan mempercepat suara:

```bash
python3 tools/potong_hening.py narasi.mp3 -o narasi-rapat.m4a \
  --waktu-kata waktu-kata.json \
  --waktu-kata-baru waktu-kata-baru.json \
  --json laporan-hening.json
```

- Tool memotong hanya kelebihan hening; jeda alami 0,35 detik tetap ada
  dan tempo pelan sekitar 92% tidak diubah. Bila masih kepanjangan,
  pendekkan naskah, jangan naikkan tempo.
- Kode keluar 1 berarti potongan di atas 40% atau ada kata jatuh di
  bagian terpotong: dengar hasil penuh dan perbaiki timing dulu.
- Sesudahnya cek karaoke satu blok di bawah 60px dengan waktu kata baru
  (`tools/periksa_karaoke.py`), loudness -14 LUFS
  (`tools/normalisasi_suara.py`), dan visual bergerak berbeda tiap
  adegan pada video jadi (`tools/periksa_video.py`).
