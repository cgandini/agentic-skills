# What was tried, with numbers (8 to 27 December 2026)

The first real project was a cabin of three stone volumes on a deck, with a lake and mountains in the view. The client and the project are left out; what is kept is what was measured. The later sections were tested on the invented house in `example/`.

| Attempt | What happened | Lesson |
|---|---|---|
| Video between AI stills (Veo, first and last frame) | Doors slid out of walls, armchairs moved, rooms cross-faded | Two stills of a room never share exact geometry |
| Blender stills finished in Nano Banana with an old photo as reference | It copied the photo and lost the camera | One input image, look described in words |
| Blender clips of 5 to 8 s, then Flow "Edit this video" (16/12) | 9 of the 11 clips with a base follow the camera. Failed: lake terrace (S09) and closing flight (S11) | Short clips work. But each one got its own light and the film was joined with cross-fades |
| One continuous take of 64 s, cut in pieces of 8 to 10 s for Flow (17/12) | Best finish of all, but the 3 pieces measured fail: gallery 32%, bedroom 46%, kitchen 43% of the time outside limits | The camera was too fast and the pieces did not match each other |
| Same take with better materials and real landscape (18/12) | Good base. Render stopped at frame 418 of 769. Flow still lagged on the steps, also with 24 real fps | The lag comes from the camera, not from the frame rate |

## The camera of the continuous take, measured

- 996 degrees of accumulated turn on foot, 73 degrees/s at the worst point (inside the bedroom). 29% of the walk turned faster than 25 degrees/s.
- 41% of the walk was faster than 1.3 m/s, with 2.3 m/s at the entry steps.
- The lens went from 25 to 20 mm while walking towards the house, so the picture zoomed out as the camera moved in. That is the stretch where Flow always lagged.
- Bedroom: where Flow lagged, the camera was turning at 52 degrees/s on average; where it did not, at 22. Gallery: 8.8 against 4.3.
- Kitchen: no such relation (21 against 24). There the base had interpolation ghosts, and Flow changed the lamps and opened a view that was not in the model. Speed is the main cause, not the only one.

## Render times (M2 Max, Cycles on Metal)

- 1600x900, 512 samples: 2.3 to 3.8 minutes per frame.
- 1280x720, 40 samples: 21 to 30 seconds per frame. One minute of film at 24 fps is about 8 to 12 hours.
- EEVEE was discarded: the shadow buffer overflowed and the glass failed.

## The camera by shots (23 December)

- The same visit in 11 shots, 71 seconds, 1,707 frames. Fastest turn on foot 12.7 degrees/s, most turn in one shot on foot 36 degrees, top walking speed 0.95 m/s, one lens per shot.
- Grey video, whole film (12 shots at the time): 991 seconds of render, plus 157 to assemble the scene.
- What the grey video showed, before spending on anything else: the roof appeared in one frame because its fall started inside the picture; the first version of the kitchen shot looked along the glass and only showed the kitchen at the end; two shots showed too much bare wall. Two consecutive shots of the living room looked almost the same, so the cut felt like a skip and one was dropped. All fixed in minutes.
- The bedroom window had a slot of 7 cm between wall and frame, from floor to roof. It came from the model, not from the AI. `--rendijas` was written because of it.
- Flow does follow these shots: in the pilot there was no lag. But its finish was timid or drifted, and it cost 72 credits in tests. It was replaced by the method below.
- Walls traced from an image have uneven ends. With materials on, those joints show as black vertical lines beside the windows, even where no light gets through. They were covered with pieces of the same stone, 1 mm proud. A model built from `planta.json` does not have this problem.
- The opening used a coloured plan and it was rejected: it has to be a black and white sheet.
- One still per shot with materials (1280x720, 24 samples), Blender alone and no AI finish, already looked close to the reference photos. Look at those stills before paying for an AI finish.
- The Cycles base used about 28 GB of memory on a Mac shared with other sessions, and it had to be stopped halfway. Run it at night, alone on the machine. Without `--rehacer`, `previa.py` goes on from the last finished frame. Check the number of frames, not the exit code: a render that was cut can still return 0.

## The finish carried from stills (26 and 27 December)

