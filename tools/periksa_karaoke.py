#!/usr/bin/env python3
"""Pemeriksa sinkron & gaya karaoke ASS SARJANA TUA (original WAWA, 28 Des 2026).

Jenis tool hari ini: pemeriksa caption karaoke sebelum render/unggah,
terinspirasi pola tool ffmpeg untuk agen AI yang sedang ramai di GitHub
(caption, buang hening, loudness) dan editor video agen AI. Bukan salinan
proyek mana pun; hanya Python stdlib, tanpa jaringan, dan tidak menjalankan
paket dari internet. Tool ini tidak mentranskripsi audio (tanpa cloud):
waktu kata dari audio asli diberikan pemakai sebagai JSON.

Yang diperiksa dari berkas .ass:
- PlayRes 1080x1920, ukuran font setara 60px, tebal, rata bawah-tengah,
  MarginV di zona aman (tidak tertutup UI platform, tidak di tengah).
- Tiap blok Dialogue 2-5 kata, maks 2 baris, tepat satu kata aktif kuning
  (tag inline {\\c&H00FFFF&} atau tag \\k dengan warna sekunder kuning).
- Timing: mulai < selesai, tidak tumpang tindih, tidak berkedip terlalu
  cepat, jeda antarblok tidak terlalu panjang.
- Bila --waktu-kata diberikan: kata aktif tiap blok dicocokkan urut dengan
  waktu ucap asli dari JSON [{"kata": "...", "mulai": 1.23}, ...];
  selisih > 0,25 detik = gagal (aturan QA SARJANA TUA). Tanpa berkas itu,
  sinkron suara TIDAK diklaim lulus, hanya struktur yang diperiksa.

Hal yang tidak bisa dibuktikan berkas .ass (visual bergerak berbeda tiap
adegan, logo pojok atas, wajah tidak tertutup teks, narasi tempo pelan
sekitar 92%) dilaporkan sebagai cek_manual.

Kode keluar: 0 = lulus, 1 = ada yang gagal, 2 = berkas/argumen bermasalah.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

KUNING = {"&H00FFFF&", "&H0000FFFF", "&H00FFFF", "&H0000FFFF&"}
TAG = re.compile(r"\{[^}]*\}")
KUNING_INLINE = re.compile(r"\{\\c(&H[0-9A-Fa-f]+&?)\}([^{]+)")
K_TAG = re.compile(r"\\k[fFoO]?\d+")


def waktu_ass(teks):
    m = re.fullmatch(r"(\d+):(\d{2}):(\d{2})\.(\d{2})", teks.strip())
    if not m:
        raise ValueError(f"format waktu ASS tidak dikenal: {teks!r}")
    jam, menit, detik, cs = (int(x) for x in m.groups())
    return jam * 3600 + menit * 60 + detik + cs / 100.0


def bersih_kata(teks):
    return re.sub(r"[^\w'-]", "", teks, flags=re.UNICODE).casefold()


def parse_ass(path):
    playres = {}
    styles = {}
    events = []
    bagian = ""
    format_style = format_event = None
    for baris in Path(path).read_text(encoding="utf-8-sig").splitlines():
        baris = baris.strip()
        if baris.startswith("[") and baris.endswith("]"):
            bagian = baris.casefold()
            continue
        if bagian == "[script info]" and ":" in baris:
            kunci, nilai = baris.split(":", 1)
            if kunci.strip().casefold() in ("playresx", "playresy"):
                playres[kunci.strip().casefold()] = int(nilai.strip())
        elif bagian == "[v4+ styles]":
            if baris.casefold().startswith("format:"):
                format_style = [x.strip() for x in baris[7:].split(",")]
            elif baris.casefold().startswith("style:") and format_style:
                nilai = [x.strip() for x in baris[6:].split(",")]
                gaya = dict(zip(format_style, nilai))
                styles[gaya.get("Name", "")] = gaya
        elif bagian == "[events]":
            if baris.casefold().startswith("format:"):
                format_event = [x.strip() for x in baris[7:].split(",")]
            elif baris.casefold().startswith("dialogue:") and format_event:
                # Text adalah kolom terakhir dan boleh mengandung koma.
                nilai = baris[9:].split(",", len(format_event) - 1)
                if len(nilai) != len(format_event):
                    raise ValueError(f"baris Dialogue rusak: {baris[:80]!r}")
                ev = dict(zip(format_event, [x.strip() for x in nilai]))
                ev["_mulai"] = waktu_ass(ev["Start"])
                ev["_selesai"] = waktu_ass(ev["End"])
                events.append(ev)
    return playres, styles, events


def kata_aktif(teks):
    """Kata yang ditandai kuning inline, atau None bila memakai tag \\k."""
    aktif = [kata.strip() for warna, kata in KUNING_INLINE.findall(teks)
             if warna.upper() in KUNING and kata.strip()]
    return aktif


def durasi_audio(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        sys.exit(f"ffprobe gagal membaca audio {path}:\n{r.stderr[-500:]}")
    return float(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ass", help="berkas karaoke .ass")
    ap.add_argument("--waktu-kata", help="JSON waktu ucap asli per kata")
    ap.add_argument("--audio", help="berkas narasi untuk cek durasi akhir")
    ap.add_argument("--json", help="tulis laporan JSON ke berkas ini")
    ap.add_argument("--toleransi", type=float, default=0.25,
                    help="batas selisih sinkron detik (bawaan 0.25)")
    a = ap.parse_args()

    if not Path(a.ass).is_file():
        sys.exit(f"berkas tidak ditemukan: {a.ass}")
    try:
        playres, styles, events = parse_ass(a.ass)
    except (ValueError, UnicodeDecodeError) as e:
        print(f"BERKAS BERMASALAH: {e}", file=sys.stderr)
        return 2
    if not events:
        print("BERKAS BERMASALAH: tidak ada baris Dialogue", file=sys.stderr)
        return 2

    gagal, peringatan = [], []

    if playres.get("playresx") != 1080 or playres.get("playresy") != 1920:
        gagal.append(f"PlayRes {playres.get('playresx')}x{playres.get('playresy')}, "
                     "target 1080x1920")

    nama_gaya = {ev.get("Style", "") for ev in events}
    for nama in sorted(nama_gaya):
        gaya = styles.get(nama)
        if gaya is None:
            gagal.append(f"gaya {nama!r} dipakai tapi tidak didefinisikan")
            continue
        try:
            ukuran = float(gaya.get("Fontsize", 0))
            margin_v = int(float(gaya.get("MarginV", 0)))
        except ValueError:
            gagal.append(f"gaya {nama!r}: Fontsize/MarginV bukan angka")
            continue
        if not 55 <= ukuran <= 65:
            gagal.append(f"gaya {nama!r}: Fontsize {ukuran:g}, target setara 60px")
        if gaya.get("Bold") not in ("-1", "1"):
            gagal.append(f"gaya {nama!r}: karaoke harus tebal (Bold -1)")
        if gaya.get("Alignment") != "2":
            gagal.append(f"gaya {nama!r}: Alignment {gaya.get('Alignment')}, "
                         "target 2 (bawah-tengah)")
        if margin_v < 150:
            gagal.append(f"gaya {nama!r}: MarginV {margin_v} terlalu bawah, "
                         "berisiko tertutup UI platform")
        elif margin_v > 800:
            gagal.append(f"gaya {nama!r}: MarginV {margin_v} terlalu ke tengah")
        elif not 300 <= margin_v <= 650:
            peringatan.append(f"gaya {nama!r}: MarginV {margin_v} di luar zona "
                              "aman biasa 300-650")

    aktif_urut = []  # (kata aktif, mulai blok) untuk cek sinkron
    sebelum_selesai = None
    for i, ev in enumerate(events, 1):
        teks = ev.get("Text", "")
        polos = TAG.sub("", teks).replace("\\N", " ").replace("\\n", " ")
        kata = polos.split()
        if len(kata) > 5:
            gagal.append(f"blok {i}: {len(kata)} kata, maks 5 kata per blok")
        elif len(kata) == 1:
            peringatan.append(f"blok {i}: hanya 1 kata, target blok 2-5 kata")
        if teks.count("\\N") + teks.count("\\n") > 1:
            gagal.append(f"blok {i}: lebih dari 2 baris")
        huruf = [c for c in polos if c.isalpha()]
        if huruf and sum(c.isupper() for c in huruf) / len(huruf) < 0.8:
            peringatan.append(f"blok {i}: karaoke belum kapital tebal semua")

        aktif = kata_aktif(teks)
        if K_TAG.search(teks):
            gaya = styles.get(ev.get("Style", ""), {})
            if gaya.get("SecondaryColour", "").upper() not in KUNING:
                gagal.append(f"blok {i}: tag \\k tapi SecondaryColour bukan kuning")
            aktif_urut.append((kata[0] if kata else "", ev["_mulai"]))
        elif len(aktif) != 1 or len(aktif[0].split()) != 1:
            gagal.append(f"blok {i}: kata aktif kuning harus tepat 1 kata, "
                         f"ditemukan {aktif!r}")
            aktif_urut.append(("", ev["_mulai"]))
        else:
            aktif_urut.append((aktif[0].split()[0], ev["_mulai"]))

        lama = ev["_selesai"] - ev["_mulai"]
        if lama <= 0:
            gagal.append(f"blok {i}: waktu selesai tidak setelah mulai")
        elif lama < 0.12:
            gagal.append(f"blok {i}: tampil {lama:.2f} detik, terlalu berkedip")
        elif lama > 2.5:
            peringatan.append(f"blok {i}: tampil {lama:.2f} detik, terlalu lama")
        if sebelum_selesai is not None:
            if ev["_mulai"] < sebelum_selesai - 0.01:
                gagal.append(f"blok {i}: tumpang tindih dengan blok sebelumnya")
            elif ev["_mulai"] - sebelum_selesai > 1.5:
                peringatan.append(f"blok {i}: jeda kosong "
                                  f"{ev['_mulai'] - sebelum_selesai:.2f} detik")
        sebelum_selesai = max(sebelum_selesai or 0, ev["_selesai"])

    sinkron = None
    if a.waktu_kata:
        try:
            ucap = json.loads(Path(a.waktu_kata).read_text(encoding="utf-8"))
            ucap = [(bersih_kata(str(x["kata"])), float(x["mulai"])) for x in ucap]
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"BERKAS BERMASALAH: --waktu-kata tidak terbaca: {e}",
                  file=sys.stderr)
            return 2
        # Kata aktif berurutan harus muncul sebagai urutan yang sama di
        # waktu ucap; cari maju dari posisi terakhir agar kata berulang
        # (mis. "dan ... dan") cocok dengan ucapannya masing-masing.
        selisih, meleset, posisi = [], [], 0
        for kata, mulai_blok in aktif_urut:
            target = bersih_kata(kata)
            ketemu = None
            for j in range(posisi, len(ucap)):
                if ucap[j][0] == target:
                    ketemu = j
                    break
            if ketemu is None:
                gagal.append(f"sinkron: kata aktif {kata!r} tidak ditemukan "
                             "berurutan di waktu ucap asli")
                break
            posisi = ketemu + 1
            beda = mulai_blok - ucap[ketemu][1]
            selisih.append(abs(beda))
            if abs(beda) > a.toleransi:
                meleset.append({"kata": kata, "selisih_detik": round(beda, 3)})
        sinkron = {
            "kata_dicek": len(selisih),
            "meleset_di_atas_toleransi": len(meleset),
            "selisih_maks_detik": round(max(selisih), 3) if selisih else None,
            "toleransi_detik": a.toleransi,
            "contoh_meleset": meleset[:5],
        }
        if meleset:
            gagal.append(f"sinkron: {len(meleset)} kata aktif meleset "
                         f"> {a.toleransi} detik dari suara asli "
                         f"(maks {sinkron['selisih_maks_detik']} detik)")

    akhir = max(ev["_selesai"] for ev in events)
    if a.audio:
        durasi = durasi_audio(a.audio)
        if akhir > durasi + 0.5:
            gagal.append(f"karaoke selesai {akhir:.2f} detik, melewati audio "
                         f"{durasi:.2f} detik")
    else:
        durasi = None

    laporan = {
        "berkas": a.ass,
        "playres": [playres.get("playresx"), playres.get("playresy")],
        "jumlah_blok": len(events),
        "karaoke_selesai_detik": round(akhir, 3),
        "durasi_audio_detik": round(durasi, 3) if durasi else None,
        "sinkron_suara": sinkron if sinkron else
            "tidak dicek (tanpa --waktu-kata, jangan diklaim lulus)",
        "gagal": gagal,
        "peringatan": peringatan,
        "lulus": not gagal,
        "cek_manual": [
            "visual bergerak berbeda tiap adegan (tools/periksa_video.py)",
            "logo kecil pojok atas, tanpa judul/panel tengah",
            "teks data tidak menutupi wajah subjek",
            "narasi tempo pelan sekitar 92%, tidak dipercepat agar muat",
            "dengar suara asli: kata aktif kuning benar-benar bersamaan",
        ],
    }
    if a.json:
        Path(a.json).write_text(json.dumps(laporan, indent=2, ensure_ascii=False)
                                 + "\n", encoding="utf-8")
    print(f"{len(events)} blok karaoke, selesai {akhir:.2f} detik")
    if sinkron:
        print(f"sinkron: {sinkron['kata_dicek']} kata dicek, "
              f"{sinkron['meleset_di_atas_toleransi']} meleset "
              f"> {a.toleransi} detik, maks {sinkron['selisih_maks_detik']} detik")
    for p in peringatan:
        print(f"PERINGATAN: {p}")
    for g in gagal:
        print(f"GAGAL: {g}")
    print("LULUS" if not gagal else "BELUM LULUS — perbaiki dulu, jangan unggah")
    return 0 if not gagal else 1


if __name__ == "__main__":
    sys.exit(main())
