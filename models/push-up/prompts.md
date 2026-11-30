# Push-up: the prompts

Two images for an image model and one video for a video model. Portrait 3:4, the largest size the image model offers
(the images get cropped later, so pixels to spare help).

## Image 1: the bottom of the push-up, elbow at 90 degrees

```
Use the attached photograph as the reference for the specimen: the same wet-dissection museum look, the same colors, lighting and black background, and the same correct human ARM anatomy (humerus, biceps, triceps, glossy white elbow cartilage, radius and ulna side by side in the forearm, red artery and pale yellow nerve, yellow fat lobules along the cut edges). Make a new photograph of ONE human right arm specimen cut lengthwise in a sagittal cutaway, strict side view, posed at the bottom of a push-up and resting on a dark floor. The hand keeps its skin: a normal human hand with five fingers, palm flat on the floor at the bottom of the frame, fingers pointing to the right, a soft contact shadow under it. From the wrist the forearm rises straight up and vertical in the left third of the frame, showing its two bones, the radius and the ulna, side by side, up to the elbow a little above the middle of the frame. At the elbow the arm bends at a right angle: the upper arm runs horizontally from the elbow to the right and leaves the frame at the right edge before the shoulder. The point of the elbow is the olecranon, the hook of the ulna, forming the top-left corner of the arm; there is no kneecap. Along the upper side of the horizontal upper arm lies the triceps brachii, glistening deep-red, long and stretched, attached along the whole humerus, its broad pale tendon wrapping over the elbow into the olecranon. Along the underside of the upper arm the biceps and brachialis. The humerus cut lengthwise showing ivory cortical bone and spongy marrow. The specimen rests directly on the floor: no glass case, no jar, no stand, no text, no labels, no people, nothing else in the frame.
```

## Image 2: the top, the arm straight, an edit of image 1

Attach image 1 and ask for the change only. An edit keeps the specimen, the light and the framing on the same pixels;
a fresh generation does not, and the video then morphs the tissue between them.

```
Edit this exact photograph. Keep the same specimen, the same camera position, framing, scale, lighting, black background, black velvet floor and colors. The hand stays flat on the floor and the forearm stays exactly where it is, vertical, with the elbow in the same spot in the middle of the frame; only the upper arm moves, swinging up around the elbow. Straighten the elbow completely: the upper arm now continues straight up from the elbow in one vertical line with the forearm and leaves the frame at the top edge, like the top of a push-up. The triceps brachii, now on the left side of the vertical upper arm (the back of the arm), is contracted: shorter, thicker and bulging, glistening deep-red, its broad pale tendon pulled taut down over the back of the elbow into the olecranon, the hook of the ulna at the point of the elbow. The biceps and brachialis on the right side of the upper arm lie long and relaxed. The humerus cut lengthwise with its marrow, the glossy white elbow cartilage, the radius and ulna, the red artery and the pale yellow nerve all follow the movement. Same wet-dissection museum specimen look, same yellow fat lobules along the cut edges. The empty black space on both sides stays empty, no text, no labels, nothing added.
```

## The video: image 1 -> image 2 -> image 1

10 s, 3:4. Image 1 as the start and end frames, image 2 as the middle frame.

```
Locked-off static camera on a wet-dissection anatomical specimen of a human arm cut lengthwise, on a black background. The forearm stays still and vertical in the same spot, leaving the frame at the bottom edge. The elbow smoothly straightens: the upper arm swings up around the elbow from horizontal, pointing to the right, to straight up in one line with the forearm, like pushing up from the bottom of a push-up; the triceps on the back of the upper arm contracts, shortens and bulges while its pale tendon pulls taut on the point of the elbow. Then the elbow smoothly bends back until the upper arm lies horizontal again, pointing to the right, and the triceps lengthens. One single arm, bones stay rigid and never bend, the elbow is the only joint that moves, no hand, no extra limbs, no other body parts appear, no text, no camera movement, studio lighting stays constant.
```

## What it took

- Image 1 without a reference came out as a leg (a vertical limb with a palm on the floor reads as a knee and a foot): the biceps example's image 1, attached as the reference, fixed the anatomy.
- The elbow sat too high, so the straight arm would have left the frame: `kit/reframe.py` pulled the camera back on image 1 (`plate_wide.jpg`) before image 2 was made from it.
- The hand kept its skin next to a dissected arm and looked stuck on; a cut stump of the shoulder showed at the edge. Both went with a crop of both images (`pose1.jpg`, `pose2.jpg`): the arm now leaves the frame on every side.
- `track.py` takes its scale (the ulna, 26 cm) off `plate_wide.jpg`, where the wrist is still in the frame.