- 11 shots, 1,731 frames, 57 finished stills (3 to 9 per shot), 0 credits. No paid clip was used in the final video.
- The camera check gives 0% outside limits and no lag in every shot, because the frames are the model's own.
- Part of each frame that a finished still really covers: from 80% to 97% on average. The rest is filled from the 3D frame and from its neighbours.
- Geometry pass: 1 second per frame. Carrying the finish: about 1 minute per shot of 5 seconds. Each still: 30 seconds in Nano Banana. The slow part is still the Cycles base, 15 to 34 seconds per frame.
- What took the time was looking: every defect was found in enlarged windows, borders of the moving roof and contact sheets, never in the scores.
- Stills that had to be thrown away: those where a photo of the landscape or another view of the house was attached (the camera moved), and those of almost empty walls (it painted alcoves).
- A cut between two shots needs nothing special if the stills of one shot are started from a frame carried from the other, or from the same stone and wood samples.

## 27/12: from 11 shots to one take

- The verdict on the 11-shot film: "it is not continuous, it is missing the scenes in between". The jumps between shots were up to 12.5 m and 171 degrees. Separate shots had been chosen because AI video generators make short clips; with the exact projection that reason is gone.
- The 2D sheet at the start was also taken out, and the roof was asked to slam down. A real fall from 22 m, with only the last 0.6 s inside the picture, reads as a hit. 0.3 s in the picture was too short: it looked like a pop.
- One take of 96 s, 129 m of path, 40 keys, turns up to 40 degrees/s, no jump between frames. Designed on the free-space map, with three rounds of samples.
- 57 finished stills from the 11 shots cover 89% of the new take on average. The holes are the moments that did not exist before: patio to bedroom, bedroom to kitchen, and the way out of the kitchen.
- 27/12, day: the grey draft was approved and the finished version asked for at once. 1 of every 4 Cycles frames (about 18 s each, 580 frames instead of 2,307) brought nine hours and a half down to three. 21 new stills, 0 credits.
- One good still of a wall is enough: its neighbours come out right by projection alone. Before making a still, carry what already exists to that frame and look: half of the planned stills were not needed.
- What Nano Banana invents when a gap in the picture is small or empty: a lake or snow behind a house where there is dry land, a peninsula in the water, a second flush plate, a timber floor over concrete, bushes on the shore, and a higher horizon in aerial views. Say in the prompt what is there AND what is not ("dry slope, NO lake, NO snow"). If the house came out well and the landscape did not, compose: house from the still, landscape from a neighbour carried by depth.
- Do not add an old still at a moment where it is seen from a very different angle just to fill a hole: it tints the walls.
- Water changes colour with the angle: deep from above, pale when seen flat. Two stills never paint the same water, so the colour of the new one is matched to its neighbour by that angle, and stills that look at the water from another angle do not vote.
- The finish ran in blocks behind the base render. The first 18 seconds were ready while the render was at 30%, and five defects were found and fixed before the rest was computed.
- A brightness step of 3 levels in 255 between two frames, found by `control_saltos.py`, led to the biggest gain of the day: the ceiling had been marked as a moving part for the whole take, so no still was used on it. The number looked harmless; look at every step above 2.

## 27/12, afternoon: closing the single take

- 2,307 frames, 0 credits. The first complete version was ready at midday; the rest of the day went into five defects of the landscape, none of the house. **The house comes right by projection; the landscape is what costs.** Start with it next time.
- Far shore that changed shape behind each window pane: solved with one fixed landscape for all of them. It should have been the starting point.
- Dark line on the hills: the edge of the barbecue of ANOTHER still, painted 3 px outside its place and carried onto the background. To find which still is guilty, remove them one at a time in one frame (`acabado-continuo.json` without that entry, one `hibrido`, all in parallel: under a minute). Then erase a band of 15 to 20 px next to that edge.
- Shrubs as pale blue cut-outs, tufts floating on the lake: the still and the model disagree at the water's edge. `borrar_contradicciones.py` erases both cases from depth and colour, in all the stills at once.
- Water painted where the model has land: look at the geometry (`k`, `z`) before choosing which still is right. Erase the wrong ones, on one side of ONE fixed direction in the landscape, so the cove ends at the same place in every frame.
- Two stills with another haze on the same mountains, or another tone of gravel: match mean and contrast in the PNG. No new generation.
- One new still in the middle of a difficult stretch (frame 2046), made on top of what was already carried, fixed about 60 frames at once. Naming the defect in the prompt ("along the edge there is a plain brown band with small holes: finish it as the gravel next to it, and keep the water line where it is") worked at the first try, twice.

