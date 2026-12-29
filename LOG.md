# Log tool harian SARJANA TUA

Satu jenis tool/skill ORIGINAL berbeda tiap hari, terinspirasi pola yang
sedang ramai di GitHub. Baca log ini dulu agar tidak mengulang jenis yang
sudah dibuat. Dilarang menyalin kode orang, me-remake video orang, dan
menjalankan paket yang gagal pemeriksaan keamanan.

| Tanggal | Jenis tool | Berkas utama | Pola GitHub yang dianalisis |
| --- | --- | --- | --- |
| 2026-12-24 | Renderer video vertikal dari spec JSON + pratinjau HTML per adegan | `tools/render.py`, `tools/preview.py`, `skill/SKILL.md` | HTML menjadi MP4, bedah video per adegan, video explainer pendek |
| 2026-12-25 | Pemeriksa mutu video sebelum unggah (adegan bergerak berbeda, layar hitam, hening, volume, laporan JSON untuk agen) | `tools/periksa_video.py`, `examples/periksa-demo.sh` | Tool ffmpeg untuk agen AI berkontrak JSON, auto-clipper/pemeriksa highlight video pendek |

| 2026-12-26 | Perencana adegan dari naskah (adegan 3-6 detik tempo 92%, klip unik berbeda, blok karaoke 2-5 kata, kata kunci visual, cek hook/penutup, JSON siap render + daftar Markdown) | `tools/rencana_adegan.py`, `examples/rencana-demo.sh` | Sistem produksi video agen AI dari naskah, kartu resep adegan/shot list, caption karaoke untuk agen |

| 2026-12-27 | Penormal suara narasi dua tahap -14 LUFS / true peak -1 dBTP (ukur, koreksi dari hasil ukur, ukur ulang; tempo hanya diperlambat, patokan 0,92; video disalin utuh) | `tools/normalisasi_suara.py`, `examples/suara-demo.sh` | Tool ffmpeg untuk agen AI: caption/hening/loudness, editor video agen AI |

| 2026-12-28 | Pemeriksa sinkron & gaya karaoke ASS (font 60px, MarginV zona aman, blok 2-5 kata maks 2 baris, tepat satu kata aktif kuning, timing tidak tumpang tindih, kata aktif vs waktu ucap asli >0,25 detik gagal, laporan JSON) | `tools/periksa_karaoke.py`, `examples/karaoke-demo.sh` | Tool ffmpeg untuk agen AI: caption/buang hening/loudness, editor video agen AI |

## Aturan tetap semua tool

- Visual bergerak **berbeda** tiap adegan; dilarang mengulang klip yang
  sama dan dilarang foto diam di-zoom sebagai visual utama.
- Karaoke satu blok di bawah, setara 60px pada 1080x1920, 2-5 kata
  kapital tebal outline hitam, kata aktif kuning, maks 2 baris.
- Logo kecil pojok atas 12-14% lebar, opacity 80-90%; tanpa label teks
  SARJANA TUA, tanpa judul besar/panel hitam di tengah.
- Narasi tempo pelan sekitar 92%; jangan dipercepat agar muat,
  pendekkan naskah.
- Hanya materi milik sendiri atau berlisensi bebas yang dikreditkan;
  bukan potongan video/berita orang lain.
| 2026-12-29 | Pemotong hening narasi (silencedetect, potong hanya kelebihan hening, jeda alami 0,35 detik dipertahankan, tempo tidak diubah, peta segmen + pemetaan waktu kata untuk karaoke, laporan JSON) | `tools/potong_hening.py`, `examples/hening-demo.sh` | Tool ffmpeg untuk agen AI: caption/buang hening/loudness, editor otomatis pemotong hening |
