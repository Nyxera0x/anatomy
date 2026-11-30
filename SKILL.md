---
name: anatomy
description: Turn a movement into live anatomy. An image model draws the joint as a wet-dissection specimen in two poses, a video model moves it, OpenCV tracks the bones frame by frame, and the skill reads the joint angle, the muscle's lever and how far it shortens off the picture. Out come a 30 s film (1080 x 1350, chapters, a cursor clicking through, sound) and a live page where the visitor drags the joint, clicks a muscle and slides a tissue map. Use when someone wants an exercise, a muscle, a joint or a movement explained as anatomy, cut open, as a video or an interactive page.
---

# Anatomy

One movement in, one film and one page out. Every angle on screen is measured off the generated clip, and in the
push-up and the calf raise the lever and the shortening too. The biceps example takes its lever from the textbook curve
over its measured angle: `track.py` in the push-up shows how to measure it instead.

`SKILL_DIR` is the folder this file lives in. Everything is written to `$ANATOMY_OUT/<model>` (default `./anatomy-out`).

## What you need

- **Python 3** with `pip install -r requirements.txt` (opencv-python, numpy, pillow).
- **Node 18+**, then `npm run setup` in `SKILL_DIR`: Playwright's Chromium and the three fonts.
- **ffmpeg** on PATH, or `FFMPEG=/path/to/ffmpeg` and `FFPROBE=...`.
- **An image model and a video model.** Any that take a reference image, an edit, and a video from start, middle and
  end frames. Each example's `prompts.md` has the exact prompts. Expect about $3 of generation per movement.
- **Optional:** `ELEVENLABS_API_KEY` for a composed music track. Without it the film plays the built-in lo-fi bed.

## The three examples

| Example | Folder | What it reads off the clip |
|---|---|---|
| **Biceps curl** | `models/biceps-curl/` | The elbow flexes 67-132 degrees off the clip; the biceps' lever follows the textbook curve over that angle; the tissue map of the arm. |
| **Push-up** | `models/push-up/` | The elbow opens 83 -> 163 degrees at the bottom of a push-up; the triceps' lever 1.7-2.4 cm against the hand 25 cm out, so it pulls about 13 times the push; it shortens 29 mm. |
| **Calf raise** | `models/calf-raise/` | The ankle points 22 degrees, the heel rises 69 mm; the Achilles' lever 5.6 cm against the ball of the foot, so on one foot it pulls 2.3 times body weight; the unit shortens 22 mm. |

