"""The triceps push-up clip's motion, read off the picture (2026-11-30): the forearm and the upper arm tracked as two rigid bodies.

Lucas-Kanade points on the forearm (ulna, radius, the muscles between them, the artery and the nerve) give the forearm's
similarity per frame; points on the upper arm (the humerus and its cut marrow, the triceps and biceps bellies, the nerve
along the bone) give the upper arm's. From the two:
  elbow   the interior angle between the upper arm's axis and the forearm's (about 90 at the bottom of the push-up)
  centre  the elbow's centre of rotation: the fixed point of the upper arm's motion against the forearm's
  lever   the triceps' lever arm: the centre's distance to its line of pull, from the olecranon's tip (forearm) to a point
          on the triceps belly (upper arm). Read per frame.
  unit    how much the triceps shortened: the integral of that lever arm over the angle the elbow opened (the biceps' and
          the calf's method)
  ratio   a push at the wrist against the triceps: the wrist's distance from the centre over the lever arm
One scale, off the plate the clip starts from (models/push-up/plate_wide.jpg, before the crops): the ulna from the
olecranon's tip to its end at the wrist, taken as 26 cm. Plate px map to clip px as (p - (824, 700)) * 1244 / 2235.

    python models/push-up/track.py [--sheet]      # prints the curves, writes anatomy-out/push-up/track.npz
"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(os.path.abspath(os.environ.get("ANATOMY_OUT", "anatomy-out")), "push-up")
os.makedirs(WORK, exist_ok=True)
CLIP = os.path.join(HERE, "clip.mp4")
OUT = os.path.join(WORK, "track.npz")


def plate(p):
    return (np.asarray(p, float) - (824.0, 700.0)) * 1244.0 / 2235.0


FA0 = np.array([[430, 1250], [445, 1400], [460, 1550], [600, 1200], [615, 1350], [625, 1500], [380, 1300], [680, 1350],
                [548, 1300], [527, 1450], [400, 1600]], np.float32)
HUM0 = np.array([[760, 830], [900, 835], [1050, 840], [1180, 838], [1120, 845], [850, 725], [1000, 728], [1150, 735],
                 [850, 960], [1000, 975], [1150, 990], [760, 868]], np.float32)
OLEC = plate([1510, 2150])      # the olecranon's tip, where the triceps tendon goes in (forearm)
WRIST = plate([1930, 4130])     # the ulna's end at the wrist, below the frame (forearm)
CENTRE0 = plate([1740, 2260])   # the trochlea's centre by eye, frame 0: the fallback and the check
TRI = np.array([900.0, 730.0])  # a point on the triceps belly, along its line of pull (upper arm)
# the tendon where it runs over the back of the humerus and wraps the elbow (upper arm): bent, the straight line from
# the olecranon to the belly cuts under that wrap, so the lever is the larger of the two distances
WRAP = np.array([[600.0, 756.0], [900.0, 746.0]])
HUM_AX = np.array([1180.0, 840.0])  # far along the humerus, for its axis (upper arm)
PXMM = np.linalg.norm(WRIST - OLEC) / 260.0

cap = cv2.VideoCapture(CLIP)
frames = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    frames.append(f)
gray = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
LK = dict(winSize=(41, 41), maxLevel=5, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01))


def track(p0):
    pts = [p0.copy()]
    for i in range(1, len(gray)):
        prev = pts[-1].reshape(-1, 1, 2).astype(np.float32)
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(gray[i - 1], gray[i], prev, None, **LK)
        back, st2, _ = cv2.calcOpticalFlowPyrLK(gray[i], gray[i - 1], nxt, None, **LK)
        err = np.linalg.norm(back.reshape(-1, 2) - prev.reshape(-1, 2), axis=1)
        good = (st.ravel() == 1) & (st2.ravel() == 1) & (err < 2.0)
        d = nxt.reshape(-1, 2) - prev.reshape(-1, 2)
        med = np.median(d[good], axis=0) if good.any() else np.zeros(2)
        pts.append(np.where(good[:, None], nxt.reshape(-1, 2), prev.reshape(-1, 2) + med))
    return np.array(pts)


def h3(M):
    return np.vstack([M, [0, 0, 1]])


def ap(M, p):
    return M[:2, :2] @ np.asarray(p, float) + M[:2, 2]


def smooth(x, n=7):
    return np.convolve(np.pad(x, n // 2, mode="edge"), np.ones(n) / n, mode="valid")


fa = track(FA0)
hu = track(HUM0)
FA, HUM = [], []
for i in range(len(gray)):
    Mi, _ = cv2.estimateAffinePartial2D(FA0, fa[i].astype(np.float32), method=cv2.LMEDS)
    Hi, _ = cv2.estimateAffinePartial2D(HUM0, hu[i].astype(np.float32), method=cv2.LMEDS)
    FA.append(h3(Mi)); HUM.append(h3(Hi))
FA, HUM = np.array(FA), np.array(HUM)

# the centre of rotation: the upper arm's motion in the forearm's frame-0 coordinates, R p + t = p, least squares over
# every frame the elbow has opened past 30 degrees (small turns pin nothing down)
REL = np.array([np.linalg.inv(F) @ Hm for F, Hm in zip(FA, HUM)])
turn = np.degrees(np.abs(np.arctan2(REL[:, 1, 0], REL[:, 0, 0])))
A, b = [], []
for R in REL[turn > 30]:
    A.append(np.eye(2) - R[:2, :2]); b.append(R[:2, 2])
CENTRE = np.linalg.lstsq(np.vstack(A), np.concatenate(b), rcond=None)[0] if A else CENTRE0
print(f"centre of rotation {CENTRE.round(1)} (by eye {CENTRE0.round(1)}), px/mm {PXMM:.2f}")


def unit_vec(v):
    return v / np.linalg.norm(v)


def dist(c, a, b):
    d = b - a
    return abs(d[0] * (c[1] - a[1]) - d[1] * (c[0] - a[0])) / np.linalg.norm(d)


def elbow_at(F, Hm):
    c = ap(F, CENTRE)
    hum = unit_vec(ap(Hm, HUM_AX) - ap(Hm, CENTRE))
    fore = unit_vec(ap(F, WRIST) - c)
    ang = np.degrees(np.arccos(np.clip(hum @ fore, -1, 1)))
    arm_t = max(dist(c, ap(F, OLEC), ap(Hm, TRI)), dist(c, ap(Hm, WRAP[0]), ap(Hm, WRAP[1])))
    arm_w = np.linalg.norm(ap(F, WRIST) - c)
    return ang, arm_t / PXMM / 10, arm_w / PXMM / 10, c


E = np.array([elbow_at(F, Hm)[:3] for F, Hm in zip(FA, HUM)])
elbow = smooth(E[:, 0])
arm_tri, arm_wrist = smooth(E[:, 1]), smooth(E[:, 2])
dth = np.radians(np.diff(elbow, prepend=elbow[0]))
unit = np.cumsum(arm_tri * 10 * dth)  # mm, + as the elbow opens
ratio = arm_wrist / arm_tri
drift = np.array([np.linalg.norm(ap(F, [540, 1400]) - [540, 1400]) for F in FA])

for i in range(0, len(gray), 6):
    print(f"{i / 24:5.2f}s elbow {elbow[i]:6.1f} deg  triceps lever {arm_tri[i]:4.2f} cm  wrist {arm_wrist[i]:5.1f} cm  "
          f"x{ratio[i]:5.2f}  unit -{unit[i]:5.1f} mm  forearm drift {drift[i]:5.1f} px")
print(f"elbow {elbow.min():.1f} -> {elbow.max():.1f} deg (peak at {elbow.argmax() / 24:.2f} s); unit {unit.max():.1f} mm; "
      f"lever {arm_tri.min():.2f}-{arm_tri.max():.2f} cm; ratio {ratio.min():.2f}-{ratio.max():.2f}")
np.savez(OUT, FA=FA, HUM=HUM, elbow=elbow, unit=unit, ratio=ratio, arm_tri=arm_tri, arm_wrist=arm_wrist, centre=CENTRE, pxmm=PXMM)
if "--sheet" in sys.argv:
    tiles = []
    for i in np.linspace(0, len(frames) - 1, 6).astype(int):
        g = frames[i].copy()
        for p in fa[i]:
            cv2.circle(g, tuple(int(v) for v in p), 8, (80, 255, 80), 2)
        for p in hu[i]:
            cv2.circle(g, tuple(int(v) for v in p), 8, (40, 150, 255), 2)
        c = ap(FA[i], CENTRE)
        o, t = ap(FA[i], OLEC), ap(HUM[i], TRI)
        for p in [c, o, t]:
            cv2.drawMarker(g, tuple(int(v) for v in p), (255, 60, 255), cv2.MARKER_CROSS, 26, 3)
        cv2.line(g, tuple(int(v) for v in o), tuple(int(v) for v in t), (255, 230, 60), 2)
        cv2.line(g, tuple(int(v) for v in ap(HUM[i], WRAP[0])), tuple(int(v) for v in ap(HUM[i], WRAP[1])), (60, 230, 255), 2)
        cv2.putText(g, f"{i / 24:.2f}s {elbow[i]:.0f}deg lever {arm_tri[i]:.1f}cm x{ratio[i]:.1f}", (20, 1640), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
        tiles.append(cv2.resize(g, (415, 554)))
    cv2.imwrite(os.path.join(WORK, "track_sheet.jpg"), np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])]))
