"""Builds the biceps live page into one HTML next to its clip (2026-11-29).

    python tools/motion/models/biceps-curl/prep.py --web anatomy-out/biceps-curl/web      # the tracked data, biceps_data.json
    python tools/motion/models/biceps-curl/web/build_page.py [--out anatomy-out/biceps-curl/web]

Inlines biceps_data.json and the three fonts (Instrument Serif, Inter, JetBrains Mono, as base64 woff2) into live.html
and writes biceps-curl.html. The clip (biceps-curl.mp4, short GOP so the slider seeks fast) and the poster
(biceps-curl-poster.webp, frame 0 under the overview camera) sit next to it. Serve the folder over http: the clip needs byte
ranges.
"""
import argparse
import base64
import json
import os
import pathlib

HERE = os.path.dirname(os.path.abspath(__file__))
FS = str((pathlib.Path(os.environ["ANATOMY_DEPS"]) if os.environ.get("ANATOMY_DEPS") else pathlib.Path(HERE, "..", "..", "..", "node_modules")).resolve() / "@fontsource")
FONTS = [("Ser", 400, "instrument-serif/files/instrument-serif-latin-400-normal.woff2"),
         ("In", 400, "inter/files/inter-latin-400-normal.woff2"), ("In", 500, "inter/files/inter-latin-500-normal.woff2"),
         ("In", 600, "inter/files/inter-latin-600-normal.woff2"), ("In", 700, "inter/files/inter-latin-700-normal.woff2"),
         ("Mono", 400, "jetbrains-mono/files/jetbrains-mono-latin-400-normal.woff2"), ("Mono", 700, "jetbrains-mono/files/jetbrains-mono-latin-700-normal.woff2")]

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="anatomy-out/biceps-curl/web")
a = ap.parse_args()

html = open(os.path.join(HERE, "live.html"), encoding="utf-8").read()
faces = "\n".join(
    f"@font-face{{font-family:{fam};font-weight:{w};font-display:block;src:url(data:font/woff2;base64,{base64.b64encode(open(os.path.join(FS, f), 'rb').read()).decode()}) format('woff2')}}"
    for fam, w, f in FONTS)
data = json.load(open(os.path.join(a.out, "biceps_data.json"), encoding="utf-8"))
for mark in ("/*FONTS*/", "/*DATA*/null"):
    assert html.count(mark) == 1, mark
html = html.replace("/*FONTS*/", faces).replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
for f in ("biceps-curl.mp4", "biceps-curl-poster.webp"):
    assert os.path.exists(os.path.join(a.out, f)), f
out = os.path.join(a.out, "biceps-curl.html")
open(out, "w", encoding="utf-8").write(html)
print(f"wrote {out}: {len(html) // 1024} KB")
