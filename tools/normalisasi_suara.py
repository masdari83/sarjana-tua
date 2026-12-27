#!/usr/bin/env python3
"""Penormal suara narasi SARJANA TUA (original WAWA, 27 Des 2026).

Jenis tool hari ini: penormal loudness dua tahap (two-pass) untuk
narasi/video jadi, terinspirasi pola tool ffmpeg untuk agen AI yang
sedang ramai di GitHub (caption, buang hening, loudness). Bukan salinan
proyek mana pun; hanya memakai Python stdlib + ffmpeg/ffprobe lokal,
tanpa jaringan dan tanpa menjalankan paket dari internet.

Cara kerja:
1. Ukur loudness berkas masuk (ffmpeg loudnorm, print_format=json).
2. Terapkan koreksi dari hasil ukur itu (bukan tebakan satu tahap).
3. Ukur ulang berkas keluar dan laporkan lulus/belum secara jujur.

Target bawaan aturan SARJANA TUA: -14 LUFS terintegrasi, true peak
maksimal -1 dBTP. Tempo hanya boleh diperlambat (0,5-1,0; patokan
suara pelan sekitar 92% = 0,92) — mempercepat suara agar muat
ditolak; pendekkan naskahnya. Berkas video: stream video disalin apa
adanya, hanya audionya yang dinormalkan, jadi visual bergerak
berbeda tiap adegan dan karaoke bawah 60px tidak diubah tool ini
(tetap wajib dicek dengan tools/periksa_video.py + mata manusia).

Kode keluar: 0 = lulus target, 1 = hasil belum mencapai target,
2 = berkas/alat/argumen bermasalah.
"""
import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path


