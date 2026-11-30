"""Build one example end to end: the film with its sound, and the live page.

    python kit/make.py push-up              # both
    python kit/make.py push-up --film       # the film only
    python kit/make.py push-up --page       # the page only

Each step is a command you can run by hand (all output under $ANATOMY_OUT, default ./anatomy-out/<model>):
  1. python models/<m>/track.py             the two bodies tracked off the clip (push-up, calf-raise; the biceps
                                            tracks inside its prep)                     -> track.npz, track_sheet.jpg
  2. python models/<m>/prep.py              film frames, data.js, hud.html, timeline.json -> build/
  3. node capture.mjs build/hud.html --size 1080x1350 --dpr 1 --fps 30                  -> silent.mp4
  4. python run_sfx.py tools/lofi.py        the lo-fi bed                               -> lofi.wav
  5. python tools/music.py                  the action sounds over the bed, muxed       -> <m>.mp4
  6. python models/<m>/prep.py --web web/ then models/<m>/web/build_page.py              -> web/<m>.html
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
m = sys.argv[1]
want_film = "--page" not in sys.argv or "--film" in sys.argv
want_page = "--film" not in sys.argv or "--page" in sys.argv
MODEL = os.path.join(ROOT, "models", m)
if not os.path.isdir(MODEL):
    raise SystemExit(f"no models/{m}; examples: {', '.join(sorted(os.listdir(os.path.join(ROOT, 'models'))))}")
WORK = os.path.join(os.path.abspath(os.environ.get("ANATOMY_OUT", "anatomy-out")), m)
os.makedirs(WORK, exist_ok=True)
PY = sys.executable


def run(*cmd):
    print(">", " ".join(cmd), flush=True)
    subprocess.run(list(cmd), check=True, cwd=ROOT)


if os.path.exists(os.path.join(MODEL, "track.py")) and not os.path.exists(os.path.join(WORK, "track.npz")):
    run(PY, os.path.join(MODEL, "track.py"), "--sheet")
if want_film:
    build = os.path.join(WORK, "build")
    run(PY, os.path.join(MODEL, "prep.py"))
    run("node", os.path.join(ROOT, "capture.mjs"), os.path.join(build, "hud.html"), "--size", "1080x1350", "--dpr", "1", "--fps", "30",
        "--out", os.path.join(WORK, "silent.mp4"))
    tl = os.path.join(build, "timeline.json")
    run(PY, os.path.join(ROOT, "run_sfx.py"), os.path.join(ROOT, "tools", "lofi.py"), "--timeline", tl, "--out", os.path.join(WORK, "lofi.wav"))
    run(PY, os.path.join(ROOT, "tools", "music.py"), "--film", os.path.join(WORK, "silent.mp4"), "--score", os.path.join(MODEL, "score.py"),
        "--timeline", tl, "--music", os.path.join(WORK, "lofi.wav"), "--out", os.path.join(WORK, f"{m}.mp4"))
    print("film:", os.path.join(WORK, f"{m}.mp4"))
if want_page:
    web = os.path.join(WORK, "web")
    run(PY, os.path.join(MODEL, "prep.py"), "--web", web)
    run(PY, os.path.join(MODEL, "web", "build_page.py"), "--out", web)
    print("page:", web, "(serve it over http: the clip needs byte ranges)")
