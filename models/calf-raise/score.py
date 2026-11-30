"""Action sounds for the calf-raise film (models/calf-raise/prep.py writes anatomy-out/calf-raise/build/timeline.json), the biceps v4 set: a low
room bed, a typed tick per label letter, a whoosh and a blip on every chapter, a pulse on every heel rise, the cursor's
clicks, a riser and a scan sweep into the tissue map. music_fx.py lays these under the lo-fi bed.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))  # the skill root: sfx

from sfx.score_kit import airy, env_fade, hz  # noqa: E402
from sfx.synth import blip, chime, click, impact, riser, whoosh  # noqa: E402

TIMELINE = os.path.join(os.path.abspath(os.environ.get("ANATOMY_OUT", "anatomy-out")), "calf-raise", "build", "timeline.json")
TARGET_LUFS = -14.0
SEED = 2913


def score(mix, tl):
    random.seed(SEED)
    dur = tl["duration"]
    mix.put(0.0, env_fade(airy(dur, 180, 900, 0.8), 0.4, 0.6), 0.01)
    for i, t in enumerate(tl["chapters"][1:], 1):
        mix.put(t - 0.25, whoosh(0.6, 400, 2600, 0.4), 0.02, pan=-0.2 if i % 2 else 0.2)
        mix.put(t + 0.05, blip(hz("E6") if i % 2 else hz("B5"), 0.12, 0.04), 0.012)
    # a tick per typed letter
    for L in tl["labels"]:
        for k in range(L["n"]):
            mix.put(L["t"] + 0.9 * k / max(1, L["n"]), click(random.uniform(2400, 3400), 0.012), 0.006, pan=random.uniform(-0.3, 0.3))
    for t in tl["flexes"]:
        mix.put(t, impact(0.5), 0.012)
        mix.put(t + 0.02, blip(hz("A2"), 0.4, 0.15), 0.02)
    for t in tl.get("clicks", []):  # the cursor's clicks, presses and releases
        mix.put(t, click(random.uniform(1500, 1900), 0.03), 0.03)
        mix.put(t + 0.01, blip(hz("E6"), 0.08, 0.03), 0.008)
    ts = tl["tissue"]
    mix.put(ts - 1.1, riser(1.1, 300, 3200), 0.02)
    mix.put(ts, whoosh(1.4, 900, 5200, 0.5), 0.03, pan=0.3)
    mix.put(ts + 1.4, chime([hz("A4"), hz("E5"), hz("A5")], 1.6, 0.6), 0.012)
