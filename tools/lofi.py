"""The anatomy films' music bed: lo-fi at 84 bpm, Fmaj7 Em7 Dm7 Cmaj7 on electric piano with reverb, a round bass,
swung kick-snare-hats, vinyl crackle and a three-note answer every other bar. Everything is synthesised.

A cue sheet for run_sfx.py, rendered 2 s longer than the film so tools/music.py trims it on a full groove:

    python run_sfx.py tools/lofi.py --timeline anatomy-out/push-up/build/timeline.json --out anatomy-out/push-up/lofi.wav
"""
from sfx.dsp import add, reverb, svf, zeros
from sfx.synth import SR, bass, crackle, epiano, hat, kick, snare

TIMELINE = "timeline.json"
OUT = "anatomy-out/lofi.wav"
TARGET_LUFS = -14.0
SEED = 5

BPM = 84
BEAT = 60 / BPM
BAR = 4 * BEAT
# IV iii ii I in C major, each voiced to move by step: Fmaj7, Em7, Dm7, Cmaj7
CHORDS = [
    ([174.61, 220.00, 261.63, 329.63], 87.31),
    ([164.81, 196.00, 246.94, 293.66], 82.41),
    ([146.83, 174.61, 220.00, 261.63], 73.42),
    ([164.81, 196.00, 246.94, 261.63], 65.41),
]
# a three-note answer every other bar, from the C major pentatonic
MOTIF = [(2.5, 659.25), (3.0, 587.33), (3.5, 523.25)]


def env_fade(x, fin, fout):
    n = len(x)
    a = int(fin * SR)
    b = int(fout * SR)
    for i in range(min(a, n)):
        x[i] *= i / a
    for i in range(min(b, n)):
        x[n - 1 - i] *= i / b
    return x


def music(dur):
    n = int(dur * SR)
    keys, low, drums = zeros(n), zeros(n), zeros(n)
    bars = int(dur / BAR) + 1
    for b in range(bars):
        t = 0.15 + b * BAR
        notes, root = CHORDS[b % 4]
        for i, f in enumerate(notes):
            add(keys, epiano(f, 2.9, 0.9), int((t + 0.012 * i) * SR))
            if i >= 2:
                add(keys, epiano(f, 1.4, 0.45), int((t + 1.5 * BEAT + 0.01 * i) * SR))
        if b % 2 == 1:
            for beat, f in MOTIF:
                add(keys, epiano(f, 1.2, 0.32, 0.7), int((t + beat * BEAT) * SR))
        add(low, bass(root, 1.15 * BEAT, 0.9), int(t * SR))
        add(low, bass(root, 0.85 * BEAT, 0.6), int((t + 2.5 * BEAT) * SR))
        if 1 <= b < bars - 2:  # drums after a one-bar intro, out before the last bar
            add(drums, kick(1.0), int(t * SR))
            add(drums, kick(0.7), int((t + 2.75 * BEAT) * SR))
            for beat in (1, 3):
                add(drums, snare(0.55), int((t + beat * BEAT) * SR))
            for e in range(8):
                swing = 0.12 * BEAT if e % 2 else 0.0
                add(drums, hat(0.5 if e % 2 == 0 else 0.32), int((t + e * BEAT / 2 + swing) * SR))
    keys = svf(keys, 4200, 0.6, "lp")
    wet_l, wet_r = reverb(keys, size=0.62, damp=0.5, scale=0.9)
    left = [k * 0.8 + w * 0.38 for k, w in zip(keys, wet_l)]
    right = [k * 0.8 + w * 0.38 for k, w in zip(keys, wet_r)]
    low = svf(low, 900, 0.7, "lp")
    drums = svf(drums, 7000, 0.6, "lp")
    vinyl = crackle(dur, density=6.0)
    for buf in (left, right, low, drums, vinyl):
        env_fade(buf, 1.2, 2.6)
    return left, right, low, drums, vinyl


def score(mix, tl):
    left, right, low, drums, vinyl = music(tl["duration"] + 2.0)
    mix.put_stereo(0, left, right, 0.16)
    mix.put(0, low, 0.2)
    mix.put(0, drums, 0.13, pan=0.05)
    mix.put(0, vinyl, 0.5)
