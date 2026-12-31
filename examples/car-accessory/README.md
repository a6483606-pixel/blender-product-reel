# Car accessory reel (16 s)

A complete reel: a small printed clip that keeps a dashboard button pressed. City from above, dive through the glass roof, dash to the button, hologram scan, x-ray shot, engine start, green light, end card.

| File | What's inside |
|---|---|
| `scene.py` | timeline, switch panel, the clip, hologram, lights, animation, cameras. Loads the files below |
| `interior.py` | SUV cabin: dashboard, steering wheel, screens, seats, roof, stitching |
| `street.py` | wet road, buildings with shops, glass towers, trees grown branch by branch, cars, auto-rickshaw, traffic light |
| `aerial.py` | the drone opening, the car from outside, the one-take camera through the roof |
| `air.py` | HDRI, sun, haze, light shafts, light linking |
| `endcard.py` | studio shot of the pack of two |
| `reel.json` | captions, sound, planned cuts |

## Run it

```
python <skill>/scripts/reel.py new C:\reels\car          (or any short path)
copy everything from this folder over it
cd C:\reels\car
python reel.py textures
python reel.py sky --width 4096
python reel.py build
python reel.py render 1-426
python reel.py run endcard.py 100 48 frames 427-486
python reel.py finish
python reel.py check
```

About 80 minutes of rendering on an RTX 4060 laptop. Test first with `render 4,30,75,130,200,266,310,340,400 --scale 40 --samples 16 --out test`.

The code is dense and shares names between files (they run as one program), so read a file before borrowing from it. Two pieces lift out most easily: `Geo`, `block`, `tower` and `grow_tree` from `street.py`, and the camera loop in `aerial.py`. The frame numbers all hang on `S1..S7`, `END` and `OFF` in `scene.py`. Price and shop name are placeholders. Shop signs and dashboard lettering use Windows' Bahnschrift font and fall back to Blender's own.
