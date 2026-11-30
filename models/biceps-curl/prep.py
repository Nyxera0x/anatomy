"""The biceps dashboard film, part 1: everything the HUD reads, off the generated clip (2026-11-29).

  1. The clip (straight -> flexed -> straight, 24 fps) is motion-interpolated to 72 fps once (ffmpeg
     minterpolate), so the slow stretches of the remap stay smooth.
  2. Tracking (OpenCV): the forearm's rotation about the elbow from Lucas-Kanade points on the forearm (median angle
     about the fixed pivot), the biceps belly and tendon points tracked forward with a forward-backward check. The elbow
     angle is read off the picture: the angle between the humerus axis and the forearm.
  3. A 30 s loop at 30 fps: four flex cycles of the 10 s clip at mixed speeds; the camera per chapter (zoom and centre,
     eased); the tissue map (k-means colour classes) on the right of a sweeping divider in its chapter.
  4. Writes the backgrounds (build/bg/NNNN.jpg, 1080 x 1350) and data.js (per frame: angle, velocity, moment arm,
     shortening, activation, prime mover, label anchors and the biceps' line of pull in screen px, the log lines).

    python models/biceps-curl/prep.py
"""
import argparse
import json
import math
import os
import shutil
import subprocess

import pathlib

import cv2
import numpy as np

FF = os.environ.get("FFMPEG", "ffmpeg")
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS_URL = ((pathlib.Path(os.environ["ANATOMY_DEPS"]) if os.environ.get("ANATOMY_DEPS") else pathlib.Path(HERE, "..", "..", "node_modules")).resolve() / "@fontsource").as_uri() + "/"
ap = argparse.ArgumentParser()
ap.add_argument("--clip", default=os.path.join(HERE, "clip.mp4"))
ap.add_argument("--work", default=os.path.join(os.path.abspath(os.environ.get("ANATOMY_OUT", "anatomy-out")), "biceps-curl"))
ap.add_argument("--handle", default="")
ap.add_argument("--web", default="", help="write the live page's data (biceps_data.json) into this folder and stop, no film frames")
ap.add_argument("--v4", action="store_true", default=True, help="the clicks on the full 1080 x 1350 frame with the interface laid over the arm (script.json, hud.html)")
a = ap.parse_args()
V3, V4 = False, True  # the v4 cut: the full frame with the interface over the arm
SCRIPTED = V3 or V4  # the cursor's script drives the arm, the chapters and the divider
W, H, FPS, DUR = (1080, 780, 30, 30.0) if V3 else (1080, 1350, 30, 30.0)
NF = int(DUR * FPS)
build = os.path.join(a.work, "build")
SCRIPT = json.load(open(os.path.join(HERE, "script.json"), encoding="utf-8")) if SCRIPTED else None
os.makedirs(os.path.join(build, "bg"), exist_ok=True)

# ---------------------------------------------------------------- 1. the clip, at 72 fps
interp = os.path.join(a.work, "interp72")
if not os.path.isdir(interp) or len(os.listdir(interp)) < 100:
    os.makedirs(interp, exist_ok=True)
    subprocess.run([FF, "-y", "-v", "error", "-i", a.clip, "-vf", "minterpolate=fps=72:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1",
                    "-q:v", "2", os.path.join(interp, "i_%04d.jpg")], check=True)
IF = sorted(os.listdir(interp))
SRC_FPS = 72.0
cap = cv2.VideoCapture(a.clip)
frames24 = []
while True:
    ok, fr = cap.read()
    if not ok:
        break
    frames24.append(fr)
SH, SW = frames24[0].shape[:2]
SRC_DUR = len(frames24) / 24.0
print("clip", SW, SH, len(frames24), "frames;", len(IF), "interpolated")

