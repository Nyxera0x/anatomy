# Biceps curl: the prompts

Two images for an image model and one video for a video model. Portrait 3:4, the largest size the image model offers
(the images get cropped later, so pixels to spare help).

## Image 1: the arm straight

```
Hyperrealistic wet-dissection anatomy photograph of ONE human right arm cut lengthwise in a sagittal cutaway, lateral view, on a pure black background. The upper arm lies horizontally across the middle of the frame, the shoulder end leaving the left edge, the elbow just right of center, the forearm continuing straight toward the right edge: the elbow is fully extended. On top of the upper arm the biceps brachii, long head and short head, glistening deep-red muscle with fibers running lengthwise, its distal tendon crossing the front of the elbow and inserting into the radius. Under the biceps the brachialis muscle lying on the humerus; along the bottom of the arm the triceps. The humerus cut lengthwise showing ivory cortical bone and spongy marrow, glossy white cartilage at the elbow joint, radius and ulna in the forearm. Thin skin and yellow subcutaneous fat lobules along the cut edges, the brachial artery in red and the median nerve in pale yellow along the inner side. Museum-quality anatomical specimen, macro studio lighting from above, crisp detail, no text, no labels, no hands holding it, nothing else in the frame.
```

## Image 2: the elbow bent, an edit of image 1

Attach image 1 and ask for the change only. An edit keeps the specimen, the light and the framing on the same pixels;
a fresh generation does not, and the video then morphs the tissue between them.

```
Edit this exact photograph. Keep the same specimen, the same camera position, framing, lighting, black background and colors. The shoulder end and the whole upper arm with the humerus stay exactly where they are; only the forearm moves. Bend the elbow to about 100 degrees: the forearm (radius and ulna with their muscles) now rises from the elbow up toward the top right of the frame, staying fully inside the frame. Because the elbow is flexed, the biceps brachii is shortened and thickened into a tall rounded bulge with its fibers bunched, its distal tendon pulled taut across the front of the elbow into the radius; the brachialis under it is also shortened; the triceps along the bottom of the upper arm is stretched long and thinner. The elbow joint cartilage, the fat along the cut edges, the artery and nerve stay the same, following the bend. Same wet-dissection museum specimen look, no text, no labels, nothing added.
```

## The video: image 1 -> image 2 -> image 1

10 s, 3:4. Image 1 as the start and end frames, image 2 as the middle frame.

```
Locked-off static camera on a wet-dissection anatomical specimen of a human arm on a black background. The upper arm and shoulder stay perfectly still. The elbow smoothly flexes: the forearm swings up around the elbow joint toward the top right, and the biceps brachii contracts, shortening and bulging into a tall rounded belly while its tendon pulls taut; the triceps underneath stretches. Then the elbow smoothly extends back down to the starting straight position and the biceps relaxes and lengthens again. One single arm, bones stay rigid and never bend, the elbow joint stays connected, no extra limbs, no hands appear, no text, no camera movement, studio lighting stays constant.
```

## What it took

- 2 variants of image 1, the cleaner one kept; image 2 is an edit of it, so the shoulder and the upper arm stay on the same pixels.
- The video runs image 1 -> image 2 -> image 1: a 10 s loop that starts and ends on the same frame.
