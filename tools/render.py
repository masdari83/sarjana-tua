#!/usr/bin/env python3
"""Render video vertikal SARJANA TUA dari spec JSON (ffmpeg).

Original WAWA. Aturan: klip bergerak berbeda tiap adegan, caption karaoke
satu blok di bawah (kata aktif kuning), judul hook, logo pojok atas,
narasi tempo ~92%.
"""
import argparse, hashlib, json, subprocess, sys, tempfile
from pathlib import Path

W, H, FPS = 1080, 1920, 30

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"ffmpeg gagal:\n{' '.join(cmd)}\n{r.stderr[-1500:]}")
    return r

def frame_gray(clip, at):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(clip),
                        "-frames:v", "1", "-vf", "scale=64:64,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    return r.stdout

def motion_score(clip, seconds):
    a, b = frame_gray(clip, 0.2), frame_gray(clip, max(0.3, seconds - 0.3))
    if len(a) != len(b) or not a:
        return 999.0
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)

def ass_time(t):
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"

def build_ass(spec):
    lines = [f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Karaoke,Noto Sans,60,&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,0,2,60,60,400,1
Style: Title,Noto Sans,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,0,8,60,60,180,1
Style: Label,Noto Sans,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,0,7,40,40,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]
    total = sum(s["seconds"] for s in spec["scenes"])
    title = spec.get("title", "").replace("\n", "\\N")
    if title:
        lines.append(f"Dialogue: 1,{ass_time(0)},{ass_time(min(3,total))},Title,,0,0,0,,{title}")
    lines.append(f"Dialogue: 1,{ass_time(0)},{ass_time(total)},Label,,0,0,0,,SARJANA TUA")
    t = 0.0
    for s in spec["scenes"]:
        words = s["text"].upper().split()
        chunks = [words[i:i+3] for i in range(0, len(words), 3)] or [[]]
        step = s["seconds"] / len(chunks)
        for i, ch in enumerate(chunks):
            # karaoke: tiap kata menyala kuning bergiliran dalam chunk
            for j, _ in enumerate(ch):
                txt = " ".join(
                    f"{{\\c&H00FFFF&}}{w}{{\\c&HFFFFFF&}}" if k == j else w
                    for k, w in enumerate(ch))
                a = t + i * step + j * step / max(len(ch), 1)
                b = t + i * step + (j + 1) * step / max(len(ch), 1)
                lines.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Karaoke,,0,0,0,,{txt}")
        t += s["seconds"]
    return "\n".join(lines) + "\n", total

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("-o", "--output", default="out.mp4")
    ap.add_argument("--logo"); ap.add_argument("--allow-still", action="store_true",
                    help="izinkan klip hampir diam (alasan wajib dicatat manual)")
    a = ap.parse_args()
    spec_path = Path(a.spec).resolve(); base = spec_path.parent
    spec = json.loads(spec_path.read_text())
    scenes = spec["scenes"]
    seen = {}
    for i, s in enumerate(scenes, 1):
        clip = (base / s["clip"]).resolve()
        if not clip.exists():
            sys.exit(f"Adegan {i}: klip tidak ada: {clip}")
        digest = hashlib.sha256(clip.read_bytes()).hexdigest()
        if digest in seen:
            sys.exit(f"Adegan {i} mengulang klip adegan {seen[digest]} — dilarang.")
        seen[digest] = i
        score = motion_score(clip, s["seconds"])
        print(f"Adegan {i}: {clip.name} skor gerak {score:.1f}")
        if score < 2.0 and not a.allow_still:
            sys.exit(f"Adegan {i} hampir diam (skor {score:.1f}). Ganti klip bergerak.")
    ass, total = build_ass(spec)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); (td / "cap.ass").write_text(ass)
        parts = []
        for i, s in enumerate(scenes):
            part = td / f"p{i}.mp4"; parts.append(part)
            run(["ffmpeg", "-y", "-v", "error", "-i", str(base / s["clip"]),
                 "-t", str(s["seconds"]), "-an",
                 "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                        f"crop={W}:{H},fps={FPS},format=yuv420p",
                 "-c:v", "libx264", "-preset", "veryfast", str(part)])
        (td / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
               "-i", str(td / "list.txt")]
        narration = spec.get("narration")
        if narration:
            tempo = float(spec.get("voice_tempo", 0.92))
            cmd += ["-i", str(base / narration)]
            audio = f"[1:a]atempo={tempo},apad,atrim=0:{total}[aud]"
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
            audio = f"[1:a]atrim=0:{total}[aud]"
        vf = f"[0:v]ass={td/'cap.ass'}[v0]"
        if a.logo:
            cmd += ["-i", str(a.logo)]
            vf += (f";[2:v]scale=140:-1,format=rgba,colorchannelmixer=aa=0.85[lg];"
                   f"[v0][lg]overlay=W-w-36:36[v]")
            vmap = "[v]"
        else:
            vmap = "[v0]"
        cmd += ["-filter_complex", vf + ";" + audio, "-map", vmap, "-map", "[aud]",
                "-t", str(total), "-c:v", "libx264", "-preset", "veryfast",
                "-c:a", "aac", "-movflags", "+faststart", a.output]
        run(cmd)
    print(f"Selesai: {a.output} ({total:.1f} detik, {len(scenes)} adegan berbeda)")

if __name__ == "__main__":
    main()