# ---------------------------------------------------------------- 2. tracking
PIVOT = np.array([765.0, 1130.0])  # the trochlea's cartilage disc: the elbow's axis (the humerus never moves)
HUMERUS = np.array([165.0, 470.0])  # the humeral head: humerus axis = pivot -> head
FORE0 = np.array([[930, 1140], [1000, 1110], [1060, 1060], [1120, 1030], [1180, 1070], [1150, 1120], [1080, 1010], [990, 1060]], np.float32)
SOFT0 = {"biceps": (560, 770), "bic_up": (430, 650), "tendon": (760, 1010), "brachialis": (640, 960), "artery": (700, 1050)}
gray = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames24]
LK = dict(winSize=(41, 41), maxLevel=5, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01))


def track(p0):
    """forward LK from frame 0 with a forward-backward check; a lost point keeps moving with the median of the rest"""
    pts = [p0.copy()]
    for i in range(1, len(gray)):
        prev = pts[-1].reshape(-1, 1, 2).astype(np.float32)
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(gray[i - 1], gray[i], prev, None, **LK)
        back, st2, _ = cv2.calcOpticalFlowPyrLK(gray[i], gray[i - 1], nxt, None, **LK)
        err = np.linalg.norm(back.reshape(-1, 2) - prev.reshape(-1, 2), axis=1)
        good = (st.ravel() == 1) & (st2.ravel() == 1) & (err < 2.0)
        d = (nxt.reshape(-1, 2) - prev.reshape(-1, 2))
        med = np.median(d[good], axis=0) if good.any() else np.zeros(2)
        out = np.where(good[:, None], nxt.reshape(-1, 2), prev.reshape(-1, 2) + med)
        pts.append(out)
    return np.array(pts)  # [frame, point, xy]


fore = track(FORE0)
# the forearm moves as one rigid piece: a similarity fit of its tracked points against frame 0 gives its rotation and
# carries any point drawn on it in frame 0 (the insertion, the radius, the ulna)
aff, rot = [], []
for i in range(len(gray)):
    Mx, _ = cv2.estimateAffinePartial2D(FORE0, fore[i].astype(np.float32), method=cv2.LMEDS)
    aff.append(Mx)
    rot.append(math.atan2(Mx[1, 0], Mx[0, 0]))
aff = np.array(aff)
rot = np.array(rot)
rot = np.convolve(np.pad(rot, 3, mode="edge"), np.ones(7) / 7, mode="valid")
# the bone axes off the first frame: the humeral shaft (elbow -> shoulder) and the radius (elbow -> wrist)
HUM_DIR = math.atan2(550 - 1090, 230 - 700)
FORE_DIR0 = math.atan2(950 - 1080, 1240 - 850)
flex = []
for r in rot:
    inner = abs(((HUM_DIR - (FORE_DIR0 + r)) + math.pi) % (2 * math.pi) - math.pi)
    flex.append(180.0 - math.degrees(inner))
flex = np.array(flex)
soft_keys = list(SOFT0)
soft = track(np.array([SOFT0[k] for k in soft_keys], np.float32))
print(f"flexion read off the clip: {flex.min():.1f} to {flex.max():.1f} deg")


def on_forearm(p, M):
    return M[:, :2] @ np.array(p, float) + M[:, 2]


def at_src(ts, arr):
    """value of a per-24fps-frame array at source time ts (linear)"""
    x = ts * 24.0
    i = int(np.clip(math.floor(x), 0, len(arr) - 2))
    k = float(np.clip(x - i, 0, 1))
    return arr[i] * (1 - k) + arr[i + 1] * k


def anchors_src(ts):
    Mx = at_src(ts, aff)
    sp = at_src(ts, soft)
    A = {k: sp[j] for j, k in enumerate(soft_keys)}
    A["humerus"] = np.array([420.0, 700.0])
    A["head"] = HUMERUS + np.array([40.0, 20.0])
    A["triceps"] = np.array([400.0, 900.0])
    A["elbow"] = PIVOT.copy()
    A["insertion"] = on_forearm((880, 1090), Mx)
    A["radius"] = on_forearm((1060, 1010), Mx)
    A["ulna"] = on_forearm((960, 1170), Mx)
    # the biceps' line of pull: from the long head's tendon up by the shoulder, through the belly, down the tendon to
    # its insertion on the radius
    path = [np.array([300.0, 560.0]), A["bic_up"], A["biceps"], A["tendon"], A["insertion"]]
    return A, path


