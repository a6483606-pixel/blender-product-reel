# Example: night street, "The Fall"

17.5 seconds. A plain car key slides off a roof in the rain, a metal case locks onto it in mid-air, it lands in front of a car, the city loses power and only the buttons glow. Then the lights return and a price page follows. Shop name, price and contact are placeholders.

```
python scripts/reel.py new fall
cp examples/night-street/* fall/          # replaces the sample reel.json
cd fall
python reel.py textures
python reel.py sky
python reel.py build fall.py              # -> scene.blend, frames 1-450
python reel.py build card.py              # -> card.blend, the price page, 75 frames
python reel.py render 1-450 --samples 24
python reel.py render 1-75 --samples 40 --blend card.blend --offset 450
python reel.py sfx get
python reel.py finish
python reel.py check
```

About an hour of rendering on an RTX 4060 laptop. For a look first: `python reel.py render 20,110,206,241,400 --scale 30 --out test`, then `python reel.py sheet test`.

| File | Holds |
|---|---|
| `fall.py` | the animation: path of the key, parts docking (`part`), rain (`slabs`), splash, rings, power cut, lights, three cameras |
| `city.py` | street, building modules with rooms behind the glass, skyline, lamps, traffic, roof kit; `glow` and `powered` for the power cut |
| `st_base.py`, `st_tree.py`, `st_rick.py`, `lathe_src.txt` | wet road (`wet`), trees, auto rickshaw, turned shapes |
| `hatchback.py` | a small car without a badge, with working lamps |
| `key.py` | the product: key, case halves, screws, strap that bends |
| `card.py` | price page |
| `still.py`, `strip.py` | the before and after strip of the upgrade steps |

## The upgrade strip

Set the environment variable `STAGE` to 0, 1 or 2 before `python reel.py build fall.py`; it saves `stage0.blend` and so on, with only the steps up to that number (no `STAGE` means the full scene). Then:

```
python reel.py run still.py EEVEE 32 raw0.png --blend stage0.blend      # same for 1 and 2
python reel.py run still.py CYCLES 64 raw5.png                          # the full scene
python strip.py                                                         # -> stages/steps.png, bloom and grade added here
```
