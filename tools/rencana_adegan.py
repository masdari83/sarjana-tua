#!/usr/bin/env python3
"""Perencana adegan SARJANA TUA dari naskah narasi (original WAWA).

Jenis tool 26 Desember 2026. Terinspirasi pola yang ramai di GitHub
(sistem produksi video agen AI dari naskah, kartu resep adegan, caption
karaoke untuk agen) — semua kode ditulis sendiri, stdlib saja, tanpa
jaringan, tanpa menyalin proyek mana pun.

Masukan : berkas teks naskah narasi bahasa Indonesia.
Keluaran: JSON rencana adegan yang kompatibel dengan tools/render.py
          (scenes[].clip/seconds/text) + daftar adegan Markdown.

Aturan bawaan SARJANA TUA yang ditegakkan/dicek di sini:
- adegan 3-6 detik, tiap adegan wajib klip BERGERAK yang BERBEDA
  (nama klip placeholder dibuat unik: klip-01.mp4, klip-02.mp4, ...);
- karaoke satu blok di bawah setara 60px pada 1080x1920, 2-5 kata
  kapital per blok, kata aktif kuning (dikerjakan render.py);
- narasi tempo pelan sekitar 92%: durasi dihitung dari kata per menit
  efektif = wpm x tempo, jangan mempercepat suara agar muat —
  pendekkan naskah;
- hook kalimat pertama sebaiknya memuat angka/pertanyaan/konflik;
- penutup sebaiknya pendapat teratribusi (menurut/kata/ujar + sumber)
  lalu pertanyaan komentar spesifik.
Tool ini hanya merencanakan; ia tidak membuktikan visual benar-benar
bergerak/berbeda — itu dicek tools/periksa_video.py pada file jadi.
"""
import argparse
import json
import re
import sys
from pathlib import Path

# Kata henti bahasa Indonesia untuk memilih kata kunci visual.
STOP = set(
    "yang dan di ke dari untuk dengan pada ini itu adalah tidak akan "
    "juga sudah atau karena tetapi namun saat ketika setelah sebelum "
    "dalam sebagai oleh ada bisa lebih sangat hanya saja pun lah kah "
    "para sebuah suatu mereka kita kami saya anda dia ia tersebut "
    "antara tentang hingga sampai sejak bagi demi agar supaya kalau "
    "mengapa kenapa bagaimana setiap menurut sesudah tersebut "
    "jika maka lalu kemudian yakni yaitu seperti menjadi ada pun".split()
)
KONFLIK = set(
    "mengapa kenapa bagaimana ternyata rahasia gagal runtuh hilang "
    "berbahaya melawan menolak dilarang pertama terbesar tercepat "
    "termahal misteri aneh mengejutkan".split()
)
ATRIBUSI = ("menurut", "kata ", "ujar", "pendapat", "mengatakan", "menilai")


def kalimat(teks):
    """Pecah teks menjadi kalimat, tanda akhir dipertahankan."""
    teks = re.sub(r"\s+", " ", teks).strip()
    if not teks:
        return []
    return [s.strip() for s in re.findall(r"[^.!?]+[.!?]?", teks) if s.strip()]


def kata(teks):
    return teks.split()