# ---------------------------------------------------------------- 3. the loop: source time per output frame
SEG = [  # (seconds in the film, source from, source to): flex, hold flexed, extend, rest straight; four cycles
    (2.2, 0.0, 3.6), (1.4, 3.6, 6.4), (2.4, 6.4, 8.6), (0.8, 8.6, 10.0),
    (4.6, 0.0, 3.6), (2.0, 3.6, 6.4), (3.6, 6.4, 8.6), (0.8, 8.6, 10.0),
    (1.7, 0.0, 3.6), (2.6, 3.6, 6.4), (1.9, 6.4, 8.6), (0.6, 8.6, 10.0),
    (2.2, 0.0, 3.6), (0.6, 3.6, 4.6), (2.0, 5.4, 8.6), (0.6, 8.6, 10.0),
]
tot = sum(s[0] for s in SEG)
SEG = [(d * DUR / tot, s0, s1) for d, s0, s1 in SEG]


def src_time(t):
    acc = 0.0
    for d, s0, s1 in SEG:
        if t <= acc + d:
            return min(SRC_DUR - 1e-3, s0 + (s1 - s0) * (t - acc) / d)
        acc += d
    return SEG[-1][2]


if SCRIPTED:
    # the flex phase of the clip (straight -> flexed in its first 3.6 s) as a monotone angle -> time table
    n_flex = int(3.6 * 24)
    th_mono = np.maximum.accumulate(flex[:n_flex])
    t_flex = np.arange(n_flex) / 24.0
    PROG = SCRIPT["program"]

    def _ease(x):
        x = min(1.0, max(0.0, x))
        return x * x * (3 - 2 * x)

    def src_time(t):
        acc = 0.0
        for kind, d, p0, p1 in PROG:
            if t <= acc + d + 1e-9:
                u = (t - acc) / d
                if kind == "play":
                    return min(SRC_DUR - 1e-3, p0 + (p1 - p0) * u)
                th = p0 + (p1 - p0) * _ease(u)
                return float(np.interp(th, th_mono, t_flex))
            acc += d
        return 0.0