## 27/12: the finishes sheet, tested on the example house

- Two sheets on the same plan and camera (light oak and plaster; stone, dark wood and olive fronts, with a longer island and another lamp). Only the sheet changed: model, board, prompts and light came out of the programs.
- One finished still of the kitchen per version, 0 credits, first try: window, counter, tap, island and fridge in the same place. The view, which the 3D had as a flat pale green, came out as the same dry plain and hill in both.
- What the test found and is now fixed: textures with the wrong colour (`tenir`), dark interiors (soft lights at the windows and ceiling), an outside burnt by two suns (HDRI with its own sun plus `sol`), zone names in English on a board meant for the client.
- `gancho_paisaje.py` was run on that house too: 83 objects hidden, the view alone in 6 seconds. The ground came out as one flat pale colour: give `terreno` a texture (dry grass, gravel) as any other material, or the still has nothing to refine.
- Not tested yet: a whole walk of that second house, and changing one piece of furniture in a film that is already finished.

## 27 December 2026: a plan has no heights

- With only a floor plan, the skill must ask for ceiling heights, kind of roof and so on. It had one line, "2.60 m, flat; mark it as assumed", and nothing to mark it with: an assumption written in `planta.json` looked the same as a fact.
- Now: twelve topics in `alturas.py`, who said each one in `de_donde`, and a sheet with the four sides where the assumed heights are orange.
- Tested on the example house with one slope, gable, hip, butterfly, and flat behind a low wall: all the models came out closed (no ray leaves a room). Six wrong answers were tried (no slope, no side, unknown kind, two figures that disagree, an L with a hip roof, a low wall on a gable) and each one is refused with its reason (the L is solved since later that day, see below).
- Found by the test: a flat ceiling at the height where a sloped roof rests on the wall was refused, and it is the most common case. Two gables over wings that touch do cross: solved the same day, see below.
- Not tested: a real client answering the questions.

## 27 December 2026: roofs that meet

- The problem: the meeting of the roofs in a house in L.
- The rule: carry each side on past the inward corner to split the outline into wings that overlap, roof each wing as if it stood alone, and keep the highest one at every point. The valley is the line where two are equal. No booleans, no drawing by hand.
- A lower wing (`entra_en`) goes on into the other roof until it dies against the slope that faces it, and what is hidden of both goes away.
- The ridge of a wing that goes in points at the other roof. "Along the longest side" gave a gutter against the wall in the example house.
- Checked with numbers on 18 houses (L, T, U, Z, cross, a wing at 45 degrees, lower wings, a rotated one): no gap, no overlap, no step, and in the hip roofs with square corners the exact height at every point. Built in 3D: no ray leaves a room, with the rooms open up to the roof.
- A lean-to against a taller wall (`alero` null on that side): the eaves of the taller house used to go on into its room. Now they stop at the wall, unless they pass clear above.
- Four sides seen flat do not show a valley. `control-fachadas.jpg` now has two views from above.
- Not tested: a real house in L from a client's plan, nor one taken to the finished video.

## 27 December 2026: the light that changed along the take

- The continuous video was approved, with a request to pass it through Flow to fix the shadows and lights that changed.
- Measured first: two faults, not one. The light of the walls drifted because every still came back from Nano Banana with its own light; the small shadows changed where one still faded into the next.
- Flow fixes neither of them well. It follows the clip it gets, so it keeps the drift. What it does clean: specks behind plants, faint seams, shimmer.
- What fixed it: compare the finish with the 3D render at every point of the house and keep one difference per point (`luz_fija.py`), first at the scale of a wall, last at the scale of a stone.
- Order for the next house: `luz_fija.py` right after the finish, before showing the video. Flow only if specks remain.
- A mistake that the numbers did not show: the correction burnt the sky reflected in a glass door. Found by looking at the frames next to the approved ones. It is now a rule in the script.
- A smudge or a cut in the far landscape has a fixed direction. Measure it once over several good frames, by direction, and apply the same correction to every frame: it does not flicker. What a wall was hiding is completed as a mirror image, which has no edge.
- Then a person saw what the numbers had left out: around 1:30 the lake and the mountains changed. `control_luz.py` and `luz_fija.py` stop at 60 m. A check that covers only the house does not speak for the landscape: look at it apart.
- Three causes together: another texture on the hills in every still, water going from grey-blue to teal, and a straight edge between lake and shore that slid 5 degrees in two seconds, because some stills painted water where the model has land. The first two are solved by `paisaje_fijo.py`; the third needs a decision about what is there, written once in a hook.
- Not every change is a fault: water seen from above is teal and from low down grey, and a hill gets lighter when the camera comes out from behind a pane of glass. Correcting those makes the video worse.

