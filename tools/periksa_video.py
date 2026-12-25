#!/usr/bin/env python3
"""Pemeriksa video SARJANA TUA sebelum unggah (original WAWA, 25 Des 2026).

Jenis tool hari ini: pemeriksa mutu (QA) untuk agen/manusia, terinspirasi
pola tool ffmpeg untuk agen AI yang sedang ramai di GitHub. Bukan salinan
proyek mana pun; hanya memakai Python stdlib + ffmpeg/ffprobe lokal,
tanpa jaringan dan tanpa menjalankan paket dari internet.

Yang diperiksa dari file video jadi:
- format (vertikal 1080x1920, atau --mode panjang 1920x1080), durasi, fps
- batas adegan (deteksi potongan) dan lama tiap adegan (target 3-6 detik)
- tiap adegan benar-benar bergerak (frame awal vs akhir dibandingkan)
- visual adegan tidak berulang (sidik frame tengah tiap adegan dibandingkan)
- layar hitam, hening panjang, ada/tidaknya audio, volume rata-rata/puncak

Yang TIDAK bisa dibuktikan dari file dan tetap wajib dicek mata manusia
(dilaporkan sebagai cek_manual): karaoke satu blok di bawah setara 60px
kata aktif kuning, logo kecil pojok atas 12-14% opacity 80-90% tanpa
label teks SARJANA TUA/judul tengah/panel hitam, narasi tempo pelan ~92%,
visual terkait narasi dan berlisensi bebas/milik sendiri.

Kode keluar: 0 = lulus, 1 = ada yang gagal, 2 = file/alat bermasalah.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# Ambang gerak: rata-rata selisih piksel abu-abu 64x64 awal vs akhir adegan.
GERAK_MIN = 2.0
# Sidik frame 16x16=256 bit; jarak <= ini dianggap visual yang sama/berulang.
SIDIK_SAMA = 16


def jalankan(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = jalankan(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                  "-of", "json", str(path)])
    if r.returncode:
        sys.exit(f"ffprobe gagal membaca {path}:\n{r.stderr[-800:]}")
    return json.loads(r.stdout)


def deteksi_potong(path, ambang):
    """Waktu (detik) tiap potongan adegan menurut ffmpeg scene detection."""
    r = jalankan(["ffmpeg", "-v", "info", "-i", str(path), "-an",
                  "-vf", f"select='gt(scene,{ambang})',showinfo",
                  "-f", "null", "-"])
    waktu = []
    for m in re.finditer(r"pts_time:([0-9.]+)", r.stderr):
        t = float(m.group(1))
        if t > 0.4 and (not waktu or t - waktu[-1] > 0.8):
            waktu.append(round(t, 3))
    return waktu


def frame_abu(path, at, ukuran=64):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{at:.3f}", "-i", str(path),
         "-frames:v", "1", "-vf", f"scale={ukuran}:{ukuran},format=gray",
         "-f", "rawvideo", "-"], capture_output=True)
    return r.stdout


def skor_gerak(path, mulai, selesai):
    a = frame_abu(path, mulai + 0.25)
    b = frame_abu(path, max(mulai + 0.35, selesai - 0.25))
    if not a or len(a) != len(b):
        return None
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def sidik_frame(path, at):
    """Average-hash 16x16 dari frame tengah adegan (untuk cek pengulangan)."""
    px = frame_abu(path, at, ukuran=16)
    if len(px) != 256:
        return None
    rata = sum(px) / len(px)
    return tuple(1 if p > rata else 0 for p in px)


def jarak_sidik(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def deteksi_hitam(path):
    r = jalankan(["ffmpeg", "-v", "info", "-i", str(path), "-an",
                  "-vf", "blackdetect=d=0.4:pix_th=0.10", "-f", "null", "-"])
    hasil = []
    for m in re.finditer(r"black_start:([0-9.]+) black_end:([0-9.]+) "
                         r"black_duration:([0-9.]+)", r.stderr):
        hasil.append({"mulai": float(m.group(1)), "selesai": float(m.group(2)),
                      "lama": float(m.group(3))})
    return hasil


def deteksi_hening_dan_volume(path):
    r = jalankan(["ffmpeg", "-v", "info", "-i", str(path), "-vn",
                  "-af", "silencedetect=noise=-45dB:d=1.5,volumedetect",
                  "-f", "null", "-"])
    hening, mulai = [], None
    for baris in r.stderr.splitlines():
        m = re.search(r"silence_start: ([0-9.]+)", baris)
        if m:
            mulai = float(m.group(1))
        m = re.search(r"silence_end: ([0-9.]+) \| silence_duration: ([0-9.]+)", baris)
        if m and mulai is not None:
            hening.append({"mulai": mulai, "selesai": float(m.group(1)),
                           "lama": float(m.group(2))})
            mulai = None
    vol = {}
    for kunci, pola in (("rata_db", r"mean_volume: (-?[0-9.]+) dB"),
                        ("puncak_db", r"max_volume: (-?[0-9.]+) dB")):
        m = re.search(pola, r.stderr)
        if m:
            vol[kunci] = float(m.group(1))
    return hening, vol


def periksa(path, mode, ambang_potong, boleh_bisu):
    info = probe(path)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if video is None:
        sys.exit(f"{path} tidak punya stream video.")
    durasi = float(info["format"].get("duration") or video.get("duration") or 0)
    lebar, tinggi = int(video["width"]), int(video["height"])
    fps = 0.0
    if "/" in str(video.get("avg_frame_rate", "")):
        pembilang, penyebut = video["avg_frame_rate"].split("/")
        fps = float(pembilang) / float(penyebut) if float(penyebut) else 0.0

    gagal, peringatan = [], []

    target = (1920, 1080) if mode == "panjang" else (1080, 1920)
    if (lebar, tinggi) != target:
        gagal.append(f"Ukuran {lebar}x{tinggi}, target mode {mode} "
                     f"{target[0]}x{target[1]}.")
    if mode == "pendek" and not (20 <= durasi <= 70):
        peringatan.append(f"Durasi {durasi:.1f} detik di luar kebiasaan "
                          "video pendek 45-58 detik (cek lagi niatnya).")
    if mode == "panjang" and durasi < 240:
        peringatan.append(f"Durasi {durasi:.1f} detik pendek untuk mode "
                          "panjang (target 8-10 menit).")
    if audio is None and not boleh_bisu:
        gagal.append("Tidak ada audio/narasi (pakai --boleh-bisu bila memang bisu).")

    potong = deteksi_potong(path, ambang_potong)
    batas = [0.0] + [t for t in potong if t < durasi - 0.4] + [durasi]
    adegan, sidik = [], []
    for i in range(len(batas) - 1):
        mulai, selesai = batas[i], batas[i + 1]
        lama = selesai - mulai
        gerak = skor_gerak(path, mulai, selesai)
        sid = sidik_frame(path, (mulai + selesai) / 2)
        adegan.append({"nomor": i + 1, "mulai": round(mulai, 2),
                       "selesai": round(selesai, 2), "lama": round(lama, 2),
                       "skor_gerak": None if gerak is None else round(gerak, 2)})
        sidik.append(sid)
        if gerak is not None and gerak < GERAK_MIN:
            gagal.append(f"Adegan {i + 1} ({mulai:.1f}-{selesai:.1f} dtk) "
                         f"hampir diam, skor gerak {gerak:.2f} < {GERAK_MIN}. "
                         "Ganti klip bergerak; foto diam di-zoom dilarang.")
        if mode == "pendek" and lama > 7.0:
            peringatan.append(f"Adegan {i + 1} lama {lama:.1f} detik "
                              "(target 3-6 detik, visual jangan kelamaan).")
        if lama < 1.2 and len(batas) > 2:
            peringatan.append(f"Adegan {i + 1} hanya {lama:.1f} detik "
                              "(terlalu cepat, mungkin potongan palsu).")

    berulang = []
    for i in range(len(sidik)):
        for j in range(i + 1, len(sidik)):
            if sidik[i] and sidik[j]:
                jarak = jarak_sidik(sidik[i], sidik[j])
                if jarak <= SIDIK_SAMA:
                    berulang.append({"adegan": [i + 1, j + 1], "jarak_sidik": jarak})
                    gagal.append(f"Visual adegan {i + 1} dan {j + 1} tampak sama/"
                                 f"berulang (jarak sidik {jarak}/256). "
                                 "Tiap adegan wajib visual bergerak berbeda.")

    hitam = deteksi_hitam(path)
    for h in hitam:
        if h["lama"] >= 0.5:
            gagal.append(f"Layar hitam {h['lama']:.1f} detik mulai "
                         f"{h['mulai']:.1f} detik.")

    hening, volume = ([], {})
    if audio is not None:
        hening, volume = deteksi_hening_dan_volume(path)
        for h in hening:
            if h["lama"] >= 2.0:
                peringatan.append(f"Hening {h['lama']:.1f} detik mulai "
                                  f"{h['mulai']:.1f} detik (narasi putus?).")
        if volume.get("puncak_db", -99) > -0.3:
            peringatan.append(f"Volume puncak {volume['puncak_db']} dB hampir "
                              "pecah (clipping).")
        if volume.get("rata_db", 0) < -32:
            peringatan.append(f"Volume rata-rata {volume['rata_db']} dB "
                              "terlalu pelan.")

    return {
        "file": str(path), "mode": mode, "lulus": not gagal,
        "durasi_detik": round(durasi, 2), "lebar": lebar, "tinggi": tinggi,
        "fps": round(fps, 2), "ada_audio": audio is not None,
        "volume": volume, "jumlah_adegan": len(adegan), "adegan": adegan,
        "visual_berulang": berulang, "layar_hitam": hitam,
        "hening": hening, "gagal": gagal, "peringatan": peringatan,
        "cek_manual": [
            "Karaoke satu blok di bawah, setara 60px pada 1080x1920, "
            "2-5 kata kapital tebal outline hitam, kata aktif kuning, maks 2 baris.",
            "Logo kecil pojok atas 12-14% lebar, opacity 80-90%, tidak "
            "menutupi wajah/teks; tanpa label teks SARJANA TUA, tanpa judul "
            "besar/panel hitam di tengah.",
            "Narasi tempo pelan sekitar 92%, tidak dipercepat agar muat.",
            "Visual tiap adegan terkait narasi, milik sendiri/berlisensi "
            "bebas dan dikreditkan; bukan potongan video orang.",
            "Pendapat teratribusi (nama + sumber) + pertanyaan komentar di akhir.",
        ],
    }


def cetak_laporan(hasil):
    print(f"File     : {hasil['file']}")
    print(f"Format   : {hasil['lebar']}x{hasil['tinggi']}, "
          f"{hasil['durasi_detik']} detik, {hasil['fps']} fps, "
          f"audio: {'ada' if hasil['ada_audio'] else 'tidak ada'}"
          + (f", volume rata-rata {hasil['volume']['rata_db']} dB, "
             f"puncak {hasil['volume']['puncak_db']} dB"
             if hasil["volume"] else ""))
    print(f"Adegan   : {hasil['jumlah_adegan']}")
    for a in hasil["adegan"]:
        print(f"  {a['nomor']:>2}. {a['mulai']:6.2f}-{a['selesai']:6.2f} dtk "
              f"({a['lama']:.2f} dtk) skor gerak {a['skor_gerak']}")
    for pesan in hasil["gagal"]:
        print(f"GAGAL    : {pesan}")
    for pesan in hasil["peringatan"]:
        print(f"PERINGATAN: {pesan}")
    print("Cek manual (tidak bisa dibuktikan dari file):")
    for item in hasil["cek_manual"]:
        print(f"  - {item}")
    print("HASIL    : " + ("LULUS, siap dicek manual lalu unggah."
                           if hasil["lulus"] else
                           "BELUM LULUS, perbaiki yang GAGAL dulu."))


def main():
    ap = argparse.ArgumentParser(
        description="Periksa video SARJANA TUA sebelum unggah.")
    ap.add_argument("video")
    ap.add_argument("--mode", choices=("pendek", "panjang"), default="pendek")
    ap.add_argument("--ambang-potong", type=float, default=0.35,
                    help="kepekaan deteksi potongan adegan (0-1, bawaan 0.35)")
    ap.add_argument("--boleh-bisu", action="store_true")
    ap.add_argument("--json", metavar="FILE", help="tulis laporan JSON ke FILE")
    ap.add_argument("--json-stdout", action="store_true",
                    help="cetak laporan JSON saja (untuk agen AI)")
    a = ap.parse_args()
    path = Path(a.video)
    if not path.exists():
        print(f"File tidak ada: {path}", file=sys.stderr)
        return 2
    hasil = periksa(path, a.mode, a.ambang_potong, a.boleh_bisu)
    if a.json:
        Path(a.json).write_text(json.dumps(hasil, indent=2, ensure_ascii=False)
                                + "\n")
    if a.json_stdout:
        print(json.dumps(hasil, indent=2, ensure_ascii=False))
    else:
        cetak_laporan(hasil)
    return 0 if hasil["lulus"] else 1


if __name__ == "__main__":
    sys.exit(main())
