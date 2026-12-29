#!/usr/bin/env python3
"""Pemotong hening narasi SARJANA TUA (original WAWA, 29 Des 2026).

Jenis tool hari ini: memangkas jeda hening yang kepanjangan pada narasi,
terinspirasi pola tool ffmpeg untuk agen AI yang sedang ramai di GitHub
(caption, buang hening, loudness) dan editor otomatis pemotong hening.
Bukan salinan proyek mana pun; hanya Python stdlib + ffmpeg lokal, tanpa
jaringan, dan tidak menjalankan paket dari internet.

Cara kerja:
- ffmpeg `silencedetect` mencari hening di bawah ambang dB selama minimal
  --hening-min detik.
- Yang dipotong hanya KELEBIHAN heningnya: jeda alami sebesar
  --simpan-jeda detik tetap dipertahankan di tengah, dan sedikit ruang
  napas dipertahankan di awal/akhir. Suara tidak dipercepat sama sekali
  (tempo pelan sekitar 92% tidak diubah tool ini; pendekkan naskah bila
  masih kepanjangan).
- Laporan JSON memuat peta segmen lama -> baru. Bila --waktu-kata
  diberikan (JSON [{"kata": "...", "mulai": 1.23}, ...] dari penyelarasan
  audio sendiri), waktu kata dipetakan ke garis waktu baru dan ditulis ke
  --waktu-kata-baru, supaya karaoke satu blok di bawah 60px tetap sinkron
  dan bisa dicek ulang dengan tools/periksa_karaoke.py. Kata yang jatuh
  di bagian terpotong dilaporkan sebagai gagal, tidak dibuang diam-diam.

Tool ini hanya mengolah berkas audio narasi, bukan video jadi: visual
bergerak berbeda tiap adegan, karaoke bawah 60px, logo pojok atas, dan
wajah tidak tertutup teks tetap cek_manual di laporan.

Kode keluar: 0 = lulus, 1 = hasil perlu ditinjau (potongan terlalu
banyak / kata terbuang / hampir semua hening), 2 = berkas/alat bermasalah.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CODEC = {
    ".wav": ["-c:a", "pcm_s16le"],
    ".mp3": ["-c:a", "libmp3lame", "-q:a", "2"],
    ".m4a": ["-c:a", "aac", "-b:a", "160k"],
    ".ogg": ["-c:a", "libvorbis", "-q:a", "5"],
    ".flac": ["-c:a", "flac"],
}
AWAL = re.compile(r"silence_start:\s*([0-9.]+)")
AKHIR = re.compile(r"silence_end:\s*([0-9.]+)")


def jalankan(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def durasi(path):
    r = jalankan(["ffprobe", "-v", "error", "-show_entries",
                  "format=duration", "-of", "csv=p=0", str(path)])
    if r.returncode or not r.stdout.strip():
        print(f"ffprobe gagal membaca {path}:\n{r.stderr[-500:]}",
              file=sys.stderr)
        sys.exit(2)
    return float(r.stdout.strip())


def cari_hening(path, ambang_db, hening_min, total):
    r = jalankan(["ffmpeg", "-hide_banner", "-i", str(path), "-af",
                  f"silencedetect=noise={ambang_db}dB:d={hening_min}",
                  "-f", "null", "-"])
    if r.returncode:
        print(f"ffmpeg silencedetect gagal:\n{r.stderr[-800:]}",
              file=sys.stderr)
        sys.exit(2)
    hening = []
    mulai = None
    for baris in r.stderr.splitlines():
        m = AWAL.search(baris)
        if m:
            mulai = float(m.group(1))
            continue
        m = AKHIR.search(baris)
        if m and mulai is not None:
            hening.append((mulai, min(float(m.group(1)), total)))
            mulai = None
    if mulai is not None:  # hening sampai akhir berkas
        hening.append((mulai, total))
    return [(s, e) for s, e in hening if e - s >= hening_min - 0.01]


def segmen_disimpan(hening, total, simpan_jeda):
    """Kurangi kelebihan hening; sisakan jeda alami dan ruang napas tepi."""
    potong = []
    for s, e in hening:
        if e - s <= simpan_jeda:
            continue
        if s <= 0.01:  # hening di awal: sisakan 0,10 detik
            potong.append((0.0, max(0.0, e - 0.10)))
        elif e >= total - 0.01:  # hening di akhir: sisakan 0,15 detik
            potong.append((min(total, s + 0.15), total))
        else:  # di tengah: sisakan simpan_jeda, separuh di tiap sisi
            potong.append((s + simpan_jeda / 2, e - simpan_jeda / 2))
    segmen = []
    kursor = 0.0
    for s, e in sorted(potong):
        if s > kursor:
            segmen.append((kursor, s))
        kursor = max(kursor, e)
    if kursor < total:
        segmen.append((kursor, total))
    return [(s, e) for s, e in segmen if e - s >= 0.03], potong


def petakan_waktu(t, segmen):
    """Waktu lama -> waktu baru, atau None bila jatuh di bagian terpotong."""
    geser = 0.0
    for s, e in segmen:
        if s - 0.001 <= t <= e + 0.001:
            return round(geser + max(0.0, t - s), 3)
        geser += e - s
    return None


def tulis_audio(masuk, keluar, segmen):
    bagian = []
    label = []
    for i, (s, e) in enumerate(segmen):
        bagian.append(
            f"[0:a]atrim=start={s:.3f}:end={e:.3f},"
            f"asetpts=PTS-STARTPTS[a{i}]")
        label.append(f"[a{i}]")
    saring = ";".join(bagian) + (
        f";{''.join(label)}concat=n={len(segmen)}:v=0:a=1[out]")
    r = jalankan(["ffmpeg", "-hide_banner", "-y", "-i", str(masuk),
                  "-filter_complex", saring, "-map", "[out]",
                  *CODEC[keluar.suffix.lower()], str(keluar)])
    if r.returncode:
        print(f"ffmpeg gagal menulis {keluar}:\n{r.stderr[-800:]}",
              file=sys.stderr)
        sys.exit(2)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("audio", help="berkas narasi (wav/mp3/m4a/ogg/flac)")
    ap.add_argument("-o", "--keluar", help="berkas audio hasil potongan")
    ap.add_argument("--cek-saja", action="store_true",
                    help="hanya laporkan rencana potongan, jangan tulis audio")
    ap.add_argument("--ambang-db", type=float, default=-35.0,
                    help="di bawah dB ini dianggap hening (bawaan -35)")
    ap.add_argument("--hening-min", type=float, default=0.40,
                    help="hening minimal detik agar dipotong (bawaan 0.40)")
    ap.add_argument("--simpan-jeda", type=float, default=0.35,
                    help="jeda alami detik yang dipertahankan (bawaan 0.35)")
    ap.add_argument("--waktu-kata", help="JSON waktu ucap asli per kata")
    ap.add_argument("--waktu-kata-baru",
                    help="tulis waktu kata hasil pemetaan ke JSON ini")
    ap.add_argument("--json", help="tulis laporan JSON ke berkas ini")
    a = ap.parse_args()

    masuk = Path(a.audio)
    if not masuk.is_file():
        print(f"berkas tidak ditemukan: {masuk}", file=sys.stderr)
        return 2
    if not a.cek_saja and not a.keluar:
        print("beri -o berkas hasil, atau --cek-saja", file=sys.stderr)
        return 2
    keluar = Path(a.keluar) if a.keluar else None
    if keluar and keluar.suffix.lower() not in CODEC:
        print(f"format keluar tidak didukung: {keluar.suffix} "
              f"(pilih {', '.join(sorted(CODEC))})", file=sys.stderr)
        return 2
    if keluar and keluar.resolve() == masuk.resolve():
        print("berkas keluar tidak boleh sama dengan berkas masuk",
              file=sys.stderr)
        return 2
    if not (-80 <= a.ambang_db <= -5 and 0.1 <= a.hening_min <= 5
            and 0 <= a.simpan_jeda <= 2):
        print("argumen di luar batas aman: --ambang-db -80..-5, "
              "--hening-min 0.1..5, --simpan-jeda 0..2", file=sys.stderr)
        return 2

    total = durasi(masuk)
    hening = cari_hening(masuk, a.ambang_db, a.hening_min, total)
    segmen, potong = segmen_disimpan(hening, total, a.simpan_jeda)
    rencana = sum(e - s for s, e in segmen)
    dipotong = round(total - rencana, 3)
    persen = round(100 * dipotong / total, 1) if total else 0.0

    gagal, peringatan = [], []
    if rencana < 0.30:
        gagal.append(f"sisa suara hanya {rencana:.2f} detik; berkas "
                     "hampir semua hening, periksa rekamannya")
    if persen > 40:
        peringatan.append(f"potongan {persen}% dari durasi awal; tinjau "
                          "manual, mungkin ambang hening terlalu tinggi")

    kata_baru, kata_terbuang = [], []
    if a.waktu_kata:
        try:
            kata = json.loads(Path(a.waktu_kata).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"--waktu-kata tidak terbaca: {exc}", file=sys.stderr)
            return 2
        for k in kata:
            baru = petakan_waktu(float(k["mulai"]), segmen)
            if baru is None:
                kata_terbuang.append(k)
            else:
                entri = dict(k)
                entri["mulai"] = baru
                if "selesai" in k:
                    selesai = petakan_waktu(float(k["selesai"]), segmen)
                    if selesai is not None:
                        entri["selesai"] = selesai
                kata_baru.append(entri)
        if kata_terbuang:
            gagal.append(f"{len(kata_terbuang)} kata jatuh di bagian "
                         "terpotong; jangan pakai hasil ini sebelum "
                         "timing diperbaiki")
        if a.waktu_kata_baru:
            Path(a.waktu_kata_baru).write_text(
                json.dumps(kata_baru, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")

    terukur = None
    if keluar and not a.cek_saja and rencana >= 0.30:
        tulis_audio(masuk, keluar, segmen)
        terukur = round(durasi(keluar), 3)
        if abs(terukur - rencana) > 0.25:
            peringatan.append(f"durasi hasil terukur {terukur} detik, "
                              f"rencana {rencana:.2f} detik")

    geser, peta = 0.0, []
    for s, e in segmen:
        peta.append({"mulai": round(s, 3), "selesai": round(e, 3),
                     "mulai_baru": round(geser, 3)})
        geser += e - s
    laporan = {
        "berkas": masuk.name,
        "berkas_keluar": keluar.name if keluar and terukur else None,
        "ambang_db": a.ambang_db,
        "hening_min_detik": a.hening_min,
        "simpan_jeda_detik": a.simpan_jeda,
        "durasi_awal_detik": round(total, 3),
        "durasi_rencana_detik": round(rencana, 3),
        "durasi_terukur_detik": terukur,
        "detik_dipotong": dipotong,
        "persen_dipotong": persen,
        "jumlah_hening": len(hening),
        "hening_dipotong": [{"mulai": round(s, 3), "selesai": round(e, 3)}
                            for s, e in potong],
        "segmen_disimpan": peta,
        "tempo_diubah": False,
        "kata_dipetakan": len(kata_baru) if a.waktu_kata else None,
        "kata_terbuang": kata_terbuang,
        "peringatan": peringatan,
        "gagal": gagal,
        "lulus": not gagal and not peringatan,
        "cek_manual": [
            "dengar hasil penuh: jeda antar kalimat masih alami, tidak "
            "ada kata terpotong di tepi segmen",
            "narasi tempo pelan sekitar 92% tidak diubah tool ini; "
            "jangan percepat suara agar muat, pendekkan naskah",
            "visual bergerak berbeda tiap adegan dan logo pojok atas "
            "dicek pada video jadi (tools/periksa_video.py)",
            "karaoke satu blok di bawah 60px kata aktif kuning dicek "
            "ulang dengan waktu kata baru (tools/periksa_karaoke.py)",
            "loudness akhir -14 LUFS dicek tools/normalisasi_suara.py",
        ],
    }
    if a.json:
        Path(a.json).write_text(
            json.dumps(laporan, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    print(f"{masuk.name}: {total:.2f} -> {rencana:.2f} detik "
          f"(dipotong {dipotong:.2f} detik / {persen}%, "
          f"{len(hening)} hening, tempo tidak diubah)")
    if a.waktu_kata:
        print(f"waktu kata: {len(kata_baru)} dipetakan, "
              f"{len(kata_terbuang)} terbuang")
    for pesan in peringatan:
        print(f"PERINGATAN: {pesan}")
    for pesan in gagal:
        print(f"GAGAL: {pesan}")
    print("LULUS" if laporan["lulus"] else "BELUM LULUS — tinjau dulu")
    return 0 if laporan["lulus"] else 1


if __name__ == "__main__":
    sys.exit(main())