## 28 to 30 December 2026: a second real house, one continuous take (137 s, 3,296 frames, 0 paid credits in the film)

**Clips with cuts were tried first and rejected.** Nine separate Flow clips are not a walkthrough: the film is one continuous take, and the grey video is approved before any finish or any credit is spent (269 credits had been spent without that approval).

Grey stage:
- `previa.py --suelo` did not measure the floor for a `continuo` shot, and the camera walked at 1.18 m indoors. Fixed: it reads the stops on foot, those with `[x, y]`. Run it again when the path goes somewhere new, and look at the eye height in the grey video.
- Doors that are closed in the stills hide a wrong swing. Before opening them for the walk, compare every swing with the plan: three were wrong.
- Doors of 0.75 m leave about 0.28 m each side: the path has to cross them square and centred, also on the way back.
- In a tiny room the camera enters looking at the best wall, turns to the fixture beside the door from the far corner, and walks out facing the door. Backing out never showed the toilet. When `rumbo` goes on turning instead of coming back, subtract 360 from the later stops and nothing else changes. Do not add a `lente` in the middle of an existing take: it changes the lens of hundreds of frames around it.
- The falling roof has to start above the camera, not only high: with the camera at 36 m, `techo_desde` 24 pops in and 48 falls in from outside the picture.

Finish:
- The approved stills of the house are the best start: give them passes with their own cameras (lens shift = picture moved) and list them in `fotos`. Six of them covered 72 to 91% of the living room. About 60 finished stills covered the 137 seconds.
- A still made with the front door closed can carry a false glow or ghosts to the frames of the door crossing: take it out of the crossing.
- Slivers of another colour behind window mullions are floor that every still hides behind a mullion. A still from another position fills them; one more from the same path does not.
- Loose parts of a door (long pulls) modelled apart stay in the air when the leaf opens: move them with the leaf in the hook.
- Ceiling lamps of small rooms were modelled above the ceiling, so those rooms came out black. Check the height of every lamp and that every room is in `cuartos` before the base render.
- Outdoors use the same exposure as the approved photos, from the start.
- `acabado_continuo.py` uses only the stills nearest in frame order. When the camera comes back to a room, list the useful stills again at that later frame, with `{pases, base, cuadro}`.
- When something appears twice (a lamp, a handle), render that frame once without each neighbouring still: the culprit shows in half a minute. Leave it out only of that stretch and blend the ends over 10 frames.
- A material that ends where a still ends (street, deck) must come from one source: make that surface transparent in the stills that only show part of it.
- `luz_fija.py` left torn edges beside burnt whites; it now fades the correction before them.
- After removing old stills from a stretch, look at the pictures on the walls: one seen almost edge-on was repainted with another drawing. Take it back from the 3D render by exact position.
- Outlines of a still on a plain wall survive `luz_fija.py` as a faint line. On plain walls keep the render and only the blurred light of the finish. Leave burnt whites out of that average.

A more photographic look, and changes:
- Two things, in this order: (1) in Flow, ask for the photograph and not for the finish: full frame camera and shift lens, exterior a little brighter than the room, true contact shadows, plaster barely textured, real folds and seams, "no HDR, no plastic skin, no oversharpening, no saturated colours"; (2) `foto_real.py` as the very last pass over photos and film. Grain .6 for photos, strength .6 for the plans seen from above. `--pases` also smooths the stairs on thin edges, and `--jpg` keeps 3,296 frames at 1920 in about 2 GB.
- Small change, approved photos: do not go back to Flow. `parche_render.py` takes only what changed from the new render of the same camera. In the film, only the frames where the piece is visible need a new base: compute them first by projecting it on the old depth (240 frames of 3,296 here).
- `fondo_lejos.py` comes from the repair of one window. On a frame damaged on purpose it gave back the approved picture, pixel for pixel, wherever a good frame saw the place.
- The finished walk was asked for at 1.5x (137 s to 92 s): same frames at 36 per second. Offer that speed from the grey video on.
