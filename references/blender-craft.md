# Building it in Blender

Contents: 1 how a project works, 2 the kit, 3 order of realism, 4 the hero shots, 5 camera, 6 light, 7 traps, 8 speed

## 1. How a project works

`scene.py` builds everything from code, so any change is an edit plus a rebuild of a few seconds, and nothing gets lost. `reel.py build` runs it in a hidden Blender and saves `scene.blend`; `reel.py render` renders frames from that file. Errors land in `job.err` and are printed. The user's own open Blender window isn't touched.

If a Blender connector is available, it can show the user a build live in their window. Do that in a new scene, never on top of their work.

Units: 1 = 1 cm. x right, y away from the camera, z up. Split a big project into files (`interior.py`, `street.py`) and `exec` them from `scene.py`, as the car example does.

## 2. The kit (`from kit import *`)

| Function | Use |
|---|---|
| `setup(end)` / `save()` | first and last line of `scene.py` |
| `mat(name, colour, rough, metal=, coat=, bump=, emit=, xray=)` | material; `bump=('layers', 13, .22, .012)` gives fine 3D-print lines; `xray=True` allows glass mode |
| `tx(m, [(set, tile_cm, strength)])` | real texture set on a material, no UVs needed, adds ambient occlusion. Sets: leather plastic perf grille carpet fabric brushed smudge wrinkle quilt asphalt plaster bark pavers |
| `box`, `loft`, `tube`, `disc`, `text`, `mesh`, `sweep`, `outline`, `stitch` | shapes. `loft` stacks rounded rectangles (buttons, housings, screens); `sweep` runs a profile that changes along x (dashboards, car bodies); `stitch` makes real thread |
| `cam(name, first_frame, lens, fstop, [(frame, position, looks_at, focus, lens)])` | one camera per shot; a timeline marker makes the cut |
| `light(name, kind, position, target, energy, colour, size)` | area lights at this scale need thousands of watts |
| `show(objs, (first, last))`, `on(lamp, energy, (first, last))` | who exists, and which light burns, in which shot |
| `only_light([lamps], [objs])` | light linking: rim light on the product only |
| `move(o, frame, loc, rot, scale)`, `key(...)`, `insert(...)`, `interp('LINEAR')` | animation |
| `glass(0..1, frame)` | turns every `xray` material see-through |
| `scatter(name, [variants], points, rot, size, idx)` | procedural instancing: thousands of copies of a few variants (windows, leaves, drops, cars) |
| `glow(name, colour, strength, rand=, off=, cool=)` | lamp and window material; every scattered copy differs in brightness and colour, some stay dark |
| `mirror_floor`, `backdrop`, `world(hdri=)`, `air(...)` | true reflection, studio sweep, sky, haze |

Textures and sky are generated, so nothing needs a licence.

## 3. Order of realism

What a viewer notices, in the order it pays off (`realism.md` has the step by step version for whole scenes):

1. **Right proportions**, taken from several real photos of the real thing. Nothing below rescues a wrong shape.
2. **Bevels on every edge.** Real edges catch light; razor edges say CGI.
3. **Light with a direction**, large sources and soft shadows, plus dark contact where things touch (ambient occlusion).
4. **Roughness variation**: smudges on gloss, grain on leather. Uniform gloss looks like plastic.
5. **Normal-mapped textures** at true scale. Leather grain is about 1-2 mm; oversized grain makes a toy.
6. **Small story details**: stitching, gaps, screws, screens showing the right message ("ENGINE AUTO STOP", then "ENGINE ON").
7. **Depth of field**, gentle. Heavy blur hides a weak background but also says so. If the background is weak, build it.
8. **Air**: thin haze and light shafts outdoors.

Fine grain disappears in wide shots on a phone. Spend texture time on the close-ups.

## 4. Hero shots that worked

