"""The calf-raise film, part 1 (2026-11-29): everything hud.html reads, off the generated clip and track.py's curves.

The biceps v4 recipe on a lower leg cut open from the side: the clip (heel down -> on tiptoe -> heel down,
24 fps) interpolated to 72 fps; a 30 s loop at 30 fps driven by script.json (play = a stretch of the clip, scrub = the heel
raised to a height in mm by the slider, through the clip's monotone rise); a camera per chapter; the tissue map behind
the divider. Off the picture (track.py): the ankle's plantarflexion, the heel's rise in mm, the Achilles' lever arm and
the ball's lever arm (and their ratio: how many body weights the tendon pulls on one foot). The calf-and-tendon unit's
shortening is the integral of the tendon's measured lever arm over the measured angle, the biceps' method.
Writes anatomy-out/calf-raise/build/bg/NNNN.jpg (1080 x 1350), data.js, hud.html and timeline.json.

    python models/calf-raise/track.py
    python models/calf-raise/prep.py
    python models/calf-raise/prep.py --web anatomy-out/calf-raise/web      # the live page's data, clip and poster
"""
import json
import math
import os
import subprocess
import sys

import pathlib

import cv2
import numpy as np

FF = os.environ.get("FFMPEG", "ffmpeg")
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS_URL = ((pathlib.Path(os.environ["ANATOMY_DEPS"]) if os.environ.get("ANATOMY_DEPS") else pathlib.Path(HERE, "..", "..", "node_modules")).resolve() / "@fontsource").as_uri() + "/"
WORK = os.path.join(os.path.abspath(os.environ.get("ANATOMY_OUT", "anatomy-out")), "calf-raise")
CLIP = os.path.join(HERE, "clip.mp4")
W, H, FPS, DUR = 1080, 1350, 30, 30.0
NF = int(DUR * FPS)
build = os.path.join(WORK, "build")
os.makedirs(os.path.join(build, "bg"), exist_ok=True)
SCRIPT = json.load(open(os.path.join(HERE, "script.json"), encoding="utf-8"))

interp = os.path.join(WORK, "interp72")
if not os.path.isdir(interp) or len(os.listdir(interp)) < 100:
    os.makedirs(interp, exist_ok=True)
    subprocess.run([FF, "-y", "-v", "error", "-i", CLIP, "-vf", "minterpolate=fps=72:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1",
                    "-q:v", "2", os.path.join(interp, "i_%04d.jpg")], check=True)
IF = sorted(os.listdir(interp))
SRC_FPS = 72.0
cap = cv2.VideoCapture(CLIP)
n24 = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
ok, f0 = cap.read()
SH, SW = f0.shape[:2]
SRC_DUR = n24 / 24.0

T = np.load(os.path.join(WORK, "track.npz"))
LEG, FOOT = T["LEG"], T["FOOT"]
ang, heel, ratio, arm_ball, arm_ach = T["ankle"], T["heel"], T["ratio"], T["arm_ball"], T["arm_ach"]
# the unit's shortening: the tendon's lever arm (cm, read per frame) times the angle turned, summed over the rise
dth = np.radians(np.diff(ang, prepend=ang[0]))
unit = np.cumsum(arm_ach * 10 * dth)  # mm
print(f"clip {SW}x{SH}, {n24} frames; ankle +{ang.max():.1f} deg, heel {heel.max():.1f} mm, unit {unit.max():.1f} mm, ratio {ratio.max():.2f} -> {ratio.min():.2f}")


def at_src(ts, arr):
    x = ts * 24.0
    i = int(np.clip(math.floor(x), 0, len(arr) - 2))
    k = float(np.clip(x - i, 0, 1))
    return arr[i] * (1 - k) + arr[i + 1] * k


def ap(M, p):
    return M[:2, :2] @ np.asarray(p, float) + M[:2, 2]