def blok_karaoke(words, maks=4):
    """Bagi kata adegan jadi blok karaoke seimbang 2-5 kata."""
    if not words:
        return []
    n_blok = max(1, -(-len(words) // maks))
    dasar, sisa = divmod(len(words), n_blok)
    blok, i = [], 0
    for b in range(n_blok):
        ukuran = dasar + (1 if b < sisa else 0)
        blok.append(" ".join(words[i:i + ukuran]).upper())
        i += ukuran
    return blok


def kata_kunci(words, maks=4):
    """Kata kunci visual: angka/nama berhuruf kapital dulu, lalu kata isi."""
    bersih = [re.sub(r"[^\w\-]", "", w) for w in words]
    skor = []
    for i, w in enumerate(bersih):
        if not w or w.lower() in STOP or len(w) < 3:
            continue
        nilai = 0
        if any(c.isdigit() for c in w):
            nilai += 3
        if w[0].isupper() and i > 0:
            nilai += 2
        if len(w) >= 7:
            nilai += 1
        skor.append((-nilai, i, w))
    skor.sort()
    hasil, terlihat = [], set()
    for _, _, w in skor:
        if w.lower() not in terlihat:
            terlihat.add(w.lower())
            hasil.append(w)
        if len(hasil) >= maks:
            break
    return hasil


def pecah_adegan(sents, kata_per_detik, min_detik=3.0, maks_detik=6.0):
    """Kelompokkan kata jadi adegan 3-6 detik.

    Berhenti di akhir kalimat bila adegan sudah cukup panjang; kalimat
    panjang dipotong paksa pada batas maks agar tidak ada adegan >6 detik.
    """
    maks_kata = max(4, int(maks_detik * kata_per_detik))
    min_kata = max(3, round(min_detik * kata_per_detik))
    adegan, kini = [], []
    for s in sents:
        for w in kata(s):
            kini.append(w)
            akhir_kalimat = w.endswith((".", "!", "?"))
            if len(kini) >= maks_kata or (akhir_kalimat and len(kini) >= min_kata):
                adegan.append(kini)
                kini = []
    if kini:
        # Sisa sangat pendek digabung ke adegan terakhir bila masih muat.
        if adegan and len(kini) < min_kata and len(adegan[-1]) + len(kini) <= maks_kata + 2:
            adegan[-1].extend(kini)
        else:
            adegan.append(kini)
    return adegan


def buat_rencana(teks, judul, target, wpm, tempo):
    sents = kalimat(teks)
    if not sents:
        sys.exit("Naskah kosong.")
    efektif = wpm * tempo  # kata/menit setelah tempo pelan
    kpd = efektif / 60.0
    kelompok = pecah_adegan(sents, kpd)
    scenes, t = [], 0.0
    for i, words in enumerate(kelompok, 1):
        detik = round(len(words) / kpd, 2)
        kunci = kata_kunci(words)
        scenes.append({
            "clip": f"klip-{i:02d}.mp4",
            "seconds": detik,
            "text": " ".join(words),
            "mulai": round(t, 2),
            "selesai": round(t + detik, 2),
            "karaoke": blok_karaoke(words),
            "kata_kunci_visual": kunci,
            "kebutuhan_visual": (
                "Klip BERGERAK berbeda dari semua adegan lain, terkait: "
                + (", ".join(kunci) if kunci else "isi narasi adegan ini")
                + ". Bukan foto diam di-zoom, bukan potongan video orang."
            ),
        })
        t += detik
    total = round(t, 2)
    peringatan = []
    if not (target - 7 <= total <= target + 7):
        peringatan.append(
            f"Total {total:.1f} detik di luar kisaran target {target}±7 detik; "
            "pendekkan/panjangkan naskah, jangan ubah tempo suara.")
    pertama = sents[0].lower()
    if not (any(c.isdigit() for c in pertama) or "?" in pertama
            or KONFLIK & set(re.findall(r"[a-z]+", pertama))):
        peringatan.append(
            "Hook kalimat pertama belum memuat angka, pertanyaan, atau kata "
            "konflik; penonton bisa pergi di 3 detik pertama.")
    penutup = " ".join(sents[-2:]).lower()
    if not any(a in penutup for a in ATRIBUSI):
        peringatan.append(
            "Penutup belum memuat pendapat teratribusi (menurut/kata/ujar "
            "+ nama dan sumber tepercaya; jangan dikarang).")
    if "?" not in " ".join(sents[-2:]):
        peringatan.append(
            "Penutup belum memuat pertanyaan komentar yang spesifik.")
    teks_adegan = [s["text"].lower() for s in scenes]
    if len(set(teks_adegan)) != len(teks_adegan):
        peringatan.append("Ada teks adegan yang berulang persis; ubah redaksinya.")
    for s in scenes[:-1]:
        if not (2.8 <= s["seconds"] <= 6.2):
            peringatan.append(
                f"Adegan {s['clip']} {s['seconds']} detik di luar 3-6 detik.")
            break
    return {
        "judul": judul,
        "voice_tempo": tempo,
        "narration": "",
        "target_detik": target,
        "total_detik": total,
        "kata_per_menit_efektif": round(efektif, 1),
        "jumlah_kata": sum(len(kata(s)) for s in sents),
        "aturan": {
            "visual": "bergerak dan berbeda tiap adegan, tanpa pengulangan",
            "karaoke": "satu blok bawah setara 60px pada 1080x1920, "
                       "2-5 kata kapital, kata aktif kuning, maks 2 baris",
            "suara": f"tempo pelan {tempo:.0%}, jangan dipercepat agar muat",
            "logo": "kecil pojok kanan atas, tanpa judul besar di tengah",
        },
        "peringatan": peringatan,
        "scenes": scenes,
    }


def ke_markdown(r):
    baris = [
        f"# Rencana adegan: {r['judul']}",
        "",
        f"Total {r['total_detik']} detik (target {r['target_detik']}), "
        f"{r['jumlah_kata']} kata, tempo suara {r['voice_tempo']:.0%} "
        f"({r['kata_per_menit_efektif']} kata/menit efektif).",
        "",
        "Aturan: visual bergerak **berbeda** tiap adegan; karaoke satu blok "
        "di bawah setara 60px, kata aktif kuning; suara pelan, jangan "
        "dipercepat agar muat; logo kecil pojok kanan atas.",
        "",
    ]
    if r["peringatan"]:
        baris += ["## Peringatan", ""] + [f"- {p}" for p in r["peringatan"]] + [""]
    baris += ["| # | Waktu | Detik | Klip (bergerak, berbeda) | Narasi | Karaoke | Kata kunci visual |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for i, s in enumerate(r["scenes"], 1):
        baris.append(
            f"| {i} | {s['mulai']:.1f}-{s['selesai']:.1f} | {s['seconds']} | "
            f"`{s['clip']}` | {s['text']} | {' / '.join(s['karaoke'])} | "
            f"{', '.join(s['kata_kunci_visual'])} |")
    baris += ["",
              "Langkah berikut: siapkan klip bergerak berbeda sesuai kata "
              "kunci (milik sendiri/lisensi bebas), isi `narration`, render "
              "dengan `tools/render.py`, lalu periksa dengan "
              "`tools/periksa_video.py` sebelum unggah.", ""]
    return "\n".join(baris)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("naskah", help="berkas .txt naskah narasi")
    ap.add_argument("--judul", default="Video SARJANA TUA")
    ap.add_argument("--target", type=float, default=52.0,
                    help="target durasi detik (bawaan 52)")
    ap.add_argument("--wpm", type=float, default=125.0,
                    help="kata/menit suara asli sebelum tempo (bawaan 125)")
    ap.add_argument("--tempo", type=float, default=0.92,
                    help="tempo suara pelan (bawaan 0.92)")
    ap.add_argument("-o", "--output", default="rencana.json")
    ap.add_argument("--md", help="tulis juga daftar adegan Markdown ke berkas ini")
    ap.add_argument("--ketat", action="store_true",
                    help="kode keluar 1 bila ada peringatan")
    a = ap.parse_args()
    if not (0.5 <= a.tempo <= 1.0):
        sys.exit("Tempo harus 0.5-1.0; aturan SARJANA TUA sekitar 0.92.")
    teks = Path(a.naskah).read_text(encoding="utf-8")
    r = buat_rencana(teks, a.judul, a.target, a.wpm, a.tempo)
    Path(a.output).write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
    if a.md:
        Path(a.md).write_text(ke_markdown(r), encoding="utf-8")
    print(f"{len(r['scenes'])} adegan, total {r['total_detik']} detik, "
          f"{r['jumlah_kata']} kata -> {a.output}")
    for p in r["peringatan"]:
        print(f"PERINGATAN: {p}")
    if a.ketat and r["peringatan"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
