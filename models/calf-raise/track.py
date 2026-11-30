"""The calf-raise clip's motion, read off the picture (2026-11-29): the leg and the foot tracked as two rigid bodies.

Lucas-Kanade points on the tibia (its cut marrow and cortex) give the leg's similarity per frame; points on the rear and
mid foot (heel bone, talus, navicular, cuneiforms, a metatarsal shaft, two fat lobules) give the foot's. The toes stay on
the floor and are not tracked. From the two:
  ankle   the foot's rotation against the leg's (plantarflexion added since frame 0)
  heel    how far the heel's lowest point rose, mm
  unit    how much the calf-and-Achilles unit shortened: a point on the leg at the top of the frame to the tendon's
          insertion on the heel bone (the part above the frame moves with the leg, so the change is the whole unit's)
  lever   standing on one foot, the body weight acts at the ball of the foot and the Achilles pulls the heel: the ankle's
          distance to the ball (horizontal, gravity is vertical) over its distance to the tendon's line is how many body
          weights the tendon pulls. Read per frame.
One scale: the foot measured heel to toe in frame 0, taken as 26 cm.

    python models/calf-raise/track.py [--sheet]      # prints the curves, writes anatomy-out/calf-raise/track.npz
"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(os.path.abspath(os.environ.get("ANATOMY_OUT", "anatomy-out")), "calf-raise")
os.makedirs(WORK, exist_ok=True)
CLIP = os.path.join(HERE, "clip.mp4")
OUT = os.path.join(WORK, "track.npz")

LEG0 = np.array([[470, 1080], [480, 960], [490, 850], [500, 720], [505, 600], [515, 480], [520, 380], [455, 1010]], np.float32)
FOOT0 = np.array([[340, 1320], [300, 1290], [450, 1235], [560, 1260], [650, 1290], [575, 1325], [760, 1340], [400, 1400], [700, 1310]], np.float32)
ANKLE = np.array([460.0, 1195.0])      # the talus dome's centre under the tibia's cartilage, frame 0
HEEL = np.array([330.0, 1435.0])       # the heel's lowest point (skin), frame 0
INSERT = np.array([262.0, 1300.0])     # the Achilles' insertion on the back of the heel bone, frame 0 (foot)
TEND_UP = np.array([285.0, 900.0])     # a point on the tendon higher up (leg)
UNIT_TOP = np.array([300.0, 120.0])    # the calf near the top of the frame (leg)
BALL = np.array([900.0, 1440.0])       # the ball of the foot on the floor (fixed)
FOOT_PX = np.linalg.norm(np.array([1128.0, 1390.0]) - np.array([238.0, 1350.0]))  # heel to toe tip, frame 0
PXMM = FOOT_PX / 260.0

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


lg = track(LEG0)
ft = track(FOOT0)
LEG, FOOT = [], []
for i in range(len(gray)):
    Mi, _ = cv2.estimateAffinePartial2D(LEG0, lg[i].astype(np.float32), method=cv2.LMEDS)
    Fi, _ = cv2.estimateAffinePartial2D(FOOT0, ft[i].astype(np.float32), method=cv2.LMEDS)
    LEG.append(h3(Mi)); FOOT.append(h3(Fi))
LEG, FOOT = np.array(LEG), np.array(FOOT)
rot = lambda M: np.degrees(np.arctan2(M[:, 1, 0], M[:, 0, 0]))
ankle = smooth(rot(FOOT) - rot(LEG))  # + when the heel lifts: plantarflexion added against the leg
heel = smooth(np.array([HEEL[1] - ap(F, HEEL)[1] for F in FOOT])) / PXMM
L0 = np.linalg.norm(UNIT_TOP - INSERT)
unit = smooth(np.array([L0 - np.linalg.norm(ap(M, UNIT_TOP) - ap(F, INSERT)) for M, F in zip(LEG, FOOT)])) / PXMM


def lever_at(M, F):
    c = 0.5 * (ap(M, ANKLE) + ap(F, ANKLE))
    a, b = ap(M, TEND_UP), ap(F, INSERT)
    d = b - a
    arm_a = abs(d[0] * (c[1] - a[1]) - d[1] * (c[0] - a[0])) / np.linalg.norm(d)
    arm_f = abs(BALL[0] - c[0])
    return arm_f / PXMM / 10, arm_a / PXMM / 10, c


lev = np.array([lever_at(M, F)[:2] for M, F in zip(LEG, FOOT)])
ratio = smooth(lev[:, 0] / lev[:, 1])
drift = np.array([np.linalg.norm(ap(F, [1000, 1400]) - [1000, 1400]) for F in FOOT])

for i in range(0, len(gray), 6):
    print(f"{i / 24:5.2f}s ankle +{ankle[i]:5.1f} deg  heel {heel[i]:5.1f} mm  unit -{unit[i]:5.1f} mm  "
          f"ball {lev[i, 0]:4.1f} cm  achilles {lev[i, 1]:4.1f} cm  x{ratio[i]:4.2f}")
print(f"peak ankle {ankle.max():.1f} deg at {ankle.argmax() / 24:.2f} s; heel {heel.max():.1f} mm; unit {unit.max():.1f} mm; px/mm {PXMM:.2f}")
np.savez(OUT, LEG=LEG, FOOT=FOOT, ankle=ankle, heel=heel, unit=unit, ratio=ratio, arm_ball=smooth(lev[:, 0]), arm_ach=smooth(lev[:, 1]), pxmm=PXMM)
if "--sheet" in sys.argv:
    tiles = []
    for i in np.linspace(0, len(frames) - 1, 6).astype(int):
        g = frames[i].copy()
        for p in lg[i]:
            cv2.circle(g, tuple(int(v) for v in p), 8, (80, 255, 80), 2)
        for p in ft[i]:
            cv2.circle(g, tuple(int(v) for v in p), 8, (40, 150, 255), 2)
        _, _, c = lever_at(LEG[i], FOOT[i])
        for p in [c, ap(FOOT[i], HEEL), ap(FOOT[i], INSERT), ap(LEG[i], TEND_UP), BALL]:
            cv2.drawMarker(g, tuple(int(v) for v in p), (255, 60, 255), cv2.MARKER_CROSS, 22, 3)
        cv2.line(g, tuple(int(v) for v in ap(LEG[i], TEND_UP)), tuple(int(v) for v in ap(FOOT[i], INSERT)), (255, 230, 60), 2)
        cv2.putText(g, f"{i / 24:.2f}s +{ankle[i]:.0f}deg {heel[i]:.0f}mm x{ratio[i]:.2f}", (20, 760), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (255, 255, 255), 3)
        tiles.append(cv2.resize(g[700:1600, 100:1200], (440, 360)))
    cv2.imwrite(os.path.join(WORK, "track_sheet.jpg"), np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])]))
