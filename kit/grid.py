"""Frames of a clip with a pixel grid drawn on, for picking tracking points by eye.

    python kit/grid.py models/push-up/clip.mp4 0 5.0 [--out anatomy-out/grid]

Writes grid_<t>.jpg per time: a line every 50 px, labelled every 100. Read the frames and write the points into
model.json: textured spots on each body, the joint's centre, the muscle's insertion and a point along its belly.
"""
import os
import sys

import cv2

args = [a for a in sys.argv[1:] if not a.startswith("--")]
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(os.environ.get("ANATOMY_OUT", "anatomy-out"), "grid")
if "--out" in sys.argv:
    args.remove(out)
clip, times = args[0], [float(x) for x in args[1:]] or [0.0]
os.makedirs(out, exist_ok=True)
cap = cv2.VideoCapture(clip)
fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
for t in times:
    cap.set(cv2.CAP_PROP_POS_FRAMES, round(t * fps))
    ok, f = cap.read()
    if not ok:
        print("no frame at", t); continue
    h, w = f.shape[:2]
    for x in range(0, w, 50):
        cv2.line(f, (x, 0), (x, h), (0, 255, 255) if x % 100 == 0 else (0, 120, 120), 1)
        if x % 100 == 0:
            cv2.putText(f, str(x), (x + 2, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    for y in range(0, h, 50):
        cv2.line(f, (0, y), (w, y), (0, 255, 255) if y % 100 == 0 else (0, 120, 120), 1)
        if y % 100 == 0:
            cv2.putText(f, str(y), (2, y - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    p = os.path.join(out, f"grid_{t:.1f}.jpg")
    cv2.imwrite(p, f, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(p)
