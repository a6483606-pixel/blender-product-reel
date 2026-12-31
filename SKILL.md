---
name: blender-product-reel
description: Turns a link to a social page, reel or shop into a finished vertical product reel (Instagram Reels, YouTube Shorts, TikTok) made in Blender, from studying which videos work in that niche, through concept, modelling from real photos, realistic city or room scenes, textures and light, camera moves, render, captions and sound effects, to a checked MP4 and an optional pitch email. Use it whenever someone shares an Instagram/YouTube/TikTok page or a product link and wants "a video like this but better", a 3D or CGI ad, a product animation, a Blender commercial, a sample reel to win a client, or asks to analyse a page's niche and make content for it, even if they don't mention Blender or the word "skill". Also use it to change a reel made this way (new shot, earlier price, more realism, different product).
---

# Blender product reel

Link in, finished reel out. The result should make a viewer in the niche think "that's my problem", then "that's clever", then "where do I buy it".

Two ideas carry the whole process:

- **The page tells you what to make.** View counts show which problem people care about. Good looks can't rescue the wrong subject.
- **You never see the reel the way a viewer does**, so look at pictures constantly: test frames, contact sheets, the finished video. Most quality comes from this loop.

## What you need

Blender (built and tested on 5.3; older versions may need small fixes), ffmpeg, Python with numpy, and ideally a GPU. A browser tool for the research. Check with `python scripts/reel.py doctor`. If something is missing, tell the user what and why before installing.

## The steps

### 1. Study the page
Read `references/niche-study.md`. Watch the given reel frame by frame, collect views for every reel you can see, group them by topic and compare medians, then read the comments and the product page. Finish with a short answer: what works, what doesn't, why the winning video won, and what it leaves out. The missing part (the problem never shown, the proof cut off) is usually your concept.

If the user has a theory ("only car videos work"), test it against the numbers and say plainly where it holds and where it doesn't.

### 2. Agree on the concept
Read `references/story.md`. Give a shot table with times, captions and the one hero shot nobody else in the niche has. Ask only what you can't find out: exact product size, facts the video will claim, price and link.

The user usually wants to see something quickly. When they say "just make it", work the product's shape out from close-up frames and product photos, note your guesses, and carry on.

### 3. Build
```
python scripts/reel.py new <short-folder-path>     # on Windows keep it short: paths over 260 characters break Python and Blender
cd <that folder>
python reel.py textures
python reel.py build
python reel.py render 1,60,120 --scale 50 --samples 24 --out test
python reel.py sheet test
```
`new` copies the kit and a working 5 second sample. Rewrite `scene.py` for the product and `reel.json` for captions, sound and planned cuts. Read `references/blender-craft.md` before modelling: it holds the kit's functions, the order in which realism pays off, and mistakes that cost hours.

**Photos before polygons.** Look up real photos of every single thing you are about to model (product, car, building, street, roof) and model from those, never from memory. Then climb the upgrade ladder in `references/realism.md`: base, procedural instancing, PBR textures, emissive bloom, colour grading, path tracing. One step at a time, same camera, one saved picture per step, so the user can see and compare what each step adds. Read that file whenever the product needs a place around it or someone asks for more realism.

`examples/night-street/` is a 17.5 second reel: a one-take fall from a roof down a rainy city street, parts locking on in mid-air, a water impact, a power cut that proves the glow, and a price page. Borrow from it for rain, wet roads, buildings with real rooms behind the glass, traffic, splashes and flying assembly.

`examples/car-accessory/` is a complete 16 second reel: a drone shot over a city that dives through a car's glass roof to a dashboard button, a hologram scan, an x-ray shot and an end card. Borrow from it when the job needs a street, buildings, trees, traffic, a car interior, volumetric light or an outside-to-inside camera move. Each README says which file holds what.

Build the product first and compare it with the real photos from the same angle. Everything else may be simplified; the product may not. Never change its design unless asked.

### 4. Look, fix, look again
Render one small frame per shot, make a sheet and **open the picture**. Ask of each frame: is the product the clearest thing here? Would someone in this niche find a mistake? Does anything look like CGI? Fix the worst thing first. Once a shot works as a still, render every 5th to 10th frame to judge the movement.

Time one full-quality frame, multiply, and give the user a clock time. Start the full render only when every shot has passed as a still.

### 5. Render
```
python reel.py render 1-480          # skips finished frames, so it can be interrupted and resumed
python reel.py live                  # the user can watch frames arrive in a browser
```
Run the render in the background; one GPU render at a time. People like watching, so offer the live view early. Render frames only; never render straight to video, because fixing 10 frames should cost 10 frames.

### 6. Finish and check
```
python reel.py sfx get                # real sound effects named in reel.json (free, CC0)
python reel.py finish
python reel.py check
```
Read `references/deliver.md`. `check` finds missing frames, silence, wrong loudness and jumps that aren't planned. List intended light flashes in `flashes` and intended blackouts in `dark` (`[[244, 338]]`) in `reel.json`, but only after looking at those frames. Then open `check_sheet.png` yourself and look for covered faces, unreadable captions and a dark product. If a shot isn't good enough, re-render that shot and say so; a later good reel beats an on-time weak one. Keep every sent version (`reel_v1.mp4`, `reel_v2.mp4`).

### 7. Hand over
Send the file and say what's in it, what is a guess, and what the owner must confirm before posting. You can't hear, so say the sound needs a listen. If the reel is a pitch, `references/deliver.md` has the email.

## Changes the user asks for

Treat feedback as pointing at the weakest part, not only at the words. "Design the interior properly" means go back to real photos and rebuild, not add two props. After each version, name the weakest part yourself; it's usually the next request.

Work out which frames a change touches and re-render only those. A caption, price or sound change needs no render at all. When frames are added at the start, shift everything with one offset constant instead of renumbering by hand.

## Honesty, because this is advertising

- Show only what the product really does. If the video claims something nobody has confirmed (a light turning on, a fit, a size), ask, and repeat the open question at hand-over until it's answered.
- Every fact on the end page (models it fits, phone, delivery, price) must come from the shop's own posts; go back and check before the final render. No price found? Write "DM for price", never a guess.
- Illustrative views (x-ray, internals) are fine; say they're illustrative.
- Realistic CGI can pass for real footage, so suggest a short "3D animation" note in the post.
- Study other people's reels for what works; don't copy their footage, music or design. Leave car makers' and other companies' logos out unless the user has the right to use them.
- Report view numbers as you saw them, with how many reels you could see. Don't invent reach or promise results.