# ---------------------------------------------------------------- chapters and the camera
CH = [
    dict(t0=0.0, num="CURL", title="Biceps curl, cut open", text="The elbow bends and the biceps shortens and thickens. Every angle on this screen is read off the picture.",
         cam=(1.0, 622, 790), labels=[("biceps", "BICEPS BRACHII", -150, -120, 0.4), ("elbow", "ELBOW JOINT", 120, 110, 0.9), ("humerus", "HUMERUS", -170, 120, 1.3)]),
    dict(t0=3.0, num="01 · TWO HEADS", title="Two heads, one belly", text="The long head starts above the shoulder joint, the short head on the coracoid. They merge before the elbow.",
         cam=(1.45, 470, 700), labels=[("biceps", "BICEPS · ONE BELLY", 140, -150, 0.3), ("bic_up", "LONG + SHORT HEAD", -200, -110, 0.8), ("head", "HUMERAL HEAD", 90, 70, 1.4)]),
    dict(t0=7.6, num="02 · THE TENDON", title="One tendon pulls the radius", text="Its lever on the elbow grows from ~1.6 cm with the arm straight to ~4.5 cm at 90 degrees.",
         cam=(1.75, 800, 990), labels=[("tendon", "DISTAL BICEPS TENDON", -230, -90, 0.3), ("insertion", "RADIAL TUBEROSITY", 110, 100, 0.8), ("artery", "BRACHIAL ARTERY", -210, 120, 1.4)]),
    dict(t0=12.4, num="03 · BRACHIALIS", title="The flexor under the biceps", text="The brachialis lies on the humerus and pulls the ulna. It flexes the elbow whichever way the palm faces.",
         cam=(1.5, 600, 920), labels=[("brachialis", "BRACHIALIS · MAIN FLEXOR", -250, 120, 0.3), ("triceps", "TRICEPS · STRETCHES", -120, 250, 1.0)]),
    dict(t0=16.8, num="04 · ELBOW HINGE", title="One axis, 0 to ~145°", text="The ulna rolls around the trochlea of the humerus on glossy cartilage: a hinge with one degree of freedom.",
         cam=(1.85, 790, 1090), labels=[("elbow", "TROCHLEA · CARTILAGE", -260, 110, 0.3), ("ulna", "ULNA", 140, 90, 0.9), ("radius", "RADIUS", -170, 70, 1.3)]),
    dict(t0=21.0, num="05 · TISSUE MAP", title="Split by tissue", text="Each frame sorted by colour into bone, cartilage, muscle, fat and skin, measured per frame.",
         cam=(1.08, 622, 790), labels=[], particles=False),
    dict(t0=25.6, num="CURL", title="Biceps curl, cut open", text="The elbow bends and the biceps shortens and thickens. Every angle on this screen is read off the picture.",
         cam=(1.0, 622, 790), labels=[("biceps", "BICEPS BRACHII", -150, -120, 0.4), ("elbow", "ELBOW JOINT", 120, 110, 0.9)]),
]
if SCRIPTED:  # the clicks set the chapters; the landscape viewport (v3) sits the arm a little lower
    for c, t0 in zip(CH, SCRIPT["chapters"]):
        c["t0"] = t0
        if V3:
            z, cx, cy = c["cam"]
            c["cam"] = (z * (0.95 if z < 1.2 else 0.9), cx, cy + (30 if z < 1.2 else 0))
for i, c in enumerate(CH):
    c["t1"] = CH[i + 1]["t0"] if i + 1 < len(CH) else DUR


def chap_at(t):
    return max(i for i, c in enumerate(CH) if c["t0"] <= t)


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * x * (x * (x * 6 - 15) + 10)


def cam_at(t):
    i = chap_at(t)
    c = CH[i]["cam"]
    if i == 0:
        return c
    p = CH[i - 1]["cam"]
    k = ease((t - CH[i]["t0"]) / 1.3)
    return tuple(p[j] + (c[j] - p[j]) * k for j in range(3))


def crop_of(cam):
    z, cx, cy = cam
    cw = SW / z
    ch = cw * H / W
    x0 = min(max(cx - cw / 2, 0), SW - cw)
    y0 = min(max(cy - ch / 2, 0), SH - ch)
    return x0, y0, cw, ch


# ---------------------------------------------------------------- the tissue map's classes
# nearest of five reference colours sampled off the clip (RGB): muscle, bone, fat, cartilage and tendon, skin
REF = [("MUSCLE", (172, 74, 80), (226, 54, 64)), ("BONE", (226, 206, 162), (245, 232, 190)), ("FAT", (228, 176, 74), (255, 205, 60)),
       ("CARTILAGE · TENDON", (232, 228, 228), (120, 214, 255)), ("SKIN · FASCIA", (214, 150, 128), (200, 120, 210))]
