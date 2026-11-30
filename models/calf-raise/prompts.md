# Calf raise: the prompts

Two images for an image model and one video for a video model. Portrait 3:4, the largest size the image model offers
(the images get cropped later, so pixels to spare help).

## Image 1: heel down

```
Hyperrealistic wet-dissection anatomy photograph of ONE human right lower leg and foot cut lengthwise in a sagittal cutaway, strict side view, toes pointing to the right, on a pure black background. The leg stands upright: the shin rises vertically from the ankle to the top edge of the frame, leaving the frame just above the knee; the foot rests flat on a dark floor with the heel down, a soft contact shadow under the sole. At the back of the leg, on the left side, the calf muscles: the gastrocnemius with its rounded belly high up and the soleus beneath it, glistening deep-red with fibers running lengthwise, narrowing into the thick pale Achilles tendon that runs down to the back of the heel bone. The tibia cut lengthwise showing ivory cortical bone and spongy marrow, glossy white cartilage at the ankle joint between the tibia and the talus, the heel bone and the small bones of the foot cut open, the pale plantar fascia along the sole, a yellow fat pad under the heel and under the ball of the foot. Thin skin and yellow subcutaneous fat lobules along the cut edges, an artery in red and a nerve in pale yellow running down the back of the leg. The whole foot and ankle fully inside the frame. Museum-quality anatomical specimen, macro studio lighting from above, crisp detail, no text, no labels, no hands, nothing else in the frame.
```

## Image 2: on tiptoe, an edit of image 1

Attach image 1 and ask for the change only. An edit keeps the specimen, the light and the framing on the same pixels;
a fresh generation does not, and the video then morphs the tissue between them.

```
Edit this exact photograph. Keep the same specimen, the same camera position, framing, scale, lighting, dark floor, black background and colors. The ball of the foot and the toes stay exactly where they are on the floor; only the heel rises: the leg goes up on tiptoe, the heel lifted about 8 centimeters off the floor, the foot now steeply angled with the weight on the ball of the foot and the toes bent up at their joints, flat on the floor. The whole leg above the ankle rises straight up with it and stays vertical, still leaving the frame at the top. The calf muscles, gastrocnemius and soleus, are contracted: shorter, thicker and bulging; the thick pale Achilles tendon pulled taut from the calf down to the back of the raised heel bone. The ankle joint cartilage, the cut-open foot bones, the plantar fascia, the fat pads, the artery and the nerve all follow the movement. Same wet-dissection museum specimen look, same fat lobules along the cut edges, no text, no labels, nothing added.
```

## The video: image 1 -> image 2 -> image 1

10 s, 3:4. Image 1 as the start and end frames, image 2 as the middle frame.

```
Locked-off static camera on a wet-dissection anatomical specimen of a human lower leg and foot cut lengthwise, standing on a dark floor on a black background. The ball of the foot and the toes stay planted on the floor in the same spot. The heel smoothly rises: the leg goes up on tiptoe, the ankle extends, the calf muscles contract, shorten and bulge while the thick Achilles tendon pulls taut on the heel bone, and the leg moves straight up staying vertical. Then the heel smoothly lowers back down until the whole sole rests flat on the floor again and the calf relaxes. One single leg, bones stay rigid and never bend, the foot keeps its shape, the toes stay on the floor, no extra limbs, no hands appear, no text, no camera movement, studio lighting stays constant.
```

## What it took

- Of 2 variants of image 1 the one whose leg leaves the top edge was kept: a leg that ends inside the frame reads as a stump.
- The video runs image 1 -> image 2 -> image 1.
