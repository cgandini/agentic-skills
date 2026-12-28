# Google Flow: prompts, costs and mechanics

Measured between 10 and 18 December 2026. Models and prices change: read the cost Flow shows before each generation (hover the send arrow: "Generating will use N credits").

## Costs seen

| Action | Credits |
|---|---|
| Nano Banana still | 0 |
| "Edit this video", Omni 1.2 Flash, 4 s | 12 |
| "Edit this video", Omni 1.2 Flash, 5.6 s | 15 |
| "Edit this video", Omni 1.2 Flash, 8 s | 21 to 24 |
| Veo 3.1 Lite, 6 s, first and last frame | 5 |

## Still: one image, architecture locked

```
Edit this image. Keep the architecture, the camera and the framing exactly as they are: every wall,
roof edge, window, counter, step and piece of furniture is LOCKED; do not move, resize, add or remove
anything. Only improve the photographic finish so it looks like a high-end architectural magazine
photograph: <materials, one by one>, <light and hour>, <what is seen through the windows>.
```

- A new chat for each still. Two prompts in a row merge into one answer.
- Do not attach a photo of the same view: it returns that photo.
- Name the view outside. Otherwise it invents one.
- Red-line check: edges of the render in red over the finished image.

```python
from PIL import Image, ImageFilter
r = Image.open('render.png').convert('L').resize((1346, 756))
e = r.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0)
p = Image.open('terminada.png').convert('RGB').resize((1346, 756))
Image.composite(Image.new('RGB', p.size, (255, 0, 0)), p, e).save('control.jpg')
```

## Order that worked best (24 December 2026): finished stills first, then the video

1. Take one or two frames of the 3D shot: one near the end, and one that shows any opening the first one does not.
2. Finish each frame for 0 credits: open the uploaded frame, press Edit, add surface samples (a stone swatch, a close crop of the fabric, the landscape) and use the locked prompt. Do it with Edit on the frame, not with /image: direct generation changed the crop to 4:3. Do not attach a photo of a whole room: with one attached, the framing widened and stones moved.
3. Check each still with the red-line overlay.
4. Edit the video with those finished stills as the main references. They carry the approved look and the exact geometry.

In the video prompt, name every opening and say what is seen through it. "The opening on the left" was not enough: Flow closed an open doorway with a wood panel. Naming the frame, the wall behind it and the small window, plus a finished still that shows them, fixed it on the next try.

5. Run `scripts/control_video.py base.mp4 finished.mp4` and look at frames from every second.
6. Run `scripts/suavizar_flow.py finished.mp4 smooth.mp4`. Flow drops part of a camera step about every 24 frames, seen as a small tug once per second. The script adds the missing in-between frames (0 credits).

7. Compare the clip with its finished still, not only with the 3D base. A very high score in `control_video.py` (0.97 or more) means Flow barely changed the finish. `scripts/igualar_color.py clip.mp4 out.mp4 --par <frame>:<still.png>` then moves the clip towards the colour of the stills for 0 credits (colour only, no texture). Seen on an exterior with every object listed as LOCKED and two stills attached: geometry perfect, finish timid.

8. **Before paying for a clip, carry the finished stills onto the whole shot for 0 credits**: `references/exact-finish.md`. On 11 of 11 shots it made the paid clip unnecessary.

Finish one still of EVERY shot before rendering the full clips. It costs 0 credits and shows early what each shot will get wrong. Seen on ten shots: a deck behind a window became gravel, a concrete floor became timber because the deck sample was attached, a mirror showed another landscape, a half-hidden fixture was completed as a different model. The fix each time was one sentence that names the thing, its material and its limit ("the line where the boards stop stays where it is"), sent on the original frame uploaded again.

To correct one detail of a good still, press Edit on it and write "Change only <place>: ... Everything else stays pixel for pixel identical". No references needed.

Edit the original 3D clip each time, uploaded again under a new name. Editing the previous result stacks its errors.

## Video: "Edit this video"

- Open the uploaded clip and use its editor. Do not use "Video, Ingredients": the reference photos replaced parts of the scene.
- Reference images inside the editor help the look (stone, sky, landscape). Three is enough. Same three for every shot of that space.
- Prompt: say what is locked (camera path, walls, openings, furniture positions, frame by frame), then each material by name, including the ones that drifted (roof edge, floor tone, lamps), then the light. One paragraph.
- Upload limit of the browser tool: about 10 MB per call. Two clips of 8 s at 4.8 Mbit/s (two-pass) go in one call; ten stills go in another.
- The editor's player keeps showing the original. See the edited version in the project grid ("V2", "V3").
- To send in the chat: click at the end of the text, End, Return. A second click on the button cancels.
- Upload from the built-in browser: intercept `HTMLInputElement.prototype.click`, take the input, pass it the file, restore the original.
- Downloading, and every generation that costs credits, needs the user's OK.

## Shadows and light that change along the take (27 December 2026)

Start with `references/light.md`: Flow does not fix a drifting light, it follows the clip it receives. It is only for what remains after `luz_fija.py`: specks behind plants, faint seams, grain that shimmers. Send it the corrected take by pieces ("Edit this video", light-only prompt) and join them with `unir_flow.py`. It cost 372 credits for 96 seconds, tests included: state the cost first.

About Flow:

- **Pieces of 8 seconds, 24 frames in common, joins where the camera is calm.** The editor now takes 15 seconds, but the piece of 15 s followed the camera worse and cost more per second (60 credits against 24 for 8 s, 18 for 6 s, 12 for 4 s).
- **Do not name objects in this prompt.** With a list of locked objects ("the dining table, the chairs, the small shrub"), Flow added a second table with chairs and a shrub on an empty deck, once the real ones had left the picture. With "every frame shows exactly the same things as the same frame of the original and nothing more; empty floor, deck, ground, water and sky stay empty; what the camera leaves behind does not come back", 12 of 12 pieces came back with nothing added.
- One frame of the same clip as the reference: "take from it only the light and the colour, never objects".
- A turn faster than about 30 degrees per second at the end of a piece can lag in the last frames. Use the piece only up to there (`832-1009:file.mp4`) and let the next one start earlier.
- `control_video.py` did not see the invented table (score 0.92, OK). Always look at frames of the start, the middle and the end next to the ones that were sent. `unir_flow.py` also keeps the sent frame wherever Flow moved or invented something.
- The rule that keeps the sent frame also brings back specks that Flow had cleaned. Look at plants with sky or water behind them after joining.
- If the frames were corrected again after sending them, pass the folder that was sent as `--enviado`: what changed between the two then comes from the corrected frames.
- It comes back a little softer, so `unir_flow.py` returns half of the fine grain.

## Video: "Animate" between two finished stills (28 December 2026)

Tried on a 165 m2 house, with stills finished in Nano Banana from the same 3D model. Veo 3.1 Lite, first and last frame, 16:9, 8 s, 720p: **5 credits per clip**. Two of three pairs were usable at the first attempt.

- **It works for a short move inside one room**, when the last frame shows mostly what the first one already shows. Walls, furniture and lamps hold.
- **It fails when an object has to leave or enter the picture mid-clip**: lamps turn transparent, corridors dissolve. Add a middle render, or generate the pair reversed and play it backwards with ffmpeg.
- **What neither picture shows is invented**: corridors behind a door, views through a high window. Render them so that both stills show them.
- **The model resets on every new picture** to a more expensive one (24 credits). Check model and price before each send.
- Chain the clips: the last still of one is the first of the next, so the join has no jump. Remove the audio track that comes with each clip.
- This does not replace the exact-geometry finish for a single take through several rooms.