cent = cv2.cvtColor(np.array([[c for _, c, _ in REF]], np.uint8)[:, :, ::-1], cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
CLASSES = [(i, n, out[::-1]) for i, (n, _, out) in enumerate(REF)]
HEX = {n: "#%02x%02x%02x" % out for n, _, out in REF}


def tissue_pct(img):
    small = cv2.resize(img, (img.shape[1] // 4, img.shape[0] // 4), interpolation=cv2.INTER_AREA)
    L = cv2.cvtColor(small, cv2.COLOR_BGR2LAB).astype(np.float32)
    cl = ((L.reshape(-1, 3)[:, None, :] - cent[None, :, :]) ** 2).sum(-1).argmin(1).reshape(small.shape[:2])
    on = L[:, :, 0] > 45
    n_on = max(1, int(on.sum()))
    return [[name, HEX[name], round(100.0 * ((cl == k) & on).sum() / n_on, 1)] for k, name, _ in CLASSES]


def tissue(img):
    L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    flat = L.reshape(-1, 3)
    d = ((flat[:, None, :] - cent[None, :, :]) ** 2).sum(-1)
    cl = d.argmin(1).reshape(img.shape[:2])
    on = L[:, :, 0] > 45
    out = np.zeros_like(img)
    shade = np.clip(L[:, :, 0:1] / 180.0, 0.55, 1.15)
    pct = []
    n_on = max(1, int(on.sum()))
    for k, name, col in CLASSES:
        m = (cl == k) & on
        out[m] = (np.array(col)[None, :] * shade[m]).clip(0, 255).astype(np.uint8)
        pct.append([name, HEX[name], round(100.0 * m.sum() / n_on, 1)])
    return out, pct


# ---------------------------------------------------------------- the live page's data (--web): the clip's own frames, no film
if a.web:
    # per source frame (24 fps): the elbow angle and every tracked point in source px; the page plays the clip itself,
    # crops it to each chapter's camera on the GPU and sorts the tissues in a shader against the same reference colours
    keys = ["biceps", "bic_up", "tendon", "brachialis", "artery", "humerus", "head", "triceps", "elbow", "insertion", "radius", "ulna"]
    pts = {k_: [] for k_ in keys}
    for i in range(len(frames24)):
        A, _ = anchors_src(i / 24.0)
        for k_ in keys:
            pts[k_].append([round(float(A[k_][0]), 1), round(float(A[k_][1]), 1)])
    # the flex phase runs from the first frame to the first one at the peak (the clip plateaus at ~4.3 s, 131.6 deg)
    peak = float(flex[:150].max())
    n_flex = int(np.argmax(flex[:150] >= peak - 0.5)) + 1
    mono = np.maximum.accumulate(flex[:n_flex])
    VIEW_ = ["OVERVIEW", "TWO HEADS", "DISTAL TENDON", "BRACHIALIS", "HUMEROULNAR JOINT", "TISSUE MAP"]
    web = dict(sw=SW, sh=SH, fps=24, n=len(frames24), theta=[round(float(x), 2) for x in flex], anchors=pts, pull0=[300.0, 560.0],
               flex_mono=[round(float(x), 2) for x in mono], flex_t=[round(i / 24.0, 4) for i in range(n_flex)],
               chapters=[dict(num=c["num"], title=c["title"], text=c["text"], cam=list(c["cam"]), particles=c.get("particles", True), view=VIEW_[i],
                              labels=[dict(key=k_, text=tx, dx=dx, dy=dy, delay=dl) for k_, tx, dx, dy, dl in c["labels"]]) for i, c in enumerate(CH[:6])],
               tissue=[dict(name=n, ref=list(rgb), out=list(o)) for n, rgb, o in REF])
    os.makedirs(a.web, exist_ok=True)
    json.dump(web, open(os.path.join(a.web, "biceps_data.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    # the clip for the page (short GOP so the slider seeks fast) and its poster: frame 0 under the overview's camera
    subprocess.run([FF, "-y", "-v", "error", "-i", a.clip, "-vf", "scale=1036:-2", "-c:v", "libx264", "-crf", "27", "-g", "4", "-pix_fmt", "yuv420p",
                    "-an", "-movflags", "+faststart", os.path.join(a.web, "biceps-curl.mp4")], check=True)
    x0_, y0_, cw_, ch_ = crop_of(CH[0]["cam"])
    poster = cv2.resize(frames24[0][int(y0_):int(y0_ + ch_), int(x0_):int(x0_ + cw_)], (W, H), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(a.web, "biceps-curl-poster.webp"), poster, [cv2.IMWRITE_WEBP_QUALITY, 80])
    print("wrote", a.web)
    raise SystemExit


# ---------------------------------------------------------------- 4. per frame: the background and the numbers
def r_arm(th):  # the biceps' moment arm about the elbow, cm: ~1.6 straight, ~4.5 at 90 degrees
    return 1.6 + 2.9 * math.sin(math.radians(min(th, 180)))


def short_pct(th):  # shortening against the straight arm: integral of the moment arm, over a 36 cm muscle-tendon unit
    t = math.radians(th)
    return 100.0 * (1.6 * t + 2.9 * (1 - math.cos(t))) / 36.0


frames = []
flow = 0.0
prev_th = None
for fi in range(NF):
    t = fi / FPS
    ts = src_time(t)
    # background: the interpolated source frame
    k = ts * SRC_FPS
    i0 = int(min(len(IF) - 1, round(k)))
    img = cv2.imread(os.path.join(interp, IF[i0]))
    if img.shape[1] != SW:
        img = cv2.resize(img, (SW, SH))
    comp = tissue_pct(img)
    cam = cam_at(t)
    x0, y0, cw, chh = crop_of(cam)
    ch_i = chap_at(t)
    tis = None
    div = None
    if SCRIPTED:
        dk = SCRIPT["divider"]
        if dk[0][0] <= t <= dk[-1][0]:
            j = max(i for i in range(len(dk)) if dk[i][0] <= t)
            j = min(j, len(dk) - 2)
            u = ease((t - dk[j][0]) / max(1e-6, dk[j + 1][0] - dk[j][0]))
            div = dk[j][1] + (dk[j + 1][1] - dk[j][1]) * u
            split = int(x0 + div * cw)
            if div < 0.995:
                tm, tis = tissue(img)
                img = img.copy()
                img[:, split:] = tm[:, split:]
            else:
                div = None
    elif CH[ch_i]["num"].startswith("05"):
        since = t - CH[ch_i]["t0"]
        left = CH[ch_i]["t1"] - t
        s = ease(since / 1.4) * ease(left / 0.9)
        split = int(SW - s * (SW - (x0 + cw * 0.36)))
        if split < SW - 2:
            tm, tis = tissue(img)
            img = img.copy()
            img[:, split:] = tm[:, split:]
            cv2.line(img, (split, 0), (split, SH), (230, 240, 255), 3)
    M = np.array([[W / cw, 0, -x0 * W / cw], [0, H / chh, -y0 * H / chh]], np.float32)
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC)
    cv2.imwrite(os.path.join(build, "bg", f"{fi:04d}.jpg"), out, [cv2.IMWRITE_JPEG_QUALITY, 92])

    th = float(at_src(ts, flex))
    th_next = float(at_src(src_time(min(DUR, t + 1 / FPS)), flex))
    vel = (th_next - th) * FPS
    if prev_th is not None:
        vel = 0.5 * vel + 0.5 * (th - prev_th) * FPS
    prev_th = th
    flow = (flow + (0.05 + 0.6 * min(1.0, abs(vel) / 160.0)) / FPS) % 1.0
    act = min(1.0, max(0.05, 0.12 + 0.5 * min(1, max(0, (th - 45) / 95)) + 0.4 * min(1, max(0, vel / 160)) - 0.12 * min(1, max(0, -vel / 160))))
    if vel > 6:
        mover, msub = "BICEPS + BRACHIALIS", "concentric"
    elif vel < -6:
        mover, msub = "BICEPS", "eccentric · lowering"
    else:
        mover, msub = "BICEPS + BRACHIALIS", "isometric hold"
    A, path = anchors_src(ts)
    scr = lambda p: [round(float((p[0] - x0) * W / cw), 1), round(float((p[1] - y0) * H / chh), 1)]
    anchors = {k_: scr(v) for k_, v in A.items()}
    for k_ in list(anchors):
        x, y = anchors[k_]
        # off the frame, or (v4) under the caption on top or the pills and the control bar at the bottom
        if not ((30 < x < W - 30 and 40 < y < H - 30) if V3 else (40 < x < W - 40 and 180 < y < 1140) if V4 else (40 < x < W - 60 and 150 < y < 1110)):
            anchors[k_] = None
    log = (f"<b>θ</b>  = ∠(humerus, forearm)      <u>{th:5.1f}°</u>\n"
           f"<b>ω</b>  = dθ/dt                    {vel:+6.0f}°/s\n"
           f"<b>r</b>  = 1.6 + 2.9·sin θ          {r_arm(th):5.2f} cm\n"
           f"<b>ΔL</b> = ∫ r dθ / 36 cm           −{short_pct(th):4.1f} %\n"
           f"track  pivot + 8 forearm pts   frame {fi:04d}\n"
           f"mover  {mover.lower()} · {msub}")
    frames.append(dict(bg=f"bg/{fi:04d}.jpg", ang=round(th, 2), vel=round(vel, 1), arm=round(r_arm(th), 3), len=round(short_pct(th), 2),
                       act=round(act, 3), mover=mover, moverSub=msub, zoom=round(cam[0], 3), chap=ch_i, anchors=anchors,
                       path=[scr(p) for p in path], flow=round(flow, 4), log=log, tissue=tis, comp=comp, div=None if not SCRIPTED or div is None else round(div, 4),
                       tempo='FAST' if abs(vel) > 110 else ('SLOW' if abs(vel) > 6 else 'HOLD')))
    if fi % 100 == 0:
        print("frame", fi, f"t={t:.1f} src={ts:.2f} flex={th:.1f}")

VIEW = ["OVERVIEW", "TWO HEADS", "DISTAL TENDON", "BRACHIALIS", "HUMEROULNAR JOINT", "TISSUE MAP", "OVERVIEW"]
chapters = [dict(t0=c["t0"], t1=c["t1"], num=c["num"], title=c["title"], text=c["text"], particles=c.get("particles", True), view=VIEW[i], idx=i,
                 labels=[dict(key=k_, text=tx, dx=dx, dy=dy, delay=dl) for k_, tx, dx, dy, dl in c["labels"]]) for i, c in enumerate(CH)]
data = dict(duration=DUR, fps=FPS, handle=a.handle, chapters=chapters, frames=frames, script=SCRIPT)
open(os.path.join(build, "data.js"), "w", encoding="utf-8").write("window.DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
html = open(os.path.join(HERE, "hud.html"), encoding="utf-8").read().replace("FONTS/", FONTS_URL)
open(os.path.join(build, "hud.html"), "w", encoding="utf-8").write(html)
# the sound's clock: chapters, every label's typing, every flex onset, the tissue sweep
acc, flexes = 0.0, []
for d, s0, s1 in SEG:
    if s0 == 0.0:
        flexes.append(round(acc, 3))
    acc += d
if SCRIPTED:
    acc, flexes = 0.0, []
    for kind, d, p0, p1 in SCRIPT["program"]:
        if (kind == "play" and p0 == 0.0) or (kind == "scrub" and p1 > p0):
            flexes.append(round(acc, 3))
        acc += d
TLS = dict(duration=DUR, chapters=[round(c["t0"], 3) for c in CH], flexes=flexes,
           labels=[dict(t=round(c["t0"] + dl, 3), n=len(tx)) for c in CH for _, tx, _, _, dl in c["labels"]],
           tissue=[round(c["t0"], 3) for c in CH if c["num"].startswith("05")][0],
           clicks=[round(e[0], 3) for e in (SCRIPT["cursor"] if SCRIPTED else []) if e[1] in ("click", "down", "up")])
json.dump(TLS, open(os.path.join(build, "timeline.json"), "w"), indent=1)
print("wrote", build)
