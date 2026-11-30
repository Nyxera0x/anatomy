"""Pull the camera back on a generated plate without a new generation: shrink it into the same frame, pinned to the
right and bottom edges (where the limb leaves the frame and the floor is), and fill the band that opens on the left and
top with mirror tiles of the plate's own clean background.

    python kit/reframe.py plate.png plate_wide.png 0.69 [--left 0.10] [--top 0.05]

0.69 is the new scale. --left / --top: how wide a strip of the plate's left and top edge holds only background (no
tissue), as a fraction of its width and height; those strips are what gets tiled. Use it when a pose's limb would leave
the frame in the other pose (an arm that straightens up out of the top).
"""
import sys

import numpy as np
from PIL import Image

src, dst, s = sys.argv[1], sys.argv[2], float(sys.argv[3])
left = float(sys.argv[sys.argv.index("--left") + 1]) if "--left" in sys.argv else 0.10
top = float(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 0.05
im = Image.open(src).convert("RGB")
W, H = im.size
sw, sh = round(W * s), round(H * s)
small = np.asarray(im.resize((sw, sh), Image.LANCZOS))
canvas = np.zeros((H, W, 3), np.uint8)
x0, y0 = W - sw, H - sh
canvas[y0:, x0:] = small


def tile(strip, n, axis):
    out, flip = [], False
    while sum(a.shape[axis] for a in out) < n:
        out.append(np.flip(strip, axis) if flip else strip)
        flip = not flip
    return np.concatenate(out, axis)


w0 = max(1, int(sw * left))
canvas[y0:, :x0] = tile(small[:, :w0][:, ::-1], x0, 1)[:, :x0][:, ::-1]
h0 = max(1, int(sh * top))
canvas[:y0] = tile(canvas[y0:y0 + h0][::-1], y0, 0)[:y0][::-1]
Image.fromarray(canvas).save(dst)
print(f"{W}x{H}: plate at {s} in the lower right, offset {x0},{y0}")