# ---------------------------------------------------------------- the clock
RISE0, RISE1 = 1.2, 4.4  # the clip's rise (track.py: flat until 1.2 s, up from 4.4 s)
i0, i1 = int(RISE0 * 24), int(RISE1 * 24)
heel_mono = np.maximum.accumulate(heel[i0:i1])
t_rise = np.arange(i0, i1) / 24.0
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
            mm = p0 + (p1 - p0) * _ease(u)
            return float(np.interp(mm, heel_mono, t_rise)) if mm > 0.05 else 0.0
        acc += d
    return 0.0


assert abs(sum(p[1] for p in PROG) - DUR) < 1e-6, sum(p[1] for p in PROG)

# ---------------------------------------------------------------- chapters and the camera (zoom, centre in clip px)
R0, RMIN, HMAX, UMAX, AMAX = ratio[0], ratio.min(), heel.max(), unit.max(), ang.max()
ARM_A, ARM_B = arm_ach[0], arm_ball[0]
CH = [
    dict(num="CALF", title="Calf raise, cut open", text="The heel lifts, the calf shortens and the Achilles pulls. Every angle and millimetre on this screen is read off the picture.",
         cam=(1.0, 622, 832), labels=[("calf", "CALF", 170, -60, 0.4), ("achilles", "ACHILLES TENDON", -200, 60, 0.9), ("ankle", "ANKLE", 140, -80, 1.3)]),
    dict(num="01 · CALF MUSCLES", title="Two muscles, one tendon",
         text="The gastrocnemius on top and the soleus under it both end in the Achilles. Together they lift the heel.",
         cam=(1.45, 360, 560), labels=[("calf", "GASTROCNEMIUS", 200, -80, 0.3), ("soleus", "SOLEUS", 190, 70, 0.8), ("tibia", "TIBIA", 150, 90, 1.4)]),
    dict(num="02 · ACHILLES", title="The thickest tendon in the body",
         text=f"It ties both calf muscles to the heel bone, {ARM_A:.1f} cm behind the ankle. On tiptoe the unit is {UMAX:.0f} mm shorter.",
         cam=(1.6, 360, 1080), labels=[("achilles", "ACHILLES TENDON", 190, -90, 0.3), ("insertion", "HEEL BONE", 170, 90, 0.8), ("fatpad", "HEEL FAT PAD", -170, 80, 1.4)]),
    dict(num="03 · ANKLE", title="One hinge under the shin",
         text=f"The talus turns under the tibia on white cartilage: {AMAX:.0f}° of it lifts the heel {HMAX:.0f} mm.",
         cam=(1.55, 520, 1170), labels=[("ankle", "TALUS · CARTILAGE", 170, -90, 0.3), ("tibia_lo", "TIBIA", 150, -60, 0.8), ("heel", "HEEL", -150, 70, 1.4)]),
    dict(num="04 · THE LEVER", title=f"Your tendon pulls {R0:.1f}× your weight",
         text=f"On one foot, the ball of the foot is {ARM_B:.1f} cm in front of the ankle, the Achilles {ARM_A:.1f} cm behind. That gap is the multiplier.",
         cam=(1.12, 640, 1150), labels=[("ball", "BALL OF THE FOOT", 120, -110, 0.3), ("ankle", "PIVOT", 130, -90, 0.8), ("insertion", "ACHILLES PULLS HERE", -200, -70, 1.4)]),
    dict(num="05 · TISSUE MAP", title="Split by tissue", text="Each frame sorted by colour into bone, tendon and cartilage, muscle, fat and skin, measured per frame.",
         cam=(1.04, 622, 900), labels=[], particles=False),
    dict(num="CALF", title="Calf raise, cut open", text="The heel lifts, the calf shortens and the Achilles pulls. Every angle and millimetre on this screen is read off the picture.",
         cam=(1.0, 622, 832), labels=[("calf", "CALF", 170, -60, 0.4), ("achilles", "ACHILLES TENDON", -200, 60, 0.9)]),
]
for c, t0 in zip(CH, SCRIPT["chapters"]):
    c["t0"] = t0