Each folder holds the clip, the two pose images, `prompts.md`, and the code: `track.py` (the bodies tracked off the
clip; the biceps tracks inside `prep.py`), `prep.py` (film frames, chapters, numbers, `--web` for the page's data),
`hud.html` (the film's interface), `script.json` (the 30 s clock: what plays, the cursor's clicks, the slider drags),
`score.py` (the action sounds), `web/live.html` and `web/build_page.py` (the page).

```
python kit/make.py push-up          # film + page -> anatomy-out/push-up/push-up.mp4, anatomy-out/push-up/web/push-up.html
python kit/make.py push-up --film   # the film only
node sheet.mjs --video anatomy-out/push-up/push-up.mp4 --every 2.5   # contact sheets to check it
```

The page loads its clip with byte ranges: serve `anatomy-out/<model>/web/` over http (`npx serve`, any static host),
not from `file://`.

## A new movement

### 1. Pick one that moves

- **One joint, a big swing.** A whole segment turns 60 degrees or more and the muscle visibly shortens or bulges. A
  joint that shifts a few degrees (a hoof settling under weight) films as a still, however good the fact behind it.
- **No faces, no heads.** A face without skin reads as gore and gets a sensitive-media label. Limbs read as a museum
  specimen.
- **The whole frame is the specimen.** No part with its skin on next to a dissected one (a skinned arm ending in a
  normal hand looks stuck on), and no cut stump inside the frame: the limb leaves the frame on every side it ends.

### 2. Image 1: the start pose

Start from the closest example's `prompts.md`. Attach that example's `pose1.jpg` as the reference for the look and the
anatomy: without one, a vertical limb with a palm on the floor came out as a knee and a foot. Ask for 2 variants,
portrait 3:4, the largest size. Check the anatomy before anything else: the right number of bones, a muscle where the
body has one (a horse has none below the knee and the model drew one there; an edit removed it).

Then the framing, both poses in mind: the moving segment must stay in the frame in the other pose too. If it would
leave, pull the camera back without a new generation:

```
python kit/reframe.py image1.png image1_wide.png 0.69      # shrink into the lower right, mirror-tile the background
```

and crop away anything with skin or a stump. Crops are free; a new generation is not.

### 3. Image 2: the end pose, as an edit of image 1

Attach image 1, ask for the change only, and give it geometry: which part stays on the same pixels, which part turns,
by how much ("the upper arm swings up around the elbow from horizontal to vertical"). An edit keeps the light and the
specimen; a fresh image does not, and the video then morphs tissue between the two. If the edit barely moves the
joint, skip image 2: give the video model image 1 as both the start and the end frame and describe the movement in
the prompt.

### 4. The video

10 s, 3:4: image 1 -> image 2 -> image 1. The loop starts and ends on the same frame, so the film can repeat it.
Re-encode it without metadata as `models/<new>/clip.mp4`:

```
ffmpeg -i video.mp4 -map_metadata -1 -c:v libx264 -crf 12 -pix_fmt yuv420p -an models/<new>/clip.mp4
```

### 5. Track it

Copy the closest example to `models/<new>/` (an elbow that opens: `push-up`; an ankle: `calf-raise`). Pick points off
a grid:

```
python kit/grid.py models/<new>/clip.mp4 0 5          # anatomy-out/grid/grid_0.0.jpg, grid_5.0.jpg
```

In `track.py` set, all in clip pixels of frame 0: 8-12 points on each body (textured spots: cut marrow, fibre, a nerve,
a fat lobule; spread along the body, away from the joint); the joint's centre (fitted from the motion, or a point
carried by both bodies); the muscle's lines of pull (insertion to belly, and the tendon where it wraps the joint: the
straight line cuts under the wrap and reads the lever too short); where the load acts; one length to scale by (a bone
end to end, its ends may sit on the uncropped image).

```
python models/<new>/track.py --sheet
```

Read `track_sheet.jpg`: the points stay on their bodies, the pivot sits on the joint, the line of pull runs along the
tendon. Then check the numbers against the body: a moment arm of 1.5-5 cm, a range of angle the joint has.

### 6. Write it

- `prep.py`: the chapters (the numbers in their text come from the track), a camera per chapter (zoom and centre in
  clip pixels), the label anchors on each body, the line the particles run along, the tissue reference colours
  (sample them off this clip: a bright bone reads as cartilage under another clip's references), the phases of the clip
  (rest, rise, hold, fall).
- `hud.html` and `web/live.html`: the hotspots, the inspector cards, the tags, the slider's unit and range, the kicker.
- `script.json`: the clip seconds each `play` segment covers and the hotspot each `hot` click goes to.

```
python kit/make.py <new>
node sheet.mjs --video anatomy-out/<new>/<new>.mp4 --every 2.5
```

Look at every chapter on the sheet: labels clear of the caption and the pills, the inspector beside its structure, the
divider sweeping the tissue map.

## Sound

`score.py` puts a sound on every event of the film's timeline (the chapters, every typed label, every rise, the cursor's
clicks, the tissue sweep). `tools/lofi.py` renders the lo-fi bed; `tools/music.py` lays the action sounds over it at
-14 LUFS and muxes the film. With `ELEVENLABS_API_KEY` set and no `--music`, `tools/music.py` composes a track instead.
