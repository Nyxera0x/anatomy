<p align="center"><img src="docs/banner.png" alt="Claude Code x anatomy: explore the anatomy of movement" width="100%"></p>

<h1 align="center">anatomy</h1>

<p align="center"><b>A movement in. Live anatomy out.</b><br>
A Claude Code skill. An image model draws the joint cut open, a video model moves it, and every angle, lever and
millimetre on screen is measured off the picture.</p>

<p align="center"><img src="docs/hero.gif" alt="A biceps curl, a push-up and a calf raise cut open, each with its tracked numbers and labels" width="100%"></p>

<p align="center">
<b>3 movements inside</b> &nbsp;·&nbsp; <b>a 30 s film and a live page each</b> &nbsp;·&nbsp; <b>tracked frame by frame with OpenCV</b>
</p>

---

## What it makes

You name a movement. Claude writes the prompts for two images of the joint as a wet-dissection specimen (the start
pose, then the end pose as an edit of it) and for a 10 s video between them. Then it tracks the bones frame by frame,
finds the joint's centre from the motion, and reads the angle, the muscle's lever on the joint, the load's lever and
how far the muscle shortens. Out come:

- **a film**, 1080 x 1350, 30 s: six chapters with their own camera, labels typing in beside the structures, a cursor
  that clicks hotspots, drags the angle slider and sweeps a tissue map, a sound on every event over a lo-fi bed;
- **a live page** of the same thing: the clip plays, the visitor drags the joint, clicks a muscle or a tendon for its
  card, and slides the divider between the photo and the tissue map. It works on a phone.

<table>
<tr>
<td width="33%"><img src="docs/biceps-curl.gif" alt="The biceps curl film"><br><b>Biceps curl</b><br><sub>The elbow flexes 67-132 degrees, the biceps shortens and thickens, the tendon pulls the radius.</sub></td>
<td width="33%"><img src="docs/push-up.gif" alt="The push-up film"><br><b>Push-up</b><br><sub>The triceps pulls on the point of the elbow 2 cm from the hinge while the hand pushes 25 cm out: about 13 times the push.</sub></td>
<td width="33%"><img src="docs/calf-raise.gif" alt="The calf raise film"><br><b>Calf raise</b><br><sub>The heel rises 69 mm; on one foot the Achilles pulls 2.3 times body weight.</sub></td>
</tr>
</table>

## How it works

| | |
|---|---|
| **Two poses, one edit** | Image 2 is an edit of image 1, so the specimen and the light stay on the same pixels and the video never morphs tissue. |
| **Measured, not typed** | Two rigid bodies tracked with Lucas-Kanade, the pivot fitted from their motion, one bone of known length for the scale. |
| **The lever from the picture** | The pivot's distance to the muscle's line of pull, and to the tendon where it wraps the joint. |
| **One clock** | `script.json` drives what plays, the camera, the cursor, the slider and the sound. The film and the page share it. |
| **The whole frame is the specimen** | No faces, no part with its skin on, no stump inside the frame. Crops before regenerations. |

## Install

```
npx skills add Nyxera0x/anatomy -g -a claude-code
```

Then, once, in the installed folder:

```
npm run setup
pip install -r requirements.txt
```

You need Node.js 18 or newer, Python 3 and ffmpeg. For new movements, an image model and a video model of your choice
(start, middle and end frames); each example's `prompts.md` has the prompts.

## Use

Ask Claude Code in plain words:

> Cut a squat open the way the push-up example is done. Start with the prompts for the two images.

> I generated the video. Track it and build the film and the page.

Or build an example first:

```
python kit/make.py push-up          # anatomy-out/push-up/push-up.mp4 and anatomy-out/push-up/web/push-up.html
python kit/make.py biceps-curl
python kit/make.py calf-raise
```

Serve `anatomy-out/<model>/web/` over http to open the page (the clip loads with byte ranges).

## License

MIT
