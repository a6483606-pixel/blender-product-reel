# From blockout to realistic: the upgrade ladder

Worked out on a rainy night street (`examples/night-street`): a car key falls off a roof, a metal case locks onto it in the air, it lands in front of a car and the city loses power. Read this when a scene needs a place around the product, or when someone says "more realistic".

Contents: 1 photos first, 2 the ladder, 3 each step, 4 water and rain, 5 light that behaves, 6 the last 10 percent, 7 speed, 8 sound

## 1. Photos first, for everything

Before modelling any object (product, car, building, street, roof), look up real photos of it and keep them open. Memory gives a generic shape; a photo gives the bracket, the gap, the stain. For each object collect:

- the product: every side, a hand for scale, the colour under daylight
- a vehicle: front three-quarter, front, the lamp switched on
- a place: the same time of day and weather as the scene, from the height the camera will have. A street seen from a roof looks nothing like a street seen from the pavement.

Write down proportions and the three details that make it recognisable, then model those. Afterwards render the object alone from the photo's angle and compare. Leave out makers' badges.

## 2. The ladder

Keep one fixed camera and add **one thing at a time**, saving a picture after each step. You see what each step brings, a broken step is found at once, and clients love the strip.

| Step | Adds | Where |
|---|---|---|
| 0 Base | right shapes and sizes, flat colours, simple boxes with windows | `scene.py` |
| 1 Procedural instancing | thousands of real windows, rooms, balconies, cars, leaves, drops | `scatter()` |
| 2 PBR materials and textures | roughness, normal maps, wet road, brushed metal | `tx()`, `mat()` |
| 3 Emissive bloom | bright things glow into the air around them | `finish`, no render |
| 4 Colour grading | shadows and lights get different colours, one mood | `finish`, no render |
| 5 Path tracing | true bounce light, reflections, soft shadows, blur | Cycles |

In the example one variable, `STAGE` (0 to 5, from the environment), switches the steps, `still.py` renders the fixed view and `strip.py` puts the six pictures side by side. Use EEVEE for the pictures of steps 0 to 2; they take seconds.

## 3. Each step

**Instancing.** Build a few detailed variants, then copy them. `scatter('Leaves', [leaf1, leaf2], points, rot, size)`. A facade is a grid of modules about 300 x 360 cm. What makes it read as a building:
- real depth: glass set back, a frame, and behind it a *room*: back wall, floor, ceiling lamps, a desk, a curtain. A flat glowing rectangle always looks fake.
- `glow('Room', colour, strength, rand=.9, off=.42)`: about 4 in 10 windows dark, every lit one a different brightness, about a third cold white between the warm ones.
- different modules for offices, homes (balcony, laundry, air conditioner) and shops, and a different mix per building.

**PBR.** Texture sets at true scale, and the same set at different sizes on neighbouring surfaces so nothing repeats. Two layers on big surfaces: a large soft one (stains, 4 to 9 m) and a fine one (grain). Metal is mostly roughness: about .17 for the polished frame, .30 with brushed normals beside it. Black products need two blacks (rubber .50 rough, pads .42) or they melt into one shape.

**Bloom.** Only what is brighter than about 55 percent glows; strength .45 to .55. Done in `finish`, so it can be tuned without rendering. If everything glows, lights are too strong or the picture is overexposed.

**Grade.** `reel.json` → `grade`: `rs gs bs` shift shadows, `rm bm` mid-tones, `rh bh` highlights. Night in a city: `rs -.06, bs .09, rm -.045, bm .06, rh .02, contrast 1.10, gamma 1.02, saturation 1.18`. Start at zero, move shadows towards blue until the black looks like night air, then stop. Check that the product's own colours still match the shop's photos.

**Path tracing.** Cycles, AgX, denoiser, 20 to 24 samples at full size are enough when the lights are large. Motion blur shutter .35 for action. EEVEE misses the light that bounces from the road back onto the walls; that light is what makes a wet street look right.

## 4. Water and rain

- **Wet ground sells night scenes.** Dark, rough asphalt with smooth patches: give it a clear coat as the water film and let one large soft noise drive it: coat roughness about .22 where it is only damp, .01 in the puddles, with the asphalt darker and its normal map flat there (`wet()` in `st_base.py`). Every lamp then gives a long broken reflection for free.
- Concrete in rain is mid grey, not black, and shows small rings, not dark blobs. Drops that cast hard shadows look like dirt, so switch their shadows off.
- Rain is stretched drops with transmission and a faint glow of their own, otherwise they vanish against the dark.
- **Rain with motion blur is expensive.** It took 80 percent of the time of a frame. Cut it into slabs along the fall and show each slab only while the camera can see it (`slabs()` in the example): 5.75 s went down to 1.15 s per test frame.
- An impact needs four things in the same frame: a crown of water, thrown drops, a ring running outwards, and a short camera shake.

## 5. Light that behaves

- **Area lights show up as white rectangles** in wet floors, gloss and metal. Set `lamp.visible_glossy = False` on every helper light, and link product lights to the product with `only_light`.
- For an end page: glossy floor, but a separate **matte** back wall. A single glossy sweep mirrors the lamps right behind the text.
- The product needs its own key and rim light in every shot, even in a dark city, and a brighter one in the last shot.
- Let the place explain the light: lamps, windows, headlights. If the hero shot is too dark, give the story a reason (the city's power comes back) instead of adding a mystery lamp.
- To prove "glows in the dark", make it dark: a power cut that runs outwards from the impact does it in half a second (`powered()` in `city.py`).

## 6. The last 10 percent

- Hand-held noise on the camera, small and slow, plus one shake at the impact.
- Parts that fly in should start outside the picture and never pass between lens and product. Preview every 6th to 10th frame of such a move.
- Look at single frames around each cut. One see-through frame before a cut is motion blur reaching across it: add both sides to `no_blur`.
- A smooth curve through the keys that never overshoots (`curve()` in `fall.py`) keeps a one-take dive steady.
- Look at 5 frames at full size before the long render: hook, fastest moment, hero, darkest, end page.
- Fixing one shot after the render: build a second .blend with the fix, render only its frames over the old ones, and compare the two frames where old and new meet.

## 7. Speed

A 1080x1920 frame of this street (about 32,000 copied parts, rain, puddles) took 4 to 9 s, 6 on average, on an RTX 4060 laptop at 24 samples; 450 frames took about 45 minutes. Preview at `--scale 30`. Several builds can run at the same time in separate folders; renders can't.

End page in its own file: `reel.py build card.py`, then `reel.py render 1-75 --blend card.blend --offset 450`.

## 8. Sound

Real recordings for hits, clicks, latches, splashes and whooshes; synthesised beds for wind, rain, hum and beat. `reel.py sfx find metal click`, put `{"type": "file", "id": "...", "at": 6.23, "db": 2}` in `reel.json`, then `reel.py sfx get`. `at` is the moment on screen; the kit knows where in each file the hit is.

- Stack a big moment: a sharp click, a body (metal, wood, water) and a deep boom.
- Draw air in just before the biggest hit, and go nearly silent after it.
- Keep the beds low. The usual fault is wind and beat burying the clicks. Compare the level 60 ms before and 40 ms after each hit: it should jump by 5 dB or more.
- `check` prints the loudness; aim for about -14 LUFS with `drive`, and keep the limiter under about 6 dB, more than that flattens the hits.
- You still can't hear it. Say so.