- **X-ray:** housing materials get `xray=True`, internals (spring, circuit board) are shown only in that shot, and `glass()` fades in over about 14 frames. Edges glow, faces nearly vanish. Tell the user the internals are illustrative.
- **Hologram scan:** product floating above `mirror_floor`, a thin glowing ring lying *flat* (upright rings make a messy figure of eight in the reflection). Give a dark product its own strong key and rim through `only_light`; the first version of this shot is nearly always too dark.
- **Dive from outside to inside:** one camera path. Let its height shrink by a constant ratio per frame, not a constant distance, so the zoom feels even. Aim blends from skyline to roof to dashboard. Objects in the way disappear only after the camera has passed them.
- **Suit-up:** the parts chase the falling product, then dock one by one in slow motion, each with its own sound: soft part, metal frame, screws one after the other, strap. Slow the world, not the camera.
- **One-take fall:** camera and product share one path, so there is no cut from roof to mid-air. Cut only just before the impact.
- **Blackout proof:** for anything that glows. Impact, the city loses power outwards from that point, only the product's light is left, then the car's unlock flash brings the light back.
- **End card:** cream sweep, or wet black stone with a matte dark wall for a night reel; two copies of the product, large soft key, slow turn, no hologram.

## 5. Camera

Let the camera move in every shot, slowly, and end each move settled. Fast moves get motion blur (shutter 0.5; about 0.25 for very fast dives). 22-28 mm for rooms and cars, 45-60 mm for products. The f-stop in `cam` is already scaled for centimetres.

A cut with a jump in object position needs `no_blur` for the frames on both sides in `reel.json`, otherwise the blur smears across the cut.

## 6. Light

One main direction per place, and the same sun in the first and last scene. Use `on()` so lights from one shot don't leak into the next. Outdoors: HDRI for fill and colour, a sun lamp for shadows (angle 1-9 degrees for softness). Light shafts need three things: haze (`air`), a narrow sun, and something that blocks part of it; an invisible patchy plane high above works. Let lamps other than that sun skip the volume, or everything turns to fog.

If haze washes the picture out, lower the density before touching the light.

## 7. Traps that cost real time

- **Blender hides script errors** in background mode, and the Microsoft Store version prints nothing. Always go through `reel.py`.
- **Things popping into view.** When an object must appear in a shot, let it enter from outside the picture over 8-10 frames, or fade it. `check` finds jumps; for slow shots also compare neighbours by eye.
- **Interpolation:** Blender ignores its own preference for keys added by scripts. `interp()` plus `insert/key/move` handles it; a plain `keyframe_insert` is always eased.
- **Name clashes** when files are `exec`'d together: a reused one-letter variable once deleted the world. Use trailing underscores or long names in add-on files.
- **Module names:** don't call a file `gpu.py`, `bpy.py` or `mathutils.py`.
- **Hidden in render, not in viewport** (or the reverse): `show()` sets both.
- **Long Windows paths** (over 260 characters) fail with strange errors. Use a short project folder.
- **Boolean, bevel, then scale:** apply sizes in the mesh, not through object scale, or bevels stretch.
- **Old test frames** in the same folder mix with new ones in the sheet. Use a new `--out` folder per test.
- **White rectangles in the floor** are your own area lamps mirrored in it. `lamp.visible_glossy = False`.
- **One see-through frame at a cut** is motion blur; put both sides of the cut in `no_blur`.
- **A new light can break old shots.** After any lighting or material change, test one frame of *every* shot.

## 8. Speed

`--scale 50 --samples 24` for tests, `--samples 48` for the final; the denoiser does the rest. On an RTX 4060 laptop the table-top sample took about 1.3 s per full frame and the car example about 11 s. Always measure a full-quality frame before promising a time, and add a margin for one re-render. Volumes and glass are the slow parts. Don't run two GPU renders at once. The computer has to stay awake and plugged in; say so. Rain with motion blur can take most of a frame's time; see `realism.md` for the fix.