def jalankan(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = jalankan(["ffprobe", "-v", "error", "-show_streams",
                  "-of", "json", str(path)])
    if r.returncode:
        sys.exit(f"ffprobe gagal membaca {path}:\n{r.stderr[-800:]}")
    return json.loads(r.stdout).get("streams", [])


def saring_tempo(tempo):
    return f"atempo={tempo}," if tempo != 1.0 else ""


def ukur(path, target, true_peak, lra, tempo=1.0):
    """Ukur loudness; kembalikan dict angka dari laporan loudnorm."""
    af = (f"{saring_tempo(tempo)}loudnorm=I={target}:TP={true_peak}:"
          f"LRA={lra}:print_format=json")
    r = jalankan(["ffmpeg", "-v", "info", "-i", str(path), "-vn",
                  "-af", af, "-f", "null", "-"])
    blok = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if r.returncode or not blok:
        sys.exit(f"pengukuran loudness gagal untuk {path}:\n"
                 f"{r.stderr[-800:]}")
    mentah = json.loads(blok[-1])
    hasil = {}
    for kunci, nilai in mentah.items():
        try:
            hasil[kunci] = float(nilai)
        except (TypeError, ValueError):
            hasil[kunci] = nilai
    if not math.isfinite(hasil.get("input_i", float("-inf"))):
        sys.exit("audio tampak hening total (loudness -inf); "
                 "periksa berkas masuk, tidak ada yang bisa dinormalkan.")
    return hasil


def main():
    p = argparse.ArgumentParser(
        description="Normalkan loudness narasi/video ke target LUFS "
                    "(bawaan -14 LUFS, true peak -1 dBTP), dua tahap.")
    p.add_argument("masuk", help="berkas audio/video masuk")
    p.add_argument("-o", "--keluar", required=True,
                   help="berkas keluar (.wav/.m4a/.mp3, atau .mp4/.mov/.mkv "
                        "untuk video: visual disalin, audio dinormalkan)")
    p.add_argument("--target", type=float, default=-14.0,
                   help="target loudness terintegrasi LUFS (bawaan -14)")
    p.add_argument("--true-peak", type=float, default=-1.0,
                   help="batas true peak dBTP (bawaan -1)")
    p.add_argument("--lra", type=float, default=11.0,
                   help="target loudness range LU (bawaan 11)")
    p.add_argument("--tempo", type=float, default=1.0,
                   help="tempo suara 0,5-1,0 (patokan pelan 0,92); "
                        "di atas 1,0 ditolak")
    p.add_argument("--toleransi", type=float, default=1.0,
                   help="selisih LUFS yang masih dianggap lulus (bawaan 1)")
    p.add_argument("--json", help="tulis laporan JSON ke berkas ini")
    a = p.parse_args()

    masuk, keluar = Path(a.masuk), Path(a.keluar)
    if not masuk.is_file():
        sys.exit(f"berkas masuk tidak ditemukan: {masuk}")
    if masuk.resolve() == keluar.resolve():
        sys.exit("berkas keluar tidak boleh sama dengan berkas masuk.")
    if not 0.5 <= a.tempo <= 1.0:
        sys.exit(f"tempo {a.tempo} ditolak: hanya 0,5-1,0. Suara jangan "
                 "dipercepat agar muat (patokan pelan sekitar 0,92); "
                 "pendekkan naskahnya.")
    if not -30.0 <= a.target <= -5.0 or not -9.0 <= a.true_peak <= 0.0:
        sys.exit("target/true-peak di luar rentang wajar "
                 "(target -30..-5 LUFS, true peak -9..0 dBTP).")

    streams = probe(masuk)
    if not any(s.get("codec_type") == "audio" for s in streams):
        sys.exit(f"{masuk} tidak punya stream audio.")
    ada_video = any(s.get("codec_type") == "video" for s in streams)
    akhiran = keluar.suffix.lower()
    video_keluar = ada_video and akhiran in (".mp4", ".mov", ".mkv")

    sebelum = ukur(masuk, a.target, a.true_peak, a.lra, a.tempo)
    af = (f"{saring_tempo(a.tempo)}loudnorm=I={a.target}:"
          f"TP={a.true_peak}:LRA={a.lra}:"
          f"measured_I={sebelum['input_i']}:"
          f"measured_TP={sebelum['input_tp']}:"
          f"measured_LRA={sebelum['input_lra']}:"
          f"measured_thresh={sebelum['input_thresh']}:"
          f"offset={sebelum['target_offset']}:linear=true")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(masuk)]
    if video_keluar:
        cmd += ["-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy"]
    else:
        cmd += ["-vn"]
    cmd += ["-af", af, "-ar", "48000"]
    if akhiran == ".wav":
        cmd += ["-c:a", "pcm_s16le"]
    elif akhiran == ".mp3":
        cmd += ["-c:a", "libmp3lame", "-b:a", "192k"]
    else:
        cmd += ["-c:a", "aac", "-b:a", "192k"]
    cmd.append(str(keluar))
    r = jalankan(cmd)
    if r.returncode or not keluar.is_file():
        sys.exit(f"ffmpeg gagal menulis {keluar}:\n{r.stderr[-800:]}")

    sesudah = ukur(keluar, a.target, a.true_peak, a.lra)
    selisih = abs(sesudah["input_i"] - a.target)
    lulus = selisih <= a.toleransi and \
        sesudah["input_tp"] <= a.true_peak + 0.3
    laporan = {
        "berkas_masuk": str(masuk),
        "berkas_keluar": str(keluar),
        "video_disalin_tanpa_diubah": video_keluar,
        "target_lufs": a.target,
        "batas_true_peak_dbtp": a.true_peak,
        "tempo": a.tempo,
        "sebelum": {"lufs": sebelum["input_i"],
                    "true_peak_dbtp": sebelum["input_tp"],
                    "lra_lu": sebelum["input_lra"]},
        "sesudah": {"lufs": sesudah["input_i"],
                    "true_peak_dbtp": sesudah["input_tp"],
                    "lra_lu": sesudah["input_lra"]},
        "selisih_dari_target_lu": round(selisih, 2),
        "lulus": lulus,
        "cek_manual": [
            "visual bergerak berbeda tiap adegan (tools/periksa_video.py)",
            "karaoke satu blok di bawah setara 60px, kata aktif kuning",
            "logo kecil pojok atas, tanpa judul/panel tengah",
            "suara tetap natural pada tempo pelan, tidak dipercepat",
            "musik original/berlisensi bebas atau tanpa musik",
        ],
    }
    if a.json:
        Path(a.json).write_text(
            json.dumps(laporan, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    print(f"Sebelum : {sebelum['input_i']:.2f} LUFS, "
          f"true peak {sebelum['input_tp']:.2f} dBTP")
    print(f"Sesudah : {sesudah['input_i']:.2f} LUFS (target {a.target:g}, "
          f"selisih {selisih:.2f} LU), "
          f"true peak {sesudah['input_tp']:.2f} dBTP "
          f"(batas {a.true_peak:g})")
    print("LULUS" if lulus else
          "BELUM LULUS: hasil di luar toleransi, jangan diklaim beres.")
    return 0 if lulus else 1


if __name__ == "__main__":
    sys.exit(main())