for i, c in enumerate(CH):
    c["t1"] = CH[i + 1]["t0"] if i + 1 < len(CH) else DUR
VIEW = ["OVERVIEW", "TRICEPS SURAE", "ACHILLES TENDON", "TALOCRURAL JOINT", "LEVER", "TISSUE MAP", "OVERVIEW"]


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


# ---------------------------------------------------------------- the tissue map: nearest of five reference colours
# set by hand off 7 x 7 medians of frame 0 (muscle 137,40,48 on the calf; marrow 221,179,157 in the tibia; cartilage
# 214,209,225 on the talus; fat 236,190,85 under the heel; skin 151,101,87 to 234,200,177): the clip's tendon is close to
# its bone and skin in colour, so a straight sample of each mixed the classes up
REF = [("MUSCLE", (140, 45, 52), (226, 54, 64)), ("BONE", (218, 178, 160), (245, 232, 190)), ("FAT", (234, 185, 90), (255, 205, 60)),
       ("TENDON · CARTILAGE", (232, 222, 218), (120, 214, 255)), ("SKIN", (200, 145, 120), (200, 120, 210))]
cent = cv2.cvtColor(np.array([[c for _, c, _ in REF]], np.uint8)[:, :, ::-1], cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
CLASSES = [(i, n, out[::-1]) for i, (n, _, out) in enumerate(REF)]
HEX = {n: "#%02x%02x%02x" % out for n, _, out in REF}


def lit(L):
    """the tissue, without the black background and the dark glossy floor (grey: low chroma, not bright)"""
    chroma = np.hypot(L[:, :, 1] - 128, L[:, :, 2] - 128)
    return (L[:, :, 0] > 45) & ~((L[:, :, 0] < 120) & (chroma < 16))


def tissue_pct(img):
    small = cv2.resize(img, (img.shape[1] // 4, img.shape[0] // 4), interpolation=cv2.INTER_AREA)
    L = cv2.cvtColor(small, cv2.COLOR_BGR2LAB).astype(np.float32)
    cl = ((L.reshape(-1, 3)[:, None, :] - cent[None, :, :]) ** 2).sum(-1).argmin(1).reshape(small.shape[:2])
    on = lit(L)
    n_on = max(1, int(on.sum()))
    return [[name, HEX[name], round(100.0 * ((cl == k) & on).sum() / n_on, 1)] for k, name, _ in CLASSES]


def tissue(img):
    L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    cl = ((L.reshape(-1, 3)[:, None, :] - cent[None, :, :]) ** 2).sum(-1).argmin(1).reshape(img.shape[:2])
    on = lit(L)
    out = np.zeros_like(img)
    shade = np.clip(L[:, :, 0:1] / 180.0, 0.55, 1.15)
    pct = []
    n_on = max(1, int(on.sum()))
    for k, name, col in CLASSES:
        m = (cl == k) & on
        out[m] = (np.array(col)[None, :] * shade[m]).clip(0, 255).astype(np.uint8)
        pct.append([name, HEX[name], round(100.0 * m.sum() / n_on, 1)])
    return out, pct


# ---------------------------------------------------------------- anchors: leg points ride LEG, foot points ride FOOT
LEG_PTS = {"calf": (300, 330), "soleus": (375, 640), "tibia": (500, 700), "tibia_lo": (470, 1060), "unit_top": (300, 150), "tend_up": (285, 900)}
FOOT_PTS = {"insertion": (262, 1300), "heel": (330, 1432), "fatpad": (390, 1418), "talus": (460, 1215)}
ANKLE = (460.0, 1195.0)
BALL = np.array([900.0, 1438.0])


def anchors_src(ts):
    M, F = at_src(ts, LEG), at_src(ts, FOOT)
    P = {k: ap(M, p) for k, p in LEG_PTS.items()}
    P.update({k: ap(F, p) for k, p in FOOT_PTS.items()})
    P["ankle"] = 0.5 * (ap(M, ANKLE) + ap(F, ANKLE))
    P["achilles"] = 0.5 * (P["tend_up"] + P["insertion"]) + np.array([2.0, 0.0])
    P["ball"] = BALL.copy()
    # the calf's line of pull: down the gastrocnemius, along the tendon, into the heel bone
    path = [P["unit_top"], P["calf"], P["tend_up"], P["achilles"], P["insertion"]]
    return P, path


# ---------------------------------------------------------------- the live page's data (--web DIR): the clip's own frames, no film
if "--web" in sys.argv:
    out_dir = sys.argv[sys.argv.index("--web") + 1]
    keys = sorted(set(LEG_PTS) | set(FOOT_PTS) | {"ankle", "achilles", "ball"})
    pts = {k: [] for k in keys}
    for i in range(n24):
        P, _ = anchors_src(i / 24.0)
        for k in keys:
            pts[k].append([round(float(P[k][0]), 1), round(float(P[k][1]), 1)])
    r2 = lambda a: [round(float(x), 3) for x in a]
    web = dict(sw=SW, sh=SH, fps=24, n=n24, ang=r2(ang), heel=r2(heel), unit=r2(unit), ratio=r2(ratio), armA=r2(arm_ach), armB=r2(arm_ball),
               anchors=pts, heel_mono=r2(heel_mono), heel_t=r2(t_rise), maxHeel=80,
               chapters=[dict(num=c["num"], title=c["title"], text=c["text"], cam=list(c["cam"]), particles=c.get("particles", True), view=VIEW[i],
                              labels=[dict(key=k, text=tx, dx=dx, dy=dy, delay=dl) for k, tx, dx, dy, dl in c["labels"]]) for i, c in enumerate(CH[:6])],
               tissue=[dict(name=n, ref=list(rgb), out=list(o)) for n, rgb, o in REF])
    os.makedirs(out_dir, exist_ok=True)
    json.dump(web, open(os.path.join(out_dir, "calf_data.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    # the clip for the page (short GOP so the slider seeks fast) and its poster: frame 0 under the overview's camera
    subprocess.run([FF, "-y", "-v", "error", "-i", CLIP, "-vf", "scale=1036:-2", "-c:v", "libx264", "-crf", "27", "-g", "4", "-pix_fmt", "yuv420p",
                    "-an", "-movflags", "+faststart", os.path.join(out_dir, "calf-raise.mp4")], check=True)
    x0_, y0_, cw_, ch_ = crop_of(CH[0]["cam"])
    poster = cv2.resize(f0[int(y0_):int(y0_ + ch_), int(x0_):int(x0_ + cw_)], (W, H), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(out_dir, "calf-raise-poster.webp"), poster, [cv2.IMWRITE_WEBP_QUALITY, 80])
    print("wrote", out_dir)
    raise SystemExit

# ---------------------------------------------------------------- per frame
frames = []
flow = 0.0
for fi in range(NF):
    t = fi / FPS
    ts = src_time(t)
    img = cv2.imread(os.path.join(interp, IF[int(min(len(IF) - 1, round(ts * SRC_FPS)))]))
    if img.shape[1] != SW:
        img = cv2.resize(img, (SW, SH))
    comp = tissue_pct(img)
    cam = cam_at(t)
    x0, y0, cw, chh = crop_of(cam)
    ch_i = chap_at(t)
    tis, div = None, None
    dk = SCRIPT["divider"]
    if dk[0][0] <= t <= dk[-1][0]:
        j = min(max(i for i in range(len(dk)) if dk[i][0] <= t), len(dk) - 2)
        u = ease((t - dk[j][0]) / max(1e-6, dk[j + 1][0] - dk[j][0]))
        div = dk[j][1] + (dk[j + 1][1] - dk[j][1]) * u
        if div < 0.995:
            split = int(x0 + div * cw)
            tm, tis = tissue(img)
            img = img.copy()
            img[:, split:] = tm[:, split:]
        else:
            div = None
    M = np.array([[W / cw, 0, -x0 * W / cw], [0, H / chh, -y0 * H / chh]], np.float32)
    cv2.imwrite(os.path.join(build, "bg", f"{fi:04d}.jpg"), cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 92])

    th = float(at_src(ts, ang))
    th_next = float(at_src(src_time(min(DUR, t + 1 / FPS)), ang))
    vel = (th_next - th) * FPS  # deg/s, + rising
    flow = (flow + (0.05 + 0.6 * min(1.0, abs(vel) / 25.0)) / FPS) % 1.0
    # the calf: working hard on the way up, holding the body on tiptoe, braking on the way down, quiet when flat
    act = min(1.0, max(0.05, 0.08 + 0.55 * min(1, th / 18) + 0.35 * min(1, max(0, vel / 20)) - 0.1 * min(1, max(0, -vel / 20))))
    P, path = anchors_src(ts)
    scr = lambda p: [round(float((p[0] - x0) * W / cw), 1), round(float((p[1] - y0) * H / chh), 1)]
    anchors = {k: scr(v) for k, v in P.items()}
    for k in list(anchors):
        x, y = anchors[k]
        if not (40 < x < W - 40 and 180 < y < 1140):
            anchors[k] = None
    frames.append(dict(bg=f"bg/{fi:04d}.jpg", ang=round(th, 2), heel=round(max(0.0, float(at_src(ts, heel))), 2), unit=round(max(0.0, float(at_src(ts, unit))), 2),
                       ratio=round(float(at_src(ts, ratio)), 3), armA=round(float(at_src(ts, arm_ach)), 2), armB=round(float(at_src(ts, arm_ball)), 2), act=round(act, 3),
                       zoom=round(cam[0], 3), chap=ch_i, anchors=anchors, path=[scr(p) for p in path], flow=round(flow, 4),
                       tissue=tis, comp=comp, div=None if div is None else round(div, 4)))
    if fi % 150 == 0:
        print("frame", fi, f"t={t:.1f} src={ts:.2f} ang={th:.1f}")

chapters = [dict(t0=c["t0"], t1=c["t1"], num=c["num"], title=c["title"], text=c["text"], particles=c.get("particles", True), view=VIEW[i], idx=i,
                 labels=[dict(key=k, text=tx, dx=dx, dy=dy, delay=dl) for k, tx, dx, dy, dl in c["labels"]]) for i, c in enumerate(CH)]
data = dict(duration=DUR, fps=FPS, chapters=chapters, frames=frames, script=SCRIPT, maxOpen=80)
open(os.path.join(build, "data.js"), "w", encoding="utf-8").write("window.DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
html = open(os.path.join(HERE, "hud.html"), encoding="utf-8").read().replace("FONTS/", FONTS_URL)
open(os.path.join(build, "hud.html"), "w", encoding="utf-8").write(html)
acc, rises = 0.0, []
for kind, d, p0, p1 in PROG:
    if (kind == "play" and p0 <= RISE0 < p1) or (kind == "scrub" and p1 > p0):
        rises.append(round(acc + (max(0.0, (RISE0 - p0) / (p1 - p0) * d) if kind == "play" else 0.0), 3))
    acc += d
TLS = dict(duration=DUR, chapters=[round(c["t0"], 3) for c in CH], flexes=rises,
           labels=[dict(t=round(c["t0"] + dl, 3), n=len(tx)) for c in CH for _, tx, _, _, dl in c["labels"]],
           tissue=[round(c["t0"], 3) for c in CH if c["num"].startswith("05")][0],
           clicks=[round(e[0], 3) for e in SCRIPT["cursor"] if e[1] in ("click", "down", "up")])
json.dump(TLS, open(os.path.join(build, "timeline.json"), "w"), indent=1)
print("wrote", build)
