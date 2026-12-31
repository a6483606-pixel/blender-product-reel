# From niche study to shot list

Length 12 to 17 seconds. 9:16, 1080x1920, 30 fps.

## The shape that works for problem-solving products

| Part | Share | Job |
|---|---|---|
| Hook | 0-2 s | Name the group and their pain: "[X] owners know this pain". The problem is visibly happening. |
| Cause | 2-4 s | Fast move to the exact thing that causes it. |
| Product | 4-6.5 s | The product alone, lit so its shape is clear at phone size. |
| How it works | 6.5-9 s | **The hero shot.** Something a phone can't film: the wall turns to glass, a cut-away, a scan. |
| Proof | 9-12 s | The light turns on, the thing holds, the needle moves. Never cut before this. |
| Relief + offer | 12-14 s | The first scene again, now fixed. Price appears as soon as this shot starts. |
| End card | 2 s | Product on a clean light background, name, price, pack size, website, "link in bio". |

Start with movement. A shot from high above that dives into the scene in one take stops thumbs better than a static frame, and the hook caption can already be on screen during the dive.

End close to the opening view, so the loop feels natural.

## Choosing the look

One new idea per reel. If the style is "futuristic", keep the world real and let only the product shot and the see-through shot be futuristic. A fully neon world looks like every other CGI clip and hides whether the product is real.

Avoid what CGI does badly: hands, faces, cloth in close-up, liquids. Let the product move by itself.

## Captions

- Two to five words at a time, one idea each, on screen long enough to read twice.
- Say the pain in the group's own words (take them from the comments).
- One coloured word per caption: amber for the problem, blue for the product, green for the fix.
- Put them where nothing important is. Check against every shot; a caption over the traffic light ruins the traffic light.
- Keep clear of the app's own buttons: roughly the top 220, bottom 320 and right-hand 120 pixels.
- Price earlier than feels polite, and long enough (2 s or more).

In `reel.json`: `{"from": 2.1, "to": 3.2, "y": 590, "size": 102, "text": "Engine OFF.\n[Every. Single. Signal.](#FF9B1E)"}`. Use separate entries for lines of different size. `"plain": true` with a dark `"color"` suits a light end card.

## Sound

`reel.json` events: `ambience`, `whoosh` (camera moves), `slide`, `click` and `boom` together (the moment it snaps in), `chime` (proof, price), `pad` (product shot), `beat`, and `engine` with an rpm curve. Put the click on the exact frame of contact: `(frame-1)/fps`. All of it is synthesised, so there's no licence problem; the owner can lay a trending track over it in the app.

## Planning frames

Name the shot starts once (`S1, S2, S3 ... END`) and derive everything from them: lights, visibility, captions, sound. You will retime this reel at least twice.

## Show the user

A table (time, shot, caption), the hero shot in one sentence, what is realistic and what is stylised, and what you still need from the owner.
