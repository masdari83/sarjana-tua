#!/usr/bin/env python3
"""Pratinjau HTML daftar adegan sebelum render (original WAWA)."""
import argparse, html, json
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("spec")
ap.add_argument("-o", "--output", default="preview.html"); a = ap.parse_args()
spec = json.loads(Path(a.spec).read_text())
cards = "".join(
    f"<section><h2>Adegan {i} · {s['seconds']} dtk</h2>"
    f"<video src='{html.escape(s['clip'])}' controls muted loop playsinline></video>"
    f"<p>{html.escape(s['text'])}</p></section>"
    for i, s in enumerate(spec["scenes"], 1))
Path(a.output).write_text(
    "<!doctype html><meta charset=utf-8><title>Pratinjau SARJANA TUA</title>"
    "<style>body{font-family:sans-serif;background:#111;color:#fff}"
    "section{max-width:360px;margin:16px auto}video{width:100%;aspect-ratio:9/16;"
    "object-fit:cover;background:#000}</style>"
    f"<h1 style='text-align:center'>{html.escape(spec.get('title',''))}</h1>{cards}")
print(f"Selesai: {a.output}")
